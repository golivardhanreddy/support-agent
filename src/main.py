"""FastAPI application for the local documentation support agent."""
import json
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import urllib.request

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.agent import (
    ask,
    MODEL,
    OLLAMA_BASE_URL,
    OllamaUnavailableError,
    OllamaResponseError,
    TicketStorageError
)
from src.search import index


PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOG_DIR = PROJECT_ROOT / "logs"
LOG_DIR.mkdir(exist_ok=True)

logger = logging.getLogger("support_agent")
logger.setLevel(logging.INFO)
logger.propagate = False

if not logger.handlers:
    handler = RotatingFileHandler(
        LOG_DIR / "app.log",
        maxBytes=1_000_000,
        backupCount=3,
        encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter(
        "%(asctime)s %(levelname)s %(message)s"
    ))
    logger.addHandler(handler)

app = FastAPI(title="Docs Support Agent")


@app.on_event("startup")
def startup_event():
    logger.info("Application started")


@app.on_event("shutdown")
def shutdown_event():
    logger.info("Application stopped")


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=1000)


@app.get("/health")
def health():
    """Confirm that the API process is running."""
    return {"status": "ok"}


@app.get("/ready")
def ready():
    """Check documentation and local Ollama readiness."""
    checks = {
        "documentation": "not_checked",
        "ollama": "not_checked",
        "model": "not_checked"
    }

    try:
        chunks, _ = index()
        if not chunks:
            raise RuntimeError("Documentation index is empty.")
        checks["documentation"] = "ok"
    except Exception:
        checks["documentation"] = "unavailable"
        logger.exception("Documentation readiness check failed")

    try:
        url = f"{OLLAMA_BASE_URL}/api/tags"

        with urllib.request.urlopen(url, timeout=2) as response:
            payload = json.loads(response.read().decode("utf-8"))

        models = payload.get("models", [])
        installed_models = [
            item.get("name") for item in models
            if isinstance(item, dict)
        ]

        checks["ollama"] = "ok"

        if MODEL in installed_models:
            checks["model"] = "ok"
        else:
            checks["model"] = "not_installed"
            logger.warning("Configured Ollama model is not installed")

    except Exception:
        checks["ollama"] = "unavailable"
        checks["model"] = "not_checked"
        logger.exception("Ollama readiness check failed")

    if all(value == "ok" for value in checks.values()):
        logger.info("Readiness check passed")
        return {"status": "ready", "checks": checks}

    logger.warning("Readiness check failed: %s", checks)

    raise HTTPException(
        status_code=503,
        detail={"status": "not_ready", "checks": checks}
    )


@app.post("/chat")
def chat(q: Question):
    logger.info("Chat request received")

    try:
        result = ask(q.question)
        logger.info(
            "Chat request completed with action=%s",
            result.get("action", "unknown")
        )
        return result

    except OllamaUnavailableError:
        logger.exception("Ollama unavailable during chat request")
        raise HTTPException(
            status_code=503,
            detail="The local AI service is unavailable. Check Ollama."
        )

    except OllamaResponseError:
        logger.exception("Invalid Ollama response during chat request")
        raise HTTPException(
            status_code=502,
            detail="The local AI service returned an invalid response."
        )

    except TicketStorageError:
        logger.exception("Ticket storage failed during chat request")
        raise HTTPException(
            status_code=500,
            detail="The handoff ticket could not be saved."
        )
