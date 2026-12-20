#!/usr/bin/env python3
"""Validate data/manifest.json + every file it lists. Exit 1 on error."""
import json, sys, hashlib, collections

ROOT = sys.argv[1] if len(sys.argv) > 1 else "data"
CATS = {"restaurant", "cafe", "nightlife", "park", "culture", "cinema", "mall", "fun", "fitness", "outdoor"}
errs = []
man = json.load(open(f"{ROOT}/manifest.json", encoding="utf-8"))
place_ids, district_ids = {}, {}
for f in man["files"]:
    path = f["path"]
    raw = open(path.replace("data/", f"{ROOT}/", 1), "rb").read()
    if hashlib.sha256(raw).hexdigest() != f["sha256"]:
        errs.append(f"{path}: sha256 mismatch")
    if len(raw) != f["bytes"]:
        errs.append(f"{path}: size mismatch")
    doc = json.loads(raw)
    if "places" in doc:
        city = doc["city"]
        for d in doc["districts"]:
            district_ids[d["id"]] = city
        for p in doc["places"]:
            if p["id"] in place_ids:
                errs.append(f"duplicate place id {p['id']}")
            place_ids[p["id"]] = p
            if p["category"] not in CATS:
                errs.append(f"{p['id']}: bad category {p['category']}")
            if p["district"] not in district_ids:
                errs.append(f"{p['id']}: unknown district {p['district']}")
            if p["city"] != city:
                errs.append(f"{p['id']}: city mismatch")
            if not (-90 < p["lat"] < 90 and -180 < p["lng"] < 180):
                errs.append(f"{p['id']}: bad coords")
            if "confidence" not in p.get("geo_source", {}):
                errs.append(f"{p['id']}: missing confidence")
    if "outings" in doc:
        ids = [o["id"] for o in doc["outings"]]
        for dup in [k for k, v in collections.Counter(ids).items() if v > 1]:
            errs.append(f"duplicate outing id {dup}")
        for o in doc["outings"]:
            if not 2 <= len(o["steps"]) <= 5:
                errs.append(f"{o['id']}: steps={len(o['steps'])}")
            if not 1 <= o["budget_band"] <= 4:
                errs.append(f"{o['id']}: budget_band")
            if o["district"] not in district_ids:
                errs.append(f"{o['id']}: unknown district {o['district']}")
            for s in o["steps"]:
                if s["place_id"] not in place_ids:
                    errs.append(f"{o['id']}: unknown place {s['place_id']}")
if man["totals"]["places"] != len(place_ids):
    errs.append(f"manifest places {man['totals']['places']} != {len(place_ids)}")
outings_total = sum(1 for f in man["files"] if "outings_count" in f for _ in [0]) and man["totals"]["outings"]
print(f"files={len(man['files'])} places={len(place_ids)} outings={outings_total} districts={len(district_ids)} errors={len(errs)}")
for e in errs[:20]:
    print(" -", e)
sys.exit(1 if errs else 0)
