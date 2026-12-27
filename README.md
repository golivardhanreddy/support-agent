# Docs Support Agent

A local AI-powered documentation support system that answers questions using FastAPI documentation, provides source URLs, and escalates unsupported questions to human support.

**Inference:** Ollama
**Model:** Qwen 3.5 4B
**Retrieval:** BM25
**Backend:** FastAPI

No paid AI API keys required.

## 1. Architecture

```text
User Question
     |
     v
FastAPI REST API
     |
     v
Support Agent
     |
     v
BM25 Document Retrieval
     |
     v
Relevant Documentation
     |
     v
Local Ollama (Qwen 3.5 4B)
     |
     v
Structured JSON Response
     |
     +------> Answer + Sources
     |
     +------> Human Handoff
                    |
                    v
               tickets.jsonl
```

## 2. Technology Stack

| Component | Technology |
|---|---|
| Language | Python |
| Backend | FastAPI |
| Server | Uvicorn |
| LLM runtime | Ollama |
| Local model | qwen3.5:4b |
| Retrieval | BM25 |
| Retrieval library | rank-bm25 |
| Configuration | python-dotenv |
| Response format | JSON |

## 3. Requirements

- Python 3.10+
- Ollama installed
- qwen3.5:4b model downloaded
- Internet connection for initial documentation download

No Anthropic API key or OpenAI API key is required.

## 4. Installation

### Step 1: Clone the repository

```bash
git clone YOUR_REPOSITORY_URL
cd support-agent
```

Skip this step if you already have the project locally.

### Step 2: Create virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 4: Install and configure Ollama

Download Ollama:

https://ollama.com/download

Pull the model:

```bash
ollama pull qwen3.5:4b
```

Verify:

```bash
ollama list
```

### Step 5: Configure environment

```powershell
Copy-Item .env.example .env
```

Environment configuration:

```env
MODEL=qwen3.5:4b
OLLAMA_BASE_URL=http://localhost:11434
```

### Step 6: Download documentation

```bash
python scripts/fetch_docs.py
```

### Step 7: Run search evaluation

```bash
python -m evals.run_evals
```

### Step 8: Run answer evaluation

```bash
python -m evals.run_evals --answers
```

### Step 9: Start the API

```bash
uvicorn src.main:app --reload
```

Open:

http://127.0.0.1:8000/docs

## 5. API Reference

### POST /chat

Accepts a question and returns the support agent response.

Example request:

```json
{
  "question": "What is FastAPI?"
}
```

PowerShell example:

```powershell
Invoke-RestMethod `
    -Uri "http://127.0.0.1:8000/chat" `
    -Method Post `
    -ContentType "application/json" `
    -Body '{"question":"What is FastAPI?"}'
```

Validation:
- Minimum question length: 3 characters
- Maximum question length: 1000 characters

## 6. Agent Behavior

### Answer

When retrieved documentation supports an answer, the agent returns:
- Generated answer
- Supporting documentation URLs
- Input and output token counts

### Human Handoff

The agent escalates when:
- No documentation is retrieved.
- The model response is invalid.
- No valid supporting sources are returned.
- The question requires human assistance.

Handoff records are stored in `tickets.jsonl`.

## 7. Evaluation

Dataset:

`evals/questions.jsonl`

Search evaluation:

```bash
python -m evals.run_evals
```

Answer and handoff evaluation:

```bash
python -m evals.run_evals --answers
```

## 8. Project Structure

```text
support-agent/
â”œâ”€â”€ data/
â”œâ”€â”€ evals/
â”‚   â”œâ”€â”€ questions.jsonl
â”‚   â””â”€â”€ run_evals.py
â”œâ”€â”€ scripts/
â”‚   â””â”€â”€ fetch_docs.py
â”œâ”€â”€ src/
â”‚   â”œâ”€â”€ agent.py
â”‚   â”œâ”€â”€ main.py
â”‚   â””â”€â”€ search.py
â”œâ”€â”€ .env
â”œâ”€â”€ .env.example
â”œâ”€â”€ .gitignore
â”œâ”€â”€ requirements.txt
â””â”€â”€ README.md
```

## 9. Current Limitations

- BM25 is keyword-based rather than semantic retrieval.
- Answer quality depends on the relevance of retrieved documentation.
- Small local models can produce incomplete answers.
- CPU inference can be slow.
- Handoff tickets are stored locally in a JSONL file.
- Authentication and production monitoring are not yet implemented.

## 10. Future Improvements

1. Expand the evaluation dataset to 100+ questions.
2. Add semantic retrieval and compare it with BM25.
3. Integrate PostgreSQL and pgvector.
4. Add LangGraph for multi-step agent workflows.
5. Add observability and tracing.
6. Implement persistent human-support ticket management.
7. Add automated testing and CI/CD.
8. Add authentication and production deployment.

## 11. Documentation

- FastAPI: https://fastapi.tiangolo.com/
- FastAPI GitHub: https://github.com/fastapi/fastapi
- Ollama: https://ollama.com/

---

Built with Python, FastAPI, BM25, and local Ollama inference.
