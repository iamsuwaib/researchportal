#!/usr/bin/env python3
"""Nightly long-form write-ups with Google Gemini (free tier). Zero Claude tokens.

For listings that are hidden (needs_summary) or have no long-form write-up yet, send the
ad text (cached privately by import_feeds.py, never committed) or the official link to
Gemini, check the result, and publish it.

Needs the GitHub secret GEMINI_API_KEY. Without it, this step does nothing.
"""
import hashlib, json, os, re, sys, time, urllib.request, urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = ROOT / "data" / "positions.json"
CACHE = ROOT / "cache" / "ads"          # git-ignored: ad text never becomes public
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
MODELS = [m for m in [os.environ.get("GEMINI_MODEL")] + CFG.get("gemini_models", [CFG.get("gemini_model", "gemini-flash-latest")]) if m]
MODEL = MODELS[0]
PER_NIGHT = int(os.environ.get("GEMINI_LIMIT") or CFG.get("gemini_per_night", 25))
FIELDS = ["Life Sciences & Medicine", "Computer Science & AI", "Engineering", "Physics & Mathematics",
          "Chemistry & Materials", "Earth & Environment", "Social Sciences & Economics", "Humanities & Arts",
          "Agriculture & Food", "Multiple disciplines"]

PROMPT = """You write long, detailed, easy-to-read write-ups of academic job ads for international PhD students and postdocs.
Cover EVERY fact in the ad so a reader needs nothing else, but write entirely IN YOUR OWN WORDS in simple, friendly English
for non-native speakers. Never copy sentences or phrases from the ad. Keep facts exact (numbers, names, dates, documents, emails).
Never invent anything; leave out what the ad does not say. If the ad is closed or not a PhD/postdoc/research position, return {{"status":"skip"}}.

Return ONLY a JSON object:
{{"status":"ok",
 "title":"clear descriptive title, no reference codes, e.g. 'Postdoc in sustainable polymer chemistry'",
 "type":"PhD or Postdoc", "department":"", "funding":"exact salary/stipend or 'Not stated'", "duration":"or 'Not stated'",
 "deadline":"YYYY-MM-DD or Rolling", "field":"one of: {fields}",
 "summary":"2-3 sentence plain-English overview",
 "requirements":["3-5 short key requirements"],
 "full":{{"about":"2-4 paragraphs separated by blank lines","duties":["..."],"team":"1-2 paragraphs","offer":["salary","contract","start","benefits"],
   "essential":["..."],"desirable":["..."],"how_to_apply":["each step and document, and the deadline"],"contact":"who to ask and how",
   "notes":["2-4 notes for international applicants: eligibility and language as stated in the ad; the official page is the final word; never guess visa rules"]}}}}

Position: {title} at {institution}
Official link: {url}
{source}"""


def list_models():
    """Print the models this key can use (shown in the job log when something fails)."""
    try:
        req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200",
                                     headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]})
        with urllib.request.urlopen(req, timeout=30) as r:
            ms = json.loads(r.read()).get("models", [])
        names = [m["name"].split("/")[-1] for m in ms if "generateContent" in m.get("supportedGenerationMethods", [])]
        print("  models available to this key:", ", ".join(names))
    except Exception as exc:
        print("  could not list models:", exc)


def call_gemini(prompt, use_url):
    global MODEL
    last = None
    for model in MODELS:
        try:
            out = _call(model, prompt, use_url)
            MODEL = model
            return out
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")[:300].replace("\n", " ")
            print(f"  {model}: HTTP {exc.code} {body}")
            last = exc
            if exc.code in (400, 403, 404, 429):
                continue  # try the next model in the list
            raise
    raise last


def _call(model, prompt, use_url):
    body = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.4}}
    if not use_url:
        body["generationConfig"]["responseMimeType"] = "application/json"
    if use_url:
        body["tools"] = [{"url_context": {}}]  # let Gemini read the official page itself
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        data=json.dumps(body).encode(), method="POST",
        headers={"Content-Type": "application/json", "x-goog-api-key": os.environ["GEMINI_API_KEY"]})
    with urllib.request.urlopen(req, timeout=240) as r:
        data = json.loads(r.read())
    text = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
    text = re.sub(r"^```(json)?|```$", "", text.strip(), flags=re.M).strip()
    return json.loads(text[text.find("{"): text.rfind("}") + 1])


def copied(out, ad_text):
    """True if any 10-word run from the ad appears in the write-up (we never republish the ad's wording)."""
    if not ad_text:
        return False
    words = lambda t: re.findall(r"[a-z0-9]+", t.lower())
    ad = words(ad_text)
    grams = {" ".join(ad[i:i + 10]) for i in range(max(0, len(ad) - 9))}
    w = words(json.dumps(out, ensure_ascii=False))
    return any(" ".join(w[i:i + 10]) in grams for i in range(max(0, len(w) - 9)))


def good(o):
    f = o.get("full") or {}
    return (o.get("status") == "ok" and o.get("summary") and len(f.get("about", "")) > 300
            and f.get("how_to_apply") and (f.get("essential") or o.get("requirements")))


def main():
    if not os.environ.get("GEMINI_API_KEY"):
        print("GEMINI_API_KEY not set: skipping write-ups")
        return
    db = json.loads(DB.read_text(encoding="utf-8"))
    todo = [p for p in db if not p.get("hidden") and not p.get("full") and not p.get("gemini_failed")]
    todo.sort(key=lambda p: (not p.get("needs_summary"), p.get("deadline") or ""))  # hidden ones first
    done = failed = 0
    for p in todo[:PER_NIGHT]:
        cache = CACHE / (hashlib.sha1(p.get("official_url", "").encode()).hexdigest()[:16] + ".txt")
        ad_text = cache.read_text(encoding="utf-8") if cache.exists() else ""
        source = f"Ad text:\n{ad_text[:12000]}" if ad_text else "Read the ad at the official link above."
        prompt = PROMPT.format(fields=" | ".join(FIELDS), title=p["title"], institution=p.get("institution", ""),
                               url=p.get("official_url", ""), source=source)
        o, last = None, None
        for attempt in range(3):  # Google's free model is sometimes busy (503): wait and retry
            try:
                o = call_gemini(prompt, use_url=not ad_text)
                break
            except Exception as exc:
                last = exc
                if getattr(exc, "code", None) in (500, 502, 503, 504):
                    time.sleep(30 * (attempt + 1))
                    continue
                break
        if o is None:
            exc = last
            print(f"  error for {p.get('id')}: {exc.__class__.__name__} {getattr(exc, 'code', '')}")
            failed += 1
            if "429" in str(exc):
                break  # free daily limit reached: continue tomorrow
            time.sleep(5)
            continue
        if o.get("status") == "skip":
            p["hidden"] = True
            p.pop("needs_summary", None)
            continue
        if not good(o) or copied(o, ad_text):
            p["gemini_failed"] = True  # stays as it is; can be retried by removing this flag
            failed += 1
            continue
        for k in ("title", "type", "department", "funding", "duration", "summary", "requirements", "full"):
            if o.get(k):
                p[k] = o[k]
        if o.get("field") in FIELDS:
            p["field"] = o["field"]
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}|Rolling", str(o.get("deadline", ""))):
            p["deadline"] = o["deadline"]
        p["enriched"] = True
        p.pop("needs_summary", None)
        done += 1
        time.sleep(8)  # about 7 requests a minute: well inside free-tier per-minute limits
    if failed and not done:
        list_models()
    DB.write_text(json.dumps(db, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Gemini ({MODEL}): {done} written, {failed} failed, {max(0, len(todo) - PER_NIGHT)} left for later nights")


if __name__ == "__main__":
    main()
