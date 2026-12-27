"""Check the staged tree without uploading files or printing matched values.

The project accepts text and reviewed graphics of its own charts.
Run this from a Git checkout before pushing. Archives require a separate check.
"""

import re
import subprocess
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
PICTURES = {
    f"site/screens/{name}.png"
    for name in (
        "overview",
        "controls",
        "comparison",
        "analysis",
        "charts",
        "inputs",
        "cover",
        "metrics",
        "outlier",
        "paths",
        "learning",
        "transfer",
        "training-study",
        "rates",
    )
}
ANIMATIONS = {"site/screens/turnier.gif", "site/screens/paths.gif"}
FILES = {
    ".gitattributes",
    ".gitignore",
    ".github/workflows/ci.yml",
    ".github/ISSUE_TEMPLATE/result.yml",
    ".github/ISSUE_TEMPLATE/experiment.yml",
    "CITATION.cff",
    "site/badges/coverage.svg",
    "site/badges/license.svg",
    "site/badges/matches.svg",
    "site/badges/python.svg",
    "LICENSE",
    "README.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "pyproject.toml",
    "uv.lock",
    "src/arena_distill/py.typed",
    "site/index.html",
    "site/app.js",
    "site/charts.js",
    "site/charts.css",
    "site/data.js",
    "site/style.css",
    "site/games.csv",
    "site/learning.csv",
    "site/rates.csv",
    "site/rates-transfer.csv",
    "site/icon.svg",
    "site/README.md",
}
SOURCE = re.compile(
    r"(?:src/arena_distill|tests|examples|tools)/[a-z_][a-z0-9_]*\.py|docs/[a-z0-9_-]+\.md"
)
SUSPICIOUS = re.compile(
    rb"-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----|"
    rb"(?:gh[pousr]_|github_pat_|sk-(?:proj-)?)[a-zA-Z0-9_-]{20,}|"
    rb"AKIA[A-Z0-9]{16}|[A-Za-z0-9/+]{320,}|"
    rb"version https://git-lfs\.github\.com/spec/"
)


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=ROOT)


def allowed(path: str, data: bytes) -> bool:
    """Reject unexpected paths, binary content and common credential formats."""
    if len(data) > 600_000 or SUSPICIOUS.search(data):
        return False
    if path in ANIMATIONS:
        return data.startswith(b"GIF89a") and data.endswith(b";")
    if path in PICTURES:
        return data.startswith(b"\x89PNG\r\n\x1a\n") and data.endswith(b"IEND\xaeB\x60\x82")
    if path not in FILES and not SOURCE.fullmatch(path):
        return False
    if PurePosixPath(path).stem.lower().startswith(("secret", "credentials", "kickstart")):
        return False
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return b"\0" not in data


def main() -> None:
    entries = git("ls-files", "-s", "-z").split(b"\0")
    count = 0
    for entry in entries:
        if not entry:
            continue
        attributes, name = entry.split(b"\t", 1)
        mode, digest, stage = attributes.split()
        if mode not in (b"100644", b"100755") or stage != b"0":
            raise SystemExit("Unmerged or special files in index")
        data = git("cat-file", "blob", digest.decode("ascii"))
        if not allowed(name.decode("utf-8"), data):
            raise SystemExit(f"Review staged file {name!r} before distributing")
        count += 1
    if not count:
        raise SystemExit("Empty index")
    print(f"Checked {count} staged files")


if __name__ == "__main__":
    main()
