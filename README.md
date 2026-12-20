# Khorga Data · خطة خروجة

An open data catalog of real places and ready-made outings in Egypt, used by the **Khorga Plan** Flutter app ([`Ahmedmego-ux/khorga-plan`](https://github.com/Ahmedmego-ux/khorga-plan)).
The app reads it straight from this repository over jsDelivr, so new places and outings reach people without an app update.

| | |
| --- | --- |
| Places | **3,837** |
| Ready-made outings | **120** |
| Districts | **18** across 3 governorates (Cairo, Giza, Alexandria) |
| Place source | Overture Maps Places, release `2026-12-16.0` |
| Serving | jsDelivr (static, free, no API keys, no server) |

## Files

```
data/manifest.json            version, file list, byte sizes and sha256 for every file
data/places/cairo.json        921 places  (Zamalek, Downtown, Heliopolis, Maadi)
data/places/giza.json         1,362 places (6th of October, Sheikh Zayed, Haram, Faisal, Dokki, Mohandessin)
data/places/alexandria.json   1,554 places (Mansheya, Sidi Gaber, Smouha, Stanley, Cleopatra, Mandara, Montazah, Agami)
data/outings.json             120 curated outings
schema/*.schema.json          JSON Schema for each file type
tools/build_seed.py           rebuild the places from Overture (keeps outings untouched)
tools/approve.py              reviewed CSV → published outings
tools/validate.py             integrity and reference checks
.github/workflows/validate.yml runs the validator on every change under data/
```

Places are split per governorate so no single file gets much past 1 MB, and the app downloads only the governorates it shows.

## Data shape

**manifest.json** — `version`, `generated_at`, `currency`, `attribution`, `cities[]`, `files[]` (path, sha256, bytes, counts, districts) and `totals`.

**Place** — `id`, `name`, `name_ar`, `category`, `district`, `city`, `address`, `lat`, `lng`, `price_band` (1–4), `avg_cost_egp {min,max}`, `duration_min`, `indoor`, `best_time[]`, `tags[]`, `hours`, `hours_verified`, `booking {required,phone,url}`, `links {website,instagram}`, `photos[]`, `geo_source {provider,release,confidence}`, `price_source`, `needs_curation`, `status`.

**Outing** — `id`, `title`, `district`, `budget_band` (1–4), `total_cost_egp`, `duration_min`, `group {min,max}`, `best_time[]`, `steps[{order,place_id,activity,duration_min,cost_egp}]`, `tags[]`, `created_by`, `approved_at`, `status`.

**Categories** — restaurant (1,464), cafe (1,251), fitness (380), culture (259), mall (124), nightlife (107), park (90), outdoor (79), cinema (45), fun (38).

## How the app consumes it

1. Reads `data/manifest.json` and compares `version` with its stored copy.
2. If newer, downloads the governorate files it needs plus `data/outings.json`.
3. Verifies the sha256 and byte size of every file before accepting it, then stores it locally (SQLite on mobile).
4. Falls back to the last stored copy when offline; a seed copy of the catalog ships inside the app for the very first launch.

Public URLs:

```
https://cdn.jsdelivr.net/gh/Ahmedmego-ux/khorga-data@main/data/manifest.json
https://cdn.jsdelivr.net/gh/Ahmedmego-ux/khorga-data@main/data/outings.json
https://cdn.jsdelivr.net/gh/Ahmedmego-ux/khorga-data@main/data/places/cairo.json
```

## Updating the data

- **New outing from a review queue** — export the approved rows as CSV with `status,title,district,group_min,group_max,best_time,tags,steps`, then:

  ```bash
  python3 tools/approve.py --csv approved.csv
  ```

  The script checks the district and every place reference, appends the outing, updates the counts, and recomputes sha256 and the manifest version.
- **New place** — edit the governorate file directly, then run `python3 tools/validate.py data`.
- **Refresh from Overture** — `python3 tools/build_seed.py` reads the release from S3 and rebuilds the places, leaving outings untouched.

## Validation

```bash
python3 tools/validate.py data
# files=4 places=3837 outings=120 districts=18 errors=0
```

It checks sha256 and size against the manifest, duplicate ids, unknown districts, unknown categories, dangling `place_id` references in outings, and schema shape. CI runs the same check on every push that touches `data/`.

## Attribution and limits

- Places data © Overture Maps Foundation ([overturemaps.org](https://overturemaps.org)), CDLA-Permissive-2.0 / Apache-2.0. Outings curated for Khorga.
- **Prices are estimates**, derived from the price band and category; the app labels them as estimates. Opening hours are mostly unverified (`hours_verified`), and rows flagged `needs_curation` should be treated as draft.
