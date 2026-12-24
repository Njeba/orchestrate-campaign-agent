"""Code fingerprint recorded in every run manifest, so an output.csv traces to the exact code that made it.

code_exec_sha256 covers every file under code/ except Markdown documentation (*.md), so decision notes and
reports written after a run do not change it; code_tree_sha256 covers every file. Both hash the sorted lines
"relative_path NUL file_sha256". __pycache__ and *.pyc are skipped. Git commit and the hash of
`git diff HEAD -- code` are recorded too (untracked files are covered by the tree hashes, not by git).
"""
from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parents[1]
REPO = CODE_DIR.parent


def _files() -> list[Path]:
    return sorted(p for p in CODE_DIR.rglob("*")
                  if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc")


def _tree(files: list[Path]) -> str:
    h = hashlib.sha256()
    for p in files:
        h.update(f"{p.relative_to(REPO).as_posix()}\0{hashlib.sha256(p.read_bytes()).hexdigest()}\n".encode())
    return h.hexdigest()


def _git(*args: str) -> str:
    try:
        return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def code_fingerprint() -> dict:
    files = _files()
    exec_files = [p for p in files if p.suffix.lower() != ".md"]
    return {"code_exec_sha256": _tree(exec_files), "code_exec_files": len(exec_files),
            "code_tree_sha256": _tree(files), "code_tree_files": len(files),
            "git_commit": _git("rev-parse", "HEAD").strip() or None,
            "git_diff_code_sha256": hashlib.sha256(_git("diff", "HEAD", "--", "code").encode()).hexdigest(),
            "untracked_code_files": len(_git("ls-files", "--others", "--exclude-standard", "code").split())}
