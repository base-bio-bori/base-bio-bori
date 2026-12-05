# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "tzdata==2026.6",   # Windows has no system time-zone database; needed for America/Puerto_Rico timestamps
# ]
# ///
# =============================================================================
# 06_build_site_data.py
# Purpose : Write the small catalog file the website loads in the browser: one compact
#           record per catalog entry, with only what the Explorar page needs to list,
#           filter (text, taxon group, data type, place) and cite. The full catalog stays
#           in catalog/datasets.jsonl; this is a derived copy for display.
# Inputs  : catalog/datasets.jsonl (step 03)
# Outputs : site/data/catalog.json   {"built": …, "rules_version": …, "fields": […], "entries": [[…], …]}
#           Rows are arrays in the order of "fields" (about half the size of objects).
# Run     : uv run scripts/06_build_site_data.py    (after step 03)
# =============================================================================

# %% ⚙️ Settings
# =============================================================================
MAX_KEYWORDS = 200             # characters of keywords kept for text search
MAX_AUTHORS = 160              # characters of authors kept for the suggested citation
# An extent wider than this (degrees of longitude) says nothing about WHERE in Puerto Rico the data
# are (world collections, ocean basins). The site treats such entries like «extent unknown»:
# hidden when a place is picked, still included in the download (decision 2026-12-05).
PLACE_MAX_WIDTH_DEG = 60       # same threshold step 03 uses for "global"

# %% 📁 Paths (anchored to the project root, not the working directory)
# =============================================================================
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CATALOG = PROJECT_ROOT / "catalog" / "datasets.jsonl"
OUT = PROJECT_ROOT / "site" / "data" / "catalog.json"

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


FIELDS = ["id", "title", "url", "repo", "scope", "box", "place_ok", "taxa", "types", "flags",
          "years", "published", "pr_records", "menor", "licence", "authors", "keywords", "series", "link"]
entries = [json.loads(l) for l in CATALOG.read_text(encoding="utf-8").splitlines() if l.strip()]
rows = []
for e in entries:
    x = e.get("extent")
    box = [round(x["w"], 3), round(x["s"], 3), round(x["e"], 3), round(x["n"], 3)] if x else None
    # place_ok: the extent is known AND narrow enough to say where in Puerto Rico the data are.
    # Antimeridian boxes (w > e) are wide by definition (see step 03, box_of).
    place_ok = bool(box) and box[0] <= box[2] and (box[2] - box[0]) <= PLACE_MAX_WIDTH_DEG
    counts = [c for c in (e.get("pr_records_in_gbif"), e.get("pr_georeferenced_records_in_gbif")) if c is not None]
    rows.append([
        e["entry_id"], e["title"], e["url"], e["home_repository"], e["scope"], box, place_ok,
        e.get("taxon_groups") or [], e.get("data_types") or [], e.get("flags") or [],
        # published: the year for the suggested citation (not the coverage years, which say when the data were collected)
        years(e), (int(m.group(0)) if (m := re.match(r"\d{4}", str(e.get("published") or ""))) else None),
        max(counts) if counts else None, e.get("menor"), licence(e),
        text(e.get("authors"))[:MAX_AUTHORS], text(e.get("keywords"))[:MAX_KEYWORDS],
        e.get("series_title"), e.get("link_status"),
    ])

# %% 2. Write atomically and report
# =============================================================================
rules = sorted({e.get("rules_version") for e in entries})
payload = {"built": now(), "rules_version": rules[0] if len(rules) == 1 else rules, "fields": FIELDS, "entries": rows}
OUT.parent.mkdir(parents=True, exist_ok=True)
tmp = OUT.with_suffix(".tmp")
tmp.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
os.replace(tmp, OUT)
print(f"{now()} 🌐 {len(rows):,} entries → {OUT} ({OUT.stat().st_size / 1024:,.0f} KB); "
      f"place-filterable {sum(r[FIELDS.index('place_ok')] for r in rows):,}, not ({sum(not r[FIELDS.index('place_ok')] for r in rows):,}: extent unknown or wider than {PLACE_MAX_WIDTH_DEG}°)")
print(f"{now()} ✅ done")
