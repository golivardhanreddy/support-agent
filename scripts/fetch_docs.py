"""Download the FastAPI docs (MIT license) used as our help center."""
import subprocess
from pathlib import Path

DEST = Path("data/fastapi")
if not DEST.exists():
    subprocess.run(["git", "clone", "--depth", "1", "--filter=blob:none", "--sparse",
                    "https://github.com/fastapi/fastapi", str(DEST)], check=True)
    subprocess.run(["git", "-C", str(DEST), "sparse-checkout", "set",
                    "docs/en/docs", "docs_src"], check=True)
subprocess.run(["git", "-C", str(DEST), "log", "-1", "--format=Docs commit: %H"], check=True)
