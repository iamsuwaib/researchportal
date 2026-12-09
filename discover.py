#!/usr/bin/env python3
"""Daily discovery of new PhD/postdoc positions with Gemini + Google Search (free tier).

Rotates through regions, fields and China postdoc sources. Every candidate is verified here
(the official page must load, match the title and not be past its deadline) before it is
queued; the nightly writer then produces the full write-up. Zero Claude tokens.
"""
import datetime as dt, json, re
from pathlib import Path
import llm
from gemini_write import fetch_text, cache_path

ROOT = Path(__file__).resolve().parent
DB = ROOT / "data" / "positions.json"
TODAY = dt.date.today()
PER_RUN = int(llm.CFG.get("discover_searches_per_run", 6))

SLOTS = [
    ("Europe", "funded PhD positions in life sciences, medicine or biology in Germany, Netherlands, Switzerland, Austria"),
    ("Europe", "postdoctoral researcher positions in computer science, AI or data science in Europe"),
    ("Europe", "PhD positions in Sweden, Denmark, Norway or Finland in any field"),
    ("Europe", "postdoc positions in physics, chemistry or materials science in Europe"),
    ("Europe", "funded PhD studentships in the UK and Ireland in engineering or environmental science"),
    ("Europe", "PhD and postdoc positions in France, Spain, Italy, Portugal, Belgium or Poland"),
    ("Europe", "Marie Sklodowska-Curie doctoral network PhD positions currently open"),
    ("Europe", "PhD or postdoc positions in social sciences, economics or humanities in Europe"),
    ("North America", "postdoctoral fellow positions at US universities in biomedical or life sciences"),
    ("North America", "postdoc positions in Canada at universities in any field"),
    ("North America", "postdoctoral research positions in the USA in engineering, physics or computer science"),
    ("Asia-Pacific", "postdoc or funded PhD positions in Singapore, Hong Kong, Japan or South Korea"),
    ("Asia-Pacific", "PhD scholarships or postdoc positions in Australia or New Zealand"),
    ("Middle East", "postdoc or PhD positions at KAUST, Qatar, UAE or Saudi universities"),
    ("China", "postdoctoral recruitment announcements at Chinese universities (博士后招聘 2026, site:edu.cn) open to international applicants"),
    ("China", "postdoc positions at Chinese Academy of Sciences institutes or Shenzhen, Shanghai, Beijing universities, recent announcements"),
    ("China", "recent postdoctoral announcements listed on boshihou.gaoxiaojob.com/gonggao, give the university's own announcement page where possible"),
    ("Other", "PhD or postdoc positions in Africa, India or Latin America with funding"),
]

PROMPT = """Use Google Search to find up to 10 academic positions advertised in the last 14 days: {query}.
Only real, currently open positions with an application deadline on or after {min_date}, or open until filled.
Only PhD or postdoctoral positions. Prefer the institution's own announcement page as the link.
Return ONLY a JSON array, no other text:
[{{"title":"position title","type":"PhD or Postdoc","institution":"English name","city":"","country":"",
   "deadline":"YYYY-MM-DD or Rolling","official_url":"direct link to this specific position's page"}}]"""

STOP = {"phd", "postdoc", "postdoctoral", "position", "positions", "research", "researcher", "fellow", "in", "of",
        "and", "the", "for", "on", "at", "a", "doctoral", "student", "candidate", "university"}


def norm(u):
    return re.sub(r"^https?://(www\.)?", "", (u or "").strip().lower()).rstrip("/")


def verified(c, text):
    """Page loads, mentions the position, and is not obviously closed."""
    if len(text) < 400:
        return False
    low = text.lower()
    words = [w for w in re.findall(r"[a-z]{4,}", c.get("title", "").lower()) if w not in STOP]
    if words and sum(w in low for w in words) < max(1, len(words) // 2):
        return False
    if re.search(r"(this (position|vacancy|job) (is|has been) (closed|filled)|no longer (accepting|available)|application period has ended)", low):
        return False
    return True


def main():
    db = json.loads(DB.read_text(encoding="utf-8"))
    known_urls = {norm(p.get("official_url")) for p in db}
    known_titles = {re.sub(r"\W+", "", (p["title"] + p.get("institution", "")).lower()) for p in db}
    start = TODAY.toordinal() * PER_RUN % len(SLOTS)  # rotate so every slot comes up every few days
    slots = [SLOTS[(start + i) % len(SLOTS)] for i in range(PER_RUN)]
    found, checked = [], 0
    for region, query in slots:
        try:
            text, who = llm.gemini(PROMPT.format(query=query, min_date=(TODAY + dt.timedelta(days=5)).isoformat()),
                                   tools=[{"google_search": {}}])
            cands = llm.parse_json(text)
        except Exception as exc:
            print(f"  search '{query[:50]}': {exc}")
            if "gemini" in llm.exhausted:
                break  # free daily quota used up; the remaining searches run next time
            continue
        for c in cands if isinstance(cands, list) else []:
            url = c.get("official_url", "")
            key = re.sub(r"\W+", "", (c.get("title", "") + c.get("institution", "")).lower())
            if not url.startswith("http") or norm(url) in known_urls or key in known_titles:
                continue
            dl = c.get("deadline", "")
            if dl != "Rolling" and (not re.fullmatch(r"\d{4}-\d{2}-\d{2}", dl) or dl < (TODAY + dt.timedelta(days=3)).isoformat()):
                continue
            checked += 1
            text = fetch_text(url)
            if not verified(c, text):
                continue
            cp = cache_path(url)
            cp.parent.mkdir(parents=True, exist_ok=True)
            cp.write_text(text[:20000], encoding="utf-8")  # private copy for the writer (git-ignored)
            found.append({
                "title": c["title"], "type": "Postdoc" if "post" in c.get("type", "").lower() else "PhD",
                "institution": c.get("institution", ""), "department": "", "city": c.get("city", ""),
                "country": c.get("country", ""), "region": region if region != "Other" else "Other",
                "field": "Multiple disciplines", "funding": "Not stated", "duration": "Not stated",
                "deadline": dl, "posted": "", "summary": "Full write-up in progress.", "requirements": [],
                "official_url": url, "source_url": url, "verified_on": TODAY.isoformat(),
                "auto": True, "discovered": True, "needs_summary": True,
            })
            known_urls.add(norm(url))
            known_titles.add(key)
    if found:
        out = ROOT / "raw" / f"discovered-{TODAY.isoformat()}.json"
        out.parent.mkdir(exist_ok=True)
        out.write_text(json.dumps(found, ensure_ascii=False, indent=1), encoding="utf-8")
    run = ROOT / "data" / "last_run.json"
    info = json.loads(run.read_text()) if run.exists() else {}
    info.update({"discovered": len(found)})
    run.write_text(json.dumps(info, indent=1))
    print(f"Discovery: {len(slots)} searches, {checked} candidate links checked, {len(found)} verified new positions")


if __name__ == "__main__":
    main()
