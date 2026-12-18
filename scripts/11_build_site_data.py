# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "tzdata==2026.6",   # Windows has no system time-zone database; needed for America/Puerto_Rico timestamps
#   "shapely==2.2.0",   # section 6: which grid cells each named place touches
#   "pyyaml==6.0.4",    # section 7: catalog/layers.yaml
# ]
# ///
# =============================================================================
# 11_build_site_data.py
# Purpose : Write the small files the website loads in the browser:
#           1. catalog.json: one compact record per catalog entry, with only what the pages need
#              to list, filter (text, taxon group, data type, place) and cite. The full catalog
#              stays in catalog/datasets.jsonl; this is a derived copy for display.
#           2. grid.json: the GBIF record grid (step 06) with each cell's datasets pointed at
#              catalog entries, so picking a place on the map lists the datasets with records there.
#           3. species/: the species index (step 07) cut into small files, so a search loads only
#              the slice it needs (see section 4).
#           4. vacios.json: the numbers behind the Vacíos y metas page: cells without records (where),
#              the last year recorded per cell (when) and records, species and names per group (what).
#           5. lugares.json: named places for the search box.
#           6. capas.json: the island-wide layers (catalog/layers.yaml) for the «Capas» page.
#           GBIF entries get their taxon groups from their own records (step 07) instead of keywords.
# Inputs  : catalog/datasets.jsonl (step 03)
#           D:\basebiobori_data\derived\gbif_grid\grid_<date>.json (step 06; the newest is used)
#           D:\basebiobori_data\derived\gbif_species\species_<date>.json (step 07; the newest is used)
#           D:\basebiobori_data\derived\sensitive_lists\sensitive_<date>.json (step 08; the newest is used; required with the index)
#           D:\basebiobori_data\raw\gbif_grid\<date>\cells.jsonl (step 06: every cell asked, with or without records)
#           D:\basebiobori_data\derived\gbif_years\years_<date>.json (step 09; must come from the same grid)
#           catalog/layers.yaml (kept by hand; section 7)
# Outputs : site/data/catalog.json   {"built", "rules_version", "fields": […], "entries": [[…], …]}
#           site/data/grid.json      {"built", "grid_deg", "groups", "cells": [[w, s, total, [groups], [[entry, n], …], other], …]}
#           site/data/species/meta.json, names/n_<xxx>.json, sp/<n>.json, words.json, lists.json   (section 4)
#           site/data/vacios.json    (section 5)
#           site/data/lugares.json   (section 6) {"built", "sources", "fields", "places": [[name, kind, municipio, [w, s, e, n],
#                                    [grid.json cell positions], outline rings | [lon, lat, radius_km]], …]}
#           site/data/capas.json     (section 7) {"built", "layers": [{…layers.yaml fields, "entry": catalog entry_id | null}, …]}
#           Rows are arrays in the order of "fields" (about half the size of objects).
# Run     : uv run scripts/11_build_site_data.py    (after steps 03, 06, 07, 08, 09 and 10)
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
# Species index files (section 4):
NAME_PREFIX_LEN = 3            # name slices are keyed by the first 3 letters of each word of each name («coq» → coquí, common coqui…);
                               # 2 letters made slices of up to 410 KB («de», «co»), 3 keeps them small
NAME_SKIP_WORDS = ["de", "del", "la", "las", "los", "el", "y", "of", "the", "and", "or"]   # filler words: no slice of their own (they would hold
                               # most names); the site reads this list from meta.json and never picks a slice by them
INVASIVE_LIST = "INVASORAS"    # code of the invasive-species ready-made list (step 08, list B; DECISIONS 2026-12-18)
READY_LISTS = ["ESA", "DRNA-6766", "PRSWAP-2025"]   # step-08 lists offered as ready-made lists on Explorar (FWS species of concern
                               # left out: not a protection status, and fewer buttons keep the panel plain)
FUZZY_MIN_LEN = 4              # typo-tolerant search: only words this long go in species/words.json (shorter ones need an exact start)
SP_BUCKETS = 128               # per-species details (datasets, cells) in this many files, by species id
SENSITIVE_BLOCK_DEG = 0.1      # sensitive species (IUCN CR/EN/VU, or on any list of step 08): cells shown as 0.1° blocks (≈ 10 km),
                               # never ≈ 2 km (AGENTS.md rule 3)
SENSITIVE_DATASET_SHARE = 0.25  # a GBIF dataset with at least this share of its Puerto Rico species records from sensitive
                               # species is placed on the grid only by 0.1° blocks: at 2 km its cells would show where those
                               # species are. 0.25 takes in the reef monitoring compilations (≈ 24–35 %), not eBird (≈ 21 %),
                               # whose cells say nothing about any one species (DECISIONS 2026-12-17)
# Vacíos y metas (section 5):
RECENT_FROM_YEAR = 2018        # «recent» = recorded in 2018 or later: the first full year after Hurricane María (20 Sept 2017)

# %% 📁 Paths (anchored to the project root, not the working directory)
# =============================================================================
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CATALOG = PROJECT_ROOT / "catalog" / "datasets.jsonl"
GRID_DIR = Path(r"D:\basebiobori_data\derived\gbif_grid")
OUT = PROJECT_ROOT / "site" / "data" / "catalog.json"
OUT_GRID = PROJECT_ROOT / "site" / "data" / "grid.json"
SPECIES_DIR = Path(r"D:\basebiobori_data\derived\gbif_species")
SENSITIVE_DIR = Path(r"D:\basebiobori_data\derived\sensitive_lists")
INVASIVE_DIR = Path(r"D:\basebiobori_data\derived\invasive_lists")
NAMES_DIR = Path(r"D:\basebiobori_data\derived\common_names")
OUT_SPECIES = PROJECT_ROOT / "site" / "data" / "species"
RAW_GRID_DIR = Path(r"D:\basebiobori_data\raw\gbif_grid")
YEARS_DIR = Path(r"D:\basebiobori_data\derived\gbif_years")
OUT_VACIOS = PROJECT_ROOT / "site" / "data" / "vacios.json"
GAZETTEER = Path(r"D:\basebiobori_data\derived\boundaries\gazetteer.geojson")   # step 01, section 7
OUT_PLACES = PROJECT_ROOT / "site" / "data" / "lugares.json"
PLACE_OUTLINE_DEG = 0.0005     # outlines simplified to ≈ 50 m for drawing on the map (the cells use the full shape)
PLACE_DECIMALS = 4             # ≈ 10 m
LAYERS = PROJECT_ROOT / "catalog" / "layers.yaml"
OUT_LAYERS = PROJECT_ROOT / "site" / "data" / "capas.json"

# %% 1. Build compact rows
# =============================================================================
import json
import os
import re
import unicodedata
from datetime import datetime
from zoneinfo import ZoneInfo


def norm(t: str) -> str:   # the same normalisation as the site's search: no accents, lowercase, words only
    t = unicodedata.normalize("NFD", t or "")
    t = "".join(ch for ch in t if unicodedata.category(ch) != "Mn").lower()
    return " ".join("".join(ch if ch.isalnum() else " " for ch in t).split())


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


# Taxon groups of GBIF datasets come from their own records when the species index exists: a herbarium is
# «plantas» because of its plants, not «corales» because its coverage lists the orchid Corallorhiza.
spx_files = sorted(SPECIES_DIR.glob("species_*.json"))
SPX = json.loads(spx_files[-1].read_text(encoding="utf-8")) if spx_files else None
ds_groups = SPX["dataset_groups"] if SPX else {}
print(f"{now()} 🧬 species index: {spx_files[-1].name if spx_files else 'none yet (run step 07); GBIF entries keep keyword groups'}")
# Sensitive-species lists (step 08). Without them the species maps would show listed species at ≈ 2 km, so the
# index is never published without a list.
sens_files = sorted(SENSITIVE_DIR.glob("sensitive_*[0-9].json"))
assert sens_files or not SPX, "species index found but no sensitive-species list: run step 08 first"
SENS = json.loads(sens_files[-1].read_text(encoding="utf-8"))["species"] if sens_files else {}
if sens_files:
    print(f"{now()} 🛡️ sensitive lists: {sens_files[-1].name} ({len(SENS):,} species)")
# Invasive species in Puerto Rico (step 08, list B): only a ready-made list. It never touches sensitivity.
inv_files = sorted(INVASIVE_DIR.glob("invasive_*[0-9].json"))
INV = json.loads(inv_files[-1].read_text(encoding="utf-8")) if inv_files else None
print(f"{now()} 🌵 invasive list: {inv_files[-1].name + f' ({len(INV["species"]):,} species)' if INV else 'none yet (run step 08)'}")
# More common names (step 10): Puerto Rican documents and iNaturalist, each name with its source.
# Each species' Spanish and English lists are written in the order the site shows them:
#   1. names from a Puerto Rican source (DRNA, Little & Woodbury, iNaturalist names tagged PR), even if GBIF has them too,
#   2. GBIF's names, 3. iNaturalist's other names.
# Spellings that differ only in accents or capitals are one name; the spelling with accents is kept («Coquí Guajón», not
# «Coqui Guajon»). MORE keeps the source of every name that isn't GBIF's alone.
names_files = sorted(NAMES_DIR.glob("common_names_*[0-9].json"))
NAMES, MORE = {}, {}   # GBIF key → {"es": [...], "en": [...]} in display order; GBIF key → [[lang, name, source], …]


def accents(t: str) -> int:
    return sum(ord(ch) > 127 for ch in t)


if SPX and names_files:
    _cn = json.loads(names_files[-1].read_text(encoding="utf-8"))["species"]
    for _k, _v in _cn.items():
        _sp = SPX["species"].get(_k)
        if _sp is None:
            continue
        for _lang in ("es", "en"):
            ordered = ([(n, s_) for n, s_ in _v[_lang] if s_ != "iNaturalist"] + [(n, None) for n in _sp[_lang]]
                       + [(n, s_) for n, s_ in _v[_lang] if s_ == "iNaturalist"])
            seen, out = {}, []
            for n, s_ in ordered:
                k_ = norm(n)
                if k_ in seen:
                    j = seen[k_]
                    if accents(n) > accents(out[j][0]):   # same name, better spelling: keep the position, take the spelling
                        out[j] = (n, out[j][1])
                    continue
                seen[k_] = len(out); out.append((n, s_))
            NAMES.setdefault(_k, {})[_lang] = [n for n, _ in out]
            MORE.setdefault(_k, []).extend([_lang, n, s_] for n, s_ in out if s_)
    MORE = {k: v for k, v in MORE.items() if v}
    n_new = sum(len(NAMES[k][l]) - len({norm(n) for n in SPX["species"][k][l]}) for k in NAMES for l in ("es", "en"))
    print(f"{now()} 🗣️ more common names: {names_files[-1].name} ({n_new:,} names GBIF lacks; {len(MORE):,} species with a sourced name)")
elif SPX:
    print(f"{now()} ⚠️ no common-names file in {NAMES_DIR} (step 10): species get GBIF's names only")

FIELDS = ["id", "title", "url", "repo", "scope", "box", "coverage", "gbif", "gbif_keys", "taxa", "taxa_from", "types", "flags",
          "years", "published", "pr_records", "menor", "licence", "authors", "keywords", "series", "link", "alt"]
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
    rec_groups = sorted({g for k in keys if k in ds_groups for g in ds_groups[k]})
    from_records = any(k in ds_groups for k in keys)
    rows.append([
        e["entry_id"], e["title"], e["url"], e["home_repository"], e["scope"], box, coverage(box), bool(keys),
        keys,   # GBIF dataset keys: the species search (GBIF API) answers with these
        rec_groups if from_records else (e.get("taxon_groups") or []), "registros" if from_records else "palabras",
        e.get("data_types") or [], e.get("flags") or [],
        # published: the year for the suggested citation (not the coverage years, which say when the data were collected)
        years(e), (int(m.group(0)) if (m := re.match(r"\d{4}", str(e.get("published") or ""))) else None),
        max(counts) if counts else None, e.get("menor"), licence(e),
        text(e.get("authors"))[:MAX_AUTHORS], text(e.get("keywords"))[:MAX_KEYWORDS],
        e.get("series_title"), e.get("link_status"),
        # alt: when the link was dead at the last check, a copy of the same dataset held by an aggregator
        # ([repository, url]): GBIF, then OBIS, then DataONE. Not another page of the same publisher, which tends to be
        # gone too (the one CASC entry's ScienceBase item was, 2026-12-18). None when the link works.
        next(([r["repository"], r["url"]] for rep in ("gbif", "obis", "dataone") for r in e["access_routes"]
              if r["url"] != e["url"] and r["repository"].split(" ")[0] == rep), None)
        if e.get("link_status") == "sin acceso" else None,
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
grid_cells_ws = []   # (w, s) of each raw grid cell, in raw order; section 4 uses it
raw_to_cell = {}     # raw grid cell index → position in grid.json (cells left empty are dropped)
if not grids:
    print(f"{now()} ⚠️ no record grid in {GRID_DIR}: run step 06 first. grid.json not written")
else:
    g = json.loads(grids[-1].read_text(encoding="utf-8"))
    ds = g["datasets"]
    # Sensitive species (IUCN CR/EN/VU or on a step-08 list) must not show at 2 km here either (AGENTS.md rule 3):
    #   a. their records are taken out of each cell's group counts and total (they stay in the totals per group,
    #      which say nothing about where: `group_records`);
    #   b. datasets made mostly of them (SENSITIVE_DATASET_SHARE) leave the 2 km cells for 0.1° blocks;
    #   c. a cell left with nothing is dropped, so its position says nothing either.
    # The grid has no per-dataset-per-species counts, so (b) works by dataset share, not record by record.
    gi_ = {grp: i for i, grp in enumerate(g["groups"])}
    sens_keys = {k for k, sp in SPX["species"].items() if sp["sensitive"] or k in SENS} if SPX else set()
    sens_grp, sens_tot = {}, {}            # raw cell index → sensitive records per group / in all
    for k in sens_keys:
        sp = SPX["species"][k]
        for ci, n in sp["cells"].items():
            ci = int(ci)
            sens_tot[ci] = sens_tot.get(ci, 0) + n
            if sp["group"] in gi_:
                sens_grp.setdefault(ci, [0] * len(g["groups"]))[gi_[sp["group"]]] += n
    ds_sens, ds_all = {}, {}
    for k, sp in (SPX["species"].items() if SPX else []):
        for dk, n in sp["datasets"].items():
            ds_all[dk] = ds_all.get(dk, 0) + n
            if k in sens_keys:
                ds_sens[dk] = ds_sens.get(dk, 0) + n
    block_ds = {dk for dk, n in ds_all.items() if n and ds_sens.get(dk, 0) / n >= SENSITIVE_DATASET_SHARE}
    unmatched = {}
    cells, blocks, cell_block, raw_to_cell = [], {}, [], {}
    for i, c in enumerate(g["cells"]):
        w, s = c["bounds"][0], c["bounds"][1]
        grid_cells_ws.append((w, s))   # every raw cell, for the species blocks of section 4
        bkey = (round(SENSITIVE_BLOCK_DEG * (w // SENSITIVE_BLOCK_DEG), 1), round(SENSITIVE_BLOCK_DEG * (s // SENSITIVE_BLOCK_DEG), 1))
        pairs, other = [], 0
        for di, n in c["datasets"]:
            row = gbif_to_row.get(ds[di])
            if row is None:   # a GBIF dataset not in the catalog (edge cells reach a little past the zone): kept in «other»
                other += n; unmatched[ds[di]] = unmatched.get(ds[di], 0) + n
            elif ds[di] in block_ds:
                b = blocks.setdefault(bkey, {}); b[row] = b.get(row, 0) + n
            else:
                pairs.append([row, n])
        sg = sens_grp.get(i, [0] * len(g["groups"]))
        groups_ = [max(0, a - b) for a, b in zip(c["groups"], sg)]   # never below zero: the two counts were asked apart
        total_ = max(0, c["total"] - sens_tot.get(i, 0))
        if total_ == 0 and not pairs and not other:
            continue
        raw_to_cell[i] = len(cells)
        cells.append([w, s, total_, groups_, pairs, other])
        cell_block.append(bkey)
    block_list = sorted(blocks)
    block_index = {b: j for j, b in enumerate(block_list)}
    out = {"built": now(), "grid_from": grids[-1].name, "gbif_asked_between": g["asked_between"],
           "grid_deg": g["grid_deg"], "crs": g["crs"], "groups": g["groups"],
           "group_records": [sum(c["groups"][j] for c in g["cells"]) for j in range(len(g["groups"]))],
           "fields": ["w", "s", "total", "groups", "entries", "other"], "cells": cells,
           "block_deg": SENSITIVE_BLOCK_DEG, "blocks_fields": ["w", "s", "entries"],
           "blocks": [[w, s, sorted([[r, n] for r, n in blocks[(w, s)].items()], key=lambda x: -x[1])] for w, s in block_list],
           "cell_block": [block_index.get(b, -1) for b in cell_block]}
    tmp = OUT_GRID.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, OUT_GRID)
    print(f"{now()} 🟧 {len(cells):,} cells → {OUT_GRID} ({OUT_GRID.stat().st_size / 1024:,.0f} KB); "
          f"{len(unmatched)} GBIF datasets not in the catalog ({sum(unmatched.values()):,} records, kept as «other»)")
    print(f"{now()} 🛡️ grid without sensitive species at 2 km: {sum(sens_tot.values()):,} records taken out of cell counts; "
          f"{len(g['cells']) - len(cells):,} cells dropped; {len(block_ds)} datasets (≥ {SENSITIVE_DATASET_SHARE:.0%} sensitive) "
          f"in {len(block_list):,} blocks of {SENSITIVE_BLOCK_DEG}°")

# %% 4. Species index → small files for the site
# =============================================================================
# The browser never loads the whole index. Layout:
#   species/meta.json         sizes and dates
#   species/names/n_<xxx>.json  every species with a name word starting with «xxx» (scientific, Spanish or English;
#                             the n_ prefix because «aux», «con», «nul», «prn» are reserved file names on Windows):
#                             [id, scientific name, [Spanish names], [English names], PR records, group, rank, IUCN, [lists], [more]]
#                             names: GBIF's plus step 10's, in display order (Puerto Rican sources first);
#                             more: [[lang, name, source], …] for every name that isn't GBIF's alone
#                             lists: the step-08 lists naming the species (ESA, FWS-SOC, DRNA-6766, PRSWAP-2025)
#                             A search for «coquí» loads names/n_coq.json only.
#   species/sp/<n>.json       per species (id % SP_BUCKETS = n): {"k": GBIF key, "d": [[catalog row, records], …],
#                             "c": [grid cell index, …]} or, for sensitive species, "b": [[w, s], …] 0.1° blocks instead of "c"
#   species/lists.json        ready-made lists (READY_LISTS): {"lists": {code: {"ids": [...], "absent": [names]}}, "rows": {id: name row}}
#   species/words.json        every name word of FUZZY_MIN_LEN+ letters with the records of its most-recorded species:
#                             [[word, records], …]. The site loads it only when a search finds nothing, to offer
#                             «¿Quisiste decir…?» (typo-tolerant search, DECISIONS 2026-12-17 22:58)
import shutil

if not SPX:
    print(f"{now()} ⚠️ no species index: site/data/species not written")
else:
    sp_items = sorted(SPX["species"].items(), key=lambda kv: (-kv[1]["pr_records"], kv[1]["name"] or ""))
    tmpdir = OUT_SPECIES.with_name("species.tmp")
    if tmpdir.exists():
        shutil.rmtree(tmpdir)
    (tmpdir / "names").mkdir(parents=True); (tmpdir / "sp").mkdir()
    names, buckets, n_blocks, vocab = {}, {}, 0, {}
    rows_by_key = {}
    for key, sp in sp_items:
        # id = the GBIF taxon key: stable between builds, so a rebuild rewrites only the files whose species changed
        # (until 2026-12-17 it was the species' rank by records, and one new species shifted every file).
        i = int(key)
        lists = sorted({t["list"] for t in SENS.get(key, {}).get("lists", [])})
        es, en = NAMES.get(key, {}).get("es", sp["es"]), NAMES.get(key, {}).get("en", sp["en"])
        row = [i, sp["name"], es, en, sp["pr_records"], sp["group"], sp["rank"], sp["iucn"], lists, MORE.get(key, [])]
        prefixes = {w[:NAME_PREFIX_LEN] for nm in [sp["name"], *es, *en]
                    for w in norm(nm).split() if len(w) >= NAME_PREFIX_LEN and w not in NAME_SKIP_WORDS}
        rows_by_key[key] = row
        for pre in prefixes:
            names.setdefault(pre, []).append(row)
        for w in {w for nm in [sp["name"], *es, *en] for w in norm(nm).split() if len(w) >= FUZZY_MIN_LEN}:
            vocab[w] = max(vocab.get(w, 0), sp["pr_records"] or 0)
        d = sorted(([gbif_to_row[k], n] for k, n in sp["datasets"].items() if k in gbif_to_row), key=lambda x: -x[1])
        det = {"k": int(key), "d": d}
        if sp["sensitive"] or lists:   # IUCN CR/EN/VU or on a list: which 0.1° blocks, never which ≈ 2 km cells
            blocks = set()
            for ci in sp["cells"]:
                w, s_ = grid_cells_ws[int(ci)]
                blocks.add((round(SENSITIVE_BLOCK_DEG * (w // SENSITIVE_BLOCK_DEG), 1), round(SENSITIVE_BLOCK_DEG * (s_ // SENSITIVE_BLOCK_DEG), 1)))
            det["b"] = sorted(blocks); n_blocks += 1
        else:
            det["c"] = sorted(raw_to_cell[int(c)] for c in sp["cells"] if int(c) in raw_to_cell)   # grid.json positions
        buckets.setdefault(i % SP_BUCKETS, {})[i] = det
    for pre, rows_ in names.items():
        (tmpdir / "names" / f"n_{pre}.json").write_text(json.dumps(rows_, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for b, obj in buckets.items():
        (tmpdir / "sp" / f"{b}.json").write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    meta = {"built": now(), "index_from": spx_files[-1].name, "species": len(sp_items), "name_prefix_len": NAME_PREFIX_LEN, "skip_words": NAME_SKIP_WORDS,
            "fuzzy_min_len": FUZZY_MIN_LEN,
            "buckets": SP_BUCKETS, "grid_deg": SPX["grid_deg"], "sensitive_block_deg": SENSITIVE_BLOCK_DEG,
            "sensitive_from": sens_files[-1].name, "fields_names": ["id", "name", "es", "en", "pr_records", "group", "rank", "iucn", "lists", "more"],
            "names_from": names_files[-1].name if names_files else None}
    (tmpdir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    # Ready-made lists for the list search (Explorar): the conservation lists of step 08, each species as its name row.
    # Species on a list with no GBIF records in Puerto Rico are kept by name (`absent`), so the page can show them.
    ready = {"built": now(), "from": [sens_files[-1].name] + ([inv_files[-1].name] if INV else []), "lists": {}, "rows": {}}
    for code in READY_LISTS:
        on = [(k, v) for k, v in SENS.items() if any(t["list"] == code for t in v["lists"])]
        ids = sorted((int(k) for k, _ in on if k in rows_by_key), key=lambda i: -rows_by_key[str(i)][4])
        absent = sorted(v["name"] for k, v in on if k not in rows_by_key)
        ready["lists"][code] = {"ids": ids, "absent": absent}
        for i in ids:
            ready["rows"][str(i)] = rows_by_key[str(i)]
    if INV:
        on = INV["species"]
        ids = sorted((int(k) for k in on if k in rows_by_key), key=lambda i: -rows_by_key[str(i)][4])
        absent = sorted({v["name"] for k, v in on.items() if k not in rows_by_key} | set(INV["listed_without_species"]))
        ready["lists"][INVASIVE_LIST] = {"ids": ids, "absent": absent}
        for i in ids:
            ready["rows"][str(i)] = rows_by_key[str(i)]
        print(f"{now()} 🌵 ready list {INVASIVE_LIST}: {len(ids)} species with records, {len(absent)} without: {absent}")
    (tmpdir / "lists.json").write_text(json.dumps(ready, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (tmpdir / "words.json").write_text(json.dumps(sorted(vocab.items()), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # Swap the new folder in whole, so the site never sees a half-written index.
    old = OUT_SPECIES.with_name("species.old")
    if OUT_SPECIES.exists():
        os.replace(OUT_SPECIES, old)
    os.replace(tmpdir, OUT_SPECIES)
    if old.exists():
        shutil.rmtree(old)   # the previous build of these generated files (rebuildable; history is in git)
    sizes = sorted(f.stat().st_size for f in (OUT_SPECIES / "names").glob("*.json"))
    bsizes = sorted(f.stat().st_size for f in (OUT_SPECIES / "sp").glob("*.json"))
    total = sum(f.stat().st_size for f in OUT_SPECIES.rglob("*.json"))
    print(f"{now()} 🔤 {len(sp_items):,} species → {OUT_SPECIES}: {len(sizes)} name files (median {sizes[len(sizes) // 2] / 1024:,.0f} KB, "
          f"largest {sizes[-1] / 1024:,.0f} KB), {len(bsizes)} detail files (median {bsizes[len(bsizes) // 2] / 1024:,.0f} KB, "
          f"largest {bsizes[-1] / 1024:,.0f} KB); total {total / 1024 / 1024:,.1f} MB; {n_blocks:,} sensitive species generalised to {SENSITIVE_BLOCK_DEG}°")

# %% 5. Vacíos y metas → vacios.json
# =============================================================================
# Where: every cell of the zone was asked in step 06 (records with coordinates, any country code);
#        a cell asked with 0 records is a gap. Kept as its south-west corner.
# When:  per grid cell (same order as grid.json), the last year with a dated record; null = no dated record
#        (never a made-up year). Records with no year are counted apart.
# What:  per taxon group: records with coordinates in the grid, species (index), species with a Spanish
#        GBIF name, species with an IUCN assessment (not NE / unknown), threatened (CR, EN, VU), datasets.
years_files = sorted(YEARS_DIR.glob("years_*.json"))
if not (grids and years_files and SPX):
    print(f"{now()} ⚠️ vacios.json not written: needs steps 06, 07 and 09")
else:
    raw_grid = RAW_GRID_DIR / grids[-1].stem.removeprefix("grid_") / "cells.jsonl"
    asked = [json.loads(l) for l in raw_grid.read_text(encoding="utf-8").splitlines() if l.strip()]
    empty = [[round(c["w"], 5), round(c["s"], 5)] for c in asked if c["count"] == 0]
    Y = json.loads(years_files[-1].read_text(encoding="utf-8"))
    assert Y["grid_from"] == grids[-1].name, f"years file is from {Y['grid_from']}, grid is {grids[-1].name}: rerun step 09"
    last, by_year, no_year = [], {}, 0
    for i, c in enumerate(g["cells"]):
        yc = Y["cells"][c["cell"]]
        ys = [int(y) for y in yc["years"]]
        if i in raw_to_cell:   # per cell: only the cells grid.json keeps, in its order
            last.append(max(ys) if ys else None)
        for y, n in yc["years"].items():   # totals by year: every cell (they say nothing about where)
            by_year[int(y)] = by_year.get(int(y), 0) + n
        no_year += yc["no_year"]
    gi = {grp: i for i, grp in enumerate(g["groups"])}
    taxa_i = FIELDS.index("taxa")
    groups_out = []
    for grp in g["groups"]:
        sp = [x | {"more_es": bool(NAMES.get(k, {}).get("es"))} for k, x in SPX["species"].items() if x["group"] == grp]
        groups_out.append({"group": grp,
                           "records": sum(c["groups"][gi[grp]] for c in g["cells"]),
                           "species": len(sp),
                           "species_es": sum(bool(x["es"]) or x["more_es"] for x in sp),   # GBIF's or step 10's
                           "species_iucn": sum(x["iucn"] not in (None, "NE") for x in sp),
                           "threatened": sum(bool(x["sensitive"]) for x in sp),
                           "datasets": sum(grp in r[taxa_i] for r in rows)})
    vac = {"built": now(), "grid_from": grids[-1].name, "years_from": years_files[-1].name, "species_from": spx_files[-1].name,
           "grid_deg": g["grid_deg"], "crs": g["crs"], "zone_cells": len(asked), "cells_with_records": len(g["cells"]),
           "empty": empty, "recent_from_year": RECENT_FROM_YEAR, "last_year": last,
           "by_year": dict(sorted(by_year.items())), "no_year_records": no_year, "groups": groups_out}
    tmp = OUT_VACIOS.with_suffix(".tmp")
    tmp.write_text(json.dumps(vac, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, OUT_VACIOS)
    dated = [y for y in last if y is not None]
    print(f"{now()} 🕳️ vacios.json ({OUT_VACIOS.stat().st_size / 1024:,.0f} KB): {len(empty):,} of {len(asked):,} cells without records; "
          f"{sum(y < RECENT_FROM_YEAR for y in dated):,} cells last recorded before {RECENT_FROM_YEAR}; {no_year:,} records with no year")
# %% 6. Named places for the search box → lugares.json (decision 2026-12-17)
# =============================================================================
# Barrios, protected areas and named natural features (bays, cays, beaches, swamps…) from step 01's gazetteer. Each
# place carries the grid.json cells it touches, so choosing it in the search works like choosing a municipio, and a
# light outline (or its point and radius) to draw. Grid cells and places are both EPSG:4326: touching is a
# topological test, so degrees are fine here.
import shapely

if not GAZETTEER.exists() or not OUT_GRID.exists():
    print(f"{now()} ⚠️ no gazetteer ({GAZETTEER}) or grid.json: run step 01 (and 06). lugares.json not written")
else:
    gz = json.loads(GAZETTEER.read_text(encoding="utf-8"))
    G = json.loads(OUT_GRID.read_text(encoding="utf-8"))
    d = G["grid_deg"]
    boxes = [shapely.box(c[0], c[1], c[0] + d, c[1] + d) for c in G["cells"]]
    tree = shapely.STRtree(boxes)
    rnd = lambda v: round(v, PLACE_DECIMALS)
    places, no_cells = [], 0
    for f in gz["features"]:
        pr_ = f["properties"]
        geom = shapely.geometry.shape(f["geometry"])
        cells = sorted(int(i) for i in tree.query(geom, predicate="intersects"))   # empty = no GBIF records there (not zero cells asked)
        no_cells += not cells
        w, s_, e, n = geom.bounds
        if pr_.get("radius_km") is not None:
            shape = [rnd(pr_["lon"]), rnd(pr_["lat"]), pr_["radius_km"]]
        else:
            simple = geom.simplify(PLACE_OUTLINE_DEG, preserve_topology=True)
            polys = shapely.get_parts(simple)   # a Polygon, a MultiPolygon, or a collection left by the land clip (lines dropped)
            polys = [q for g in polys for q in (shapely.get_parts(g) if g.geom_type != "Polygon" else [g]) if q.geom_type == "Polygon" and not q.is_empty]
            shape = [[[rnd(x), rnd(y)] for x, y in q.exterior.coords] for q in polys]   # outer rings only: drawn as a line, holes don't change it
        places.append([pr_["name"], pr_["kind"], pr_["municipio"] or "", [rnd(w), rnd(s_), rnd(e), rnd(n)], cells, shape])
    places.sort(key=lambda r: (r[1], r[0]))
    out = {"built": now(), "fields": ["name", "kind", "municipio", "bbox", "cells", "shape"],
           "sources": {"barrio": "US Census Bureau, TIGER/Line 2024, county subdivisions of Puerto Rico (public domain)",
                       "protected": "USGS Gap Analysis Project, PAD-US 4.1 (2024), https://doi.org/10.5066/P96WBCHS (public domain)",
                       "gnis": "USGS Geographic Names Information System, domestic names for Puerto Rico, 2026-11-02 (public domain)"},
           "places": places}
    tmp = OUT_PLACES.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, OUT_PLACES)
    kinds = {}
    for r in places: kinds[r[1]] = kinds.get(r[1], 0) + 1
    print(f"{now()} 📍 lugares.json ({OUT_PLACES.stat().st_size / 1024:,.0f} KB): {len(places):,} places {kinds}; {no_cells:,} touch no cell with records")

# %% 7. Island-wide layers → capas.json (decision 2026-12-18)
# =============================================================================
# The layers are kept by hand in catalog/layers.yaml (checked by .github/scripts/check_catalog.py); this copies
# them for the page as they are. One thing is added: "entry", the catalog entry with the same DOI, if any, so the
# page can say the layer is also a dataset on Explorar. Nothing is filled in: a field the file leaves out stays out
# (a missing licence shows as «no indicada» on the page).
import yaml

layers = yaml.safe_load(LAYERS.read_text(encoding="utf-8"))["layers"]
by_doi = {e["doi"]: e["entry_id"] for e in entries if e.get("doi")}
for L in layers:
    L["checked"] = str(L["checked"])   # YAML reads 2026-12-18 as a date
    L["entry"] = by_doi.get(L.get("doi"))
out = {"built": now(), "layers": layers}
tmp = OUT_LAYERS.with_suffix(".tmp")
tmp.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
os.replace(tmp, OUT_LAYERS)
print(f"{now()} 🗺️ capas.json ({OUT_LAYERS.stat().st_size / 1024:,.0f} KB): {len(layers)} layers, "
      f"{sum(1 for L in layers if L.get('code'))} with clip code, {sum(1 for L in layers if L['entry'])} also catalog entries, "
      f"{sum(1 for L in layers if not L.get('licence'))} with no licence stated")

print(f"{now()} ✅ done")
