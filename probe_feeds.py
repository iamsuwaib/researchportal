#!/usr/bin/env python3
"""Find university job feeds automatically (free, no AI).

Takes the public world universities list (~10,000 universities with their domains) plus big
academic job boards, and checks each for a working RSS/Atom job feed: common feed addresses
used by university job systems, and feed links advertised in the page itself. Every feed that
currently contains PhD or postdoc positions is added to feeds.json.

Runs in slices (PROBE_SLICE env, default 1500 universities per run) so the whole world is
covered every few days; progress is kept in data/probe_state.json.
"""
import json, os, re, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import xml.etree.ElementTree as ET
from import_feeds import PHD, POSTDOC

ROOT = Path(__file__).resolve().parent
FEEDS = ROOT / "feeds.json"
STATE = ROOT / "data" / "probe_state.json"
UNI_LIST = "https://raw.githubusercontent.com/Hipo/university-domains-list/master/world_universities_and_domains.json"
SLICE = int(os.environ.get("PROBE_SLICE", 1500))
UA = {"User-Agent": "Mozilla/5.0 (compatible; ResearchScholarships feed finder/1.0; +https://researchscholarships.org)"}

# feed addresses used by common university job platforms
PATTERNS = [
    "https://jobs.{d}/RSS/rss.aspx", "https://www.{d}/jobs/rss/rss.aspx", "https://{d}/jobs/rss/rss.aspx",
    "https://jobs.{d}/rss", "https://jobs.{d}/feed", "https://{d}/jobs/feed", "https://www.{d}/jobs/feed",
    "https://careers.{d}/rss", "https://{d}/en/jobs/rss", "https://www.{d}/vacancies/rss",
    "https://jobs.{d}/jobs/SearchJobs/feed/", "https://careers.{d}/jobs/SearchJobs/feed/",
    "https://{s}.varbi.com/what:rssfeed/",
]
# pages that may advertise a feed (<link rel="alternate" type="application/rss+xml">)
PAGES = ["https://www.{d}/jobs", "https://www.{d}/careers", "https://www.{d}/vacancies", "https://jobs.{d}/",
         "https://www.{d}/en/jobs", "https://www.{d}/work-with-us"]

# big job boards covering many institutions (pages checked for advertised feeds)
BOARDS = [
    ("EURAXESS", "Europe", "", "https://euraxess.ec.europa.eu/jobs/search"),
    ("jobs.ac.uk", "Europe", "UK", "https://www.jobs.ac.uk/phd"),
    ("jobs.ac.uk", "Europe", "UK", "https://www.jobs.ac.uk/jobs/research-related"),
    ("AcademicTransfer", "Europe", "Netherlands", "https://www.academictransfer.com/en/jobs/"),
    ("Jobbnorge", "Europe", "Norway", "https://www.jobbnorge.no/en/available-jobs"),
    ("Nature Careers", "Other", "", "https://www.nature.com/naturecareers/jobs/postdoctoral"),
    ("Nature Careers", "Other", "", "https://www.nature.com/naturecareers/jobs/phd"),
    ("HigherEdJobs", "North America", "USA", "https://www.higheredjobs.com/search/advanced_action.cfm?JobCat=69"),
    ("Academic Positions", "Europe", "", "https://academicpositions.com/jobs/position/post-doc"),
    ("Academic Positions", "Europe", "", "https://academicpositions.com/jobs/position/phd"),
] + [(f"{u} (Varbi)", "Europe", "Sweden", f"https://{u}.varbi.com/en/") for u in
     ("lu", "uu", "gu", "umu", "su", "liu", "slu", "kth", "kau", "lnu", "miun", "oru", "hig", "mdu", "chalmers", "ki")]

REGION = {"United Kingdom": "Europe", "Germany": "Europe", "France": "Europe", "Netherlands": "Europe", "Sweden": "Europe",
          "Norway": "Europe", "Denmark": "Europe", "Finland": "Europe", "Switzerland": "Europe", "Austria": "Europe",
          "Belgium": "Europe", "Ireland": "Europe", "Italy": "Europe", "Spain": "Europe", "Portugal": "Europe",
          "Poland": "Europe", "Czech Republic": "Europe", "United States": "North America", "Canada": "North America",
          "China": "China", "Australia": "Asia-Pacific", "New Zealand": "Asia-Pacific", "Japan": "Asia-Pacific",
          "Singapore": "Asia-Pacific", "Hong Kong": "Asia-Pacific", "Korea, Republic of": "Asia-Pacific",
          "UK": "Europe", "USA": "North America", "South Korea": "Asia-Pacific", "Taiwan": "Asia-Pacific",
          "India": "Other", "Brazil": "Other", "South Africa": "Other", "Luxembourg": "Europe", "Greece": "Europe",
          "Hungary": "Europe", "Estonia": "Europe", "Iceland": "Europe", "Slovenia": "Europe", "Croatia": "Europe",
          "Saudi Arabia": "Middle East", "United Arab Emirates": "Middle East", "Qatar": "Middle East", "Israel": "Middle East"}


def get(url, limit=600_000):
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.geturl(), r.read(limit)
    except Exception:
        return None, b""


def research_items(raw):
    """Number of PhD/postdoc items in a feed, or -1 if not a feed."""
    try:
        root = ET.fromstring(raw)
    except Exception:
        return -1
    items = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
    if not items:
        return -1
    titles = [(i.findtext("title") or i.findtext("{http://www.w3.org/2005/Atom}title") or "") for i in items]
    return sum(1 for t in titles if PHD.search(t) or POSTDOC.search(t))


def advertised_feeds(page_url):
    final, raw = get(page_url, 400_000)
    if not raw:
        return []
    html = raw.decode("utf-8", "replace")
    out = []
    for tag in re.findall(r"<link[^>]+>", html, re.I):
        if re.search(r"application/(rss|atom)\+xml", tag, re.I):
            m = re.search(r'href=["\']([^"\']+)', tag)
            if m:
                out.append(urllib.parse.urljoin(final, html_unescape(m.group(1))))
    return out[:5]


def html_unescape(s):
    return s.replace("&amp;", "&")


def check_feed(url):
    _, raw = get(url)
    return research_items(raw) if raw else -1


def probe_university(u):
    domain = (u.get("domains") or [""])[0].lower().removeprefix("www.")
    if not domain:
        return []
    found = []
    for pat in PATTERNS:
        url = pat.format(d=domain, s=domain.split(".")[0])
        n = check_feed(url)
        if n > 0:
            found.append(url)
            break
    if not found:
        for page in PAGES:
            for f in advertised_feeds(page.format(d=domain)):
                if "job" in f.lower() or "vacanc" in f.lower() or "career" in f.lower():
                    if check_feed(f) > 0:
                        found.append(f)
            if found:
                break
    country = u.get("country", "")
    return [{"institution": u.get("name", domain), "city": "", "country": country,
             "region": REGION.get(country, "Other"), "url": f, "enabled": True, "found_by": "probe"} for f in found]


def probe_board(b):
    name, region, country, page = b
    feeds = [f for f in advertised_feeds(page) if check_feed(f) > 0]
    return [{"institution": name, "city": "", "country": country, "region": region, "url": f,
             "enabled": True, "found_by": "probe", "aggregator": True} for f in feeds]


def main():
    feeds = json.loads(FEEDS.read_text(encoding="utf-8"))
    have = {f["url"] for f in feeds}
    state = json.loads(STATE.read_text()) if STATE.exists() else {"offset": 0, "boards_done": False}
    _, raw = get(UNI_LIST, 20_000_000)
    unis = json.loads(raw or b"[]")
    start = state["offset"] % max(1, len(unis))
    batch = unis[start:start + SLICE]
    jobs = []
    with ThreadPoolExecutor(max_workers=32) as pool:
        if not state.get("boards_done"):
            jobs += list(pool.map(probe_board, BOARDS))
            state["boards_done"] = True
        jobs += list(pool.map(probe_university, batch))
    added = 0
    for group in jobs:
        for f in group:
            if f["url"] not in have:
                feeds.append(f)
                have.add(f["url"])
                added += 1
    state["offset"] = start + SLICE if start + SLICE < len(unis) else 0
    if state["offset"] == 0:
        state["boards_done"] = False  # re-check boards on every full pass
    FEEDS.write_text(json.dumps(feeds, ensure_ascii=False, indent=1), encoding="utf-8")
    STATE.write_text(json.dumps(state))
    print(f"Probed {len(batch)} universities (from #{start} of {len(unis)}): {added} new feeds, {len(feeds)} feeds in total")


if __name__ == "__main__":
    main()
