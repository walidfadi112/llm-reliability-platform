"""
Download the Supabase docs corpus this project indexes (pinned commit 5b68af17).

The original README skipped this step: ingestion/data/ is gitignored, so a fresh
clone has no documents to ingest. Needs `git` on PATH. Works on Windows/macOS/Linux.

Run:  python scripts/fetch_supabase_docs.py
"""

import shutil
import subprocess
import tempfile
from pathlib import Path

REPO = "https://github.com/supabase/supabase.git"
SHA = "5b68af17"
DEST = Path("ingestion/data/raw/supabase-docs")


def git(*args, cwd=None):
    subprocess.run(["git", *args], cwd=cwd, check=True)


def main():
    if DEST.exists() and any(DEST.rglob("*.mdx")):
        print(f"{DEST} already has docs — nothing to do.")
        return
    with tempfile.TemporaryDirectory() as tmp:
        git("clone", "--filter=blob:none", "--no-checkout", REPO, tmp)
        git("sparse-checkout", "set", "apps/docs/content", cwd=tmp)
        git("checkout", SHA, cwd=tmp)
        DEST.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(Path(tmp) / "apps/docs/content", DEST, dirs_exist_ok=True)
    n = len(list(DEST.rglob("*.mdx")))
    print(f"✅ {n} .mdx files in {DEST} (README expects 817, 811 without _fixtures)")


if __name__ == "__main__":
    main()
