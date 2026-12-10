#!/usr/bin/env python3
"""Italian PhD calls from the Ministry portal (bandi.mur.gov.it, run by MUR with Cineca). No AI here.

Finds the open calls, saves each call's text privately (cache/, git-ignored) and queues it for
the nightly writer, which writes the English long-form version. Listed under Italy PhD (italy.html).
"""
import datetime as dt, html, json, re, urllib.parse, urllib.request
from pathlib import Path
from gemini_write import cache_path

ROOT = Path(__file__).resolve().parent
DB = ROOT / "data" / "positions.json"
TODAY = dt.date.today()
BASE = "https://bandi.mur.gov.it/doctorate.php/public/cercaFellowship"
MAX_NEW = 40
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36",
      "Accept-Language": "it,en;q=0.8"}
LINK = re.compile(r'<a[^>]+href=["\']([^"\']*fellowship/id_fellow/(\d+))["\'][^>]*>(.*?)</a>', re.I | re.S)
DATE = re.compile(r"(scade|scaduto)[^0-9]{0,40}(\d{2})/(\d{2})/(\d{4})", re.I)


def get(url, data=None):
    try:
        req = urllib.request.Request(url, data=data, headers=UA)
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.read(15_000_000).decode(r.headers.get_content_charset() or "utf-8", "replace")
    except Exception as exc:
        print(f"  could not open {url}: {exc.__class__.__name__}")
        return ""


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def open_filter_urls(page):
    """Read the search form and build the 'Aperti' (open calls) query, whatever the field is called."""
    urls = []
    for form in re.findall(r"(?is)<form.*?</form>", page):
        action = re.search(r'action=["\']([^"\']*)', form)
        action = urllib.parse.urljoin(BASE, html.unescape(action.group(1))) if action and action.group(1) else BASE
        method = (re.search(r'method=["\'](\w+)', form) or [None, "get"])[1].lower()
        fields = {}
        for name, val in re.findall(r'<input[^>]+type=["\']hidden["\'][^>]*name=["\']([^"\']+)["\'][^>]*value=["\']([^"\']*)', form, re.I):
            fields[name] = html.unescape(val)
        found = False
        for name, body in re.findall(r'(?is)<select[^>]*name=["\']([^"\']+)["\'][^>]*>(.*?)</select>', form):
            for val, label in re.findall(r'(?is)<option[^>]*value=["\']([^"\']*)["\'][^>]*>(.*?)</option>', body):
                if clean(label).lower().startswith("apert"):
                    fields[name] = html.unescape(val)
                    found = True
        if found:
            q = urllib.parse.urlencode(fields)
            urls.append((action, q, method))
    return urls


def calls_in(page):
    """(id, url, title, deadline or None, closed?, nearby text) for each call on a results page."""
    hits = list(LINK.finditer(page))
    out = []
    for i, m in enumerate(hits):
        chunk = clean(page[m.end(): hits[i + 1].start() if i + 1 < len(hits) else m.end() + 3000])
        d = DATE.search(chunk)
        dl = None
        if d:
            try:
                dl = dt.date(int(d.group(4)), int(d.group(3)), int(d.group(2)))
            except ValueError:
                pass
        closed = bool(d and d.group(1).lower().startswith("scadut")) or (dl is not None and dl < TODAY)
        out.append((m.group(2), urllib.parse.urljoin(BASE, html.unescape(m.group(1))), clean(m.group(3)), dl, closed, chunk[:600]))
    return out


def institution(text):
    m = re.search(r'((?:Univ\.|Universit[àa]|Politecnico|Scuola|Istituto|IMT|SISSA|GSSI)[^|]{3,80}?)(?:\s{2}|Settore|S\.S\.D|G\.S\.D|Area|scad|$)', text, re.I)
    return m.group(1).strip(" -,") if m else ""


def main():
    db = json.loads(DB.read_text(encoding="utf-8"))
    known = {p.get("official_url") for p in db} | {p.get("source_url") for p in db}
    first = get(BASE)
    if not first:
        print("MUR importer: portal not reachable this run")
        return
    found = {}
    for action, q, method in open_filter_urls(first):
        page = get(f"{action}?{q}") if method == "get" else get(action, q.encode())
        for c in calls_in(page):
            found[c[0]] = c
        if found:
            break
    if not any(not c[4] for c in found.values()):
        # fallback: open each university's list (links on the search page) and keep calls not yet expired
        codes = sorted(set(re.findall(r"bb_type_code=([A-Za-z0-9_]+)", first)))
        print(f"  open-calls filter not found, scanning {len(codes)} universities")
        for code in codes:
            for c in calls_in(get(f"{BASE}?bb_type_code={code}")):
                found[c[0]] = c
    open_calls = [c for c in found.values() if not c[4]]
    print(f"  MUR portal: {len(found)} calls read, {len(open_calls)} open")
    new = []
    for cid, url, title, dl, _, near in sorted(open_calls, key=lambda c: c[3] or dt.date.max):
        if url in known or len(new) >= MAX_NEW:
            continue
        detail = get(url)
        body = clean(re.sub(r"(?is)<(script|style|nav|header|footer|noscript)[^>]*>.*?</\1>", " ", detail))
        if len(body) < 200:
            continue
        cp = cache_path(url)
        cp.parent.mkdir(parents=True, exist_ok=True)
        cp.write_text(f"{title}\n\n{near}\n\n{body[:20000]}", encoding="utf-8")  # private, git-ignored
        new.append({
            "title": title.title()[:150] if title.isupper() else title[:150], "type": "PhD",
            "institution": institution(near) or institution(body), "department": "", "city": "",
            "country": "Italy", "region": "Europe", "field": "Multiple disciplines",
            "funding": "Not stated", "duration": "3 years", "deadline": dl.isoformat() if dl else "Rolling",
            "posted": TODAY.isoformat(), "summary": "", "requirements": [], "official_url": url, "source_url": url,
            "verified_on": TODAY.isoformat(), "auto": True, "needs_summary": True, "italy_mur": True,
        })
        known.add(url)
    if new:
        out = ROOT / "raw" / f"italy-{TODAY.isoformat()}.json"
        out.parent.mkdir(exist_ok=True)
        out.write_text(json.dumps(new, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"MUR importer: {len(new)} new Italian PhD calls queued")


if __name__ == "__main__":
    main()
