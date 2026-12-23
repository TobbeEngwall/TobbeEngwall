from collections import Counter
from html import escape
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

# Matches the colours used in the profile banner.
COLORS = {
    "C": "#555555",
    "C++": "#f34b7d",
    "C#": "#7355dd",
    "Python": "#3572A5",
    "MATLAB": "#e16737",
    "AutoHotkey": "#6594b9",
    "Rust": "#dea584",
    "Java": "#b07219",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "Go": "#00ADD8",
    "Shell": "#89e051",
    "PowerShell": "#012456",
    "Lua": "#000080",
    "TeX": "#3D6117",
    "Assembly": "#6E4C13",
    "Makefile": "#427819",
    "Other": "#ededed",
}

PALETTE = (
    "#b7a3e5",
    "#e4c28a",
    "#eea7af",
    "#a9ce9d",
    "#8ba6c0",
    "#536c80",
)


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

    # Card dimensions
    width = 360
    rows = len(top)
    height = 52 + (rows - 1) * 24 + 18

    bar_x = 18
    bar_y = 18
    bar_width = width - 36
    bar_height = 12

    # Assign colours
    colors = {}
    fallback = iter(
        c for c in PALETTE
        if c not in {
            COLORS[lang] for lang, _ in top if lang in COLORS
        }
    )

    for lang, _ in top:
        colors[lang] = (
            COLORS[lang]
            if lang in COLORS
            else next(fallback, "#536c80")
        )

    # Create SVG
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<title>Repository languages</title>',
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="10" fill="#0c1722" stroke="#284553"/>',
        f'<defs><clipPath id="bar"><rect x="{bar_x}" y="{bar_y}" width="{bar_width}" height="{bar_height}" rx="3"/></clipPath></defs>',
        '<g clip-path="url(#bar)">',
    ]

    # Proportional language bar
    used = 0

    for lang, size in top:
        x = bar_x + bar_width * used / total
        used += size
        right = bar_x + bar_width * used / total

        svg.append(
            f'<rect x="{x:.5f}" y="{bar_y}" '
            f'width="{right - x:.5f}" height="{bar_height}" '
            f'fill="{colors[lang]}"/>'
        )

    svg.extend([
        '</g>',
        '<g font-family="ui-monospace, SFMono-Regular, Consolas, monospace" font-size="14">',
    ])

    # Vertical language list
    for i, (lang, size) in enumerate(top):
        x = 18
        y = 52 + i * 24

        label = lang if len(lang) <= 23 else lang[:20] + "..."

        svg.extend([
            f'<circle cx="{x + 5}" cy="{y - 5}" r="4" fill="{colors[lang]}"/>',
            f'<text x="{x + 18}" y="{y}" fill="#e1edf6">{escape(label)}<tspan dx="8" fill="{colors[lang]}">{size / total:.1%}</tspan></text>',
        ])

    svg.extend([
        '</g>',
        '</svg>',
    ])

    # Save generated SVG
    path = Path("assets/languages.svg")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(svg) + "\n", encoding="utf-8")

    return (
        '## Languages\n\n'
        '<img src="assets/languages.svg" width="360" alt="Programming language distribution">\n\n'
        '<sub>By code size across my public repositories, excluding forks and this profile.</sub>'
    )


def main():
    owner = os.environ["GITHUB_REPOSITORY_OWNER"]
    file = Path("README.md")
    text = file.read_text(encoding="utf-8")

    counts = Counter()
    page = 1

    # Collect language statistics
    while True:
        repos = api(
            f"/users/{owner}/repos?type=owner&per_page=100&page={page}"
        )

        for repo in repos:
            if (
                repo["fork"]
                or repo["private"]
                or repo["name"].lower() == owner.lower()
            ):
                continue

            counts.update(
                api(f'/repos/{repo["full_name"]}/languages')
            )

        if len(repos) < 100:
            break

        page += 1

    # Update the language section in README
    start = "<!-- languages:start -->"
    end = "<!-- languages:end -->"

    before, rest = text.split(start)
    _, after = rest.split(end)

    file.write_text(
        before + start + "\n" + summary(counts) + "\n" + end + after,
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()