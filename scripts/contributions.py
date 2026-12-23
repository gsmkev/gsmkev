"""Draws the last year of contributions as an animated isometric field.

Usage: GITHUB_TOKEN=... python scripts/contributions.py <login> <output.svg>
"""
import json
import math
import os
import sys
import urllib.request

QUERY = """query($login:String!){user(login:$login){contributionsCollection{
contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
COLORS = ["#8c5cff", "#3d80ff", "#40deff", "#f74dcc", "#ff3b4f"]
W, H = 1200, 560
DX, SLOPE, RISE = 17.6, 4.4, 12.2  # isometric steps: across, down per week, down per day


def fetch(login):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": login},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise SystemExit(payload["errors"])
    return payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def shade(color, k):
    return "#" + "".join(f"{int(int(color[i:i + 2], 16) * k):02x}" for i in (1, 3, 5))


def path(*points):
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in points) + "z"


def draw(calendar):
    weeks = calendar["weeks"]
    peak = max((d["contributionCount"] for w in weeks for d in w["contributionDays"]), default=0) or 1
    cells = []
    for i, week in enumerate(weeks):
        for j, day in enumerate(week["contributionDays"]):
            n = day["contributionCount"]
            x, y = 190 + (i - j) * DX, 156 + i * SLOPE + j * RISE
            level = math.sqrt(n / peak)
            h = 3 + level * 130 if n else 2
            c = COLORS[min(4, int(level * 4.99))] if n else "#1a1536"
            back = (x, y - h)
            east = (x + DX * .9, y - h + SLOPE * .9)
            west = (x - DX * .9, y - h + RISE * .9)
            front = (x, y - h + (SLOPE + RISE) * .9)
            top = path(back, east, front, west)
            left = path(west, front, (front[0], front[1] + h), (west[0], west[1] + h))
            right = path(east, front, (front[0], front[1] + h), (east[0], east[1] + h))
            group = (f'<path fill="{shade(c, .45)}" d="{left}"/><path fill="{shade(c, .7)}" d="{right}"/>'
                     f'<path fill="{c}" d="{top}"/>')
            cls = f' class="w" style="animation-delay:{-(i + j) * .09:.2f}s"' if n else ""
            cells.append((y, f"<g{cls}>{group}</g>"))
    cells.sort(key=lambda c: c[0])
    total = calendar["totalContributions"]
    css = (".w{animation:w 4.8s ease-in-out infinite alternate}"
           "@keyframes w{from{transform:translateY(5px)}to{transform:translateY(-7px)}}"
           "@media (prefers-reduced-motion:reduce){.w{animation:none}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" '
            f'aria-label="{total} contributions in the last year"><style>{css}</style>'
            f'<rect width="{W}" height="{H}" fill="#05040c"/>{"".join(c for _, c in cells)}'
            f'<g fill="#f4f1ff" font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif">'
            f'<text x="56" y="484" font-size="52" font-weight="700" fill="#40deff">{total:,}</text>'
            f'<text x="56" y="520" font-size="23" opacity=".8">contributions in the last year, redrawn every day</text></g></svg>')


if __name__ == "__main__":
    login, output = sys.argv[1:3]
    os.makedirs(os.path.dirname(output) or ".", exist_ok=True)
    with open(output, "w") as file:
        file.write(draw(fetch(login)))
