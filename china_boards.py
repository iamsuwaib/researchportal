#!/usr/bin/env python3
"""Free daily reader for the two China postdoc boards:
    https://boshihou.gaoxiaojob.com/gonggao
    http://www.boshihoujob.com/
Takes every postdoc announcement link (link text contains 博士后) and writes it to
raw/china-boards-YYYY-MM-DD.json as a new listing waiting for its plain-English write-up
(needs_summary). The nightly writer reads the announcement, translates it and fills in
institution, city, salary and deadline. No AI and no keys here.
"""
import html, json, re, datetime as dt, urllib.request
from urllib.parse import urljoin
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TODAY = dt.date.today()
KEEP_DAYS = 45      # announcements often have no deadline: drop them this long after we first saw them
MAX_PER_BOARD = 40  # keep the nightly writer's queue fair to other regions

BOARDS = [
    {"url": "https://boshihou.gaoxiaojob.com/gonggao", "link": re.compile(r"/announcement/detail/\d+\.html")},
    {"url": "http://www.boshihoujob.com/", "link": None},  # any page link whose text mentions 博士后
]
ANCHOR = re.compile(r'<a\b[^>]*href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', re.S | re.I)
SKIP = re.compile(r"(交流会|对接会|论坛|招生|讲座|名单|公示|结果|面试|会议)")  # events, lists, results: not job ads


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 ResearchScholarships board reader"})
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read()
    for enc in ("utf-8", "gb18030"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    return raw.decode("utf-8", "replace")


def institution_from(title):
    m = re.match(r"(.+?)(?:20\d\d|博士后|诚聘|招聘|课题组)", title)
    return (m.group(1) if m else title)[:40].strip(" ·-—") or "China"


def read_board(b, known):
    page = fetch(b["url"])
    out, seen = [], set()
    for href, text in ANCHOR.findall(page):
        title = html.unescape(re.sub(r"<[^>]+>|\s+", " ", text)).strip()
        if "博士后" not in title or len(title) < 8 or SKIP.search(title):
            continue
        link = urljoin(b["url"], html.unescape(href))
        if not link.startswith("http") or (b["link"] and not b["link"].search(link)):
            continue
        if link in seen or link in known:
            continue
        seen.add(link)
        out.append({
            "title": title, "type": "Postdoc", "institution": institution_from(title),
            "department": "", "city": "", "country": "China", "region": "China",
            "field": "Multiple disciplines", "funding": "See official announcement", "duration": "Not stated",
            "deadline": "Rolling", "posted": TODAY.isoformat(),
            "summary": "A postdoctoral position in China. The full English write-up is being prepared.",
            "requirements": [], "official_url": link, "source_url": b["url"],
            "verified_on": TODAY.isoformat(), "auto": True, "needs_summary": True,
            "expires": (TODAY + dt.timedelta(days=KEEP_DAYS)).isoformat(),
        })
        if len(out) >= MAX_PER_BOARD:
            break
    return out


def main():
    db = json.loads((ROOT / "data" / "positions.json").read_text(encoding="utf-8"))
    known = {u for p in db for u in (p.get("official_url"), p.get("source_url")) if u}
    found = []
    for b in BOARDS:
        try:
            items = read_board(b, known)
            print(f"{b['url']}: {len(items)} new postdoc announcements")
            found += items
            known |= {p["official_url"] for p in items}
        except Exception as exc:  # one board down must not stop the build
            print(f"{b['url']}: could not read ({exc})")
    if found:
        out = ROOT / "raw" / f"china-boards-{TODAY.isoformat()}.json"
        out.parent.mkdir(exist_ok=True)
        out.write_text(json.dumps(found, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"Wrote {len(found)} China postdoc announcements to {out.name}")


if __name__ == "__main__":
    main()
