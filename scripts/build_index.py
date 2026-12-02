#!/usr/bin/env python3
"""Build a PEP 503 simple repository index from the GitHub Releases of this repository.

    GITHUB_TOKEN=... python3 scripts/build_index.py --repo pyrlyn/benchcharts --out site

Writes site/index.html, site/simple/index.html and site/simple/pyrlyn-charts/index.html. Every link
points at the release asset on github.com and carries its #sha256= fragment, so
`pip install --extra-index-url https://pyrlyn.github.io/benchcharts/simple pyrlyn-charts` verifies
what it downloads. Standard library only.
"""
import argparse
import hashlib
import html
import json
import os
import urllib.request

PROJECT = "pyrlyn-charts"


def api(url, token):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                               "X-GitHub-Api-Version": "2022-11-28"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def sha256_of(url):
    h = hashlib.sha256()
    with urllib.request.urlopen(url, timeout=120) as r:
        for chunk in iter(lambda: r.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def page(title, links):
    body = "\n".join(f'    <a href="{html.escape(href)}">{html.escape(text)}</a><br>' for href, text in links)
    return (f"<!DOCTYPE html>\n<html>\n  <head>\n    <meta name=\"pypi:repository-version\" content=\"1.0\">\n"
            f"    <title>{html.escape(title)}</title>\n  </head>\n  <body>\n{body}\n  </body>\n</html>\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", default="site")
    a = ap.parse_args()
    token = os.environ.get("GITHUB_TOKEN", "")
    files = []
    releases = api(f"https://api.github.com/repos/{a.repo}/releases?per_page=100", token)
    for rel in sorted(releases, key=lambda r: r["tag_name"]):
        if rel.get("draft"):
            continue
        for asset in rel.get("assets", []):
            name = asset["name"]
            if not (name.endswith(".whl") or name.endswith(".tar.gz")):
                continue
            url = asset["browser_download_url"]
            digest = (asset.get("digest") or "").removeprefix("sha256:") or sha256_of(url)
            files.append((f"{url}#sha256={digest}", name))
    os.makedirs(os.path.join(a.out, "simple", PROJECT), exist_ok=True)
    with open(os.path.join(a.out, "simple", PROJECT, "index.html"), "w", encoding="utf-8") as f:
        f.write(page(f"Links for {PROJECT}", files))
    with open(os.path.join(a.out, "simple", "index.html"), "w", encoding="utf-8") as f:
        f.write(page("Simple index", [(f"{PROJECT}/", PROJECT)]))
    with open(os.path.join(a.out, "index.html"), "w", encoding="utf-8") as f:
        f.write(page("pyrlyn-charts package index", [("simple/", "simple/")]))
    print(f"indexed {len(files)} files")


if __name__ == "__main__":
    main()
