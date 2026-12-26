# Docs Support Agent
Answers questions from the FastAPI docs with source links, or hands off to a human.
Status: milestone 1 (keyword search). Docs: github.com/fastapi/fastapi (MIT license).

## Run (Windows PowerShell)
    python -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    python scripts/fetch_docs.py
    python -m evals.run_evals
    copy .env.example .env      # then add your API key
    python -m evals.run_evals --answers
    uvicorn src.main:app --reload    # open http://127.0.0.1:8000/docs

Mac/Linux: use `source .venv/bin/activate` and `cp`.

## Next
1. Grow the test set to 100 questions (about 15 handoffs)
2. Add meaning-based search (pgvector) and compare scores
3. Add LangGraph tools (order lookup on fake data)
4. Add tracing (Langfuse), CI checks, deploy
