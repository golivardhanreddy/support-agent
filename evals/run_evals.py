"""Free search score by default. Add --answers to also check answer/handoff (costs money)."""
import json
import sys
from src.search import search

cases = [json.loads(l) for l in open("evals/questions.jsonl") if l.strip()]
docs = [c for c in cases if c["expect"] == "answer"]
found = 0
for c in docs:
    ok = c["page"] in [h["page"] for h in search(c["q"])]
    found += ok
    if not ok:
        print("MISSED:", c["q"])
print(f"Search: right page in top 5 for {found}/{len(docs)}")

if "--answers" in sys.argv:
    from src.agent import ask
    right = sum(ask(c["q"])["action"] == c["expect"] for c in cases)
    print(f"Answer vs handoff correct: {right}/{len(cases)}")
