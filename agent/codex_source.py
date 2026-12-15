"""Codex-backed transport for the unchanged starter agent loop."""
import json
import shutil
import subprocess
import tempfile
from pathlib import Path


def ask(model, messages):
    if model not in {"gpt-5.6-sol", "gpt-5.6-terra", "gpt-5.6-luna"}:
        raise ValueError("Expected one of the three explicitly selected Codex 5.6 models")
    if not shutil.which("codex"):
        raise RuntimeError("Codex CLI is not available")
    with tempfile.TemporaryDirectory(prefix="frontieror-codex-") as work:
        out = Path(work, "answer.txt")
        # No repo, user data or credentials are supplied in the benchmark prompt.
        p = subprocess.run(
            ["codex", "exec", "--ephemeral", "--skip-git-repo-check", "--sandbox", "read-only",
             "--model", model, "--output-last-message", str(out), "-"],
            input="Respond to this solver-design conversation. Return the solver code in the requested format. "
                  "Do not call tools or read files.\n" + json.dumps(messages, ensure_ascii=False),
            text=True, cwd=work, capture_output=True, timeout=900, check=False,
        )
        if p.returncode != 0 or not out.is_file():
            if "Read-only file system" in p.stderr:
                raise RuntimeError(f"Codex {model} cannot initialize in this read-only runtime")
            raise RuntimeError(f"Codex {model} did not return a solver reply (exit {p.returncode})")
        return out.read_text(encoding="utf-8")
