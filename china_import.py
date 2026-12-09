#!/usr/bin/env python3
"""Free China postdoc importer (no AI here): collects new postdoc announcements from Chinese
recruitment portals, saves each ad's text privately (cache/, git-ignored) and queues it.
The nightly writer then translates it and writes the full English write-up in our own words.

Sources are listed in china_sources.json, so more portals can be added without code changes.
"""
import datetime as dt, html, json, re, urllib.parse, urllib.request
from pathlib import Path
from gemini_write import cache_path

ROOT = Path(__file__).resolve().parent
DB = ROOT / "data" / "positions.json"
SOURCES = ROOT / "china_sources.json"
TODAY = dt.date.today()
MAX_NEW = 30          # new announcements per source per run (the writers' free quota is the real limit)
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"}
POSTDOC = re.compile(r"博士后|博士後|postdoc", re.I)


def get(url):
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=25) as r:
            raw = r.read(2_000_000)
            enc = r.headers.get_content_charset()
            if not enc:
                m = re.search(rb'charset=["\']?([a-zA-Z0-9_-]+)', raw[:3000])
                enc = m.group(1).decode() if m else "utf-8"
            return r.geturl(), raw.decode(enc, "replace")
    except Exception as exc:
        print(f"  could not open {url}: {exc.__class__.__name__}")
        return url, ""


def text_of(page):
    page = re.sub(r"(?is)<(script|style|nav|header|footer|noscript)[^>]*>.*?</\1>", " ", page)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page))).strip()


def ad_links(base, page, host_hint):
    """Links whose text mentions a postdoc announcement and that stay on the portal."""
    out = []
    for href, label in re.findall(r'<a[^>]+href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', page, re.I | re.S):
        label = re.sub(r"<[^>]+>|\s+", " ", html.unescape(label)).strip()
        if len(label) < 8 or not POSTDOC.search(label):
            continue
        url = urllib.parse.urljoin(base, href)
        if host_hint not in urllib.parse.urlparse(url).netloc:
            continue
        if re.search(r"(list|index|page=|/tag/|search)", url, re.I) and not re.search(r"\d{4,}", url):
            continue  # list pages, not single announcements
        out.append((url, label))
    return out


def main():
    db = json.loads(DB.read_text(encoding="utf-8"))
    known = {p.get("official_url") for p in db} | {p.get("source_url") for p in db}
    sources = json.loads(SOURCES.read_text(encoding="utf-8"))
    new = []
    for s in sources:
        if not s.get("enabled", True):
            continue
        seen = 0
        for list_url in s["list_pages"]:
            base, page = get(list_url)
            links = ad_links(base, page, s["host"])
            print(f"  {s['name']}: {len(links)} postdoc links on {list_url}")
            for url, label in links:
                if url in known or seen >= MAX_NEW:
                    continue
                _, ad_page = get(url)
                body = text_of(ad_page)
                if len(body) < 300:
                    continue
                cp = cache_path(url)
                cp.parent.mkdir(parents=True, exist_ok=True)
                cp.write_text(f"{label}\n\n{body[:20000]}", encoding="utf-8")  # private, git-ignored
                new.append({
                    "title": label[:150], "type": "Postdoc", "institution": "", "department": "", "city": "",
                    "country": "China", "region": "China", "field": "Multiple disciplines",
                    "funding": "Not stated", "duration": "Not stated", "deadline": "Rolling", "posted": TODAY.isoformat(),
                    "summary": "", "requirements": [], "official_url": url, "source_url": url,
                    "verified_on": TODAY.isoformat(), "auto": True, "needs_summary": True, "china_portal": s["name"],
                })
                known.add(url)
                seen += 1
        print(f"  {s['name']}: {seen} new announcements queued")
    if new:
        out = ROOT / "raw" / f"china-{TODAY.isoformat()}.json"
        out.parent.mkdir(exist_ok=True)
        out.write_text(json.dumps(new, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"China importer: {len(new)} new postdoc announcements")


if __name__ == "__main__":
    main()
