# site/data — files served by the site

Small, derived, display-only files. Rebuild the map layers with `uv run scripts/01_prepare_boundaries.py`
and the catalog and grid files with `uv run scripts/07_build_site_data.py` (after steps 03 and 06).

| File | Contents | Features | CRS |
|---|---|---|---|
| `pr_municipios.geojson` | The 78 municipios of Puerto Rico, simplified as a coverage (shared borders stay identical) | 78 (91 polygon parts) | EPSG:4326 (WGS84) |
| `pr_costa.geojson` | Dissolved outline of the whole archipelago | 1 | EPSG:4326 |
| `catalog.json` | Compact copy of `catalog/datasets.jsonl` for the homepage and Explorar (see below) | 1,833 entries (2026-12-05) | boxes in EPSG:4326 |
| `sinonimos.json` | Search term groups, Spanish ↔ English ↔ scientific (see below). Hand-written | 63 groups | — |
| `grid.json` | GBIF records with coordinates per ≈ 2 km cell, by taxon group and by catalog entry (see below) | cells with records | EPSG:4326 |

## Fields (`pr_municipios.geojson`)
| Field | Type | Meaning | Nodata |
|---|---|---|---|
| `geoid` | text | Census GEOID: `72` + 3-digit municipio code (e.g. `72097` = Mayagüez) | none |
| `municipio` | text | Official municipio name, with Spanish accents | none |

## Coverage: the whole archipelago
- Included: Isla Grande, Vieques and Culebra (each its own municipio), Mona and Desecheo
  (part of Mayagüez), Caja de Muertos (part of Ponce), and the cays.
- **Caveat:** Isla Monito (≈0.15 km²) is not in the Census 1:500k source, so it is
  missing here.
- Extent: longitude −67.945 to −65.221, latitude 17.883 to 18.516.

## Processing
1. Source: US Census Bureau cartographic boundary file, counties, 1:500k, 2024
   (`cb_2024_us_county_500k`). Public domain. The raw copy is outside the repo, at
   `D:\basebiobori_data\raw\census_cb_2024\`.
2. Kept `STATEFP = "72"` (78 rows).
3. Reprojected to EPSG:32161 (NAD83 / Puerto Rico & Virgin Is.).
4. `shapely.coverage_simplify` at 50 m. Island parts 91 → 91; land area unchanged
   (8,927.9 km², as computed from this generalised shoreline).
5. Reprojected to EPSG:4326. The NAD83 → WGS84 datum shift here is about 1 m.
6. Coordinates rounded to 5 decimals (≈1 m).

**For display only.** These are not legal boundaries.

## `catalog.json`
A derived copy of the catalog, for display. The source of truth is `catalog/datasets.jsonl`
(data dictionary in `catalog/README.md`). Written by `scripts/07_build_site_data.py`.

Layout: `{"built": "<YYYY-MM-DD HH:MM:SS AST>", "rules_version": "…", "fields": [...], "entries": [[...], ...]}`.
Each entry is an array in the order of `fields` (about half the size of objects).

| Field | Type | Meaning | Missing value |
|---|---|---|---|
| `id` | text | `entry_id` of the catalog | never missing |
| `title`, `url` | text | Title; DOI link or landing page | never missing |
| `repo` | text | `home_repository` | never missing |
| `scope` | text | `puerto_rico`, `regional`, `global`, `unknown` | never missing |
| `box` | array | Extent `[w, s, e, n]`, decimal degrees WGS84, 3 decimals | `null` = extent unknown |
| `coverage` | text | From the box width: `sitio` (< 1°: a site or a stretch of coast), `isla` (1–5°: the island or archipelago), `amplio` (wider, crossing the antimeridian, or no box: the extent doesn't say where in Puerto Rico the data are) | never missing |
| `gbif` | boolean | The dataset is (also) in GBIF, so the record grid can place its records | never missing |
| `gbif_keys` | list | GBIF dataset keys of the entry (usually one); the species search matches GBIF's answers to entries with them | `[]` = not in GBIF |
| `taxa`, `types`, `flags` | list | `taxon_groups`, `data_types`, `flags` of the catalog | `[]` = no tag found (not "none of these") |
| `years` | array | `[first, last]` year of the temporal coverage; else the publication year twice | `[null, null]` = no year given |
| `published` | integer | Publication year, for the suggested citation | `null` = not given (the citation says «s. f.») |
| `pr_records` | integer | The larger of `pr_records_in_gbif` and `pr_georeferenced_records_in_gbif` | `null` = not in GBIF (never 0) |
| `menor` | boolean | «Menor» tier | `null` = count unknown |
| `licence` | text | Short licence label or verbatim text; `varias` for several | `no indicada` = none stated (not "free to use") |
| `authors`, `keywords` | text | Trimmed to 160 and 200 characters | `""` = not given |
| `series` | text | `series_title` | `null` = not part of a series |
| `link` | text | `link_status` | never missing |

## `grid.json`
The GBIF record grid (step 06) with each cell's GBIF datasets pointed at rows of `catalog.json`.
Written by `scripts/07_build_site_data.py` from `D:\basebiobori_data\derived\gbif_grid\grid_<date>.json`
(see the README there for the method and caveats).

Layout: `{"built", "grid_from", "gbif_asked_between", "grid_deg", "crs", "groups", "fields", "cells": [[...], ...]}`.

| Field (per cell) | Type | Meaning |
|---|---|---|
| `w`, `s` | number | South-west corner, degrees WGS84; the cell is `grid_deg` (0.02°) square |
| `total` | integer | GBIF records with coordinates in the cell |
| `groups` | list | Counts by taxon group, in the order of `groups`. «Peces» is approximate (bony fish have no class in GBIF) |
| `entries` | list | `[row in catalog.json, records]` for each catalog entry with records in the cell |
| `other` | integer | Records from GBIF datasets not in the catalog (edge cells reach a little past the zone) |

Cells with no records are left out; every cell touching the zone was asked, so a missing cell means 0
records with coordinates. **GBIF only:** records in other repositories are not in the grid.

## `sinonimos.json`
Hand-written by the project (not derived from any dataset). Catalog metadata is mostly in English, so the
Explorar search expands each word typed through these groups: «pájaro» also finds `bird*`, `ave`, `avian`…,
and «bird» also finds `pájaro*`.
- `groups`: lists of terms, lowercase, without accents. A trailing `*` means "starts with"
  (`bird*` = bird, birds, birding); no `*` means the whole word. Terms with a space are phrases.
- `stop`: filler words the search ignores (`de`, `la`, `especies`, `data`…), so «especies invasoras»
  searches «invasoras».
- Place names are left out on purpose: municipio names are recognised separately (they select the place
  on the map), and «culebra» is a municipio before it is a snake.
- Add terms freely; keep each group to one meaning, or a search will bring in unrelated datasets.
