"""Split docs by heading and search them with BM25 (keyword search)."""
import re
from functools import lru_cache
from pathlib import Path
from rank_bm25 import BM25Okapi

ROOT = Path("data/fastapi")
DOCS = ROOT / "docs/en/docs"

def words(text):
    return re.findall(r"[a-z0-9_]+", text.lower())

def include_code(match):
    """The docs pull code from other files. Put the real code back in."""
    path = ROOT / "docs_src" / match.group(1)
    return f"```python\n{path.read_text(encoding='utf-8')}\n```" if path.exists() else ""

def split_page(path):
    text = re.sub(r"\{\*\s*\S*?docs_src/(\S+).*?\*\}", include_code, path.read_text(encoding='utf-8'))
    page = path.relative_to(DOCS).with_suffix("").as_posix()
    title, lines, in_code = page, [], False
    for line in text.splitlines() + ["# end"]:
        if line.startswith("```"):
            in_code = not in_code
        if not in_code and re.match(r"#{1,3} ", line):
            body = "\n".join(lines).strip()
            if body:
                yield {"page": page + ".md", "title": title, "text": body[:4000],
                       "url": f"https://fastapi.tiangolo.com/{page.removesuffix('/index')}/"}
            title, lines = re.sub(r"\{.*?\}", "", line.lstrip("# ")).strip(), []
        else:
            lines.append(line)

@lru_cache
def index():
    chunks = [c for p in sorted(DOCS.rglob("*.md")) if p.name != "release-notes.md"
              for c in split_page(p)]
    if not chunks:
        raise RuntimeError("No docs found. Run: python scripts/fetch_docs.py")
    return chunks, BM25Okapi([words(c["title"] + " " + c["text"]) for c in chunks])

def search(question, k=5):
    chunks, bm25 = index()
    scores = bm25.get_scores(words(question))
    best = sorted(range(len(chunks)), key=lambda i: scores[i], reverse=True)[:k]
    return [chunks[i] for i in best if scores[i] > 0]
