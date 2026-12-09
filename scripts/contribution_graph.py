#!/usr/bin/env python3
"""Render a GitHub user's contribution calendar as static light and dark SVGs.

Usage: GITHUB_TOKEN=... contribution_graph.py <login> <output-dir>
"""

import json
import os
import sys
import urllib.request
from datetime import date
from pathlib import Path

QUERY = """
query ($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays { date contributionCount contributionLevel weekday }
        }
      }
    }
  }
}
"""

CELL = 11
GAP = 3
STEP = CELL + GAP
PAD = 16
BOX_TOP = 30
LEFT = PAD + 30
TOP = BOX_TOP + PAD + 18
LEGEND_GAP = 12
MIN_LABEL_WEEKS = 3

LEVELS = ("NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE")
THEMES = {
    "light": {
        "title": "#1f2328",
        "text": "#59636e",
        "border": "#1f23280d",
        "frame": "#d1d9e0",
        "cells": ("#eff2f5", "#aceebb", "#4ac26b", "#2da44e", "#116329"),
    },
    "dark": {
        "title": "#f0f6fc",
        "text": "#9198a1",
        "border": "#ffffff0d",
        "frame": "#3d444d",
        "cells": ("#151b23", "#033a16", "#196c2e", "#2ea043", "#56d364"),
    },
}
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
WEEKDAY_LABELS = {1: "Mon", 3: "Wed", 5: "Fri"}
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"


def fetch_calendar(login: str, token: str) -> dict:
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "contribution-graph",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise RuntimeError(f"GitHub GraphQL error: {payload['errors']}")
    user = payload["data"]["user"]
    if user is None:
        raise RuntimeError(f"GitHub user not found: {login}")
    return user["contributionsCollection"]["contributionCalendar"]


def month_labels(weeks: list) -> list:
    """(week index, month name) at each week holding the 1st of a month."""
    labels = [
        (index, MONTHS[date.fromisoformat(day["date"]).month - 1])
        for index, week in enumerate(weeks)
        for day in week["contributionDays"]
        if day["date"].endswith("-01")
    ]
    if not labels or labels[0][0] >= MIN_LABEL_WEEKS:
        first_day = date.fromisoformat(weeks[0]["contributionDays"][0]["date"])
        labels = [(0, MONTHS[first_day.month - 1])] + labels
    return labels


def plural(count: int) -> str:
    return f"{count:,} contribution{'' if count == 1 else 's'}"


def cell(x: int, y: int, fill: str, border: str, tooltip: str = "") -> str:
    title = f"<title>{tooltip}</title>" if tooltip else ""
    return (
        f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" '
        f'fill="{fill}" stroke="{border}">{title}</rect>'
    )


def render(calendar: dict, theme: dict) -> str:
    weeks = calendar["weeks"]
    grid_width = len(weeks) * STEP - GAP
    grid_height = 7 * STEP - GAP
    width = LEFT + grid_width + PAD
    legend_y = TOP + grid_height + LEGEND_GAP
    box_height = legend_y + CELL + PAD - BOX_TOP
    height = BOX_TOP + box_height + 1
    text = f'fill="{theme["text"]}" font-size="10"'

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="{FONT}">',
        f'<text x="0" y="17" fill="{theme["title"]}" font-size="16">'
        f'{plural(calendar["totalContributions"])} in the last year</text>',
        f'<rect x="0.5" y="{BOX_TOP + 0.5}" width="{width - 1}" height="{box_height}" rx="6" '
        f'fill="none" stroke="{theme["frame"]}"/>',
    ]
    parts += [
        f'<text x="{LEFT + index * STEP}" y="{TOP - 7}" {text}>{name}</text>'
        for index, name in month_labels(weeks)
    ]
    parts += [
        f'<text x="{PAD}" y="{TOP + weekday * STEP + CELL - 2}" {text}>{name}</text>'
        for weekday, name in WEEKDAY_LABELS.items()
    ]
    parts += [
        cell(
            LEFT + index * STEP,
            TOP + day["weekday"] * STEP,
            theme["cells"][LEVELS.index(day["contributionLevel"])],
            theme["border"],
            f'{plural(day["contributionCount"])} on {day["date"]}',
        )
        for index, week in enumerate(weeks)
        for day in week["contributionDays"]
    ]

    legend_x = width - PAD - len(LEVELS) * STEP - 28
    parts.append(f'<text x="{legend_x - 6}" y="{legend_y + CELL - 2}" text-anchor="end" {text}>Less</text>')
    parts += [
        cell(legend_x + level * STEP, legend_y, fill, theme["border"])
        for level, fill in enumerate(theme["cells"])
    ]
    parts.append(f'<text x="{width - PAD}" y="{legend_y + CELL - 2}" text-anchor="end" {text}>More</text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    login, output_dir = sys.argv[1], Path(sys.argv[2])
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN is required")

    calendar = fetch_calendar(login, token)
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, theme in THEMES.items():
        (output_dir / f"contributions-{name}.svg").write_text(render(calendar, theme))


if __name__ == "__main__":
    main()
