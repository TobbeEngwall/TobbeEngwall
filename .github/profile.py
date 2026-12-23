from collections import Counter
from html import escape
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

# Matches the colours used in the profile banner.
COLORS = {
    "C++": "#77e6ce",
    "AutoHotkey": "#9abaf5",
    "Python": "#86d5ec",
    "C": "#d2e4ff",
    "MATLAB": "#b7a3e5",
    "Other": "#536c80",
}
PALETTE = ("#b7a3e5", "#e4c28a", "#eea7af", "#a9ce9d", "#8ba6c0", "#536c80")


def api(path):
    request = Request("https://api.github.com" + path, headers={
        "Authorization": "Bearer " + os.environ["GH_TOKEN"],
        "Accept": "application/vnd.github+json",
    })
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def summary(counts):
    total = sum(counts.values())
    if not total:
        return "<!-- No language data available yet. -->"

    top = counts.most_common(5)
    if len(counts) > 5:
        top.append(("Other", total - sum(size for _, size in top)))

    # Create a compact SVG card with a proportional bar and a two-column legend.
    width = 720
    rows = (len(top) + 1) // 2
    height = 69 + (rows - 1) * 30 + 23
    bar_x, bar_y, bar_width, bar_height = 24, 24, width - 48, 16

    colors = {}
    fallback = iter(c for c in PALETTE if c not in {
        COLORS[lang] for lang, _ in top if lang in COLORS
    })
    for lang, _ in top:
        colors[lang] = COLORS[lang] if lang in COLORS else next(fallback, "#536c80")

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title description">',
        '<title id="title">Repository languages</title>',
        '<desc id="description">' + escape(", ".join(
            f"{lang} {size / total:.1%}" for lang, size in top
        )) + '</desc>',
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="10" fill="#0c1722" stroke="#284553"/>',
        f'<defs><clipPath id="bar"><rect x="{bar_x}" y="{bar_y}" width="{bar_width}" height="{bar_height}" rx="8"/></clipPath></defs>',
        '<g clip-path="url(#bar)">',
    ]
    # Calculate positions from cumulative counts to avoid gaps and rounding drift.
    used = 0
    for lang, size in top:
        x = bar_x + bar_width * used / total
        used += size
        right = bar_x + bar_width * used / total
        svg.append(f'<rect x="{x:.5f}" y="{bar_y}" width="{right - x:.5f}" height="{bar_height}" fill="{colors[lang]}"/>')
    svg.extend([
        '</g>',
        '<g font-family="ui-monospace, SFMono-Regular, Consolas, monospace" font-size="16">',
    ])

    for i, (lang, size) in enumerate(top):
        x = 24 + (i % 2) * 348
        y = 69 + (i // 2) * 30
        label = lang if len(lang) <= 23 else lang[:20] + "..."
        svg.extend([
            f'<circle cx="{x + 5}" cy="{y - 5}" r="5" fill="{colors[lang]}"/>',
            f'<text x="{x + 18}" y="{y}" fill="#e1edf6">{escape(label)}</text>',
            f'<text x="{x + 324}" y="{y}" fill="{colors[lang]}" text-anchor="end">{size / total:.1%}</text>',
        ])
    svg.extend(['</g>', '</svg>'])

    path = Path("assets/languages.svg")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(svg) + "\n", encoding="utf-8")

    return (
        '## Languages\n\n'
        '<img src="assets/languages.svg" width="100%" alt="Programming language distribution">\n\n'
        '<sub>By code size across my public repositories, excluding forks and this profile.</sub>'
    )


def main():
    owner = os.environ["GITHUB_REPOSITORY_OWNER"]
    file = Path("README.md")
    text = file.read_text(encoding="utf-8")
    counts = Counter()
    page = 1

    while True:
        repos = api(f"/users/{owner}/repos?type=owner&per_page=100&page={page}")
        for repo in repos:
            if repo["fork"] or repo["private"] or repo["name"].lower() == owner.lower():
                continue
            counts.update(api(f'/repos/{repo["full_name"]}/languages'))
        if len(repos) < 100:
            break
        page += 1

    start, end = "<!-- languages:start -->", "<!-- languages:end -->"
    before, rest = text.split(start)
    _, after = rest.split(end)
    file.write_text(before + start + "\n" + summary(counts) + "\n" + end + after, encoding="utf-8")


if __name__ == "__main__":
    main()
