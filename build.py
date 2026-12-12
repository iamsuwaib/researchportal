#!/usr/bin/env python3
"""ResearchPortal static site generator.

Reads config.json and data/positions.json, writes the full website into ./site
No third-party packages needed (Python 3.8+).

    python build.py            # build into ./site
    python build.py --today 2026-12-20   # pretend a different date (testing)
"""
import json, re, html, shutil, sys, datetime as dt
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "site"
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
SITE = CFG["site_name"]
SERVICES = CFG.get("services_enabled", True)  # paid application help; off until relaunch
BASE = CFG["base_url"].rstrip("/")
CUR = CFG.get("currency_symbol", "€")

TODAY = dt.date.today()
if "--today" in sys.argv:
    TODAY = dt.date.fromisoformat(sys.argv[sys.argv.index("--today") + 1])

FIELDS = {
    "Life Sciences & Medicine": "#0E7C7B",
    "Computer Science & AI": "#3D5AFE",
    "Engineering": "#B5651D",
    "Physics & Mathematics": "#6A4C93",
    "Chemistry & Materials": "#C2185B",
    "Earth & Environment": "#2E7D32",
    "Social Sciences & Economics": "#00838F",
    "Humanities & Arts": "#8D6E63",
    "Agriculture & Food": "#7CB342",
    "Multiple disciplines": "#546E7A",
}
REGIONS = ["Europe", "North America", "China", "Asia-Pacific", "Middle East", "Other"]
SOON_DAYS = 14

e = lambda s: html.escape(str(s or ""), quote=True)


def slugify(s):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s[:70].rstrip("-")


def parse_deadline(p):
    d = (p.get("deadline") or "").strip()
    try:
        return dt.date.fromisoformat(d[:10])
    except ValueError:
        return None


def fmt_date(d):
    return f"{d.day} {d.strftime('%b %Y')}" if d else ""


def load_positions():
    raw = json.loads((ROOT / "data" / "positions.json").read_text(encoding="utf-8"))
    seen, out = set(), []
    for p in raw:
        if p.get("hidden") or p.get("needs_summary"):  # feed items wait until explained properly
            continue
        p.setdefault("id", slugify(f"{p.get('title','')} {p.get('institution','')}"))
        if p["id"] in seen:
            p["id"] += "-" + str(len(seen))
        seen.add(p["id"])
        if p.get("field") not in FIELDS:
            p["field"] = "Multiple disciplines"
        if p.get("region") not in REGIONS:
            p["region"] = "Other"
        dl = parse_deadline(p)
        p["_dl"] = dl
        p["_rolling"] = dl is None
        if dl is None:
            p["_status"] = "open"
            p["_days"] = None
        else:
            days = (dl - TODAY).days
            p["_days"] = days
            p["_status"] = "closed" if days < 0 else ("soon" if days <= SOON_DAYS else "open")
        if p.get("expires") and p["expires"] < TODAY.isoformat():  # feed listing with no deadline, now stale
            p["_status"] = "closed"
        if p.get("link_ok") is False:  # official page has disappeared: treat as closed
            p["_status"] = "closed"
        p["_apply"] = p.get("official_url") or p.get("source_url")
        out.append(p)
    # the same position can arrive from several sources (two Chinese boards, English and Swedish pages):
    # keep one, preferring the university's own page and a fixed deadline
    agg = ("boshihoujob.com", "gaoxiaojob.com", "euraxess", "nature.com", "jobs.ac.uk", "academicpositions")
    best = {}
    for p in out:
        k = re.sub(r"\W+", "", (p["title"] + p.get("institution", "")).lower())
        rank = (any(a in (p.get("official_url") or "") for a in agg), p["_dl"] is None, str(p.get("id")))
        if k not in best or rank < best[k][0]:
            best[k] = (rank, p)
    keep = {id(v[1]) for v in best.values()}
    out = [p for p in out if id(p) in keep]
    return out


# ---------------------------------------------------------------- layout

def head(title, desc, path, extra=""):
    canon = f"{BASE}/" if path in ("", "index.html") else f"{BASE}/{path}"
    ads = ""
    if CFG.get("adsense_client"):
        ads = f'<meta name="rs-ads" content="{e(CFG["adsense_client"])}">'  # loaded by app.js only after consent
    ga = ""
    if CFG.get("google_analytics_id"):
        gid = e(CFG["google_analytics_id"])
        ga = (f'<script async src="https://www.googletagmanager.com/gtag/js?id={gid}"></script>'
              f"<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag('js',new Date());gtag('config','{gid}');</script>")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(canon)}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{e(canon)}">
<link rel="alternate" type="application/rss+xml" title="{e(SITE)} new positions" href="{{R}}feed.xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:ital,wght@0,400;0,700;1,400&family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700;12..96,800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{{R}}assets/style.css">
<link rel="icon" href="{{R}}assets/favicon.svg" type="image/svg+xml">
{ads}{ga}{extra}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top">
  <div class="wrap top-in">
    <a class="logo" href="{{R}}index.html" aria-label="{e(SITE)} home"><span class="logo-mark" aria-hidden="true"></span>{e(SITE)}</a>
    <nav class="nav" aria-label="Main">
      <a href="{{R}}phd.html">PhD</a>
      <a href="{{R}}postdoc.html">Postdoc</a>
      <a href="{{R}}china.html">China postdocs</a>
      <a href="{{R}}italy.html">Italy PhD</a>
      <a href="{{R}}guides/index.html">Guides</a>
{{SVC_NAV}}    </nav>
  </div>
</header>
"""


def foot():
    yr = TODAY.year
    news = CFG.get("newsletter_form_action")
    form_action = e(news) if news else f"mailto:{e(CFG['contact_email'])}?subject=Subscribe%20to%20weekly%20positions"
    method = "post" if news else "get"
    return f"""
<section class="news" aria-labelledby="news-h">
  <div class="wrap news-in">
    <div>
      <h2 id="news-h">New positions every Monday</h2>
      <p>One email a week with the best new openings and the ones closing soon. Unsubscribe any time.</p>
    </div>
    <form class="news-form" action="{form_action}" method="{method}">
      <label class="sr" for="news-email">Email address</label>
      <input id="news-email" type="email" name="email" placeholder="you@university.edu" required>
      <button type="submit">Subscribe</button>
    </form>
  </div>
</section>
<footer class="foot">
  <div class="wrap foot-in">
    <div>
      <a class="logo logo-sm" href="{{R}}index.html"><span class="logo-mark" aria-hidden="true"></span>{e(SITE)}</a>
      <p class="muted">{e(CFG['tagline'])}.</p>
    </div>
    <nav aria-label="Footer">
      <a href="{{R}}phd.html">PhD positions</a>
      <a href="{{R}}postdoc.html">Postdoc positions</a>
      <a href="{{R}}china.html">China postdocs</a>
      <a href="{{R}}italy.html">Italy PhD</a>
{{SVC_FOOT}}      <a href="{{R}}about.html">About</a>
      <a href="{{R}}guides/index.html">Guides</a>
      <a href="{{R}}faq.html">FAQ</a>
      <a href="{{R}}author.html">Founder</a>
      <a href="{{R}}contact.html">Contact</a>
      <a href="{{R}}advertise.html">Advertise with us</a>
      <a href="{{R}}privacy.html">Privacy policy</a>
      <a href="{{R}}terms.html">Terms and refunds</a>
      <a href="{{R}}feed.xml">RSS feed</a>
      <a href="{{R}}cookies.html">Cookie policy</a>
      <a href="#" id="cookie-settings">Cookie settings</a>
    </nav>
    <p class="muted small">Every listing is a summary written by us. Details can change, so always check the official announcement before applying. &copy; {yr} {e(SITE)}</p>
  </div>
</footer>
<div class="cookie" id="cookie" hidden role="dialog" aria-labelledby="cookie-h">
  <div>
    <p id="cookie-h"><strong>Your cookie choices</strong></p>
    <p>We use essential storage to make the site work. With your permission, our advertising partner Google may also use cookies to show and measure ads. <a href="{{R}}cookies.html">Cookie policy</a></p>
  </div>
  <div class="cookie-btns">
    <button type="button" data-consent="reject">Reject all</button>
    <button type="button" data-consent="essential">Essential only</button>
    <button type="button" data-consent="all" class="accept">Accept all</button>
  </div>
</div>
<script src="{{R}}assets/app.js" defer></script>
</body>
</html>"""


def page(path, title, desc, body, extra_head=""):
    suffix = f" | {SITE}"
    if len(title) > 65 and title.endswith(suffix):  # Google shows the site name anyway; keep the useful part visible
        title = title[: -len(suffix)]
    depth = path.count("/")
    R = "../" * depth
    doc = (head(title, desc, path, extra_head) + f'<main id="main">{body}</main>' + foot())
    doc = doc.replace("{SVC_NAV}", '      <a href="{R}services.html" class="nav-cta">Get application help</a>\n' if SERVICES else "")
    doc = doc.replace("{SVC_FOOT}", '      <a href="{R}services.html">Application help</a>\n' if SERVICES else "")
    doc = doc.replace("{R}", R)
    f = OUT / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(doc, encoding="utf-8")


# ---------------------------------------------------------------- pieces

def clock(p, big=False):
    cls = "clock big" if big else "clock"
    dl = p["_dl"]
    if p["_rolling"]:
        return (f'<div class="{cls} rolling" data-deadline=""><div class="days"><strong>Open</strong> until filled</div>'
                f'<div class="bar"><i></i></div><div class="date">No fixed deadline</div></div>')
    d = p["_days"]
    width = max(0, min(100, round(d / 60 * 100))) if d is not None else 0
    state = "closed" if d < 0 else ("soon" if d <= 7 else ("near" if d <= SOON_DAYS else ""))
    if d < 0:
        label = "<strong>Closed</strong>"
    elif d == 0:
        label = "<strong>Today</strong> last day"
    else:
        label = f"<strong>{d}</strong> {'day' if d == 1 else 'days'} left"
    return (f'<div class="{cls} {state}" data-deadline="{dl.isoformat()}"><div class="days">{label}</div>'
            f'<div class="bar"><i style="width:{width}%"></i></div><div class="date">Closes {fmt_date(dl)}</div></div>')


def tags(p):
    t = p.get("type", "")
    c = FIELDS[p["field"]]
    star = '<span class="feat">Featured</span>' if p.get("featured") else ''
    return (f'<div class="tags">{star}<span class="kind kind-{e(t.lower())}">{e(t)}</span>'
            f'<span class="field" style="--fc:{c}">{e(p["field"])}</span></div>')


def where(p):
    bits = [p.get("institution"), p.get("city"), p.get("country")]
    return ", ".join(e(b) for b in bits if b and b != "Not stated")


def row(p, R=""):
    text = " ".join(str(p.get(k, "")) for k in ("title", "institution", "department", "city", "country", "field", "summary")).lower()
    feat = ' featured' if p.get("featured") else ''
    return f"""<article class="job{feat}" data-featured="{1 if p.get('featured') else 0}" data-type="{e(p['type'])}" data-region="{e(p['region'])}" data-field="{e(p['field'])}" data-deadline="{p['_dl'].isoformat() if p['_dl'] else ''}" data-posted="{e(p.get('posted',''))}" data-text="{e(text)}">
  <div class="job-main">
    {tags(p)}
    <h3><a href="{R}positions/{p['id']}.html">{e(p['title'])}</a></h3>
    <p class="job-where">{where(p)}</p>
    <p class="job-sum">{e(p.get('summary',''))}</p>
  </div>
  {clock(p)}
</article>"""


def filters(items, preset):
    types = sorted({p["type"] for p in items})
    regions = [r for r in REGIONS if any(p["region"] == r for p in items)]
    fields = [f for f in FIELDS if any(p["field"] == f for p in items)]

    def group(name, label, opts, lock=None):
        if lock:
            return ""
        o = "".join(f'<label class="chk"><input type="checkbox" name="{name}" value="{e(v)}"><span>{e(v)}</span>'
                    f'<em>{sum(1 for p in items if p[name] == v)}</em></label>' for v in opts)
        return f'<fieldset><legend>{label}</legend>{o}</fieldset>'

    return f"""<aside class="filters" aria-label="Filter positions">
  <form id="filter-form">
    <label class="sr" for="q">Search</label>
    <input id="q" name="q" type="search" placeholder="Search a topic, university or country">
    <label class="toggle"><input type="checkbox" name="soon" value="1"><span>Closing in the next {SOON_DAYS} days</span></label>
    {group('type', 'Position', types, preset.get('type'))}
    {group('region', 'Region', regions, preset.get('region'))}
    {group('field', 'Field', fields)}
    <label class="sort">Sort by
      <select name="sort"><option value="deadline">Deadline, soonest first</option><option value="new">Newest added</option></select>
    </label>
    <button type="reset" class="reset">Clear filters</button>
  </form>
</aside>"""


def ad_slot():
    if not CFG.get("adsense_client"):
        return ""
    return (f'<div class="ad"><ins class="adsbygoogle" style="display:block" data-ad-client="{e(CFG["adsense_client"])}" '
            'data-ad-format="auto" data-full-width-responsive="true"></ins><script>(adsbygoogle=window.adsbygoogle||[]).push({});</script></div>')


def service_banner(R, pid=""):
    if not SERVICES:
        return ""
    q = f"?position={pid}" if pid else ""
    return f"""<aside class="help">
  <div>
    <h2>Applying? Let a researcher check your documents first.</h2>
    <p>We review CVs, cover letters and research proposals for PhD and postdoc applications, including the Chinese postdoc format. Most reviews come back within 48 hours.</p>
  </div>
  <a class="btn btn-sun" href="{R}services.html{q}">See services and prices</a>
</aside>"""


def listing(items, preset):
    items = sorted(items, key=lambda p: (not p.get("featured"), p["_dl"] or dt.date.max))
    rows = "\n".join(row(p) for p in items)
    lock = " ".join(f'data-lock-{k}="{e(v)}"' for k, v in preset.items())
    return f"""<div class="board" {lock}>
  {filters(items, preset)}
  <section class="results" aria-live="polite">
    <p class="count"><strong id="count">{len(items)}</strong> open positions</p>
    <div id="jobs">{rows}</div>
    <button type="button" id="more" class="more" hidden>Show more</button>
    <div class="empty" hidden><h3>No positions match these filters</h3><p>Try removing a filter or searching a broader word, like "biology" instead of "CRISPR screening".</p></div>
  </section>
</div>"""


# ---------------------------------------------------------------- pages

def build_lists(pos):
    live = [p for p in pos if p["_status"] != "closed"]
    soon = sorted([p for p in live if p["_dl"]], key=lambda p: p["_dl"])[:5]
    n_inst = len({p.get("institution") for p in live})
    n_ctry = len({p.get("country") for p in live})
    soon_html = "".join(
        f'<li><a href="positions/{p["id"]}.html"><span class="s-title">{e(p["title"])}</span>'
        f'<span class="s-inst">{e(p.get("institution",""))}</span></a>{clock(p)}</li>' for p in soon)
    hero = f"""<section class="hero">
  <div class="wrap hero-in">
    <div class="hero-copy">
      <h1>Find your PhD or postdoc before the deadline finds you.</h1>
      <p class="lead">Fully funded PhD positions, postdoc jobs and research scholarships. We read university announcements from Europe, North America, Asia and China every day and rewrite them in plain English: what the project is, who can apply, how much it pays and when it closes. Then we send you straight to the official page to apply.</p>
      <form class="hero-search" action="index.html#board" onsubmit="return window.rpHeroSearch && rpHeroSearch(this)">
        <label class="sr" for="hq">Search positions</label>
        <input id="hq" name="q" type="search" placeholder="Try &quot;cancer&quot;, &quot;machine learning&quot; or &quot;Germany&quot;">
        <button type="submit">Search</button>
      </form>
      <p class="hero-facts"><strong>{len(live)}</strong> open positions at <strong>{n_inst}</strong> institutions in <strong>{n_ctry}</strong> countries. Last updated {fmt_date(TODAY)}.</p>
    </div>
    <div class="soon-board">
      <h2>Closing soonest</h2>
      <ol class="soon">{soon_html}</ol>
    </div>
  </div>
</section>"""
    steps = """<section class="steps wrap" aria-labelledby="steps-h">
  <h2 id="steps-h">How to use this site</h2>
  <ol>
    <li><h3>Find</h3><p>Filter by field, country and deadline. Every listing shows exactly how many days are left.</p></li>
    <li><h3>Prepare</h3><p>Read our summary of the project and requirements, then get your CV and cover letter ready. We can help with that.</p></li>
    <li><h3>Apply at the source</h3><p>Every listing links to the official university announcement. You always apply directly to the institution, never through us.</p></li>
  </ol>
</section>"""
    body = hero + f'<div class="wrap" id="board">{listing(live, {})}</div>' + ad_slot() + steps + f'<div class="wrap">{service_banner("")}</div>'
    page("index.html", f"{SITE}: fully funded PhD and postdoc positions {TODAY.year + (1 if TODAY.month >= 9 else 0)}",
         f"{len(live)} open, fully funded PhD positions, postdoc jobs and research scholarships in Europe, North America, Asia and China, explained in plain English with deadlines and official links.", body)

    YR = TODAY.year + (1 if TODAY.month >= 9 else 0)  # application season targets next year's intake

    def sub(path, kind_title, intro, preset, filt, desc, seo_title=None):
        items = [p for p in live if filt(p)]
        b = f"""<section class="subhero"><div class="wrap"><h1>{kind_title}</h1><p class="lead">{intro}</p></div></section>
<div class="wrap" id="board">{listing(items, preset)}</div>{ad_slot()}<div class="wrap">{service_banner('')}</div>"""
        page(path, (seo_title.format(YR=YR) if seo_title else kind_title) + f" | {SITE}", desc, b)

    sub("phd.html", "Fully funded PhD positions",
        "Funded doctoral positions and PhD scholarships, sorted by deadline. Most come with a salary or stipend and cover tuition.",
        {"type": "PhD"}, lambda p: p["type"] == "PhD",
        "Fully funded PhD positions and PhD scholarships for international students in Europe, North America, Asia and China, with stipend, deadline and official link.",
        "Fully funded PhD positions {YR} for international students")
    sub("postdoc.html", "Postdoc positions and fellowships",
        "Postdoctoral research positions at universities and institutes, with salary, contract length and deadline at a glance.",
        {"type": "Postdoc"}, lambda p: p["type"] == "Postdoc", "Postdoc jobs and research fellowships worldwide, with salary, contract length, deadline and the official application link, explained in plain English.",
        "Postdoc positions and fellowships {YR}: postdoctoral jobs worldwide")
    sub("china.html", "Postdoc positions in China",
        "Chinese universities are hiring postdocs in every field, often with high salaries and housing support. We translate the announcements into English so you can understand them without reading Chinese. Most ask for a PhD obtained within the last few years and an age limit of about 35, so check each listing.",
        {"region": "China"}, lambda p: p["region"] == "China", "Postdoctoral jobs at Chinese universities and institutes, translated into English with salary, benefits, age limit, deadline and how to apply as a foreign researcher.",
        "Postdoc positions in China {YR} for international researchers")

    sub("italy.html", "Fully funded PhD positions in Italy",
        "Open PhD calls from Italian universities, taken from the Ministry of University and Research portal (bandi.mur.gov.it) and explained in English. Most Italian PhDs last three years and come with a monthly scholarship. Calls are often written in Italian, so we summarise what matters and link the official call. New to the Italian system? Read our <a href=\"guides/phd-in-italy-complete-guide.html\">complete guide to getting a funded PhD in Italy</a>.",
        {"type": "PhD"}, lambda p: p["type"] == "PhD" and p.get("country") == "Italy", "Fully funded PhD positions in Italy with scholarship, for international students: open calls from Italian universities explained in English, with deadlines and official links.",
        "Fully funded PhD positions in Italy {YR} (with scholarship)")

    return live


CUR_CODES = {"£": "GBP", "€": "EUR", "$": "USD", "¥": "CNY", "RMB": "CNY", "CNY": "CNY", "EUR": "EUR", "GBP": "GBP", "USD": "USD",
       "CHF": "CHF", "SEK": "SEK", "NOK": "NOK", "DKK": "DKK", "PLN": "PLN", "zł": "PLN", "CAD": "CAD", "AUD": "AUD"}


def salary(text):
    """baseSalary from a stated pay line, only when it has a currency, a number and a period."""
    t = str(text or "")
    cur = next((v for k, v in CUR_CODES.items() if k in t), None)
    unit = ("YEAR" if re.search(r"annum|year|annual|yearly|p\.a\.", t, re.I) else
            "MONTH" if re.search(r"month", t, re.I) else "HOUR" if re.search(r"hour", t, re.I) else None)
    nums = []
    for n, k in re.findall(r"(\d[\d,. ]*\d|\d)\s*(k|K)?\b", t):
        try:
            v = float(re.sub(r"[ ,]", "", n)) * (1000 if k else 1)
        except ValueError:
            continue
        if (unit == "YEAR" and 5000 <= v <= 500000) or (unit == "MONTH" and 300 <= v <= 50000) or (unit == "HOUR" and 5 <= v <= 500):
            nums.append(v)
    if not (cur and unit and nums):
        return None
    val = {"@type": "QuantitativeValue", "unitText": unit}
    if len(nums) >= 2 and nums[1] > nums[0]:
        val.update(minValue=nums[0], maxValue=nums[1])
    else:
        val["value"] = nums[0]
    return {"@type": "MonetaryAmount", "currency": cur, "value": val}


def jsonld(p):
    data = {
        "@context": "https://schema.org/", "@type": "JobPosting",
        "title": p["title"],
        "description": "<p>" + html.escape(p.get("summary", "")) + "</p><ul>" + "".join(f"<li>{html.escape(r)}</li>" for r in p.get("requirements", [])) + "</ul>",
        "datePosted": p.get("posted") or p.get("verified_on") or TODAY.isoformat(),
        "employmentType": "FULL_TIME",
        "hiringOrganization": {"@type": "Organization", "name": p.get("institution", ""), "sameAs": "https://" + urlparse(p["_apply"] or "").netloc},
        "jobLocation": {"@type": "Place", "address": {"@type": "PostalAddress", **{k: v for k, v in
                        (("addressLocality", p.get("city", "")), ("addressCountry", p.get("country", ""))) if v}}},
        "directApply": False,
    }
    end = p["_dl"].isoformat() if p["_dl"] else (str(p.get("expires", ""))[:10] if re.match(r"\d{4}-\d{2}-\d{2}", str(p.get("expires", ""))) else "")
    if end:
        data["validThrough"] = end + "T23:59"
    pay = salary(p.get("funding")) or salary((p.get("full") or {}).get("what_you_get") if isinstance(p.get("full"), dict) else "")
    if pay:
        data["baseSalary"] = pay
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def full_sections(p):
    """Long-form write-up (all in our own words), rendered when present."""
    f = p.get("full")
    if not f:
        return ""
    as_list = lambda v: [v] if isinstance(v, str) else [x if isinstance(x, str) else json.dumps(x, ensure_ascii=False) for x in (v or [])]
    as_text = lambda v: "\n\n".join(as_list(v)) if isinstance(v, list) else (v if isinstance(v, str) else "")
    lst = lambda items: "<ul class=\"reqs\">" + "".join(f"<li>{e(i)}</li>" for i in as_list(items) if str(i).strip()) + "</ul>" if items else ""
    par = lambda t: "".join(f'<p class="prose">{e(x)}</p>' for x in as_text(t).split("\n\n") if x.strip()) if t else ""
    parts = [
        ("About the project", par(f.get("about"))),
        ("What you will do", lst(f.get("duties"))),
        ("The team and where you will work", par(f.get("team"))),
        ("What you get", lst(f.get("offer"))),
        ("Essential requirements", lst(f.get("essential"))),
        ("Desirable, but not required", lst(f.get("desirable"))),
        ("How to apply", lst(f.get("how_to_apply"))),
        ("Questions about the position", par(f.get("contact"))),
        ("Our notes for international applicants", lst(f.get("notes"))),
    ]
    return "".join(f"<h2>{h}</h2>{body}" for h, body in parts if body)


def build_details(pos, live):
    for p in pos:
        R = "../"
        facts = [("Institution", p.get("institution")), ("Department", p.get("department")),
                 ("Location", ", ".join(x for x in [p.get("city"), p.get("country")] if x and x != "Not stated")),
                 ("Funding", p.get("funding")), ("Duration", p.get("duration")),
                 ("Deadline", fmt_date(p["_dl"]) if p["_dl"] else "Open until filled"),
                 ("Posted", p.get("posted") and fmt_date(dt.date.fromisoformat(p["posted"][:10]))),
                 ("Last checked by us", p.get("verified_on") and fmt_date(dt.date.fromisoformat(p["verified_on"][:10])))]
        facts_html = "".join(f"<div><dt>{k}</dt><dd>{e(v)}</dd></div>" for k, v in facts if v and v != "Not stated")
        reqs = "".join(f"<li>{e(r)}</li>" for r in p.get("requirements", []))
        similar = [q for q in live if q["field"] == p["field"] and q["id"] != p["id"]][:4]
        sim_html = "".join(row(q, R) for q in similar)
        src_host = urlparse(p.get("source_url") or "").netloc.replace("www.", "")
        off_host = urlparse(p["_apply"] or "").netloc.replace("www.", "")
        closed_note = ('<p class="closed-note">This position has closed. The listing stays up for reference.</p>' if p["_status"] == "closed" else "")
        found = f'<p class="muted small">Found via {e(src_host)}. Official page: {e(off_host)}.</p>' if src_host and src_host != off_host else ""
        body = f"""<div class="wrap detail">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="{R}index.html">All positions</a> / <a href="{R}{'china' if p['region']=='China' else p['type'].lower()}.html">{'China postdocs' if p['region']=='China' else p['type'] + ' positions'}</a></nav>
  <div class="detail-head">
    <div>
      {tags(p)}
      <h1>{e(p['title'])}</h1>
      <p class="job-where">{where(p)}</p>
      {closed_note}
    </div>
    <div class="detail-side">
      {clock(p, True)}
      <a class="btn btn-teal" href="{e(p['_apply'])}" target="_blank" rel="noopener nofollow">Apply on the official website</a>
      {found}
    </div>
  </div>
  <div class="detail-body">
    <section>
      <h2>{'In short' if p.get('full') else 'What this position is about'}</h2>
      <p class="prose">{e(p.get('summary',''))}</p>
      {full_sections(p) or (('<h2>Who should apply</h2><ul class="reqs">' + reqs + '</ul>') if reqs else '')}
      <p class="check">Our summary is written in our own words to help you decide quickly. Read the full official announcement for every requirement and the exact documents to send.</p>
    </section>
    <dl class="facts">{facts_html}</dl>
  </div>
  {ad_slot()}
  {service_banner(R, p['id'])}
  {('<section class="similar"><h2>Similar open positions</h2>' + sim_html + '</section>') if sim_html else ''}
</div>"""
        desc = f"{p['type']} at {p.get('institution','')}: {p.get('summary','')}"[:155]
        page(f"positions/{p['id']}.html", f"{p['title']} | {p.get('institution','')} | {SITE}", desc, body, jsonld(p))


def build_services(pos):
    svc = CFG["services"]
    contact = CFG["contact_email"]
    wa = CFG.get("whatsapp_number")
    cards = ""
    for s in svc:
        inc = "".join(f"<li>{e(i)}</li>" for i in s["includes"])
        pay = (f'<a class="btn btn-teal" href="{e(s["pay_link"])}" target="_blank" rel="noopener">Pay {CUR}{s["price"]} and start</a>'
               if s.get("pay_link") else f'<a class="btn btn-teal" href="#order" data-service="{e(s["id"])}">Order this</a>')
        cards += f"""<article class="svc" id="{e(s['id'])}">
  <h2>{e(s['name'])}</h2>
  <p class="price"><strong>{CUR}{s['price']}</strong> <span>delivered in {e(s['turnaround'])}</span></p>
  <p>{e(s['blurb'])}</p>
  <ul>{inc}</ul>
  {pay}
</article>"""
    opts = "".join(f'<option value="{e(s["name"])}">{e(s["name"])} ({CUR}{s["price"]})</option>' for s in svc)
    action = CFG.get("order_form_action")
    form_attr = f'action="{e(action)}" method="post"' if action else f'action="mailto:{e(contact)}" method="post" enctype="text/plain"'
    wa_html = f' or message us on <a href="https://wa.me/{e(re.sub(r"[^0-9]", "", wa))}">WhatsApp</a>' if wa else ""
    body = f"""<section class="subhero"><div class="wrap"><h1>Application help from a working researcher</h1>
<p class="lead">Your documents are reviewed personally by <a href="author.html">Dr. Sohaib Khan</a>, a postdoctoral researcher with a PhD (with honours) and 12 peer-reviewed publications, who has applied for positions in China, Italy and Poland. You get specific comments for the position you are targeting, not a generic template.</p></div></section>
<div class="wrap">
  <div class="svc-grid">{cards}</div>
  <section class="order" id="order">
    <div>
      <h2>Order a service</h2>
      <p>Fill in this form and we reply within 24 hours with a payment link and the next steps. Send your CV as a shared link (Google Drive, Dropbox or OneDrive){wa_html}.</p>
      <p class="muted small">Questions first? Email <a href="mailto:{e(contact)}">{e(contact)}</a>.</p>
    </div>
    <form class="order-form" {form_attr}>
      <label>Your name<input name="name" required autocomplete="name"></label>
      <label>Email<input name="email" type="email" required autocomplete="email"></label>
      <label>Service<select name="service" id="svc-select">{opts}</select></label>
      <label>Position you are applying for (link or name)<input name="position" id="pos-input"></label>
      <label>Link to your CV or documents<input name="documents" type="url" placeholder="https://"></label>
      <label>Anything we should know<textarea name="message" rows="4"></textarea></label>
      <button class="btn btn-sun" type="submit">Send order request</button>
    </form>
  </section>
</div>"""
    if SERVICES:
      page("services.html", f"CV review, cover letters and application help | {SITE}",
         "CV review, cover letters, research proposal feedback and Chinese postdoc application packages, done by a researcher.", body)

    about = f"""<section class="subhero"><div class="wrap"><h1>About {e(SITE)}</h1></div></section>
<div class="wrap prose-page">
<h2>What we do</h2>
<p>Academic job ads are scattered across thousands of university websites, written in many languages and full of jargon. We collect open PhD and postdoc positions, check each announcement, and write a short summary in plain English: the topic, the requirements, the funding and the deadline.</p>
<h2>Who runs this site</h2>
<p>{e(SITE)} was founded and is run by <a href="author.html">Dr. Sohaib Khan</a>, a postdoctoral researcher at the University of Gdańsk with a PhD (with honours) from the University of Rome Tor Vergata and 12 peer-reviewed publications. He has studied and worked in Pakistan, China, Italy and Poland, and knows first-hand how confusing international applications can be.</p>
<h2>How listings are written</h2>
<p>Listings are written with the help of AI tools, which turn each official announcement into a structured, plain-English write-up. Every write-up is checked automatically for completeness and against copying the original wording. Facts such as the institution, salary and deadline come from the announcement, every listing links to the official page, and that page is always the final word. Positions leave the main list automatically when the deadline passes.</p>
<h2>Positions in China</h2>
<p>We follow Chinese university and institute announcements, including those listed on Chinese postdoc recruitment portals, and translate the key information into English. Where we can, we link to the university's own announcement rather than a third-party site.</p>
<h2>Disclaimer</h2>
<p>We are not the employer and we do not take part in any hiring decision. Details can change after we publish them, so check the official announcement before applying. If you see a mistake, or you are an institution and want a listing changed or removed, email <a href="mailto:{e(contact)}">{e(contact)}</a> and we will act within two working days.</p>
</div>"""
    page("about.html", f"About and disclaimer | {SITE}", "How ResearchScholarships finds open PhD and postdoc positions, checks official links and explains each one in plain English, plus our editorial standards.", about)
    import legal
    page("cookies.html", f"Cookie policy | {SITE}", "Which cookies and similar technologies ResearchScholarships uses, why, for how long, and how to change your cookie choice at any time.",
         legal.cookies(SITE, CFG.get("contact_email", "")))
    page("privacy.html", f"Privacy policy | {SITE}", "How ResearchScholarships handles personal data, cookies and advertising.",
         legal.privacy(SITE, BASE, contact))
    page("terms.html", f"Terms of use and refund policy | {SITE}", "Terms of use for ResearchScholarships, how our paid application services work, delivery times and our refund policy.",
         legal.terms(SITE, BASE, contact, CUR))
    page("contact.html", f"Contact | {SITE}", "Contact ResearchScholarships about listings, services, corrections or partnerships.",
         legal.contact(SITE, contact, CFG.get("order_form_action", ""), re.sub(r"[^0-9]", "", CFG.get("whatsapp_number", ""))))
    a_body, a_ld = legal.author(SITE, contact)
    page("author.html", f"Dr. Sohaib Khan, founder | {SITE}", "Dr. Sohaib Khan, postdoctoral researcher and founder of ResearchScholarships: research background and why he built the site.", a_body, a_ld)
    page("advertise.html", f"Advertise with us | {SITE}", "Feature your PhD or postdoc vacancy, sponsor our newsletter or place a banner in front of researchers worldwide.",
         legal.advertise(SITE, contact, CUR, sum(1 for p in pos if p["_status"] != "closed")))
    page("404.html", f"Page not found | {SITE}", "Page not found.",
         '<section class="subhero"><div class="wrap"><h1>This page does not exist</h1><p class="lead">The position may have been removed. <a href="index.html">See all open positions</a>.</p></div></section>')


def load_guides():
    f = ROOT / "guides" / "guides.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else []


def build_guides():
    gs = load_guides()
    if not gs:
        return
    cards = "".join(f'<article class="guide-card"><h2><a href="{e(g["slug"])}.html">{e(g["title"])}</a></h2><p>{e(g["desc"])}</p></article>' for g in gs)
    page("guides/index.html", f"PhD, postdoc and scholarship application guides | {SITE}",
         "Practical, step-by-step guides on scholarships, finding supervisors, emails and CVs, written from real application experience.",
         f'<section class="subhero"><div class="wrap"><h1>Application guides</h1><p class="lead">Step-by-step advice on PhD and postdoc applications, scholarships, supervisors, emails and CVs, written from real application experience in China and Europe.</p></div></section><div class="wrap prose-page guides">{cards}</div>')
    for g in gs:
        body = (ROOT / "guides" / f'{g["slug"]}.html').read_text(encoding="utf-8")
        if not SERVICES:  # hide "we offer a CV review" notes while services are paused
            body = re.sub(r'<p class="note">[^<]*(?:<(?!/p>)[^<]*)*services\.html.*?</p>', "", body, flags=re.S)
        others = "".join(f'<li><a href="{e(o["slug"])}.html">{e(o["title"])}</a></li>' for o in gs if o["slug"] != g["slug"] and o.get("topic") == g.get("topic"))
        ld = {"@context": "https://schema.org", "@type": "Article", "headline": g["title"], "description": g["desc"],
              "dateModified": g["updated"], "datePublished": g.get("published", g["updated"]),
              "author": {"@type": "Person", "name": "Dr. Sohaib Khan", "url": f"{BASE}/author.html"},
              "publisher": {"@type": "Organization", "name": SITE, "url": BASE},
              "mainEntityOfPage": f'{BASE}/guides/{g["slug"]}.html'}
        page(f'guides/{g["slug"]}.html', f'{g["title"]} | {SITE}', g["desc"],
             f'<section class="subhero"><div class="wrap"><nav class="crumbs" aria-label="Breadcrumb"><a href="index.html">Guides</a></nav><h1>{e(g["title"])}</h1>'
             f'<p class="lead">By <a href="../author.html">Dr. Sohaib Khan</a>. Updated {fmt_date(dt.date.fromisoformat(g["updated"]))}.</p></div></section>'
             f'<div class="wrap prose-page guide">{body}'
             + (f'<h2>Related guides</h2><ul>{others}</ul>' if others else "") +
             '<p><a href="../index.html">Browse open PhD and postdoc positions</a></p></div>',
             '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>")


def build_faq():
    import md2guide
    f = ROOT / "pages" / "faq.md"
    if not f.exists():
        return
    lines = f.read_text(encoding="utf-8").splitlines()
    intro = next((l for l in lines[1:] if l.strip()), "")
    body = md2guide.convert([l for l in lines if l != intro])
    # links to our own pages stay on the site
    body = re.sub(r'<a href="' + re.escape(BASE) + r'/([^"]*)" rel="noopener" target="_blank">[^<]*</a>',
                  lambda m: f'<a href="{m.group(1) or "index"}.html">{BASE.split("//")[1]}/{m.group(1)}</a>', body)
    qa, q, ans = [], None, []
    for l in lines:
        if l.startswith("### "):
            if q: qa.append((q, " ".join(ans)))
            q, ans = l[4:].strip(), []
        elif l.startswith("#") or l.strip() == "---":
            if q: qa.append((q, " ".join(ans)))
            q, ans = None, []
        elif q and l.strip():
            ans.append(re.sub(r"^- ", "", l.strip()))
    if q: qa.append((q, " ".join(ans)))
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in qa]}
    page("faq.html", f"Frequently asked questions | {SITE}",
         "Answers about funded PhD positions, postdocs, scholarships, supervisors, application documents, interviews, visas and our services.",
         f'<section class="subhero"><div class="wrap"><h1>Frequently asked questions</h1><p class="lead">{e(intro)}</p></div></section><div class="wrap prose-page guide">{body}</div>',
         '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>")


def build_status(pos):
    import collections
    run = json.loads((ROOT / "data" / "last_run.json").read_text()) if (ROOT / "data" / "last_run.json").exists() else {}
    vis = [p for p in pos if p["_status"] != "closed"]
    full = sum(1 for p in vis if p.get("full"))
    regions = collections.Counter(p["region"] for p in vis)
    feeds = json.loads((ROOT / "feeds.json").read_text(encoding="utf-8"))
    db = json.loads((ROOT / "data" / "positions.json").read_text(encoding="utf-8"))
    waiting = sum(1 for p in db if p.get("needs_summary") and not p.get("hidden"))
    rows = [("Open positions on the site", len(vis)), ("With full write-up", full), ("Short version, waiting for rewrite", len(vis) - full),
            ("New positions waiting for their write-up (hidden)", waiting), ("Job feeds being read", len(feeds)),
            ("Last run finished", run.get("finished", "?")), ("Feeds read / research items in feeds", f"{run.get('feeds_read','?')} / {run.get('feed_items','?')}"),
            ("Found by web search (last run)", run.get("discovered", "?")), ("Write-ups last run", f"{run.get('written','?')} written, {run.get('failed','?')} failed"),
            ("Written by", ", ".join(f"{k} {v}" for k, v in (run.get("by_provider") or {}).items()) or "-"),
            ("Out of free quota", ", ".join(run.get("out_of_quota") or []) or "none")]
    rows += [(f"Region: {r}", n) for r, n in regions.most_common()]
    table = "".join(f"<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>" for k, v in rows)
    page("status.html", f"System status | {SITE}", "Internal status.",
         f'<section class="subhero"><div class="wrap"><h1>System status</h1><p class="lead">Updated by every automatic run (built {fmt_date(TODAY)}).</p></div></section><div class="wrap prose-page"><dl class="facts">{table}</dl></div>',
         '<meta name="robots" content="noindex">')


def build_feeds(pos, live):
    urls = ["", "phd.html", "postdoc.html", "china.html", "italy.html", "about.html", "contact.html", "author.html", "advertise.html", "privacy.html", "cookies.html", "terms.html", "guides/index.html", "faq.html"]
    urls += [f'guides/{g["slug"]}.html' for g in load_guides()]
    urls += [f"positions/{p['id']}.html" for p in pos]
    sm = "".join(f"<url><loc>{BASE}/{u}</loc><lastmod>{TODAY.isoformat()}</lastmod></url>" for u in urls)
    (OUT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>', encoding="utf-8")
    if CFG.get("adsense_client"):  # required by AdSense
        pub = CFG["adsense_client"].replace("ca-", "")
        (OUT / "ads.txt").write_text(f"google.com, {pub}, DIRECT, f08c47fec0942fa0\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    newest = sorted(live, key=lambda p: p.get("verified_on") or "", reverse=True)[:50]
    items = "".join(
        f"<item><title>{e(p['type'] + ': ' + p['title'] + ' (' + p.get('institution','') + ')')}</title><link>{BASE}/positions/{p['id']}.html</link>"
        f"<guid>{BASE}/positions/{p['id']}.html</guid><description>{e(p.get('summary',''))}</description></item>" for p in newest)
    (OUT / "feed.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{e(SITE)}</title><link>{BASE}/</link><description>{e(CFG["tagline"])}</description>{items}</channel></rss>', encoding="utf-8")


def clean_urls():
    """Cloudflare serves /x for x.html and 307-redirects /x.html to /x (default html_handling).
    Point every internal link, canonical, sitemap and feed URL at the served form, so nothing redirects."""
    base = re.escape(BASE)
    attr = re.compile(r'((?:href|action|content)=")([^"#?:]*?|' + base + r'/[^"#?]*?)(index\.html|\.html)([#?][^"]*)?"')
    def fix(m):
        pre, path, ext, tail = m.group(1), m.group(2), m.group(3), m.group(4) or ""
        if ext == "index.html":
            path = path or "./"
        return f'{pre}{path}{tail}"'
    for f in OUT.rglob("*.html"):
        t = f.read_text(encoding="utf-8")
        t = attr.sub(fix, t)
        t = re.sub(r'("(?:url|@id|mainEntityOfPage|item)": ")(' + base + r'/[^"]*?)(?:index)?\.html"', r'\1\2"', t)
        f.write_text(t, encoding="utf-8")
    for name in ("sitemap.xml", "feed.xml"):
        f = OUT / name
        if f.exists():
            t = re.sub(r'(' + base + r'/[^<"\s]*?)(?:index)?\.html', r'\1', f.read_text(encoding="utf-8"))
            f.write_text(t, encoding="utf-8")


def write_redirects(pos):
    """Cloudflare's default html handling answers /x.html with a temporary 307. Give every page a permanent
    301 to its clean address instead, so Google merges the old .html URLs into the clean ones.
    Static rules only (limit 2,000): main pages and guides first, then the oldest positions, which are
    the ones that were linked with .html before 10 Dec 2026."""
    rules = []
    for f in sorted(OUT.rglob("*.html")):
        rel = f.relative_to(OUT).as_posix()
        if rel.startswith("positions/") or rel == "404.html":
            continue
        clean = "/" + (rel[:-10] if rel.endswith("index.html") else rel[:-5])
        rules.append(f"/{rel} {clean} 301")
        if not rel.endswith("index.html"):
            rules.append(f"{clean}/ {clean} 301")
        elif rel != "index.html":
            rules.append(f"{clean[:-1]} {clean} 301")  # /guides -> /guides/
    for p in sorted(pos, key=lambda p: (str(p.get("posted", "")), str(p["id"]))):
        rules.append(f"/positions/{p['id']}.html /positions/{p['id']} 301")
    (OUT / "_redirects").write_text("\n".join(rules[:1990]) + "\n", encoding="utf-8")
    return min(len(rules), 1990)


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "assets", OUT / "assets")
    pos = [p for p in load_positions() if p["_status"] != "closed"]  # closed positions are removed from the site
    live = build_lists(pos)
    build_details(pos, live)
    build_services(pos)
    build_feeds(pos, live)
    build_status(pos)
    build_guides()
    build_faq()
    clean_urls()
    write_redirects(pos)
    print(f"Built {len(pos)} positions ({len(live)} open, {len(pos)-len(live)} closed) into {OUT}")


if __name__ == "__main__":
    main()
