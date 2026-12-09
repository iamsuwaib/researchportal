#!/usr/bin/env python3
"""Merge newly collected positions into data/positions.json.

    python update.py                 # merge every raw/*.json file, then move them to raw/merged/
    python update.py --check-links   # also flag listings whose official link is dead (needs internet)

A raw file is a JSON list of position objects (see data/SCHEMA.md).
Duplicates are detected by official link, then by title + institution.
"""
import json, re, sys, shutil, datetime as dt, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = ROOT / "data" / "positions.json"
RAW = ROOT / "raw"
REQUIRED = ["title", "type", "institution", "country", "region", "field", "deadline", "summary"]
TODAY = dt.date.today().isoformat()


def norm_url(u):
    u = (u or "").strip().lower()
    u = re.sub(r"^https?://(www\.)?", "", u)
    return u.rstrip("/")


def key_title(p):
    return re.sub(r"\W+", "", (p.get("title", "") + p.get("institution", "")).lower())


def valid(p):
    need = [k for k in REQUIRED if not (p.get("auto") and k in ("country", "summary", "institution"))]  # writer fills these for feed items
    missing = [k for k in need if not str(p.get(k, "")).strip()]
    if missing:
        return f"missing {', '.join(missing)}"
    if p["type"] not in ("PhD", "Postdoc"):
        return "type must be PhD or Postdoc"
    if not (p.get("official_url") or p.get("source_url", "")).startswith("http"):
        return "no link"
    d = p["deadline"]
    if d != "Rolling" and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", d):
        return "deadline must be YYYY-MM-DD or Rolling"
    return None


def main():
    db = json.loads(DB.read_text(encoding="utf-8")) if DB.exists() else []
    by_url = {norm_url(p.get("official_url")): p for p in db if p.get("official_url")}
    by_title = {key_title(p): p for p in db}
    added = updated = rejected = 0
    files = sorted(RAW.glob("*.json"))
    for f in files:
        try:
            items = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            print(f"SKIP {f.name}: not valid JSON ({exc})")
            continue
        for p in items:
            why = valid(p)
            if why:
                rejected += 1
                print(f"  rejected '{p.get('title','?')[:60]}': {why}")
                continue
            p.setdefault("added_on", TODAY)
            old = by_url.get(norm_url(p.get("official_url"))) or by_title.get(key_title(p))
            if old and old.get("enriched") and p.get("auto"):
                continue  # already explained by hand: never overwrite with a feed template
            if old:
                keep = {k: old[k] for k in ("id", "added_on") if k in old}
                old.update(p)
                old.update(keep)
                updated += 1
            else:
                if "id" not in p:  # permanent page address, never changes even if the title is improved later
                    base = re.sub(r"[^a-z0-9]+", "-", f"{p['title']} {p.get('institution','')}".lower()).strip("-")[:70].rstrip("-")
                    taken = {q.get("id") for q in db}
                    p["id"] = base if base not in taken else base + "-" + str(len(db))
                db.append(p)
                if p.get("official_url"):
                    by_url[norm_url(p["official_url"])] = p
                by_title[key_title(p)] = p
                added += 1
        dest = RAW / "merged"
        dest.mkdir(exist_ok=True)
        shutil.move(str(f), dest / f"{TODAY}-{f.name}")

    if "--check-links" in sys.argv:
        from concurrent.futures import ThreadPoolExecutor

        def check(p):
            url = p.get("official_url") or p.get("source_url")
            try:
                req = urllib.request.Request(url, method="GET", headers={"User-Agent": "Mozilla/5.0 ResearchScholarships link check"})
                with urllib.request.urlopen(req, timeout=12) as r:
                    return p, r.status < 400
            except Exception as exc:  # only a definite 404/410 retires a listing
                code = getattr(exc, "code", None)
                return p, (False if code in (404, 410) else p.get("link_ok", True))

        with ThreadPoolExecutor(max_workers=16) as pool:
            for p, ok in pool.map(check, db):
                p["link_ok"] = ok
                if ok is False:
                    print(f"  dead link: {p.get('official_url') or p.get('source_url')}")

    DB.write_text(json.dumps(db, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(files)} file(s): {added} added, {updated} updated, {rejected} rejected. Database now has {len(db)} positions.")


if __name__ == "__main__":
    main()
