"""Crawl a single site (sitemap.xml if present, else same-domain links from the
homepage) and save each page's visible text as Markdown-ish plain text.

Usage:
    python tools/scrape_site.py https://example.com [--out .tmp/scrape/example]

Output: one .txt file per page under the output directory, plus an index.json
summarizing what was found (url, title, path, fetch status).
"""

import argparse
import json
import os
import re
import time
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; StallionSiteAudit/1.0)"}
TIMEOUT = 15


def get(url: str):
    try:
        resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        return resp
    except requests.RequestException as exc:
        return exc


def discover_urls(base_url: str) -> list[str]:
    domain = urlparse(base_url).netloc
    sitemap_url = urljoin(base_url, "/sitemap.xml")
    resp = get(sitemap_url)
    urls = []
    if isinstance(resp, requests.Response) and resp.status_code == 200 and "<urlset" in resp.text:
        urls = re.findall(r"<loc>(.*?)</loc>", resp.text)
        urls = [u for u in urls if urlparse(u).netloc == domain or urlparse(u).netloc == f"www.{domain}"]

    if not urls:
        resp = get(base_url)
        if isinstance(resp, requests.Response) and resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "html.parser")
            found = set()
            for a in soup.find_all("a", href=True):
                full = urljoin(base_url, a["href"])
                if urlparse(full).netloc.endswith(domain.replace("www.", "")):
                    found.add(full.split("#")[0])
            urls = sorted(found)

    if base_url not in urls:
        urls.insert(0, base_url)
    return urls


def clean_text(html: str) -> tuple[str, str]:
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(strip=True) if soup.title else ""
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()
    text = soup.get_text("\n")
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    text = "\n".join(line.strip() for line in text.split("\n") if line.strip())
    return title, text


def slug_for(url: str) -> str:
    path = urlparse(url).path.strip("/") or "home"
    return re.sub(r"[^a-zA-Z0-9_-]+", "_", path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("url", help="Base URL of the site to scrape")
    parser.add_argument("--out", default=None, help="Output directory (default: .tmp/scrape/<domain>)")
    parser.add_argument("--delay", type=float, default=0.5, help="Seconds between requests")
    args = parser.parse_args()

    domain = urlparse(args.url).netloc.replace("www.", "")
    out_dir = args.out or os.path.join(".tmp", "scrape", domain)
    os.makedirs(out_dir, exist_ok=True)

    urls = discover_urls(args.url)
    index = []

    for url in urls:
        resp = get(url)
        if isinstance(resp, Exception):
            index.append({"url": url, "status": "error", "detail": str(resp)})
            print(f"ERROR {url}: {resp}")
            continue
        if resp.status_code != 200:
            index.append({"url": url, "status": resp.status_code})
            print(f"{resp.status_code} {url}")
            continue

        title, text = clean_text(resp.text)
        slug = slug_for(url)
        out_path = os.path.join(out_dir, f"{slug}.txt")
        with open(out_path, "w") as f:
            f.write(f"URL: {url}\nTITLE: {title}\n\n{text}")

        index.append({"url": url, "status": 200, "title": title, "file": out_path})
        print(f"200 {url} -> {out_path}")
        time.sleep(args.delay)

    with open(os.path.join(out_dir, "index.json"), "w") as f:
        json.dump(index, f, indent=2)

    print(f"\nSaved {len(index)} pages to {out_dir}")


if __name__ == "__main__":
    main()
