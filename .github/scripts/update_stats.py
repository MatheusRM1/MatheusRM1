#!/usr/bin/env python3
"""Generate minimalist dark + purple stats.svg and top-langs.svg from GitHub GraphQL API."""

import json
import os
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER", "MatheusRM1")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_DIR = Path(os.environ.get("OUT_DIR", "assets"))

QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name color }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      totalPullRequestContributions
      totalIssueContributions
    }
    pullRequests { totalCount }
    issues { totalCount }
    followers { totalCount }
  }
}
"""

ACCENT = "#7C5CFA"
ACCENT_LIGHT = "#A78BFA"
BG = "#0E0E14"
BORDER = "#27272A"
TEXT = "#D4D4D8"
MUTED = "#A1A1AA"

# Purple-tinted harmony palette for language bar & legend
LANG_COLORS = [
    "#7C5CFA",
    "#A78BFA",
    "#6366F1",
    "#C084FC",
    "#818CF8",
    "#5B42C4",
]


def fetch_stats() -> dict:
    payload = json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "MatheusRM1-Profile-Stats",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL errors: {data['errors']}")
    return data["data"]["user"]


def format_num(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def build_stats_svg(user: dict) -> str:
    repos = user["repositories"]
    contrib = user["contributionsCollection"]
    stars = sum(r["stargazerCount"] for r in repos["nodes"])
    commits = contrib["totalCommitContributions"] + contrib["restrictedContributionsCount"]
    prs = user["pullRequests"]["totalCount"]
    issues = user["issues"]["totalCount"]
    repo_count = repos["totalCount"]

    rows = [
        ("Commits (last year)", format_num(commits)),
        ("Repositories", format_num(repo_count)),
        ("Pull Requests", format_num(prs)),
        ("Issues", format_num(issues)),
        ("Stars Earned", format_num(stars)),
    ]

    row_svg = []
    for i, (label, value) in enumerate(rows):
        y = 66 + i * 24
        row_svg.append(
            f'<circle cx="28" cy="{y - 4}" r="2.5" fill="{ACCENT}"/>'
            f'<text x="42" y="{y}" class="label">{label}</text>'
            f'<text x="372" y="{y}" text-anchor="end" class="value">{value}</text>'
        )

    return f"""<svg width="400" height="190" viewBox="0 0 400 190" fill="none" xmlns="http://www.w3.org/2000/svg">
  <style>
    .title {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
      font-size: 16px;
      font-weight: 600;
      fill: {ACCENT_LIGHT};
    }}
    .label {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
      font-size: 13px;
      font-weight: 400;
      fill: {TEXT};
    }}
    .value {{
      font-family: "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace;
      font-size: 13px;
      font-weight: 600;
      fill: #F4F4F5;
    }}
  </style>
  <rect x="0.5" y="0.5" width="399" height="189" rx="10" fill="{BG}" stroke="{BORDER}"/>
  <text x="24" y="34" class="title">{USERNAME}'s GitHub Stats</text>
  <line x1="24" y1="45" x2="376" y2="45" stroke="{BORDER}" stroke-width="1"/>
  {"".join(row_svg)}
</svg>
"""


def build_langs_svg(user: dict) -> str:
    totals: dict[str, int] = {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            totals[name] = totals.get(name, 0) + edge["size"]

    top = sorted(totals.items(), key=lambda x: x[1], reverse=True)[:6]
    grand_total = sum(size for _, size in top) or 1

    bar_x = 24
    bar_w = 352
    bar_y = 58
    bar_h = 9

    segments = []
    cur_x = float(bar_x)
    for idx, (name, size) in enumerate(top):
        frac = size / grand_total
        w = frac * bar_w
        if idx == len(top) - 1:
            w = (bar_x + bar_w) - cur_x
        color = LANG_COLORS[idx % len(LANG_COLORS)]
        segments.append(f'<rect x="{cur_x:.2f}" y="{bar_y}" width="{max(w, 0):.2f}" height="{bar_h}" fill="{color}"/>')
        cur_x += w

    legend_svg = []
    for idx, (name, size) in enumerate(top):
        col = idx % 2
        row = idx // 2
        x = 24 + col * 184
        y = 96 + row * 28
        pct = (size / grand_total) * 100
        color = LANG_COLORS[idx % len(LANG_COLORS)]
        legend_svg.append(
            f'<circle cx="{x + 5}" cy="{y - 4}" r="4.5" fill="{color}"/>'
            f'<text x="{x + 17}" y="{y}" class="lang">{name}</text>'
            f'<text x="{x + 168}" y="{y}" text-anchor="end" class="pct">{pct:.1f}%</text>'
        )

    return f"""<svg width="400" height="190" viewBox="0 0 400 190" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <clipPath id="barClip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="4.5"/>
    </clipPath>
  </defs>
  <style>
    .title {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
      font-size: 16px;
      font-weight: 600;
      fill: {ACCENT_LIGHT};
    }}
    .lang {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
      font-size: 13px;
      font-weight: 500;
      fill: {TEXT};
    }}
    .pct {{
      font-family: "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace;
      font-size: 12px;
      fill: {MUTED};
    }}
  </style>
  <rect x="0.5" y="0.5" width="399" height="189" rx="10" fill="{BG}" stroke="{BORDER}"/>
  <text x="24" y="34" class="title">Top Languages</text>
  <line x1="24" y1="45" x2="376" y2="45" stroke="{BORDER}" stroke-width="1"/>
  <g clip-path="url(#barClip)">
    {"".join(segments)}
  </g>
  {"".join(legend_svg)}
</svg>
"""


def main() -> None:
    if not TOKEN:
        raise SystemExit("GITHUB_TOKEN is required")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    user = fetch_stats()
    (OUT_DIR / "stats.svg").write_text(build_stats_svg(user), encoding="utf-8")
    (OUT_DIR / "top-langs.svg").write_text(build_langs_svg(user), encoding="utf-8")
    print(f"Generated {OUT_DIR / 'stats.svg'} and {OUT_DIR / 'top-langs.svg'}")


if __name__ == "__main__":
    main()
