#!/usr/bin/env python3
"""Apply plain-English write-ups to feed listings.

Reads raw/enrich-*.json (written by the explaining agent), matches each entry to a
listing by official_url, fills in the listing and makes it visible on the site.

Each entry: {"official_url", "status": "ok"|"closed"|"unavailable",
             "title", "department", "funding", "duration", "deadline",
             "summary", "requirements": [..], "field", "type"}
"""
import json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = ROOT / "data" / "positions.json"
FIELDS = {"title", "department", "funding", "duration", "deadline", "summary", "requirements", "field", "type", "city"}


def main():
    db = json.loads(DB.read_text(encoding="utf-8"))
    by_url = {p.get("official_url"): p for p in db}
    done = gone = missing = 0
    for f in sorted((ROOT / "raw").glob("enrich-*.json")):
        for e in json.loads(f.read_text(encoding="utf-8")):
            p = by_url.get(e.get("official_url"))
            if not p:
                missing += 1
                continue
            if e.get("status") == "unavailable":
                continue  # stays hidden (needs_summary) until a later run can explain it
            if e.get("status") == "closed":
                p["hidden"] = True
                p.pop("needs_summary", None)
                gone += 1
                continue
            for k in FIELDS:
                v = e.get(k)
                if v not in (None, "", []):
                    p[k] = v
            p["enriched"] = True
            p.pop("needs_summary", None)
            done += 1
        dest = ROOT / "raw" / "merged"
        dest.mkdir(exist_ok=True)
        shutil.move(str(f), dest / f.name)
    by_id = {p.get("id"): p for p in db}
    for f in sorted((ROOT / "raw").glob("full-*.json")):  # long-form write-ups, matched by page id
        for e in json.loads(f.read_text(encoding="utf-8")):
            p = by_id.get(e.get("id"))
            if p and e.get("status") == "ok" and e.get("full"):
                p["full"] = e["full"]
                done += 1
        dest = ROOT / "raw" / "merged"
        dest.mkdir(exist_ok=True)
        shutil.move(str(f), dest / f.name)
    DB.write_text(json.dumps(db, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Explained {done}, hidden {gone} closed/unavailable, {missing} not matched.")


if __name__ == "__main__":
    main()
