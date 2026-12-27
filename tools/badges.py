"""Render the README labels from the same sources that define their claims."""

import csv
import re
import tomllib
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "site" / "badges"


def badge(label: str, value: str, color: str, left: int, right: int) -> str:
    """A two-tone label at the native height of the GitHub Actions status."""
    width = left + right
    caption = escape(f"{label} {value}")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="20" role="img" aria-label="{caption}">
  <title>{caption}</title>
  <clipPath id="pill"><rect width="{width}" height="20" rx="4"/></clipPath>
  <g clip-path="url(#pill)">
    <path fill="#303541" d="M0 0h{left}v20H0z"/>
    <path fill="{color}" d="M{left} 0h{right}v20h-{right}z"/>
  </g>
  <g font-family="Verdana, DejaVu Sans, sans-serif" font-size="11" text-anchor="middle">
    <text fill="#ffffff" x="{left / 2:g}" y="14">{escape(label)}</text>
    <text fill="#11141a" font-weight="bold" x="{left + right / 2:g}" y="14">{escape(value)}</text>
  </g>
</svg>
"""


def render() -> dict[str, str]:
    with (ROOT / "pyproject.toml").open("rb") as stream:
        project = tomllib.load(stream)["project"]
    with (ROOT / "site" / "games.csv").open(newline="", encoding="utf-8") as stream:
        matches = sum(1 for _ in csv.DictReader(stream))
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    gate = re.search(r"--cov-fail-under=([0-9]+)\b", workflow)
    python = re.fullmatch(r">=(\d+\.\d+)", project["requires-python"])
    if gate is None or python is None:
        raise ValueError("Check the CI coverage target and Python requirement")
    return {
        "python": badge("Python", f"{python[1]}+", "#69dbf5", 56, 49),
        "coverage": badge("coverage gate", f"{gate[1]}%", "#b4a0ff", 98, 45),
        "matches": badge("matches", str(matches), "#d4fe66", 66, 39),
        "license": badge("license", project["license"], "#ffaf68", 56, 37),
    }


if __name__ == "__main__":
    DIRECTORY.mkdir(exist_ok=True)
    for name, svg in render().items():
        (DIRECTORY / f"{name}.svg").write_text(svg, encoding="utf-8", newline="\n")
