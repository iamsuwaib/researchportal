#!/usr/bin/env python3
"""Nightly long-form write-ups with free AI providers (rotation in llm.py). Zero Claude tokens.

Source text per listing: the private feed cache (cache/ads, git-ignored), else the official page
fetched here, else Gemini reads the link itself. Every result is checked before publishing.
"""
import hashlib, html, json, os, re, time, urllib.request
from pathlib import Path
import llm
from probe_feeds import REGION

ROOT = Path(__file__).resolve().parent
DB = ROOT / "data" / "positions.json"
CACHE = ROOT / "cache" / "ads"
CFG = llm.CFG
PER_NIGHT = int(os.environ.get("GEMINI_LIMIT") or CFG.get("writes_per_night", 80))
TODAY_ISO = __import__("datetime").date.today().isoformat()
FIELDS = ["Life Sciences & Medicine", "Computer Science & AI", "Engineering", "Physics & Mathematics",
          "Chemistry & Materials", "Earth & Environment", "Social Sciences & Economics", "Humanities & Arts",
          "Agriculture & Food", "Multiple disciplines"]

PROMPT = """You write long, detailed, easy-to-read write-ups of academic job ads for international PhD students and postdocs.
Cover EVERY fact in the ad so a reader needs nothing else, but write entirely IN YOUR OWN WORDS in simple, friendly English
for non-native speakers. Never copy sentences or phrases from the ad: never reuse more than 8 words in a row from it
(names of the institution, project, programme and documents are fine). Rephrase everything. Keep facts exact (numbers, names, dates, documents, emails).
Translate non-English ads into English. Never invent anything; leave out what the ad does not say.
If the ad is closed, expired, or not a PhD/postdoc/research position, return {{"status":"skip"}}.

Return ONLY a JSON object, no other text:
{{"status":"ok",
 "title":"clear descriptive English title, no reference codes",
 "type":"PhD or Postdoc", "department":"", "funding":"exact salary/stipend or 'Not stated'", "duration":"or 'Not stated'",
 "deadline":"YYYY-MM-DD or Rolling", "field":"one of: {fields}",
 "institution":"employer's English name", "city":"", "country":"",
 "official_link":"the university's own announcement or application page if the ad gives one, else empty",
 "summary":"2-3 sentence plain-English overview",
 "requirements":["3-5 short key requirements"],
 "full":{{"about":"2-4 paragraphs separated by blank lines","duties":["..."],"team":"1-2 paragraphs","offer":["salary","contract","start","benefits"],
   "essential":["..."],"desirable":["..."],"how_to_apply":["each step and document, and the deadline"],"contact":"who to ask and how",
   "notes":["2-4 notes for international applicants: eligibility and language as stated in the ad; the official page is the final word; never guess visa rules"]}}}}

Position: {title} at {institution}
Official link: {url}
{source}"""


def cache_path(url):
    return CACHE / (hashlib.sha1((url or "").encode()).hexdigest()[:16] + ".txt")


def fetch_text(url):
    """Plain text of a web page (GitHub's servers can reach most university sites)."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; ResearchScholarships/1.0)"})
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read(1_500_000).decode(r.headers.get_content_charset() or "utf-8", "replace")
    except Exception:
        return ""
    raw = re.sub(r"(?is)<(script|style|nav|header|footer|noscript)[^>]*>.*?</\1>", " ", raw)
    text = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    return re.sub(r"\s+", " ", text).strip()


def copied(out, ad_text, title=""):
    """True if the write-up reuses the ad's wording: 3 or more 12-word runs taken from the ad.
    Official names (project, programme, title) may repeat, so single matches are allowed."""
    if not ad_text:
        return False
    words = lambda t: re.findall(r"[a-z0-9]+", t.lower())
    n = 12
    ad = words(ad_text)
    skip = set(words(title))
    grams = {" ".join(ad[i:i + n]) for i in range(max(0, len(ad) - n + 1))}
    w = words(json.dumps(out, ensure_ascii=False))
    hits = {" ".join(w[i:i + n]) for i in range(max(0, len(w) - n + 1)) if " ".join(w[i:i + n]) in grams}
    hits = {h for h in hits if not set(h.split()) <= skip}
    return len(hits) >= 3


def good(o):
    f = o.get("full") or {}
    return (o.get("status") == "ok" and o.get("summary") and len(f.get("about", "")) > 300
            and f.get("how_to_apply") and (f.get("essential") or o.get("requirements")))


def write_one(p):
    url = p.get("official_url", "")
    cp = cache_path(url)
    ad = cp.read_text(encoding="utf-8") if cp.exists() else fetch_text(url)
    fmt = dict(fields=" | ".join(FIELDS), title=p["title"], institution=p.get("institution", ""), url=url)
    if len(ad) >= 600:
        text, who = llm.write(PROMPT.format(source="Ad text:\n" + ad[:7000], **fmt), attempt=p.get("write_tries", 0))
    else:  # page needs a real browser: let Gemini read the link itself
        try:
            text, who = llm.gemini(PROMPT.format(source="Read the ad at the official link above.", **fmt),
                                   tools=[{"url_context": {}}])
        except llm.Busy as b:
            if str(b) in ("quota", "no key"):
                llm.exhausted.add("gemini")
            text, who = None, None
    if not text:
        return None, "no provider available", ad
    try:
        return llm.parse_json(text), who, ad
    except Exception:
        return None, f"{who}: unreadable answer", ad


def main():
    db = json.loads(DB.read_text(encoding="utf-8"))
    todo = [p for p in db if not p.get("hidden") and not p.get("full") and p.get("write_tries", 0) < 3]
    # fair sharing: alternate between new (hidden) positions and existing short listings, soonest deadline first
    by_dl = lambda p: p.get("deadline") or ""
    new = sorted([p for p in todo if p.get("needs_summary")], key=by_dl)
    old = sorted([p for p in todo if not p.get("needs_summary")], key=by_dl)
    todo = [x for pair in __import__("itertools").zip_longest(old, new) for x in pair if x]
    done = failed = 0
    for p in todo[:PER_NIGHT]:
        try:
            o, who, ad = write_one(p)
        except Exception as exc:  # never let one listing stop the whole run
            print(f"  {p.get('id')}: {exc.__class__.__name__}")
            o, who, ad = None, f"error {exc.__class__.__name__}", ""
        if o is None:
            print(f"  {p.get('id')}: {who}")
            if who == "no provider available":
                if len(llm.exhausted) >= len(llm.WRITE_ORDER):
                    break  # every free quota used up: continue next run
                continue  # not this listing's fault: try it again next run
            p["write_tries"] = p.get("write_tries", 0) + 1
            failed += 1
            continue
        if o.get("status") == "skip":
            # a published listing with a future deadline needs two "skip" answers before it disappears:
            # one answer is often a misread or a page that failed to load
            if not p.get("needs_summary") and (p.get("deadline") or "9999") >= TODAY_ISO:
                p["skip_votes"] = p.get("skip_votes", 0) + 1
                if p["skip_votes"] < 2:
                    print(f"  {p.get('id')}: writer said skip once, kept on the site ({who})")
                    continue
            p["hidden"] = True
            p.pop("needs_summary", None)
            continue
        if not good(o) or copied(o, ad, p.get("title", "")):
            why = "copied wording" if good(o) else "incomplete sections"
            print(f"  {p.get('id')}: rejected by quality check, {why} ({who})")
            p["write_tries"] = p.get("write_tries", 0) + 1
            failed += 1
            continue
        for k in ("title", "type", "department", "funding", "duration", "summary", "requirements", "full"):
            if o.get(k):
                p[k] = o[k]
        if str(o.get("official_link", "")).startswith("http") and o["official_link"] != p.get("official_url"):
            p["source_url"] = p.get("official_url")
            p["official_url"] = o["official_link"]  # send applicants to the university's own page
        if p.get("auto"):  # board/feed listings: take institution and place from the ad itself
            for k in ("institution", "city", "country"):
                if o.get(k):
                    p[k] = o[k]
            p["region"] = REGION.get(p.get("country", ""), p.get("region", "Other"))
        if o.get("field") in FIELDS:
            p["field"] = o["field"]
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}|Rolling", str(o.get("deadline", ""))):
            p["deadline"] = o["deadline"]
        p["enriched"] = True
        p["written_by"] = who
        p.pop("needs_summary", None)
        done += 1
        time.sleep(3)
    DB.write_text(json.dumps(db, ensure_ascii=False, indent=1), encoding="utf-8")
    import datetime as _dt
    run = ROOT / "data" / "last_run.json"
    info = json.loads(run.read_text()) if run.exists() else {}
    info.update({"finished": _dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"), "written": done, "failed": failed,
                 "by_provider": llm.stats, "out_of_quota": sorted(llm.exhausted)})
    run.write_text(json.dumps(info, indent=1))
    print(f"Write-ups: {done} written, {failed} failed, by provider {llm.stats}, "
          f"{max(0, len(todo) - PER_NIGHT)} left for later runs")


if __name__ == "__main__":
    main()
