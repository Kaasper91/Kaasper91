#!/usr/bin/env python3
"""Build assets/stats.svg from public GitHub data for Kaasper91.

Standard library only. Run by hand or by .github/workflows/stats.yml.
"""

import json
import pathlib
import re
import sys
import urllib.request

USER = "Kaasper91"
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "stats.svg"

W, H = 1280, 208
BG, LINE, INK, MUTED, DIM = "#0a0a0a", "#1f1f1f", "#f2f2f2", "#8a8a8a", "#6b6b6b"
DOT = ["#1a1a1a", "#363636", "#565656", "#7a7a7a", "#a8a8a8"]

MONO = 'ui-monospace, \'SF Mono\', \'Cascadia Mono\', \'Roboto Mono\', Menlo, Consolas, \'DejaVu Sans Mono\', monospace'
SANS = '\'Inter\', \'SF Pro Display\', -apple-system, \'Segoe UI\', \'Helvetica Neue\', Arial, sans-serif'


def fetch(url, accept, tries=3):
    last = None
    for _ in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": f"{USER}-profile-stats", "Accept": accept})
            with urllib.request.urlopen(req, timeout=25) as res:
                return res.read().decode("utf-8", "replace")
        except Exception as exc:  # noqa: BLE001
            last = exc
    raise SystemExit(f"Could not fetch {url}: {last}")


def level(count):
    if count <= 0:
        return 0
    if count <= 2:
        return 1
    if count <= 4:
        return 2
    if count <= 8:
        return 3
    return 4


def collect():
    repos = json.loads(fetch(f"https://api.github.com/users/{USER}", "application/vnd.github+json"))
    html = fetch(f"https://github.com/users/{USER}/contributions", "text/html")

    tips = re.findall(r'<tool-tip[^>]*for="(contribution-day-component-\d+-\d+)"[^>]*>(.*?)</tool-tip>', html, re.S)
    days = {}
    for ref, text in tips:
        row, col = map(int, re.search(r"component-(\d+)-(\d+)", ref).groups())
        m = re.search(r"(\d+) contribution", text)
        days[(col, row)] = int(m.group(1)) if m else 0
    if not days:
        raise SystemExit("No contribution data found on the profile page.")

    cols = max(c for c, _ in days) + 1
    total = sum(days.values())
    active = sum(1 for v in days.values() if v > 0)
    return {
        "public_repos": int(repos["public_repos"]),
        "contributions": total,
        "active_days": active,
        "cols": cols,
        "days": days,
    }


def build(d):
    out = []
    a = out.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="s-title s-desc">')
    a('  <title id="s-title">GitHub activity</title>')
    a(f'  <desc id="s-desc">{d["contributions"]} contributions in the last year, {d["active_days"]} active days, {d["public_repos"]} public repositories. Updated daily.</desc>')
    a('  <defs>')
    a('    <style>')
    a(f'      .mono {{ font-family: {MONO}; }}')
    a(f'      .sans {{ font-family: {SANS}; }}')
    a('    </style>')
    a('  </defs>')
    a(f'  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="14" fill="{BG}" stroke="{LINE}"/>')

    metrics = [
        ("CONTRIBUTIONS", d["contributions"]),
        ("ACTIVE DAYS", d["active_days"]),
        ("PUBLIC REPOS", d["public_repos"]),
    ]
    for i, (label, value) in enumerate(metrics):
        x = 48 + i * 190
        a(f'  <text x="{x}" y="86" class="mono" font-size="15" fill="{MUTED}" letter-spacing="1.2">{label}</text>')
        a(f'  <text x="{x - 1}" y="136" class="sans" font-size="50" font-weight="600" fill="{INK}" letter-spacing="-1.5">{value}</text>')

    # contribution calendar: 53 weeks x 7 days, monochrome
    pitch, cell = 11, 8
    gx, gy = W - 48 - (d["cols"] * pitch - (pitch - cell)), (H - (7 * pitch - (pitch - cell))) // 2
    # merge horizontal runs of the same level into one bar per run
    paths = {i: [] for i in range(5)}
    for row in range(7):
        col = 0
        while col < d["cols"]:
            lvl = level(d["days"].get((col, row), 0))
            end = col + 1
            while end < d["cols"] and level(d["days"].get((end, row), 0)) == lvl:
                end += 1
            run = (end - col) * pitch - (pitch - cell)
            paths[lvl].append(f"M{gx + col * pitch} {gy + row * pitch}h{run}v{cell}h-{run}z")
            col = end
    for lvl, segs in paths.items():
        if segs:
            a(f'  <path fill="{DOT[lvl]}" d="{"".join(segs)}"/>')
    a('</svg>')
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    data = collect()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build(data), encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)}: {data['contributions']} contributions, {data['active_days']} active days, {data['public_repos']} repos")
