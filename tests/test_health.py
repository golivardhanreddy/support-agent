import json
import unittest
from unittest.mock import patch

from fastapi import HTTPException
from src import main


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.payload


class HealthTests(unittest.TestCase):

    def test_health_returns_ok(self):
        self.assertEqual(
            main.health(),
            {"status": "ok"}
        )

    @patch.object(main, "index", return_value=([{"title": "Docs"}], object()))
    @patch.object(
        main.urllib.request,
        "urlopen",
        return_value=FakeResponse({
            "models": [{"name": main.MODEL}]
        })
    )
    def test_ready_when_dependencies_are_available(self, mock_urlopen, mock_index):
        result = main.ready()

        self.assertEqual(result["status"], "ready")
        self.assertEqual(result["checks"]["documentation"], "ok")
        self.assertEqual(result["checks"]["ollama"], "ok")
        self.assertEqual(result["checks"]["model"], "ok")

    @patch.object(main, "index", side_effect=RuntimeError("Docs unavailable"))
    @patch.object(
        main.urllib.request,
        "urlopen",
        return_value=FakeResponse({
            "models": [{"name": main.MODEL}]
        })
    )
    def test_ready_returns_503_when_docs_are_unavailable(self, mock_urlopen, mock_index):
        with self.assertRaises(HTTPException) as context:
            main.ready()

        self.assertEqual(context.exception.status_code, 503)
        self.assertEqual(
            context.exception.detail["checks"]["documentation"],
            "unavailable"
        )

    @patch.object(main, "index", return_value=([{"title": "Docs"}], object()))
    @patch.object(
        main.urllib.request,
        "urlopen",
        side_effect=OSError("Ollama unavailable")
    )
    def test_ready_returns_503_when_ollama_is_unavailable(self, mock_urlopen, mock_index):
        with self.assertRaises(HTTPException) as context:
            main.ready()

        self.assertEqual(context.exception.status_code, 503)
        self.assertEqual(
            context.exception.detail["checks"]["ollama"],
            "unavailable"
        )

    @patch.object(main, "index", return_value=([{"title": "Docs"}], object()))
    @patch.object(
        main.urllib.request,
        "urlopen",
        return_value=FakeResponse({"models": []})
    )
    def test_ready_returns_503_when_model_is_missing(self, mock_urlopen, mock_index):
        with self.assertRaises(HTTPException) as context:
            main.ready()

        self.assertEqual(context.exception.status_code, 503)
        self.assertEqual(
            context.exception.detail["checks"]["model"],
            "not_installed"
        )


if __name__ == "__main__":
    unittest.main()
