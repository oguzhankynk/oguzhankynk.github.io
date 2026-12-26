"""Tell IndexNow search engines (Bing, Yandex and others) which pages changed.

Reads the sitemaps listed in robots.txt and submits the pages whose lastmod is
yesterday or later, or every page with --all. The key is public by design: the
key file in the site root proves that the sender controls the site.
"""

import datetime
import json
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request

HOST = "oguzhankynk.github.io"
SITE = f"https://{HOST}/"
ROOT = pathlib.Path(__file__).resolve().parent.parent


def get(url):
    with urllib.request.urlopen(url, timeout=30) as reply:
        return reply.read().decode("utf-8")


def find_key():
    keys = [p.stem for p in ROOT.glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}", p.stem)]
    if len(keys) != 1:
        raise SystemExit(f"expected one key file in the site root, found {len(keys)}")
    return keys[0]


def wait_for_key(key):
    for _ in range(20):
        try:
            if get(f"{SITE}{key}.txt").strip() == key:
                return
        except urllib.error.HTTPError as error:
            if error.code != 404:
                raise
        time.sleep(15)
    raise SystemExit("the key file is not published")


def pages(since):
    found = []
    for sitemap in re.findall(r"^Sitemap:\s*(\S+)", get(f"{SITE}robots.txt"), re.M):
        for entry in re.findall(r"<url>(.*?)</url>", get(sitemap), re.S):
            loc = re.search(r"<loc>\s*(\S+?)\s*</loc>", entry).group(1)
            lastmod = re.search(r"<lastmod>\s*([\d-]{10})", entry)
            if since is None or (lastmod and lastmod.group(1) >= since):
                found.append(loc)
    return found


def main():
    since = None
    if "--all" not in sys.argv[1:]:
        today = datetime.datetime.now(datetime.timezone.utc).date()
        since = (today - datetime.timedelta(days=1)).isoformat()
    key = find_key()
    wait_for_key(key)
    urls = pages(since)
    if not urls:
        print("no changed pages")
        return
    body = {"host": HOST, "key": key, "keyLocation": f"{SITE}{key}.txt", "urlList": urls}
    request = urllib.request.Request(
        "https://api.indexnow.org/indexnow",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    with urllib.request.urlopen(request, timeout=60) as reply:
        print(f"HTTP {reply.status}: {len(urls)} pages submitted")
    print("\n".join(urls))


if __name__ == "__main__":
    main()
