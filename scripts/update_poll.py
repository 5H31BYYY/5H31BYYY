#!/usr/bin/env python3
"""Update the interactive Next-Project Poll in README.md from a GitHub Issue vote."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from urllib.parse import quote_plus

ROOT = Path(__file__).resolve().parent.parent
POLL_FILE = ROOT / "data" / "poll.json"
README_FILE = ROOT / "README.md"
REPO = "5H31BYYY/5H31BYYY"

START_MARKER = "<!-- POLL-START -->"
END_MARKER = "<!-- POLL-END -->"


def set_output(name: str, value: str) -> None:
    output_path = os.environ.get("GITHUB_OUTPUT")
    if output_path:
        with open(output_path, "a", encoding="utf-8") as fh:
            fh.write(f"{name}={value}\n")


def progress_bar(ratio: float, width: int = 12) -> str:
    filled = round(ratio * width)
    return "█" * filled + "░" * (width - filled)


def render_poll_table(data: dict) -> str:
    options: dict = data["options"]
    total = sum(len(opt["votes"]) for opt in options.values())

    lines = [
        "| Project Idea | Live Results | Cast Vote |",
        "| :--- | :--- | :---: |",
    ]

    for key, opt in options.items():
        count = len(opt["votes"])
        pct = round((count / total) * 100) if total > 0 else 0
        bar = progress_bar(count / total if total > 0 else 0.0)
        vote_word = "vote" if count == 1 else "votes"

        title_q = quote_plus(f"vote|{key}")
        body_q = quote_plus(
            f'Just click "Submit new issue" below to cast your vote for {opt["label"]}!'
        )
        vote_url = f"https://github.com/{REPO}/issues/new?title={title_q}&body={body_q}"
        badge = (
            "https://img.shields.io/badge/Vote-%E2%86%97-805CFF?style=flat-square"
        )

        lines.append(
            f"| **{opt['label']}**<br /><sub>{opt['desc']}</sub> "
            f"| `{bar}` **{pct}%** ({count} {vote_word}) "
            f"| [![Vote]({badge})]({vote_url}) |"
        )

    footer = (
        f"\n<sub>Total votes: **{total}** · One vote per GitHub account (voting again switches your pick) · Powered by GitHub Actions</sub>"
    )
    return "\n".join(lines) + footer


def main() -> None:
    data = json.loads(POLL_FILE.read_text(encoding="utf-8"))
    options: dict = data["options"]

    raw_title = os.environ.get("ISSUE_TITLE", "").strip()
    voter = os.environ.get("ISSUE_USER", "").strip()

    if raw_title:
        parts = raw_title.split("|", 1)
        choice = parts[1].strip().lower() if len(parts) == 2 else ""

        if choice not in options or not voter:
            set_output("valid", "false")
            set_output("label", "")
            set_output("total", str(sum(len(o["votes"]) for o in options.values())))
            return

        # Keep one vote per GitHub user (allows switching choice)
        for opt in options.values():
            if voter in opt["votes"]:
                opt["votes"].remove(voter)
        options[choice]["votes"].append(voter)

        POLL_FILE.write_text(
            json.dumps(data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        total = sum(len(o["votes"]) for o in options.values())
        set_output("valid", "true")
        set_output("label", options[choice]["label"])
        set_output("total", str(total))

    readme = README_FILE.read_text(encoding="utf-8")
    rendered = f"{START_MARKER}\n{render_poll_table(data)}\n{END_MARKER}"
    pattern = re.compile(
        re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
        re.DOTALL,
    )
    updated, count = pattern.subn(rendered, readme, count=1)
    if count != 1:
        raise RuntimeError("Poll markers not found in README.md")

    README_FILE.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    main()
