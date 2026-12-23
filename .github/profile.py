"""Refresh the marked section only. Change the banner src to keep a custom image."""
from collections import Counter
from html import escape
import json
import os
from pathlib import Path
import re
from urllib.parse import quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

def api(path):
    request = Request("https://api.github.com" + path, headers={
        "Authorization": "Bearer " + os.environ["GH_TOKEN"],
        "Accept": "application/vnd.github+json",
    })
    with urlopen(request, timeout=30) as response:
        return json.load(response)

def banner(repo):
    branch = quote(repo["default_branch"], safe="")
    tree = api(f'/repos/{repo["full_name"]}/git/trees/{branch}?recursive=1')
    for item in tree["tree"]:
        path = Path(item["path"])
        name = re.sub("[^a-z0-9]", "", path.stem.lower())
        if (item["type"] == "blob" and "blankbackground" in name
                and path.parent.name.lower() == "images"
                and path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".svg"}):
            return f'https://raw.githubusercontent.com/{repo["full_name"]}/{branch}/{quote(str(path))}'

def summary(counts):
    total = sum(counts.values())
    if not total:
        return "<!-- No language data available yet. -->"
    top = counts.most_common(5)
    if len(counts) > 5:
        top.append(("Other", total - sum(size for _, size in top)))
    labels = [f"{escape(lang)} {size/total:.1%}" for lang, size in top]
    return "## Languages\n\n" + " · ".join(labels) + "\n\n<sub>By code size across my public repositories, excluding forks and this profile.</sub>"

def main():
    owner = os.environ["GITHUB_REPOSITORY_OWNER"]
    file = Path("README.md")
    text = file.read_text().replace("github.com/TobbeEngwall/", f"github.com/{owner}/")
    counts = Counter()
    page = 1
    while True:
        repos = api(f"/users/{owner}/repos?type=owner&per_page=100&page={page}")
        for repo in repos:
            if repo["fork"] or repo["private"] or repo["name"].lower() == owner.lower():
                continue
            counts.update(api(f'/repos/{repo["full_name"]}/languages'))
            if repo["name"].lower() == "keycontrol" and 'src="assets/banner.svg"' in text:
                try:
                    url = banner(repo)
                    if url:
                        text = text.replace('src="assets/banner.svg"', f'src="{url}"')
                except (HTTPError, URLError, TimeoutError) as error:
                    print("Keeping fallback banner", error)
        if len(repos) < 100:
            break
        page += 1
    start, end = "<!-- languages:start -->", "<!-- languages:end -->"
    before, rest = text.split(start)
    _, after = rest.split(end)
    file.write_text(before + start + "\n" + summary(counts) + "\n" + end + after)

if __name__ == "__main__":
    main()
