#!/usr/bin/env python3
"""weekgrid: plot your commits on a grid of the week, seven days by twenty-four hours.

Reads `git log` from one or more repositories (or folders that contain
repositories), keeps the commits by one author, and writes an SVG heatmap plus
a few numbers about when the work landed. Standard library only.

Each commit sits at the hour shown on the clock of the machine that made it
(the author date with its original UTC offset), so no time zone is assumed.
"""
import argparse
import math
import os
import subprocess
import sys
from datetime import date, datetime

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
BLOCK_DAYS = range(0, 5)      # Monday to Friday
BLOCK_HOURS = range(8, 17)    # 8:00 to 16:59, the "8 to 5"


def git(repo, *args):
    out = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    return out.stdout if out.returncode == 0 else ""


def find_repos(paths, depth):
    """Yield git work trees at or below each path, up to `depth` levels down."""
    seen = set()
    for root in paths:
        root = os.path.abspath(os.path.expanduser(root))
        stack = [(root, 0)]
        while stack:
            path, level = stack.pop()
            if os.path.exists(os.path.join(path, ".git")):
                if path not in seen:
                    seen.add(path)
                    yield path
                continue
            if level >= depth:
                continue
            try:
                entries = sorted(os.scandir(path), key=lambda e: e.name)
            except OSError:
                continue
            for entry in entries:
                if entry.is_dir(follow_symlinks=False) and not entry.name.startswith("."):
                    stack.append((entry.path, level + 1))


def collect(repos, author, since, until):
    """Return {hash: datetime} for the author's commits, counted once across repos."""
    commits = {}
    for repo in repos:
        args = ["log", "--all", "--pretty=%H%x09%aI", "--regexp-ignore-case"]
        if author:
            args.append(f"--author={author}")
        if since:
            args.append(f"--since={since}")
        if until:
            args.append(f"--until={until}")
        for line in git(repo, *args).splitlines():
            sha, _, stamp = line.partition("\t")
            try:
                commits[sha] = datetime.fromisoformat(stamp)
            except ValueError:
                continue
    return commits


def summarize(commits):
    grid = [[0] * 24 for _ in range(7)]
    days = set()
    for when in commits.values():
        grid[when.weekday()][when.hour] += 1
        days.add(when.date())
    total = len(commits)
    in_block = sum(grid[d][h] for d in BLOCK_DAYS for h in BLOCK_HOURS)
    weekend = sum(grid[5]) + sum(grid[6])
    filled = sum(1 for row in grid for n in row if n)
    span = (max(days) - min(days)).days + 1 if days else 0
    return {
        "grid": grid, "total": total, "in_block": in_block, "weekend": weekend,
        "filled": filled, "active_days": len(days), "span": span,
        "first": min(days) if days else None, "last": max(days) if days else None,
    }


def pct(part, whole):
    return f"{round(100 * part / whole)}%" if whole else "0%"


def report(s, repo_count):
    if not s["total"]:
        return "No commits found. Check --author and the paths."
    return "\n".join([
        f"{s['total']:,} commits in {s['span']} days ({s['first']} to {s['last']}), "
        f"across {repo_count} repositories",
        f"{s['active_days']} of {s['span']} days with at least one",
        f"{pct(s['in_block'], s['total'])} landed Monday to Friday between 8 and 5",
        f"{pct(s['weekend'], s['total'])} landed on a Saturday or a Sunday",
        f"{s['filled']} of 168 hours of the week hold at least one commit",
    ])


def shade(n, peak):
    """Blend from the empty-cell color to the full color on a log scale."""
    if not n:
        return "#e7e3da"
    t = math.log1p(n) / math.log1p(peak)
    lo, hi = (201, 214, 223), (20, 61, 89)
    return "#%02x%02x%02x" % tuple(round(a + (b - a) * (0.15 + 0.85 * t)) for a, b in zip(lo, hi))


def svg(s, title):
    cell, gap, left, top = 30, 3, 52, 64
    step = cell + gap
    width, height = left + 24 * step + 20, top + 7 * step + 66
    peak = max(max(row) for row in s["grid"]) or 1
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" font-family="system-ui, sans-serif">',
        f'<rect width="{width}" height="{height}" fill="#f1eee7"/>',
        f'<text x="{left}" y="30" font-size="18" font-weight="600" fill="#1d1d1b">{title}</text>',
    ]
    for h in range(0, 24, 3):
        out.append(f'<text x="{left + h * step}" y="{top - 8}" font-size="11" fill="#5c5a55">{h:02d}:00</text>')
    for d, name in enumerate(DAYS):
        y = top + d * step
        out.append(f'<text x="{left - 10}" y="{y + cell * 0.65}" font-size="12" text-anchor="end" fill="#5c5a55">{name}</text>')
        for h in range(24):
            n = s["grid"][d][h]
            out.append(
                f'<rect x="{left + h * step}" y="{y}" width="{cell}" height="{cell}" rx="4" '
                f'fill="{shade(n, peak)}"><title>{name} {h:02d}:00, {n} commits</title></rect>'
            )
    bx, by = left + BLOCK_HOURS[0] * step - 2.5, top - 2.5
    bw, bh = len(BLOCK_HOURS) * step + 2, len(BLOCK_DAYS) * step + 2
    out.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="6" fill="none" stroke="#b4532a" stroke-width="2"/>')
    foot = top + 7 * step + 22
    out.append(
        f'<text x="{left}" y="{foot}" font-size="12" fill="#5c5a55">'
        f'{s["total"]:,} commits in {s["span"]} days. {pct(s["in_block"], s["total"])} inside the outlined block '
        f'(Monday to Friday, 8 to 5). {s["filled"]} of 168 hours hold at least one.</text>'
    )
    out.append(f'<text x="{left}" y="{foot + 20}" font-size="11" fill="#8a877f">Each commit sits at the hour on the clock of the machine that made it. Darker means more.</text>')
    out.append("</svg>")
    return "\n".join(out)


def main():
    p = argparse.ArgumentParser(description="Plot your commits on a 7 by 24 grid of the week.")
    p.add_argument("paths", nargs="*", default=["."], help="repositories, or folders that contain them (default: .)")
    p.add_argument("--author", help="name or email to match (default: git config user.email)")
    p.add_argument("--since", help="start date, e.g. 2026-09-11")
    p.add_argument("--until", help="end date, e.g. 2026-11-22")
    p.add_argument("--depth", type=int, default=2, help="how many folder levels to search for repositories (default: 2)")
    p.add_argument("--out", default="weekgrid.svg", help="where to write the SVG (default: weekgrid.svg)")
    p.add_argument("--title", default="My week in commits")
    a = p.parse_args()

    author = a.author or git(".", "config", "user.email").strip()
    if not author:
        sys.exit("No author given and no git user.email set. Pass --author.")
    repos = list(find_repos(a.paths, a.depth))
    if not repos:
        sys.exit("No git repositories found under: " + ", ".join(a.paths))
    s = summarize(collect(repos, author, a.since, a.until))
    print(report(s, len(repos)))
    if s["total"]:
        with open(a.out, "w") as f:
            f.write(svg(s, a.title))
        print(f"Wrote {a.out}")


if __name__ == "__main__":
    main()
