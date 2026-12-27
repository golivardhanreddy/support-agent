"""Heading-aware documentation retrieval using BM25."""
import re
from functools import lru_cache
from pathlib import Path

from rank_bm25 import BM25Okapi

ROOT = Path("data/fastapi")
DOCS = ROOT / "docs/en/docs"

EXCLUDED_FILES = {
    "_llm-test.md",
    "release-notes.md",
}

TITLE_WEIGHT = 3

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were",
    "what", "who", "where", "when", "why",
    "how", "do", "does", "did", "can", "could",
    "would", "should", "i", "you", "we", "they",
    "my", "your", "our", "their", "me", "us",
    "and", "or", "but", "to", "of", "in", "on",
    "for", "with", "from", "about", "please",
    "tell", "explain", "show", "give", "me",
}

QUESTION_EXPANSIONS = {
    "create": ["first", "steps", "application", "instance"],
    "install": ["installation", "pip", "uv", "setup"],
    "database": ["sql", "sqlmodel", "engine", "session"],
    "connection": ["database", "engine", "session"],
    "dependency": ["dependencies", "depends", "injection"],
    "test": ["testing", "pytest", "testclient", "httpx"],
    "tests": ["testing", "pytest", "testclient"],
    "testing": ["test", "pytest", "testclient"],
    "endpoint": ["path", "operation"],
    "endpoints": ["path", "operations"],
    "id": ["path", "parameter", "parameters"],
    "url": ["path", "parameter"],
    "users": ["path", "operation"],
}

def words(text):
    """Normalize text into searchable tokens."""
    return re.findall(r"[a-z0-9_]+", text.lower())


def expand_query(question):
    """Remove generic question words and add controlled related terms."""
    tokens = [
        token for token in words(question)
        if token not in STOPWORDS
    ]

    expanded = list(tokens)

    for token in tokens:
        expanded.extend(QUESTION_EXPANSIONS.get(token, []))

    # Expand HTML according to whether the user asks about forms or responses.
    if "html" in tokens:
        if "form" in tokens or "forms" in tokens:
            expanded.extend(["form", "forms", "formdata"])
        elif any(word in tokens for word in ("send", "back", "return", "page")):
            expanded.extend(["htmlresponse", "response", "custom"])

    # Distinguish sending JSON in a request from returning a JSON response.
    if "json" in tokens:
        if any(word in tokens for word in ("send", "api", "request", "body")):
            expanded.extend(["request", "body", "payload", "pydantic"])
        elif any(word in tokens for word in ("return", "response", "respond")):
            expanded.extend(["jsonresponse", "response"])

    return expanded


def include_code(match):
    """Restore code snippets imported from documentation source files."""
    path = ROOT / "docs_src" / match.group(1)

    if not path.exists():
        return ""

    return f"```python\n{path.read_text(encoding='utf-8')}\n```"


def split_page(path):
    """Split a Markdown page into sections."""
    text = re.sub(
        r"\{\*\s*\S*?docs_src/(\S+).*?\*\}",
        include_code,
        path.read_text(encoding="utf-8"),
    )

    page = path.relative_to(DOCS).with_suffix("").as_posix()

    title = page
    lines = []
    in_code = False

    for line in text.splitlines() + ["# end"]:
        if line.startswith("```"):
            in_code = not in_code

        if not in_code and re.match(r"#{1,3} ", line):
            body = "\n".join(lines).strip()

            if body:
                yield {
                    "page": page + ".md",
                    "title": title,
                    "text": body[:4000],
                    "url": (
                        "https://fastapi.tiangolo.com/"
                        f"{page.removesuffix('/index')}/"
                    ),
                }

            title = re.sub(
                r"\{.*?\}", "", line.lstrip("# ")
            ).strip()

            lines = []

        else:
            lines.append(line)


@lru_cache
def index():
    """Build and cache the documentation search index."""
    chunks = [
        chunk
        for path in sorted(DOCS.rglob("*.md"))
        if path.name not in EXCLUDED_FILES
        for chunk in split_page(path)
    ]

    if not chunks:
        raise RuntimeError(
            "No documentation found. Run: python scripts/fetch_docs.py"
        )

    corpus = [
        words(
            (chunk["title"] + " ") * TITLE_WEIGHT
            + chunk["page"].replace("/", " ").replace("-", " ")
            + " "
            + chunk["text"]
        )
        for chunk in chunks
    ]

    return chunks, BM25Okapi(corpus)


def search(question, k=5):
    """Return the highest-ranked documentation sections."""
    chunks, bm25 = index()

    query_tokens = expand_query(question)

    if not query_tokens:
        return []

    scores = bm25.get_scores(query_tokens)

    # Definition questions should prioritize the official introduction.
    question_tokens = words(question)
    is_definition = (
        "what" in question_tokens
        and "is" in question_tokens
    ) or "define" in question_tokens

    if is_definition and "fastapi" in question_tokens:
        for i, chunk in enumerate(chunks):
            if (
                chunk["page"] == "index.md"
                and chunk["title"].strip() == "FastAPI"
            ):
                scores[i] += 15

    # Tutorial questions about serving static assets should prioritize the tutorial.
    if (
        "serve" in question_tokens
        and any(token in question_tokens for token in ("image", "images", "css", "files"))
    ):
        for i, chunk in enumerate(chunks):
            if chunk["page"] == "tutorial/static-files.md":
                scores[i] += 15

    ranked = sorted(
        range(len(chunks)),
        key=lambda i: scores[i],
        reverse=True,
    )

    return [
        chunks[i]
        for i in ranked
        if scores[i] > 0
    ][:k]
