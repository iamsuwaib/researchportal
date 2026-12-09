#!/usr/bin/env python3
"""Free nightly importer: reads public university job RSS feeds listed in feeds.json
and writes new PhD / postdoc positions to raw/feeds-YYYY-MM-DD.json (merged by update.py).

No AI, no API keys. Listings get facts only (title, institution, deadline, official link)
plus a short summary written from a template, never text copied from the ad.

    python import_feeds.py            # fetch all feeds
    python import_feeds.py --file x   # parse a saved RSS file (testing)
"""
import hashlib, json, re, sys, html, datetime as dt, urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TODAY = dt.date.today()
MIN_DAYS_LEFT = 3          # skip ads closing sooner than this
ROLLING_MAX_AGE = 45       # feeds without deadlines: keep items this many days after posting

PHD = re.compile(r"\b(phd|ph\.d|doctoral|studentship|doctorate|predoc|pre-doc|dphil|mphil/phd)\b", re.I)
POSTDOC = re.compile(r"\b(post[- ]?doc\w*|post[- ]doctoral|postdoctoral|research (fellow|associate)|research scientist)\b", re.I)
SKIP = re.compile(r"\b(staff only|internal applicants|self-funded|self funded|technician|administrator|lecturer|professor|manager|assistant(?! professor)|officer)\b", re.I)

FIELD_WORDS = [
    ("Computer Science & AI", r"\b(ai|artificial intelligence|machine learning|deep learning|computer|computing|software|data science|robot|algorithm|cyber)"),
    ("Life Sciences & Medicine", r"\b(bio|cell|cancer|medic|health|clinical|neuro|gene|genom|immun|disease|pharma|nursing|protein|microb|virus|brain|patient)"),
    ("Chemistry & Materials", r"\b(chemi|material|polymer|catalys|battery|nano|molecul|electrochem)"),
    ("Physics & Mathematics", r"\b(physics|quantum|math|statistic|optic|photon|astro|particle)"),
    ("Earth & Environment", r"\b(climate|environment|ecolog|earth|ocean|water|geo|carbon|sustainab|biodiversity|net zero)"),
    ("Agriculture & Food", r"\b(agri|crop|food|soil|livestock|dairy|cattle|plant|farm|veterinar|animal welfare)"),
    ("Engineering", r"\b(engineer|mechanic|electr|civil|manufactur|energy|aerospace|structural|automotive)"),
    ("Social Sciences & Economics", r"\b(econom|social|sociolog|politic|psycholog|educat|business|law|finance|policy|management)"),
    ("Humanities & Arts", r"\b(histor|philosoph|literat|language|art|design|music|media|culture|archaeolog)"),
]

DATE_PATTERNS = [
    r"closing date:?\s*(\d{1,2} \w{3,9} \d{4})",
    r"(?:deadline|closes|apply by|application deadline):?\s*(\d{1,2} \w{3,9} \d{4})",
    r"(?:deadline|closing date):?\s*(\d{1,2})[/.](\d{1,2})[/.](\d{4})",
]


def clean(text):
    text = re.sub(r"<[^>]+>", " ", html.unescape(text or ""))
    return re.sub(r"\s+", " ", text).strip()


def find_deadline(text):
    for pat in DATE_PATTERNS:
        m = re.search(pat, text, re.I)
        if not m:
            continue
        try:
            if len(m.groups()) == 3:
                d, mth, y = map(int, m.groups())
                return dt.date(y, mth, d)
            for fmt in ("%d %b %Y", "%d %B %Y"):
                try:
                    return dt.datetime.strptime(m.group(1), fmt).date()
                except ValueError:
                    pass
        except ValueError:
            pass
    return None


def guess_field(text):
    t = text.lower()
    for name, pat in FIELD_WORDS:
        if re.search(pat, t):
            return name
    return "Multiple disciplines"


def summary_for(kind, title, feed):
    topic = re.sub(r"\s*\([A-Z0-9\-]+\)\s*$", "", title)  # drop reference codes like (ENG416)
    topic = re.sub(r"^(fully[- ]funded\s+)?(phd|ph\.d\.?)\s*(studentship|scholarship|position|project)?s?\s*[:\-]\s*", "", topic, flags=re.I)
    if kind == "PhD":
        s = f"A doctoral opportunity at {feed['institution']} on the topic \"{topic}\"."
    else:
        s = f"A postdoctoral research role at {feed['institution']} working on \"{topic}\"."
    return s + " Funding, eligibility and how to apply are set out in the official announcement, so read it in full before applying."


def parse_feed(xml_text, feed):
    root = ET.fromstring(xml_text.encode("utf-8") if isinstance(xml_text, str) else xml_text)  # bytes keep their declared encoding
    items = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
    out = []
    for it in items:
        get = lambda tag: (it.findtext(tag) or it.findtext("{http://www.w3.org/2005/Atom}" + tag) or "")
        title = clean(get("title"))
        link = get("link").strip()
        if not link:
            el = it.find("{http://www.w3.org/2005/Atom}link")
            link = el.get("href", "") if el is not None else ""
        link = re.sub(r"/rss/click\.aspx\?", "/Vacancy.aspx?", link, flags=re.I)  # direct link to the ad, not the index
        desc = clean(get("description") or get("summary") or get("content"))
        text = f"{title} {desc}"
        if link.startswith("http") and desc:  # private copy of the ad text for the nightly write-up (git-ignored)
            cdir = ROOT / "cache" / "ads"
            cdir.mkdir(parents=True, exist_ok=True)
            (cdir / (hashlib.sha1(link.encode()).hexdigest()[:16] + ".txt")).write_text(f"{title}\n\n{desc}", encoding="utf-8")
        if not title or not link.startswith("http") or SKIP.search(title):
            continue
        kind = feed.get("type") or ("Postdoc" if POSTDOC.search(title) else "PhD" if PHD.search(title) else None)  # title only, to avoid admin jobs that mention postdocs
        if not kind:
            continue
        posted = ""
        pub = get("pubDate") or get("published") or get("updated")
        try:
            posted = parsedate_to_datetime(pub).date().isoformat()
        except Exception:
            posted = pub[:10] if re.match(r"\d{4}-\d{2}-\d{2}", pub) else ""
        dl = find_deadline(desc)
        if dl:
            if (dl - TODAY).days < MIN_DAYS_LEFT:
                continue
            deadline = dl.isoformat()
        else:
            # no deadline in the feed: only keep fresh items, and let them expire automatically
            if not posted or (TODAY - dt.date.fromisoformat(posted)).days > ROLLING_MAX_AGE:
                continue
            deadline = "Rolling"
        p = {
            "title": title, "type": kind, "institution": feed["institution"],
            "department": "", "city": feed.get("city", ""), "country": feed["country"], "region": feed["region"],
            "field": feed.get("field") or guess_field(text),
            "funding": "See official announcement", "duration": "Not stated",
            "deadline": deadline, "posted": posted,
            "summary": summary_for(kind, title, feed),
            "requirements": [],
            "official_url": link, "source_url": feed["url"],
            "verified_on": TODAY.isoformat(), "auto": True, "needs_summary": True,
        }
        if deadline == "Rolling":
            p["expires"] = (dt.date.fromisoformat(posted) + dt.timedelta(days=ROLLING_MAX_AGE)).isoformat()
        out.append(p)
    return out


def main():
    feeds = json.loads((ROOT / "feeds.json").read_text(encoding="utf-8"))
    found = []
    if "--file" in sys.argv:
        f = feeds[0]
        found = parse_feed(Path(sys.argv[sys.argv.index("--file") + 1]).read_text(encoding="utf-8"), f)
    else:
        from concurrent.futures import ThreadPoolExecutor

        def fetch(f):
            try:
                req = urllib.request.Request(f["url"], headers={"User-Agent": "Mozilla/5.0 ResearchScholarships feed reader"})
                with urllib.request.urlopen(req, timeout=30) as r:
                    raw = r.read()  # bytes: let the XML parser use the feed's own encoding
                return f, parse_feed(raw, f), None
            except Exception as exc:
                return f, [], exc

        health_file = ROOT / "data" / "feed_health.json"  # own file, so the feed finder never clashes with it
        health = json.loads(health_file.read_text()) if health_file.exists() else {}
        active = [f for f in feeds if f.get("enabled", True) and health.get(f["url"], 0) < 7]  # 7 failures: skip
        with ThreadPoolExecutor(max_workers=24) as pool:
            for f, items, exc in pool.map(fetch, active):
                health[f["url"]] = health.get(f["url"], 0) + 1 if exc else 0
                found += items
        print(f"Read {len(active)} feeds, {len(found)} research items")
        run = ROOT / "data" / "last_run.json"
        run.write_text(json.dumps({"feeds_read": len(active), "feed_items": len(found)}, indent=1))
        health_file.write_text(json.dumps(health, indent=0), encoding="utf-8")
    if found:
        out = ROOT / "raw" / f"feeds-{TODAY.isoformat()}.json"
        out.parent.mkdir(exist_ok=True)
        out.write_text(json.dumps(found, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"Wrote {len(found)} positions to {out.name}")
    else:
        print("No new positions from feeds")


if __name__ == "__main__":
    main()
