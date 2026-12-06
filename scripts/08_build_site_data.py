# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "tzdata==2026.6",   # Windows has no system time-zone database; needed for America/Puerto_Rico timestamps
# ]
# ///
# =============================================================================
# 07_build_site_data.py
# Purpose : Write the small files the website loads in the browser:
#           1. catalog.json: one compact record per catalog entry, with only what the pages need
#              to list, filter (text, taxon group, data type, place) and cite. The full catalog
#              stays in catalog/datasets.jsonl; this is a derived copy for display.
#           2. grid.json: the GBIF record grid (step 06) with each cell's datasets pointed at
#              catalog entries, so picking a place on the map lists the datasets with records there.
# Inputs  : catalog/datasets.jsonl (step 03)
#           D:\basebiobori_data\derived\gbif_grid\grid_<date>.json (step 06; the newest is used)
# Outputs : site/data/catalog.json   {"built", "rules_version", "fields": […], "entries": [[…], …]}
#           site/data/grid.json      {"built", "grid_deg", "groups", "cells": [[w, s, total, [groups], [[entry, n], …], other], …]}
#           Rows are arrays in the order of "fields" (about half the size of objects).
# Run     : uv run scripts/07_build_site_data.py    (after steps 03 and 06)
# =============================================================================

# %% ⚙️ Settings
# =============================================================================
MAX_KEYWORDS = 200             # characters of keywords kept for text search
MAX_AUTHORS = 160              # characters of authors kept for the suggested citation
# Coverage class, from the width of the entry's extent (degrees of longitude). Puerto Rico's main
# island is about 1.7° wide and the archipelago about 2.7°, so:
SITE_MAX_WIDTH_DEG = 1.0       # narrower than this: a site or a stretch of coast  → «sitio» (drawn on the map)
ISLAND_MAX_WIDTH_DEG = 5.0     # up to this: the island or archipelago as a whole → «isla»
# Wider (regional, ocean basins, world collections), crossing the antimeridian, or no extent → «amplio»:
# the extent says nothing about where in Puerto Rico the data are. Such entries are still in the
# download when they match the other filters (decision 2026-12-05).

# %% 📁 Paths (anchored to the project root, not the working directory)
# =============================================================================
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CATALOG = PROJECT_ROOT / "catalog" / "datasets.jsonl"
GRID_DIR = Path(r"D:\basebiobori_data\derived\gbif_grid")
OUT = PROJECT_ROOT / "site" / "data" / "catalog.json"
OUT_GRID = PROJECT_ROOT / "site" / "data" / "grid.json"

# %% 1. Build compact rows
# =============================================================================
import json
import os
import re
from datetime import datetime
from zoneinfo import ZoneInfo


def now() -> str:
    return datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%Y-%m-%d %H:%M:%S %Z")


def text(v) -> str:
    return "; ".join(map(str, v)) if isinstance(v, list) else (v or "")


def years(e: dict) -> list:
    """[first, last] year covered, from the temporal coverage; else the publication year twice; else nulls."""
    t = e.get("temporal") or {}
    ys = [int(m.group(0)) for v in (t.get("begin"), t.get("end")) if v for m in [re.match(r"\d{4}", str(v))] if m]
    if ys:
        return [min(ys), max(ys)]
    p = re.match(r"\d{4}", str(e.get("published") or ""))
    return [int(p.group(0))] * 2 if p else [None, None]


def licence(e: dict) -> str:
    v = e.get("licence")
    v = v[0] if isinstance(v, list) and len(v) == 1 else v
    if isinstance(v, list):
        return "varias"
    return v if v else "no indicada"


def coverage(box) -> str:
    if not box or box[0] > box[2]:          # unknown, or crossing the antimeridian (wide by definition, see step 03 box_of)
        return "amplio"
    width = box[2] - box[0]
    return "sitio" if width < SITE_MAX_WIDTH_DEG else "isla" if width <= ISLAND_MAX_WIDTH_DEG else "amplio"


FIELDS = ["id", "title", "url", "repo", "scope", "box", "coverage", "gbif", "gbif_keys", "taxa", "types", "flags",
          "years", "published", "pr_records", "menor", "licence", "authors", "keywords", "series", "link"]
entries = [json.loads(l) for l in CATALOG.read_text(encoding="utf-8").splitlines() if l.strip()]
rows, gbif_to_row = [], {}
for e in entries:
    x = e.get("extent")
    box = [round(x["w"], 3), round(x["s"], 3), round(x["e"], 3), round(x["n"], 3)] if x else None
    counts = [c for c in (e.get("pr_records_in_gbif"), e.get("pr_georeferenced_records_in_gbif")) if c is not None]
    # gbif: true when the dataset is (also) in GBIF, so its records can be placed with the record grid
    keys = sorted({r["id"] for r in e["access_routes"] if r["repository"] == "gbif"})
    for k in keys:
        gbif_to_row.setdefault(k, len(rows))
    rows.append([
        e["entry_id"], e["title"], e["url"], e["home_repository"], e["scope"], box, coverage(box), bool(keys),
        keys,   # GBIF dataset keys: the species search (GBIF API) answers with these
        e.get("taxon_groups") or [], e.get("data_types") or [], e.get("flags") or [],
        # published: the year for the suggested citation (not the coverage years, which say when the data were collected)
        years(e), (int(m.group(0)) if (m := re.match(r"\d{4}", str(e.get("published") or ""))) else None),
        max(counts) if counts else None, e.get("menor"), licence(e),
        text(e.get("authors"))[:MAX_AUTHORS], text(e.get("keywords"))[:MAX_KEYWORDS],
        e.get("series_title"), e.get("link_status"),
    ])

# %% 2. Write the catalog file atomically and report
# =============================================================================
rules = sorted({e.get("rules_version") for e in entries})
payload = {"built": now(), "rules_version": rules[0] if len(rules) == 1 else rules, "fields": FIELDS, "entries": rows}
OUT.parent.mkdir(parents=True, exist_ok=True)
tmp = OUT.with_suffix(".tmp")
tmp.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
os.replace(tmp, OUT)
ci = FIELDS.index("coverage")
cov = {c: sum(r[ci] == c for r in rows) for c in ("sitio", "isla", "amplio")}
print(f"{now()} 🌐 {len(rows):,} entries → {OUT} ({OUT.stat().st_size / 1024:,.0f} KB); coverage {cov}; "
      f"in GBIF {sum(r[FIELDS.index('gbif')] for r in rows):,}")

# %% 3. Record grid: point each cell's GBIF datasets at catalog rows
# =============================================================================
grids = sorted(GRID_DIR.glob("grid_*.json"))
if not grids:
    print(f"{now()} ⚠️ no record grid in {GRID_DIR}: run step 06 first. grid.json not written")
else:
    g = json.loads(grids[-1].read_text(encoding="utf-8"))
    ds = g["datasets"]
    unmatched = {}
    cells = []
    for c in g["cells"]:
        pairs, other = [], 0
        for di, n in c["datasets"]:
            row = gbif_to_row.get(ds[di])
            if row is None:   # a GBIF dataset not in the catalog (edge cells reach a little past the zone): kept in «other»
                other += n; unmatched[ds[di]] = unmatched.get(ds[di], 0) + n
            else:
                pairs.append([row, n])
        w, s = c["bounds"][0], c["bounds"][1]
        cells.append([w, s, c["total"], c["groups"], pairs, other])
    out = {"built": now(), "grid_from": grids[-1].name, "gbif_asked_between": g["asked_between"],
           "grid_deg": g["grid_deg"], "crs": g["crs"], "groups": g["groups"],
           "fields": ["w", "s", "total", "groups", "entries", "other"], "cells": cells}
    tmp = OUT_GRID.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, OUT_GRID)
    print(f"{now()} 🟧 {len(cells):,} cells → {OUT_GRID} ({OUT_GRID.stat().st_size / 1024:,.0f} KB); "
          f"{len(unmatched)} GBIF datasets not in the catalog ({sum(unmatched.values()):,} records, kept as «other»)")
print(f"{now()} ✅ done")
