# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "tzdata==2026.6",      # Windows has no system time-zone database; needed for America/Puerto_Rico timestamps
#   "truststore==0.10.5",  # operating-system certificate store (same reason as step 05)
# ]
# ///
# =============================================================================
# 07_build_species_index.py
# Purpose : Build base-bio-bori's own species index for Puerto Rico, so the site can search species
#           by scientific or common name (Spanish and English) without asking GBIF live, show each
#           species' own map, and tag GBIF datasets by the organisms actually in them.
#           Counts only: no record, coordinate or media is downloaded («link, don't host»).
# Method  : GBIF APIs, facet counts and name lookups, in four stages (each resumable):
#   A. per GBIF dataset in the catalog: records with country = PR, faceted by kingdom, phylum, class
#      and species → which species each dataset holds in Puerto Rico, and its taxon-group mix
#   B. per ≈ 2 km grid cell with records (step 06): records with coordinates in the cell, faceted by
#      species → where each species was recorded
#   C. per species found in A or B: its backbone name and classification, its common names in
#      Spanish and English, and its IUCN Red List category
#   D. assemble the index (derived JSON; step 08 cuts it into the small files the site loads)
# Sensitive species: IUCN CR, EN and VU species are marked; step 08 coarsens their cells. ESA and
#           DRNA Regulation 6766 lists are not in yet (logs/revisit.md).
# Groups  : same definitions as step 06 (aves = class Aves, peces = Chordata minus its non-fish
#           classes, corales = Anthozoa, invertebrados = Animalia minus Chordata, …), applied here to
#           each species' classification by name.
# Inputs  : catalog/datasets.jsonl (GBIF dataset keys), D:\basebiobori_data\derived\gbif_grid\grid_<date>.json
# Outputs : D:\basebiobori_data\raw\gbif_species\<RUN_LABEL>\{datasets,cells,species}.jsonl   GBIF answers, history
#           D:\basebiobori_data\derived\gbif_species\species_<RUN_LABEL>.json                   the index (step 08 reads it)
# Run     : uv run scripts/07_build_species_index.py [YYYY-MM-DD]   (≈ 3–4 h the first time; resumable; progress every 500;
#           give the run's date to resume it on a later day)
# =============================================================================

# %% ⚙️ Settings
# =============================================================================
from datetime import datetime
from zoneinfo import ZoneInfo

import sys
# Run label = today's date, or the label given on the command line to resume a run that crossed midnight:
#   uv run scripts/07_build_species_index.py 2026-12-05
RUN_LABEL = sys.argv[1] if len(sys.argv) > 1 else datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%Y-%m-%d")
RESUME = True                  # True = skip datasets / cells / species already answered in this run's raw files
WORKERS = 6                    # concurrent requests (I/O-bound threads)
MIN_INTERVAL_S = 0.1           # min. seconds between request starts across all workers (≈ 10/s at most; 0.08 drew a 429 run late in stage B)
TIMEOUT_S = 60
RETRIES = 5                    # after timeouts / 429 / 5xx, waiting RETRY_WAIT_S × attempt
RETRY_WAIT_S = 15
FACET_PAGE = 1000              # GBIF returns at most 1,000 facet values per request; pages until done
FACET_MAX_OFFSET = 10000       # GBIF refuses offsets above 10,000; a list cut there is flagged «truncated»
MAX_NAMES_PER_LANG = 6         # common names kept per language (most species have one or two)
USER_AGENT = "base-bio-bori-species-index/0.1 (+https://github.com/base-bio-bori/base-bio-bori)"   # no personal contact details
API = "https://api.gbif.org/v1"
SENSITIVE_IUCN = {"CR", "EN", "VU"}   # IUCN categories treated as sensitive (AGENTS.md rule 3)

# %% 📁 Paths
# =============================================================================
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CATALOG = PROJECT_ROOT / "catalog" / "datasets.jsonl"
GRID_DIR = Path(r"D:\basebiobori_data\derived\gbif_grid")
RAW_DIR = Path(r"D:\basebiobori_data\raw\gbif_species") / RUN_LABEL
OUT_DIR = Path(r"D:\basebiobori_data\derived\gbif_species")
OUT = OUT_DIR / f"species_{RUN_LABEL}.json"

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


def get_json(path: str, params: dict | None = None) -> dict | list:
    """GET api.gbif.org with a shared pace; retries transient failures, raises on the rest."""
    url = f"{API}/{path}" + ("?" + urllib.parse.urlencode(params, doseq=True) if params else "")
    for attempt in range(RETRIES + 1):
        with _gate:
            wait = _last[0] + MIN_INTERVAL_S - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            _last[0] = time.monotonic()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
                if r.status == 204:          # iucnRedListCategory: "no category for this taxon" → treated like 404
                    return {"_404": True}    # (iucn = null: not assessed / unknown, never "least concern")
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {"_404": True}
            if e.code not in (429, 500, 502, 503, 504) or attempt == RETRIES:
                raise
        except (TimeoutError, urllib.error.URLError):
            if attempt == RETRIES:
                raise
        time.sleep(RETRY_WAIT_S * (attempt + 1))


def facet_all(params: dict, field: str) -> tuple[dict, bool]:
    """Every value of one facet, paged; returns ({value: count}, truncated)."""
    out, off = {}, 0
    while True:
        d = get_json("occurrence/search", params | {"limit": 0, "facet": field, "facetLimit": FACET_PAGE, "facetOffset": off})
        counts = (d.get("facets") or [{}])[0].get("counts", [])
        out.update({c["name"]: c["count"] for c in counts})
        if len(counts) < FACET_PAGE:
            return out, False
        off += FACET_PAGE
        if off > FACET_MAX_OFFSET:
            return out, True


def run_stage(name: str, items: list, key, work, raw_file: Path) -> dict:
    """Ask GBIF for every item not yet in raw_file (one JSON line per answer); returns {key: answer}."""
    done = {}
    if RESUME and raw_file.exists():
        for line in raw_file.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line); done[r["key"]] = r
    elif raw_file.exists():
        raw_file.unlink()
    todo = [it for it in items if key(it) not in done]
    print(f"{now()} ▶️ stage {name}: {len(done):,} answered, {len(todo):,} to ask", flush=True)

    def safe(it):
        try:
            return {"key": key(it), "status": "ok", "asked": now()} | work(it)
        except Exception as e:   # recorded, not fatal: asked again on the next run
            return {"key": key(it), "status": "error", "error": f"{type(e).__name__}: {e}"}

    t0, errors = time.monotonic(), 0
    with ThreadPoolExecutor(max_workers=WORKERS) as pool, open(raw_file, "a", encoding="utf-8") as fh:
        for k, fut in enumerate(as_completed([pool.submit(safe, it) for it in todo]), 1):
            r = fut.result()
            if r["status"] == "ok":
                fh.write(json.dumps(r, ensure_ascii=False) + "\n"); fh.flush(); done[r["key"]] = r
            else:
                errors += 1
                if errors <= 20:
                    print(f"{now()} ⚠️ {name} {r['key']}: {r['error']}", flush=True)
            if k % 500 == 0 or k == len(todo):
                el = time.monotonic() - t0
                print(f"{now()} ⏳ {name}: {k:,}/{len(todo):,}; {errors} errors; ETA {el / k * (len(todo) - k) / 60:.1f} min", flush=True)
    missing = [key(it) for it in items if key(it) not in done]
    if missing:
        raise SystemExit(f"❌ stage {name}: {len(missing)} still unanswered; rerun to resume")
    return done


# %% 2. Inputs: GBIF dataset keys in the catalog, grid cells with records
# =============================================================================
RAW_DIR.mkdir(parents=True, exist_ok=True)
entries = [json.loads(l) for l in CATALOG.read_text(encoding="utf-8").splitlines() if l.strip()]
ds_keys = sorted({r["id"] for e in entries for r in e["access_routes"] if r["repository"] == "gbif"})
grid_file = sorted(GRID_DIR.glob("grid_*.json"))[-1]
grid = json.loads(grid_file.read_text(encoding="utf-8"))
cells = [{"cell": c["cell"], "w": c["bounds"][0], "s": c["bounds"][1], "e": c["bounds"][2], "n": c["bounds"][3]} for c in grid["cells"]]
print(f"{now()} 📚 {len(ds_keys):,} GBIF datasets in the catalog; {len(cells):,} grid cells with records ({grid_file.name})")

# %% 3. Stage A: each dataset's species and taxon mix in Puerto Rico (country = PR)
# =============================================================================
def ask_dataset(k: str) -> dict:
    base = {"datasetKey": k, "country": "PR"}
    d = get_json("occurrence/search", base | {"limit": 0, "facet": ["kingdomKey", "phylumKey", "classKey"], "facetLimit": FACET_PAGE})
    mix = {f["field"]: {c["name"]: c["count"] for c in f["counts"]} for f in d.get("facets", [])}
    species, trunc = facet_all(base, "speciesKey")
    return {"count": d.get("count", 0), "mix": mix, "species": species, "species_truncated": trunc}


A = run_stage("A datasets", ds_keys, lambda k: k, ask_dataset, RAW_DIR / "datasets.jsonl")

# %% 4. Stage B: species per grid cell (records with coordinates in the cell)
# =============================================================================
def ask_cell(c: dict) -> dict:
    p = {"hasCoordinate": "true", "decimalLatitude": f"{c['s']},{c['n']}", "decimalLongitude": f"{c['w']},{c['e']}"}
    species, trunc = facet_all(p, "speciesKey")
    return {"species": species, "species_truncated": trunc}


B = run_stage("B cells", cells, lambda c: c["cell"], ask_cell, RAW_DIR / "cells.jsonl")

# %% 5. Stage C: names, classification, common names (es, en) and IUCN category per species
# =============================================================================
sp_keys = sorted({k for r in A.values() for k in r["species"]} | {k for r in B.values() for k in r["species"]}, key=int)
print(f"{now()} 🧬 {len(sp_keys):,} species found in stages A and B")


def ask_species(k: str) -> dict:
    s = get_json(f"species/{k}")
    v = get_json(f"species/{k}/vernacularNames", {"limit": 1000})
    iucn = get_json(f"species/{k}/iucnRedListCategory")
    names = v.get("results", []) if isinstance(v, dict) else []
    def lang(code):
        seen = []
        for n in names:
            t = (n.get("vernacularName") or "").strip()
            if n.get("language") == code and t and t.lower() not in [x.lower() for x in seen]:
                seen.append(t)
        return seen[:MAX_NAMES_PER_LANG]
    keep = ["canonicalName", "scientificName", "rank", "taxonomicStatus", "kingdom", "phylum", "class", "order", "family", "genus"]
    return {"name": {f: s.get(f) for f in keep}, "es": lang("spa"), "en": lang("eng"),
            "iucn": None if not isinstance(iucn, dict) or iucn.get("_404") else iucn.get("code")}


C = run_stage("C species", sp_keys, lambda k: k, ask_species, RAW_DIR / "species.jsonl")

# %% 6. Stage D: assemble the index and write atomically
# =============================================================================
NON_FISH_CHORDATES = {"Aves", "Mammalia", "Amphibia", "Squamata", "Testudines", "Crocodylia",
                      "Ascidiacea", "Thaliacea", "Appendicularia", "Leptocardii"}
REPTILES = {"Squamata", "Testudines", "Crocodylia"}


def group_of(n: dict) -> str | None:
    """Site taxon group from a species' backbone classification (same definitions as step 06)."""
    k, p, c = n.get("kingdom"), n.get("phylum"), n.get("class")
    if c == "Aves": return "aves"
    if c == "Mammalia": return "mamíferos"
    if c == "Amphibia" or c in REPTILES: return "anfibios y reptiles"
    if k == "Animalia" and p == "Chordata": return None if c in NON_FISH_CHORDATES else "peces"
    if c == "Anthozoa": return "corales"
    if k == "Animalia": return "invertebrados"
    if k == "Plantae": return "plantas"
    if k == "Fungi": return "hongos"
    if k in ("Bacteria", "Archaea", "Protozoa", "Viruses"): return "microorganismos"
    return None   # Chromista and anything unplaced: no group, never a guess


cell_index = {c["cell"]: i for i, c in enumerate(grid["cells"])}   # same order as the grid file (and site grid.json)
species = {}
for k in sp_keys:
    c = C[k]
    species[k] = {"name": c["name"]["canonicalName"] or c["name"]["scientificName"], "rank": c["name"]["rank"],
                  "family": c["name"]["family"], "class": c["name"]["class"], "group": group_of(c["name"]),
                  "es": c["es"], "en": c["en"], "iucn": c["iucn"], "sensitive": c["iucn"] in SENSITIVE_IUCN,
                  "pr_records": 0, "datasets": {}, "cells": {}}
for dk, r in A.items():
    for k, n in r["species"].items():
        species[k]["datasets"][dk] = n
        species[k]["pr_records"] += n
for cell, r in B.items():
    for k, n in r["species"].items():
        species[k]["cells"][cell_index[cell]] = n
# Each dataset's taxon groups from its own records: a group counts when it holds at least 1% of the
# dataset's Puerto Rico records with a species, or at least 10 records (small but real presence).
ds_groups = {}
for dk, r in A.items():
    tot = {}
    for k, n in r["species"].items():
        g = species[k]["group"]
        if g:
            tot[g] = tot.get(g, 0) + n
    s = sum(r["species"].values())
    ds_groups[dk] = sorted(g for g, n in tot.items() if n >= 10 or (s and n / s >= 0.01))

payload = {
    "built": now(), "source": "GBIF API: occurrence search facets, species, vernacularNames, iucnRedListCategory",
    "grid_from": grid_file.name, "grid_deg": grid["grid_deg"], "country": "PR",
    "datasets_truncated": [k for k, r in A.items() if r["species_truncated"]],
    "cells_truncated": [k for k, r in B.items() if r["species_truncated"]],
    "dataset_groups": ds_groups, "species": species,
}
OUT_DIR.mkdir(parents=True, exist_ok=True)
tmp = OUT.with_suffix(".tmp")
tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
os.replace(tmp, OUT)
n_es = sum(bool(s["es"]) for s in species.values()); n_en = sum(bool(s["en"]) for s in species.values())
print(f"{now()} 📊 {len(species):,} species; with a Spanish name {n_es:,}, English {n_en:,}; "
      f"IUCN CR/EN/VU {sum(s['sensitive'] for s in species.values()):,}; with cells {sum(bool(s['cells']) for s in species.values()):,}")
print(f"{now()} ⚠️ truncated lists: {len(payload['datasets_truncated'])} datasets, {len(payload['cells_truncated'])} cells")
print(f"{now()} 💾 {OUT} ({OUT.stat().st_size / 1024 / 1024:,.1f} MB)")
print(f"{now()} ✅ done")
