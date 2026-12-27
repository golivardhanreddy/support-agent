import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from src import agent, main


HITS = [
    {
        "title": "First steps",
        "text": "Create a FastAPI application.",
        "url": "https://fastapi.tiangolo.com/tutorial/first-steps/"
    }
]


class FakeResponse:
    def __init__(self, data):
        self.data = data

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.data


def ollama_response(output):
    return json.dumps({
        "message": {"content": json.dumps(output)},
        "prompt_eval_count": 12,
        "eval_count": 5
    }).encode("utf-8")


class AgentTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.ticket_path = Path(self.temp_dir.name) / "tickets.jsonl"
        self.ticket_patch = patch.object(
            agent, "TICKETS_FILE", self.ticket_path
        )
        self.ticket_patch.start()

    def tearDown(self):
        self.ticket_patch.stop()
        self.temp_dir.cleanup()

    def test_billing_request_is_classified(self):
        reason = agent.handoff_reason(
            "I need a refund for my payment"
        )
        self.assertEqual(reason, "billing or payment request")

    def test_account_deletion_is_classified(self):
        reason = agent.handoff_reason(
            "Please delete my account"
        )
        self.assertEqual(
            reason, "account deletion or closure request"
        )

    def test_handoff_ticket_is_saved(self):
        result = agent.hand_off(
            "I need a refund",
            "billing or payment request"
        )

        self.assertEqual(result["action"], "handoff")
        self.assertTrue(self.ticket_path.exists())

        ticket = json.loads(
            self.ticket_path.read_text(encoding="utf-8").strip()
        )

        self.assertEqual(ticket["question"], "I need a refund")
        self.assertEqual(
            ticket["reason"], "billing or payment request"
        )
        self.assertIn("time", ticket)

    def test_billing_bypasses_ollama(self):
        with patch.object(
            agent, "search",
            side_effect=AssertionError("Search should not run")
        ):
            result = agent.ask(
                "Please refund my subscription payment"
            )

        self.assertEqual(result["action"], "handoff")
        self.assertTrue(self.ticket_path.exists())

    def test_successful_ollama_answer(self):
        output = {
            "action": "answer",
            "answer": "Import FastAPI and create an app instance.",
            "sources": [1]
        }

        with patch.object(agent, "search", return_value=HITS):
            with patch.object(
                agent.urllib.request,
                "urlopen",
                return_value=FakeResponse(ollama_response(output))
            ):
                result = agent.ask("How do I create a FastAPI app?")

        self.assertEqual(result["action"], "answer")
        self.assertIn("FastAPI", result["answer"])
        self.assertEqual(result["sources"], [HITS[0]["url"]])
        self.assertEqual(result["tokens"]["in"], 12)
        self.assertEqual(result["tokens"]["out"], 5)

    def test_duplicate_source_urls_are_removed(self):
        duplicate_hits = [
            {
                "title": "First steps",
                "text": "Create a FastAPI application.",
                "url": "https://fastapi.tiangolo.com/tutorial/first-steps/"
            },
            {
                "title": "First steps continued",
                "text": "Define path operations.",
                "url": "https://fastapi.tiangolo.com/tutorial/first-steps/"
            }
        ]

        output = {
            "action": "answer",
            "answer": "Create a FastAPI application.",
            "sources": [1, 2]
        }

        with patch.object(agent, "search", return_value=duplicate_hits):
            with patch.object(
                agent.urllib.request,
                "urlopen",
                return_value=FakeResponse(ollama_response(output))
            ):
                result = agent.ask("How do I create a FastAPI app?")

        self.assertEqual(result["action"], "answer")
        self.assertEqual(
            result["sources"],
            ["https://fastapi.tiangolo.com/tutorial/first-steps/"]
        )

    def test_invalid_source_reference_causes_handoff(self):
        output = {
            "action": "answer",
            "answer": "Here is an answer.",
            "sources": [99]
        }

        with patch.object(agent, "search", return_value=HITS):
            with patch.object(
                agent.urllib.request,
                "urlopen",
                return_value=FakeResponse(ollama_response(output))
            ):
                result = agent.ask("Explain FastAPI routing")

        self.assertEqual(result["action"], "handoff")
        self.assertTrue(self.ticket_path.exists())

    def test_ollama_connection_failure(self):
        with patch.object(agent, "search", return_value=HITS):
            with patch.object(
                agent.urllib.request,
                "urlopen",
                side_effect=urllib.error.URLError("offline")
            ):
                with self.assertRaises(agent.OllamaUnavailableError):
                    agent.ask("Explain FastAPI routing")

    def test_ollama_http_error(self):
        error = urllib.error.HTTPError(
            "http://localhost:11434/api/chat",
            500,
            "Server error",
            None,
            None
        )

        with patch.object(agent, "search", return_value=HITS):
            with patch.object(
                agent.urllib.request,
                "urlopen",
                side_effect=error
            ):
                with self.assertRaises(agent.OllamaResponseError):
                    agent.ask("Explain FastAPI routing")

    def test_ticket_storage_failure(self):
        bad_path = Path(self.temp_dir.name) / "missing" / "tickets.jsonl"

        with patch.object(agent, "TICKETS_FILE", bad_path):
            with self.assertRaises(agent.TicketStorageError):
                agent.hand_off("Refund request", "billing")

    def test_api_maps_ollama_unavailable_to_503(self):
        question = main.Question(question="Explain FastAPI")

        with patch.object(
            main, "ask",
            side_effect=agent.OllamaUnavailableError()
        ):
            with self.assertRaises(main.HTTPException) as context:
                main.chat(question)

        self.assertEqual(context.exception.status_code, 503)

    def test_api_maps_invalid_ollama_response_to_502(self):
        question = main.Question(question="Explain FastAPI")

        with patch.object(
            main, "ask",
            side_effect=agent.OllamaResponseError()
        ):
            with self.assertRaises(main.HTTPException) as context:
                main.chat(question)

        self.assertEqual(context.exception.status_code, 502)

    def test_api_maps_ticket_failure_to_500(self):
        question = main.Question(question="Explain FastAPI")

        with patch.object(
            main, "ask",
            side_effect=agent.TicketStorageError()
        ):
            with self.assertRaises(main.HTTPException) as context:
                main.chat(question)

        self.assertEqual(context.exception.status_code, 500)


if __name__ == "__main__":
    unittest.main()

