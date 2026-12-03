#!/usr/bin/env python3
"""
List the Solfird AI blog posts on julien.org as links. No local copy: each entry sends the reader to
https://solfird.ai, and nothing of the post is archived here.

The Solfird site publishes an RSS feed (https://solfird.ai/feed.xml) of its blog posts and reports.
This script reads that feed, keeps the blog posts (links under /blog/), and rewrites one data file,
next-site/src/data/blog-listings/solfird.ts. The /blog-posts/solfird page, the julien.org RSS feed
and the sitemap read that file, like they read the Medium listing. Reports (links under /reports/)
are not listed.

It also keeps three counts in step with the number of posts, adding the change to each: the Solfird
line in publications.ts, TOTAL_ARTICLES in publications.ts, and the "Technical Posts" metric in
constants.ts. Everything written comes from the feed, so a rerun with an unchanged feed writes nothing.

Usage (stdlib only, any Python 3.9+):
    python3 scripts/sync_solfird.py --dry-run   # Preview changes
    python3 scripts/sync_solfird.py             # Apply changes
    python3 scripts/sync_solfird.py --selftest
"""

import argparse
import email.utils
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

FEED_URL = "https://solfird.ai/feed.xml"
BLOG_PREFIX = "https://solfird.ai/blog/"
MAX_FEED_BYTES = 5 * 1024 * 1024
REPO_ROOT = Path(__file__).resolve().parent.parent
DATA = REPO_ROOT / "next-site" / "src" / "data"
LISTING = DATA / "blog-listings" / "solfird.ts"
PUBLICATIONS = DATA / "publications.ts"
CONSTANTS = REPO_ROOT / "next-site" / "src" / "lib" / "constants.ts"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]
COUNT_RE = re.compile(r"(name: 'Solfird AI Blog',\s*count: )(\d+)")
TOTAL_RE = re.compile(r"(TOTAL_ARTICLES = )(\d+)")
METRIC_RE = re.compile(r"(\{ value: )(\d+)(, suffix: '[^']*', label: 'Technical Posts' \})")


def fetch_feed(url: str = FEED_URL) -> str:
    if not url.startswith("https://"):
        raise ValueError(f"refusing a non-https feed address: {url}")
    with urllib.request.urlopen(url, timeout=30) as response:  # noqa: S310 (https only, checked above)
        raw = response.read(MAX_FEED_BYTES + 1)
    if len(raw) > MAX_FEED_BYTES:
        raise ValueError("feed is larger than 5 MB")
    return raw.decode("utf-8")


def parse_posts(xml_text: str) -> list[dict]:
    """Blog posts of the feed, newest first: title, href, date ('December 3, 2026'), description."""
    if "<!DOCTYPE" in xml_text.upper() or "<!ENTITY" in xml_text.upper():
        raise ValueError("the feed declares a DOCTYPE or an entity: refused (stdlib XML parsing, no defusedxml)")
    posts = []
    for item in ET.fromstring(xml_text).iter("item"):
        link = (item.findtext("link") or "").strip()
        if not link.startswith(BLOG_PREFIX):
            continue
        stamp = email.utils.parsedate_to_datetime(item.findtext("pubDate") or "")
        posts.append({
            "title": " ".join((item.findtext("title") or "").split()),
            "href": link,
            "date": f"{MONTHS[stamp.month - 1]} {stamp.day}, {stamp.year}",
            "year": stamp.year,
            "stamp": stamp,
            "description": " ".join((item.findtext("description") or "").split()),
        })
    posts.sort(key=lambda p: p["stamp"], reverse=True)
    return posts


def ts_string(value: str) -> str:
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def render_listing(posts: list[dict]) -> str:
    lines = ["import type { BlogPost } from '@/components/ui/BlogListingPage';", "",
             "// Written by scripts/sync_solfird.py from https://solfird.ai/feed.xml. Links only: nothing here is a copy.",
             "export const SOLFIRD_POSTS: BlogPost[] = ["]
    year = None
    for post in posts:
        if post["year"] != year:
            year = post["year"]
            lines.append(f"  // {year}")
        entry = (f"  {{ title: {ts_string(post['title'])}, href: {ts_string(post['href'])}, "
                 f"date: {ts_string(post['date'])}")
        if post["description"]:
            entry += f", description: {ts_string(post['description'])}"
        lines.append(entry + " },")
    lines.append("];")
    return "\n".join(lines) + "\n"


def bump(text: str, pattern: re.Pattern, new_value=None, delta=None) -> str:
    match = pattern.search(text)
    if not match:
        raise ValueError(f"pattern not found: {pattern.pattern}")
    value = new_value if new_value is not None else int(match.group(2)) + delta
    return pattern.sub(lambda m: f"{m.group(1)}{value}{m.group(3) if m.lastindex >= 3 else ''}", text, count=1)


def current_count(publications_text: str) -> int:
    match = COUNT_RE.search(publications_text)
    if not match:
        raise ValueError("the 'Solfird AI Blog' category is missing from publications.ts")
    return int(match.group(2))


def write_if_changed(path: Path, text: str, dry_run: bool) -> bool:
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return False
    if not dry_run:
        path.write_text(text, encoding="utf-8")
    return True


def sync(xml_text: str, dry_run: bool) -> int:
    posts = parse_posts(xml_text)
    if not posts:
        print("The feed lists no blog posts: nothing written.")
        return 1
    publications = PUBLICATIONS.read_text(encoding="utf-8")
    delta = len(posts) - current_count(publications)
    changed = [write_if_changed(LISTING, render_listing(posts), dry_run)]
    if delta:
        publications = bump(bump(publications, COUNT_RE, new_value=len(posts)), TOTAL_RE, delta=delta)
        changed.append(write_if_changed(PUBLICATIONS, publications, dry_run))
        constants = bump(CONSTANTS.read_text(encoding="utf-8"), METRIC_RE, delta=delta)
        changed.append(write_if_changed(CONSTANTS, constants, dry_run))
    prefix = "[dry run] " if dry_run else ""
    if not any(changed):
        print("Solfird blog listing is up to date.")
        return 0
    print(f"{prefix}{len(posts)} Solfird blog posts listed (change in the count: {delta:+d}).")
    for post in posts:
        print(f"  {post['date']}: {post['title']}")
    return 0


def selftest() -> int:
    feed = """<rss><channel>
      <item><title>A  report</title><link>https://solfird.ai/reports/x/</link><pubDate>Sun, 29 Nov 2026 08:00:00 +0000</pubDate></item>
      <item><title>Older post</title><link>https://solfird.ai/blog/older/</link><pubDate>Wed, 11 Nov 2026 08:00:00 +0000</pubDate><description>It's  old.</description></item>
      <item><title>Newer: what's new</title><link>https://solfird.ai/blog/newer/</link><pubDate>Thu, 03 Dec 2026 08:00:00 +0000</pubDate></item>
    </channel></rss>"""
    for hostile in ('<!DOCTYPE x [<!ENTITY e "boom">]><rss/>', '<!doctype rss><rss/>'):
        try:
            parse_posts(hostile)
        except ValueError:
            pass
        else:
            raise AssertionError("a DOCTYPE feed must be refused")
    posts = parse_posts(feed)
    assert [p["href"] for p in posts] == ["https://solfird.ai/blog/newer/", "https://solfird.ai/blog/older/"]
    assert posts[0]["date"] == "December 3, 2026" and posts[1]["date"] == "November 11, 2026"
    assert posts[1]["description"] == "It's old."
    out = render_listing(posts)
    assert "title: 'Newer: what\\'s new'" in out and "// 2026" in out and out.count("// 2026") == 1
    assert "localHref" not in out
    assert out.count("description:") == 1
    pubs = "name: 'Solfird AI Blog',\n    count: 4,\n  TOTAL_ARTICLES = 500;"
    assert current_count(pubs) == 4
    assert "count: 6" in bump(pubs, COUNT_RE, new_value=6)
    assert "TOTAL_ARTICLES = 502;" in bump(pubs, TOTAL_RE, delta=2)
    metric = "  { value: 500, suffix: '+', label: 'Technical Posts' },"
    assert "value: 502, suffix: '+'" in bump(metric, METRIC_RE, delta=2)
    print("selftest ok")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true", help="show what would change, write nothing")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if args.selftest:
        return selftest()
    try:
        return sync(fetch_feed(), args.dry_run)
    except (OSError, ValueError, ET.ParseError) as error:
        print(f"Solfird sync failed, nothing written: {error}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
