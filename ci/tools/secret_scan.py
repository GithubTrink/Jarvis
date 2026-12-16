"""Einfacher Secret-Scan für ci/local (Ersatz, solange gitleaks fehlt).

Prüft alle Dateien, die Git versionieren würde (bzw. ohne Git alle Projektdateien),
auf typische Schlüsselmuster. Ignorierte Dateien wie .env werden nie gelesen.
"""
import re
import subprocess
import sys
from pathlib import Path

PATTERNS = {
    "Anthropic-API-Schlüssel": re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}"),
    "OpenRouter-Schlüssel": re.compile(r"sk-or-v1-[A-Za-z0-9]{20,}"),
    "OpenAI-Schlüssel": re.compile(r"sk-(?:proj-)?[A-Za-z0-9]{32,}"),
    "GitHub-Token": re.compile(r"gh[pousr]_[A-Za-z0-9]{36,}"),
    "AWS-Zugangsschlüssel": re.compile(r"AKIA[0-9A-Z]{16}"),
    "Privater Schlüssel": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
}
SKIP_DIRS = {".git", "process", ".venv", "__pycache__", "node_modules", ".msdp"}
SKIP_NAMES = {".env"}


def candidate_files(root: Path) -> list[Path]:
    """Dateien, die in ein Commit gelangen könnten."""
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            capture_output=True, check=True,
        ).stdout.decode("utf-8", "replace")
        return [root / p for p in out.split("\0") if p]
    except (subprocess.CalledProcessError, FileNotFoundError):
        return [
            p for p in root.rglob("*")
            if p.is_file()
            and not set(p.relative_to(root).parts) & SKIP_DIRS
            and (not p.name.startswith(".env") or p.name == ".env.example")
        ]


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    findings = []
    for f in candidate_files(root):
        if f.name in SKIP_NAMES or not f.is_file() or f.stat().st_size > 2_000_000:
            continue
        text = f.read_text("utf-8", errors="ignore")
        for name, rx in PATTERNS.items():
            for n, line in enumerate(text.splitlines(), 1):
                if rx.search(line):
                    findings.append(f"{f.relative_to(root)}:{n}: {name}")
    for item in findings:
        print("Secret-Scan: Fund –", item, file=sys.stderr)
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
