#!/usr/bin/env python3
"""Publish approved user outings from a sheet export into data/outings.json.

CSV columns: status,title,district,group_min,group_max,best_time,tags,steps
  status    approved | rejected
  steps     place_id|activity|minutes|cost_min|cost_max   separated by ' ; '
  python3 tools/approve.py --csv approved.csv
"""
import argparse, csv, datetime, hashlib, json, os


def band(hi):
    return 1 if hi <= 300 else 2 if hi <= 700 else 3 if hi <= 1200 else 4


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--data", default="data")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    man = json.load(open(f"{a.data}/manifest.json", encoding="utf-8"))
    district_city = {}
    place_ids = set()
    for f in man["files"]:
        if "places_count" not in f:
            continue
        doc = json.load(open(f["path"], encoding="utf-8"))
        for d in doc["districts"]:
            district_city[d["id"]] = doc["city"]
        place_ids.update(p["id"] for p in doc["places"])
    doc = json.load(open(f"{a.data}/outings.json", encoding="utf-8"))
    added, skipped = [], []
    with open(a.csv, encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh):
            if (row.get("status") or "").strip().lower() != "approved":
                continue
            dist = (row.get("district") or "").strip()
            if dist not in district_city:
                skipped.append((row.get("title"), f"unknown district {dist}"))
                continue
            steps = []
            for i, raw in enumerate((row.get("steps") or "").split(";")):
                parts = [x.strip() for x in raw.split("|")]
                if len(parts) != 5:
                    continue
                pid, act, minutes, cmin, cmax = parts
                if pid not in place_ids:
                    skipped.append((row.get("title"), f"unknown place {pid}"))
                    continue
                steps.append({"order": len(steps) + 1, "place_id": pid, "activity": act,
                              "duration_min": int(minutes),
                              "cost_egp": {"min": int(cmin), "max": int(cmax)}})
            if len(steps) < 2:
                skipped.append((row.get("title"), "fewer than 2 valid steps"))
                continue
            lo = sum(s["cost_egp"]["min"] for s in steps)
            hi = sum(s["cost_egp"]["max"] for s in steps)
            slug = hashlib.md5((row.get("title") or "").encode()).hexdigest()[:6]
            added.append({"id": f"{dist}-user-{slug}", "title": row["title"], "district": dist,
                          "budget_band": band(hi), "total_cost_egp": {"min": lo, "max": hi},
                          "duration_min": sum(s["duration_min"] for s in steps),
                          "group": {"min": int(row.get("group_min") or 2), "max": int(row.get("group_max") or 4)},
                          "best_time": [(row.get("best_time") or "evening").strip()],
                          "steps": steps,
                          "tags": [t.strip() for t in (row.get("tags") or "").split(";") if t.strip()],
                          "created_by": "user:" + slug,
                          "approved_at": datetime.date.today().isoformat(), "status": "published"})
    doc["outings"].extend(added)
    doc["count"] = len(doc["outings"])
    if added and not a.dry_run:
        blob = json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
        open(f"{a.data}/outings.json", "w", encoding="utf-8").write(blob)
        for f in man["files"]:
            if f["path"].endswith("outings.json"):
                f.update({"sha256": hashlib.sha256(blob.encode()).hexdigest(),
                          "bytes": len(blob.encode()), "outings_count": doc["count"]})
        man["totals"]["outings"] = doc["count"]
        man["version"] = int(man.get("version", 1)) + 1
        man["generated_at"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        man["totals"]["bytes"] = sum(f["bytes"] for f in man["files"])
        json.dump(man, open(f"{a.data}/manifest.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"added={len(added)} skipped={len(skipped)} total_outings={doc['count']}")
    for s in skipped:
        print("  skipped:", s)


if __name__ == "__main__":
    main()
