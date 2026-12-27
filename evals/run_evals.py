
"""Evaluate documentation retrieval and support routing without LLM calls."""
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.search import search
from src.agent import handoff_reason
EVAL_FILE = Path("evals/questions.jsonl")
cases = [
    json.loads(line)
    for line in EVAL_FILE.read_text(encoding="utf-8").splitlines()
    if line.strip()
]

answer_cases = [c for c in cases if c["expect"] == "answer"]
handoff_cases = [c for c in cases if c["expect"] == "handoff"]

retrieval_hits = 0
reciprocal_ranks = []

print("\n=== RETRIEVAL EVALUATION ===")

for case in answer_cases:
    results = search(case["q"], k=5)
    pages = [item["page"] for item in results]

    if case["page"] in pages:
        rank = pages.index(case["page"]) + 1
        retrieval_hits += 1
        reciprocal_ranks.append(1 / rank)
        print(f"PASS  Rank {rank}: {case['q']}")
    else:
        reciprocal_ranks.append(0)
        print(f"FAIL  Not found in top 5: {case['q']}")

recall_at_5 = retrieval_hits / len(answer_cases) if answer_cases else 0
mrr = sum(reciprocal_ranks) / len(answer_cases) if answer_cases else 0

print("\n=== HANDOFF EVALUATION ===")

handoff_hits = 0

for case in handoff_cases:
    reason = handoff_reason(case["q"])
    passed = reason is not None

    if passed:
        handoff_hits += 1
        print(f"PASS  {case['q']} -> {reason}")
    else:
        print(f"FAIL  Not routed: {case['q']}")

handoff_accuracy = (
    handoff_hits / len(handoff_cases) if handoff_cases else 0
)

print("\n=== SUMMARY ===")
print(f"Retrieval Recall@5: {retrieval_hits}/{len(answer_cases)} ({recall_at_5:.1%})")
print(f"Mean Reciprocal Rank: {mrr:.3f}")
print(f"Handoff accuracy: {handoff_hits}/{len(handoff_cases)} ({handoff_accuracy:.1%})")
print(f"Total test cases: {len(cases)}")
