#!/usr/bin/env python3
"""从 note.ageha.cn/index.xml 同步最新博客文章到 README.md。"""

from __future__ import annotations

import email.utils
import pathlib
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

RSS_URL = "https://note.ageha.cn/index.xml"
BASE_URL = "https://note.ageha.cn"
MAX_POSTS = 5
README_PATH = pathlib.Path(__file__).resolve().parent.parent / "README.md"
START_MARKER = "<!-- BLOG-POST-LIST:START -->"
END_MARKER = "<!-- BLOG-POST-LIST:END -->"


def fetch_posts(limit: int = MAX_POSTS) -> list[tuple[str, str, str]]:
    req = urllib.request.Request(
        RSS_URL,
        headers={"User-Agent": "Ageha6912-Profile-Updater/1.0"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        xml_bytes = resp.read()

    root = ET.fromstring(xml_bytes)
    items = root.findall("./channel/item")
    posts: list[tuple[str, str, str]] = []

    for item in items[:limit]:
        title = (item.findtext("title") or "").strip()
        raw_link = (item.findtext("link") or "").strip()
        pub_raw = (item.findtext("pubDate") or "").strip()

        if not title or not raw_link:
            continue

        # Hugo RSS 有时输出相对路径，自动补全为完整 URL
        full_url = urllib.parse.urljoin(BASE_URL + "/", raw_link)

        date_str = ""
        if pub_raw:
            try:
                dt = email.utils.parsedate_to_datetime(pub_raw)
                date_str = dt.strftime("%Y-%m-%d")
            except Exception:
                date_str = pub_raw[:10]

        posts.append((date_str, title, full_url))

    return posts


def update_readme(posts: list[tuple[str, str, str]]) -> bool:
    if not posts:
        print("No posts fetched; skipping README update.")
        return False

    lines = []
    for date_str, title, url in posts:
        safe_title = title.replace("[", "\\[").replace("]", "\\]")
        prefix = f"`{date_str}` · " if date_str else ""
        lines.append(f"- {prefix}[{safe_title}]({url})")

    replacement = f"{START_MARKER}\n" + "\n".join(lines) + f"\n{END_MARKER}"
    content = README_PATH.read_text(encoding="utf-8")

    pattern = re.compile(
        re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
        re.DOTALL,
    )
    if not pattern.search(content):
        raise RuntimeError("Blog post markers not found in README.md")

    new_content = pattern.sub(lambda _: replacement, content, count=1)
    if new_content != content:
        README_PATH.write_text(new_content, encoding="utf-8")
        print(f"Updated README.md with {len(posts)} blog posts.")
        return True

    print("README.md blog list is already up to date.")
    return False


if __name__ == "__main__":
    update_readme(fetch_posts())
