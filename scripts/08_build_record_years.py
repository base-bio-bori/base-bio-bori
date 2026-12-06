# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "tzdata==2026.6",      # Windows has no system time-zone database; needed for America/Puerto_Rico timestamps
#   "truststore==0.10.5",  # operating-system certificate store (same reason as step 05)
# ]
# ///
# =============================================================================
# 08_build_record_years.py
# Purpose : Count GBIF records with coordinates per ≈ 2 km grid cell BY YEAR, so the site can show
#           when each place was last recorded (Vacíos y metas, «Cuándo»). Counts only: no record,
#           coordinate or media is downloaded («link, don't host»).
# Method  : for every cell of the record grid (step 06) that has records, one GBIF occurrence search
#           with the cell's bounds, faceted by year. Records with no year are counted apart (total
#           minus the year counts), never given a year.
# Inputs  : D:\basebiobori_data\derived\gbif_grid\grid_<date>.json (step 06; the newest is used, so the
#           cells and their order match the grid the site uses)
# Outputs : D:\basebiobori_data\raw\gbif_years\<RUN_LABEL>\cells.jsonl     GBIF answers, one line per cell
#           D:\basebiobori_data\derived\gbif_years\years_<RUN_LABEL>.json   per cell: records by year (step 09 reads it)
# Run     : uv run scripts/08_build_record_years.py [YYYY-MM-DD]   (≈ 10 min; resumable; progress every 500;
#           give the run's date to resume it on a later day)
# =============================================================================

# %% ⚙️ Settings
# =============================================================================
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

RUN_LABEL = sys.argv[1] if len(sys.argv) > 1 else datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%Y-%m-%d")
RESUME = True                  # True = skip cells already answered in this run's raw file
WORKERS = 6                    # concurrent requests (I/O-bound threads)
MIN_INTERVAL_S = 0.1           # min. seconds between request starts across all workers (≈ 10/s; 12/s drew HTTP 429 in step 07)
TIMEOUT_S = 60
RETRIES = 5                    # after timeouts / 429 / 5xx, waiting RETRY_WAIT_S × attempt
RETRY_WAIT_S = 15
FACET_LIMIT = 1000             # years are fewer than 1,000 values, so one page holds them all
USER_AGENT = "base-bio-bori-record-years/0.1 (+https://github.com/base-bio-bori/base-bio-bori)"   # no personal contact details
API = "https://api.gbif.org/v1"

# %% 📁 Paths
# =============================================================================
from pathlib import Path

GRID_DIR = Path(r"D:\basebiobori_data\derived\gbif_grid")
RAW_DIR = Path(r"D:\basebiobori_data\raw\gbif_years") / RUN_LABEL
OUT_DIR = Path(r"D:\basebiobori_data\derived\gbif_years")
OUT = OUT_DIR / f"years_{RUN_LABEL}.json"

# %% 1. Helpers
# =============================================================================
import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

import truststore

truststore.inject_into_ssl()


def now() -> str:
    return datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%Y-%m-%d %H:%M:%S %Z")


_gate, _last = threading.Lock(), [0.0]


def get_json(path: str, params: dict) -> dict:
    """GET api.gbif.org with a shared pace; retries transient failures, raises on the rest."""
    url = f"{API}/{path}?" + urllib.parse.urlencode(params, doseq=True)
    for attempt in range(RETRIES + 1):
        with _gate:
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


# %% 2. Inputs: the grid cells with records
# =============================================================================
RAW_DIR.mkdir(parents=True, exist_ok=True)
grid_file = sorted(GRID_DIR.glob("grid_*.json"))[-1]
grid = json.loads(grid_file.read_text(encoding="utf-8"))
cells = grid["cells"]
print(f"{now()} 🟧 {len(cells):,} grid cells with records ({grid_file.name})", flush=True)

# %% 3. Ask GBIF: records per year in each cell (resumable, one line per cell)
# =============================================================================
done = {}
raw_file = RAW_DIR / "cells.jsonl"
if RESUME and raw_file.exists():
    for line in raw_file.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line); done[r["cell"]] = r
elif raw_file.exists():
    raw_file.unlink()
todo = [c for c in cells if c["cell"] not in done]
print(f"{now()} ▶️ {len(done):,} cells answered, {len(todo):,} to ask", flush=True)


def ask(c: dict) -> dict:
    w, s, e, n = c["bounds"]
    try:   # same query as step 06, so the totals match the grid
        d = get_json("occurrence/search", {"hasCoordinate": "true", "decimalLatitude": f"{s},{n}", "decimalLongitude": f"{w},{e}",
                                           "limit": 0, "facet": "year", "facetLimit": FACET_LIMIT})
        years = {x["name"]: x["count"] for x in (d.get("facets") or [{}])[0].get("counts", [])}
        return {"cell": c["cell"], "status": "ok", "asked": now(), "total": d.get("count", 0), "years": years}
    except Exception as ex:   # recorded, not fatal: asked again on the next run
        return {"cell": c["cell"], "status": "error", "error": f"{type(ex).__name__}: {ex}"}


t0, errors = time.monotonic(), 0
with ThreadPoolExecutor(max_workers=WORKERS) as pool, open(raw_file, "a", encoding="utf-8") as fh:
    for k, fut in enumerate(as_completed([pool.submit(ask, c) for c in todo]), 1):
        r = fut.result()
        if r["status"] == "ok":
            fh.write(json.dumps(r, ensure_ascii=False) + "\n"); fh.flush(); done[r["cell"]] = r
        else:
            errors += 1
            if errors <= 20:
                print(f"{now()} ⚠️ {r['cell']}: {r['error']}", flush=True)
        if k % 500 == 0 or k == len(todo):
            el = time.monotonic() - t0
            print(f"{now()} ⏳ cells: {k:,}/{len(todo):,}; {errors} errors; ETA {el / k * (len(todo) - k) / 60:.1f} min", flush=True)
missing = [c["cell"] for c in cells if c["cell"] not in done]
if missing:
    raise SystemExit(f"❌ {len(missing)} cells still unanswered; rerun to resume")

# %% 4. Assemble and write atomically
# =============================================================================
# Per cell, in grid order: records by year, and records with no year (total − sum of years; never
# given a year). GBIF counts are as of the asked date, so totals can differ a little from step 06.
out_cells = {}
for c in cells:
    r = done[c["cell"]]
    years = {int(y): n for y, n in r["years"].items()}
    out_cells[c["cell"]] = {"total": r["total"], "years": dict(sorted(years.items())), "no_year": max(0, r["total"] - sum(years.values()))}
payload = {"built": now(), "source": "GBIF API: occurrence search, facet year, per grid cell", "grid_from": grid_file.name,
           "grid_deg": grid["grid_deg"], "cells": out_cells}
OUT_DIR.mkdir(parents=True, exist_ok=True)
tmp = OUT.with_suffix(".tmp")
tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
os.replace(tmp, OUT)
last = [max(v["years"]) for v in out_cells.values() if v["years"]]
print(f"{now()} 📊 {len(out_cells):,} cells; with a dated record {len(last):,}; no-year records {sum(v['no_year'] for v in out_cells.values()):,}; "
      f"last year ≥ 2018 in {sum(y >= 2018 for y in last):,} cells")
print(f"{now()} 💾 {OUT} ({OUT.stat().st_size / 1024:,.0f} KB)")
print(f"{now()} ✅ done")
