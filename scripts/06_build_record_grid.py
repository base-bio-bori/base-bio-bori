# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "tzdata==2026.6",      # Windows has no system time-zone database; needed for America/Puerto_Rico timestamps
#   "truststore==0.10.5",  # operating-system certificate store (same reason as step 05)
#   "geopandas==1.2.1",    # read the Puerto Rico zone (step 01)
#   "shapely==2.2.0",
#   "pyogrio==0.13.0",
# ]
# ///
# =============================================================================
# 06_build_record_grid.py
# Purpose : Count GBIF occurrence records in a grid over Puerto Rico and its waters, for the
#           site's map: where the records are, how many per taxon group, and WHICH GBIF
#           datasets hold them. Only counts are kept: no record, species name or exact
#           coordinate is downloaded or published («link, don't host»; AGENTS.md rule 3).
# Method  : one GBIF occurrence-search request per grid cell (limit=0, facets only):
#             decimalLatitude/decimalLongitude ranges of the cell, hasCoordinate=true,
#             facets datasetKey, kingdomKey, phylumKey, classKey.
#           Every record whose coordinates fall in the cell counts, whatever its country code
#           (same rule as step 02's «gbif_geo» list). No GBIF account or download needed.
# Grid    : cells of GRID_DEG degrees in WGS84 (0.02° ≈ 2.1 km E–W × 2.2 km N–S at 18° N; cell
#           area varies by < 0.5% across the archipelago, so cells are comparable). Only cells
#           that touch the Puerto Rico zone (land + 9 nmi, step 01) are asked.
#           The grid origin is offset by GRID_OFFSET_DEG so cell edges don't fall on round
#           coordinates: GBIF ranges include both ends, and records rounded to 2 or 3 decimals
#           would otherwise be counted in two or four cells.
# Groups  : the site's taxon groups, from the facets (keys resolved by name at run time):
#             aves = class Aves · mamíferos = Mammalia · anfibios y reptiles = Amphibia,
#             Squamata, Testudines, Crocodylia · corales = Anthozoa (also sea anemones) ·
#             peces = phylum Chordata minus its non-fish classes (bony fish have no class in
#             the GBIF backbone, so they can't be counted directly; an approximation) ·
#             invertebrados = kingdom Animalia minus phylum Chordata · plantas = Plantae ·
#             hongos = Fungi · microorganismos = Bacteria, Archaea, Protozoa, Viruses.
#           Chromista (diatoms, brown algae…) is in the total only.
# Inputs  : D:\basebiobori_data\derived\boundaries\screening_zones.gpkg (layer pr_zone, step 01)
# Outputs : D:\basebiobori_data\raw\gbif_grid\<RUN_LABEL>\cells.jsonl   one line per cell, as
#             GBIF answered (history: counts change as GBIF grows); resumable
#           D:\basebiobori_data\derived\gbif_grid\grid_<RUN_LABEL>.json  cells with records:
#             bounds, total, per-group counts, per-dataset counts; read by step 07
# Run     : uv run scripts/06_build_record_grid.py      (≈ 10–20 min; progress every 200 cells)
# =============================================================================

# %% ⚙️ Settings
# =============================================================================
from datetime import datetime
from zoneinfo import ZoneInfo

RUN_LABEL = datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%Y-%m-%d")
GRID_DEG = 0.02                # cell size in degrees (≈ 2 km). Decision 2026-12-05; coarser = safer for sensitive species, finer = more requests
GRID_OFFSET_DEG = 0.00137      # origin offset so cell edges avoid round coordinates (see header)
RESUME = True                  # True = skip cells already in this run's cells.jsonl; False = ask GBIF for every cell again
WORKERS = 4                    # concurrent requests to GBIF (I/O-bound threads)
MIN_INTERVAL_S = 0.1           # min. seconds between request starts, across all workers (≈ 10/s at most)
TIMEOUT_S = 60
RETRIES = 3                    # per cell, after timeouts / 429 / 5xx, waiting RETRY_WAIT_S × attempt
RETRY_WAIT_S = 15
FACET_LIMIT = 2000             # max datasets / classes returned per cell (no cell comes near it; checked below)
USER_AGENT = "base-bio-bori-grid/0.1 (+https://github.com/base-bio-bori/base-bio-bori)"   # no personal contact details
API = "https://api.gbif.org/v1"

# %% 📁 Paths
# =============================================================================
from pathlib import Path

ZONES = Path(r"D:\basebiobori_data\derived\boundaries\screening_zones.gpkg")
RAW_DIR = Path(r"D:\basebiobori_data\raw\gbif_grid") / RUN_LABEL
RAW_CELLS = RAW_DIR / "cells.jsonl"
OUT_DIR = Path(r"D:\basebiobori_data\derived\gbif_grid")
OUT = OUT_DIR / f"grid_{RUN_LABEL}.json"

# %% 1. Helpers
# =============================================================================
import json
import math
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

import geopandas as gpd
import truststore
from shapely.geometry import box

truststore.inject_into_ssl()


def now() -> str:
    return datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%Y-%m-%d %H:%M:%S %Z")


_gate = threading.Lock()
_last = [0.0]


def get_json(path: str, params: dict) -> dict:
    """GET api.gbif.org with a shared pace; retries transient failures, raises on the rest."""
    url = f"{API}/{path}?" + urllib.parse.urlencode(params, doseq=True)
    for attempt in range(RETRIES + 1):
        with _gate:   # space request starts across all threads
            wait = _last[0] + MIN_INTERVAL_S - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            _last[0] = time.monotonic()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == RETRIES:
                raise
        except (TimeoutError, urllib.error.URLError):
            if attempt == RETRIES:
                raise
        time.sleep(RETRY_WAIT_S * (attempt + 1))


# %% 2. Resolve the taxon keys by name (never typed in by hand)
# =============================================================================
# strict=true + rank (+ kingdom) avoids homonyms (e.g. «Amphibia» also names a plant genus).
TAXA = {   # name → (rank, kingdom filter)
    "Animalia": ("KINGDOM", None), "Plantae": ("KINGDOM", None), "Fungi": ("KINGDOM", None),
    "Bacteria": ("KINGDOM", None), "Archaea": ("KINGDOM", None), "Protozoa": ("KINGDOM", None),
    "Viruses": ("KINGDOM", None), "Chordata": ("PHYLUM", "Animalia"),
    "Aves": ("CLASS", "Animalia"), "Mammalia": ("CLASS", "Animalia"), "Amphibia": ("CLASS", "Animalia"),
    "Squamata": ("CLASS", "Animalia"), "Testudines": ("CLASS", "Animalia"), "Crocodylia": ("CLASS", "Animalia"),
    "Anthozoa": ("CLASS", "Animalia"),
    # non-fish chordate classes, subtracted from Chordata to approximate «peces»
    "Ascidiacea": ("CLASS", "Animalia"), "Thaliacea": ("CLASS", "Animalia"),
    "Appendicularia": ("CLASS", "Animalia"), "Leptocardii": ("CLASS", "Animalia"),
}
key = {}
for name, (rank, kingdom) in TAXA.items():
    p = {"name": name, "rank": rank, "strict": "true"} | ({"kingdom": kingdom} if kingdom else {})
    m = get_json("species/match", p)
    if m.get("matchType") != "EXACT" or m.get("rank") != rank:
        raise SystemExit(f"❌ could not resolve {name} ({rank}) in the GBIF backbone: {m.get('matchType')}")
    key[name] = str(m["usageKey"])
print(f"{now()} 🔑 taxon keys: {key}")

NON_FISH_CHORDATES = ["Aves", "Mammalia", "Amphibia", "Squamata", "Testudines", "Crocodylia",
                      "Ascidiacea", "Thaliacea", "Appendicularia", "Leptocardii"]
GROUPS = ["aves", "plantas", "corales", "peces", "anfibios y reptiles", "mamíferos", "invertebrados", "hongos", "microorganismos"]


def groups(f: dict) -> list:
    """Per-group counts for one cell from its facet dict {facet: {key: count}}."""
    k, p, c = f.get("KINGDOM_KEY", {}), f.get("PHYLUM_KEY", {}), f.get("CLASS_KEY", {})
    g = lambda d, n: d.get(key[n], 0)
    chord = g(p, "Chordata")
    return [
        g(c, "Aves"),
        g(k, "Plantae"),
        g(c, "Anthozoa"),
        max(chord - sum(g(c, n) for n in NON_FISH_CHORDATES), 0),
        g(c, "Amphibia") + g(c, "Squamata") + g(c, "Testudines") + g(c, "Crocodylia"),
        g(c, "Mammalia"),
        max(g(k, "Animalia") - chord, 0),
        g(k, "Fungi"),
        sum(g(k, n) for n in ("Bacteria", "Archaea", "Protozoa", "Viruses")),
    ]


# %% 3. Cells that touch the Puerto Rico zone
# =============================================================================
zone = gpd.read_file(ZONES, layer="pr_zone")
assert zone.crs.to_epsg() == 4326, f"expected EPSG:4326, got {zone.crs}"
zg = zone.geometry.union_all()
w0, s0, e0, n0 = zg.bounds
i0 = math.floor((w0 - GRID_OFFSET_DEG) / GRID_DEG)
j0 = math.floor((s0 - GRID_OFFSET_DEG) / GRID_DEG)
cells = []
for i in range(i0, math.ceil((e0 - GRID_OFFSET_DEG) / GRID_DEG) + 1):
    for j in range(j0, math.ceil((n0 - GRID_OFFSET_DEG) / GRID_DEG) + 1):
        w, s = round(GRID_OFFSET_DEG + i * GRID_DEG, 5), round(GRID_OFFSET_DEG + j * GRID_DEG, 5)
        e, n = round(w + GRID_DEG, 5), round(s + GRID_DEG, 5)
        if zg.intersects(box(w, s, e, n)):
            cells.append({"cell": f"{i}_{j}", "w": w, "s": s, "e": e, "n": n})
print(f"{now()} 🗺️ zone bounds {w0:.3f}, {s0:.3f}, {e0:.3f}, {n0:.3f} (EPSG:4326); {len(cells):,} cells of {GRID_DEG}° touch it")

# %% 4. Ask GBIF, one cell at a time; persist each answer as it arrives
# =============================================================================
RAW_DIR.mkdir(parents=True, exist_ok=True)
done = {}
if RESUME and RAW_CELLS.exists():
    for line in RAW_CELLS.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line); done[r["cell"]] = r
elif RAW_CELLS.exists():
    RAW_CELLS.unlink()   # RESUME = False: a clean rerun replaces this run's answers
todo = [c for c in cells if c["cell"] not in done]
print(f"{now()} ▶️ {len(done):,} cells already answered, {len(todo):,} to ask; progress in {RAW_CELLS}")


def ask(c: dict) -> dict:
    try:
        d = get_json("occurrence/search", {
            "limit": 0, "hasCoordinate": "true",
            "decimalLatitude": f"{c['s']},{c['n']}", "decimalLongitude": f"{c['w']},{c['e']}",
            "facet": ["datasetKey", "kingdomKey", "phylumKey", "classKey"], "facetLimit": FACET_LIMIT,
        })
        facets = {f["field"]: {x["name"]: x["count"] for x in f["counts"]} for f in d.get("facets", [])}
        return c | {"status": "ok", "count": d["count"], "facets": facets, "asked": now()}
    except Exception as e:   # recorded, not fatal: the cell is asked again on the next run
        return c | {"status": "error", "error": f"{type(e).__name__}: {e}", "asked": now()}


write_lock = threading.Lock()
t0, n_ok, n_err = time.monotonic(), 0, 0
with ThreadPoolExecutor(max_workers=WORKERS) as pool, open(RAW_CELLS, "a", encoding="utf-8") as fh:
    for k, fut in enumerate(as_completed([pool.submit(ask, c) for c in todo]), 1):
        r = fut.result()
        if r["status"] == "ok":
            n_ok += 1
            with write_lock:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n"); fh.flush()
            done[r["cell"]] = r
        else:
            n_err += 1
            print(f"{now()} ⚠️ cell {r['cell']}: {r['error']}")
        if k % 200 == 0 or k == len(todo):
            el = time.monotonic() - t0
            print(f"{now()} ⏳ {k:,}/{len(todo):,} cells; {n_err} errors; ETA {el / k * (len(todo) - k) / 60:.1f} min", flush=True)

missing = [c["cell"] for c in cells if c["cell"] not in done]
if missing:
    raise SystemExit(f"❌ {len(missing)} cells still unanswered (see warnings above); rerun to resume")

# %% 5. Build the grid table (cells with records only) and write atomically
# =============================================================================
answered = [done[c["cell"]] for c in cells]
for r in answered:   # a facet at its limit would mean truncated dataset lists: stop rather than undercount
    for fld, d in r["facets"].items():
        if len(d) >= FACET_LIMIT:
            raise SystemExit(f"❌ cell {r['cell']} hit FACET_LIMIT for {fld}; raise it and rerun with RESUME = False")
datasets = sorted({ds for r in answered for ds in r["facets"].get("DATASET_KEY", {})})
ds_index = {ds: i for i, ds in enumerate(datasets)}
rows = []
for r in answered:
    if r["count"] == 0:
        continue   # empty cells are left out of the table; «not in the table» = asked, 0 records with coordinates
    dsc = sorted(r["facets"].get("DATASET_KEY", {}).items(), key=lambda x: -x[1])
    rows.append({"cell": r["cell"], "bounds": [r["w"], r["s"], r["e"], r["n"]], "total": r["count"],
                 "groups": groups(r["facets"]), "datasets": [[ds_index[d], n] for d, n in dsc]})
payload = {
    "built": now(), "source": "GBIF occurrence search API (api.gbif.org/v1/occurrence/search), facet counts",
    "asked_between": [min(r["asked"] for r in answered), max(r["asked"] for r in answered)],
    "grid_deg": GRID_DEG, "grid_offset_deg": GRID_OFFSET_DEG, "crs": "EPSG:4326",
    "cells_asked": len(cells), "cells_with_records": len(rows),
    "groups": GROUPS, "taxon_keys": key, "datasets": datasets, "cells": rows,
}
OUT_DIR.mkdir(parents=True, exist_ok=True)
tmp = OUT.with_suffix(".tmp")
tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
os.replace(tmp, OUT)
total = sum(r["total"] for r in rows)
print(f"{now()} 📊 {len(rows):,} of {len(cells):,} cells have records; {total:,} records with coordinates in the grid; "
      f"{len(datasets):,} GBIF datasets")
print(f"{now()} 💾 {OUT} ({OUT.stat().st_size / 1024:,.0f} KB)")
print(f"{now()} ✅ done")
