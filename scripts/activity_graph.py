#!/usr/bin/env python3
"""Generate the contribution activity chart as profile/activity-graph.svg.

Replaces the third-party activity-graph action, whose axis labels overlapped
beyond recognition at 1200px. Renders a daily area chart with one label per
month, from the same public contribution calendar the streak card uses.

Usage:
    python3 scripts/activity_graph.py <username> [output_path]

Standard library only. On any failure it exits 0 without touching the existing
file, so it never breaks the profile workflow.
"""

from __future__ import annotations

import datetime as dt
import json
import sys
import urllib.request

API = "https://github-contributions-api.jogruber.de/v4/{user}?y=last"

BG = "#0D1117"
BORDER = "#0E75B6"
TEXT = "#FFFFFF"
MUTED = "#8B949E"
ACCENT = "#00F7FF"

W, H = 1200, 420
X0, X1 = 72.0, 1160.0
Y0, Y1 = 92.0, 356.0
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def fetch(user: str) -> list[dict]:
    req = urllib.request.Request(
        API.format(user=user), headers={"User-Agent": "activity-graph/1.0"}
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    return sorted(data["contributions"], key=lambda d: d["date"])


def render(days: list[dict], total: int | None = None) -> str:
    counts = [int(d["count"]) for d in days]
    total = sum(counts) if total is None else total
    peak = max(counts) or 1
    step = 50 if peak > 120 else 25 if peak > 60 else 10
    ymax = max(step, -(-peak // step) * step)

    n = len(counts)
    span = (X1 - X0) / (n - 1) if n > 1 else 0

    pts = []
    for i, c in enumerate(counts):
        x = X0 + i * span
        y = Y1 - (c / ymax) * (Y1 - Y0)
        pts.append("%.1f,%.1f" % (x, y))

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
        'viewBox="0 0 %d %d" font-family="Segoe UI, Helvetica, Arial, sans-serif" '
        'role="img" aria-label="Daily contributions over the last year">' % (W, H, W, H),
        '<rect width="%d" height="%d" rx="8" fill="%s" stroke="%s" stroke-width="1"/>'
        % (W, H, BG, BORDER),
        '<text x="%d" y="46" text-anchor="middle" font-size="24" font-weight="700" '
        'fill="%s">Coding Journey</text>' % (W // 2, ACCENT),
        '<text x="%d" y="70" text-anchor="middle" font-size="13" fill="%s">'
        '%s contributions in the last year</text>' % (W // 2, MUTED, total),
    ]

    for value in range(0, ymax + 1, step):
        y = Y1 - (value / ymax) * (Y1 - Y0)
        parts.append(
            '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" '
            'stroke-width="1" stroke-dasharray="2 5" stroke-opacity="0.55"/>'
            % (X0, y, X1, y, MUTED)
        )
        parts.append(
            '<text x="%.1f" y="%.1f" text-anchor="end" font-size="11" fill="%s">%d</text>'
            % (X0 - 10, y + 4, MUTED, value)
        )

    prev_month = None
    last_label_x = -999.0
    for i, d in enumerate(days):
        date = dt.date.fromisoformat(d["date"])
        key = (date.year, date.month)
        x = X0 + i * span
        if key != prev_month and (prev_month is None or date.day <= 7) and x - last_label_x >= 34:
            parts.append(
                '<text x="%.1f" y="%.1f" text-anchor="middle" font-size="11" '
                'fill="%s">%s</text>' % (x, Y1 + 22, MUTED, MONTHS[date.month - 1])
            )
            last_label_x = x
        prev_month = key

    parts.append(
        '<path d="M %.1f,%.1f L %s L %.1f,%.1f Z" fill="%s" fill-opacity="0.22"/>'
        % (X0, Y1, " L ".join(pts), X1, Y1, ACCENT)
    )
    parts.append(
        '<polyline points="%s" fill="none" stroke="%s" stroke-width="2" '
        'stroke-linejoin="round" stroke-linecap="round"/>' % (" ".join(pts), ACCENT)
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main() -> None:
    user = sys.argv[1] if len(sys.argv) > 1 else "Ayinkx"
    out = sys.argv[2] if len(sys.argv) > 2 else "profile/activity-graph.svg"
    try:
        days = fetch(user)
        svg = render(days)
    except Exception as exc:  # never break the workflow over a badge
        print("activity graph skipped: %s" % exc)
        return
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(svg)
    print("wrote %s" % out)


if __name__ == "__main__":
    main()
