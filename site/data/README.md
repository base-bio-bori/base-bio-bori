# site/data — files served by the site

Small, derived, display-only files. Rebuild the map layers with `uv run scripts/01_prepare_boundaries.py`
and the catalog and grid files with `uv run scripts/11_build_site_data.py` (after steps 03, 06, 07, 08, 09 and 10).

| File | Contents | Features | CRS |
|---|---|---|---|
| `pr_municipios.geojson` | The 78 municipios of Puerto Rico, simplified as a coverage (shared borders stay identical) | 78 (91 polygon parts) | EPSG:4326 (WGS84) |
| `pr_costa.geojson` | Dissolved outline of the whole archipelago | 1 | EPSG:4326 |
| `catalog.json` | Compact copy of `catalog/datasets.jsonl` for the homepage and Explorar (see below) | 1,833 entries (2026-12-05) | boxes in EPSG:4326 |
| `sinonimos.json` | Search term groups, Spanish ↔ English ↔ scientific (see below). Hand-written | 59 groups | — |
| `grid.json` | GBIF records with coordinates per ≈ 2 km cell, by taxon group and by catalog entry (see below) | cells with records | EPSG:4326 |
| `vacios.json` | The numbers behind Vacíos y metas: cells without records, last year per cell, records per year, numbers per group (see below) | one object | corners in EPSG:4326 |
| `species/` | The species index, cut into small files so a search loads only a slice (see below) | 23,239 species (GBIF, 2026-12-05); 2,883 name files (median 1 KB, largest 113 KB), 128 detail files (≈ 26 KB); 15.4 MB in all | cells as indexes into `grid.json`; blocks in EPSG:4326 |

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
(data dictionary in `catalog/README.md`). Written by `scripts/11_build_site_data.py`.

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
| `taxa` | list | Taxon groups. GBIF entries: from their own Puerto Rico records (species index, step 07): a group counts when it has at least 10 of the dataset's records with a species, or at least 1% of them. Other entries: `taxon_groups` of the catalog (from keywords) | `[]` = no group found (not "none of these") |
| `taxa_from` | text | `registros` (from records, step 07) or `palabras` (from keywords, step 03) | never missing |
| `types`, `flags` | list | `data_types`, `flags` of the catalog | `[]` = no tag found (not "none of these") |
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
Written by `scripts/11_build_site_data.py` from `D:\basebiobori_data\derived\gbif_grid\grid_<date>.json`
(see the README there for the method and caveats).

Layout: `{"built", "grid_from", "gbif_asked_between", "grid_deg", "crs", "groups", "group_records", "fields", "cells": [[...], ...],
"block_deg", "blocks_fields", "blocks": [[...], ...], "cell_block": [...]}`.

**Sensitive species are not in the 2 km cells** (AGENTS.md rule 3; DECISIONS 2026-12-17 20:29). Sensitive = IUCN CR/EN/VU
or on a step-08 list (665 species in the 2026-12-17 build). So:
- each cell's `total` and `groups` leave out their records (from the species index, step 07). A cell left with no
  records is dropped (90 cells in the 2026-12-17 build);
- GBIF datasets with ≥ 25 % of their Puerto Rico species records from sensitive species (`SENSITIVE_DATASET_SHARE` in
  step 11; 190 datasets) are not in the cells' `entries` at all: they are in `blocks`, by 0.1° block (≈ 10 km);
- `group_records`: records per group over the whole grid **including** sensitive species (they say nothing about where).
  Use these for island-wide totals; summing the cells gives less.
Datasets under 25 % (eBird is ≈ 21 %) stay in the cells with all their records: a cell's count for a dataset with many
species doesn't say which species. A small dataset with one sensitive record among a few others still shows its cells;
that residual risk is accepted (see DECISIONS).

| Field (per cell) | Type | Meaning |
|---|---|---|
| `w`, `s` | number | South-west corner, degrees WGS84; the cell is `grid_deg` (0.02°) square |
| `total` | integer | GBIF records with coordinates in the cell |
| `groups` | list | Counts by taxon group, in the order of `groups`. «Peces» is approximate (bony fish have no class in GBIF) |
| `entries` | list | `[row in catalog.json, records]` for each catalog entry with records in the cell |
| `other` | integer | Records from GBIF datasets not in the catalog (edge cells reach a little past the zone) |

| Field | Type | Meaning |
|---|---|---|
| `blocks` | list | `[w, s, entries]` per 0.1° block: south-west corner (degrees WGS84) and `[row in catalog.json, records]` for the mostly-sensitive datasets in it |
| `cell_block` | list | For each cell (same order as `cells`), the index in `blocks` of the block holding it; `-1` = its block has no such datasets. Explorar uses it to count block datasets in a chosen place |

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

## `species/`
Written by `scripts/11_build_site_data.py` from `D:\basebiobori_data\derived\gbif_species\species_<date>.json`
(step 07) and `D:\basebiobori_data\derived\sensitive_lists\sensitive_<date>.json` (step 08). Rebuilt whole and
swapped in at once. Counts only; no record or coordinate is copied.
- `meta.json`: build time, source files (`index_from`, `sensitive_from`), number of species, `name_prefix_len` (3),
  `skip_words`, `fuzzy_min_len` (4), `buckets` (128), `grid_deg`, `sensitive_block_deg` (0.1) and the field names of the name files.
- `names/n_<xxx>.json`: every species with a word starting with `xxx` in its scientific, Spanish or English
  name (lowercase, no accents). Rows `[id, scientific name, [Spanish names], [English names], pr_records,
  group, rank, iucn, [lists], [more]]`, most records first. A species is in several files (one per first-three-letters of each
  name word). Filler words (`skip_words`: de, del, la, of, the…) get no file; the site never looks one up. The `n_` prefix is there because `aux`, `con`, `nul` and `prn` are reserved file names on Windows. `id` is the species' place in this build (most records first); it changes between builds,
  so links use the GBIF key and the name.
  - `pr_records`: GBIF records with country = PR, summed over the catalog's GBIF datasets.
  - `group`: site taxon group, as in `grid.json`; `null` = Chromista or not placed (never guessed).
  - `iucn`: IUCN Red List code as GBIF gives it (`LC`, `NT`, `VU`, `EN`, `CR`, `DD`…); `null` = not assessed
    or not known to GBIF (not "least concern").
  - `lists`: the conservation lists naming the species (step 08): `ESA`, `FWS-SOC`, `DRNA-6766`, `PRSWAP-2025`;
    `[]` = none of them (it may still be sensitive through its IUCN category).
  - Spanish and English names: GBIF's vernacular names (up to 6 per language, step 07) plus step 10's (Puerto Rican
    documents, eBird and iNaturalist), in the order the site shows them: names from a named source first (DRNA, Little &
    Woodbury 1980, Sea Grant 2011, Dennis 2000, eBird, iNaturalist names tagged Puerto Rico), then GBIF's, then
    iNaturalist's other names. Names differing only in accents or capitals are one name (the accented spelling is
    kept). `[]` = no name from any source.
  - `more`: `[[lang, name, source], …]` for each name that isn't GBIF's alone; `source` is `DRNA 2007`, `DRNA 2008`,
    `DRNA 2007 (crustáceos)`, `Little y Woodbury 1980`, `Sea Grant 2011`, `Dennis 2000 (Erdman 1983)`,
    `eBird (Puerto Rico)`, `eBird`, `iNaturalist (Puerto Rico)` or `iNaturalist`. A name with no entry here is GBIF's.
    Names from eBird are under eBird's terms (non-commercial use, credit eBird.org), not CC0.
    `meta.json` `names_from` names the step-10 file used.
- `words.json`: `[[word, records], …]`, every word of 4+ letters (`meta.json` `fuzzy_min_len`) in any scientific,
  Spanish or English name, lowercase without accents, with the GBIF records in Puerto Rico of the most-recorded species
  using it. Read only by the typo-tolerant search («¿Quisiste decir…?»), on the first search that finds nothing.
- `sp/<n>.json`: details by `id % 128`: `{"<id>": {"k": GBIF taxon key, "d": [[catalog row, records], …],
  "c": [grid cell index, …]}}`. Catalog rows are positions in `catalog.json` `entries`; cell indexes are
  positions in `grid.json` `cells` (as written, after empty cells are dropped).
  - **Sensitive species (IUCN CR, EN, VU, or any entry in `lists`; 665 in the 2026-12-17 build):** no `c`;
    instead `"b": [[w, s], …]`, the south-west corners of the 0.1° blocks (≈ 10 km) holding their cells
    (AGENTS.md rule 3).
  - A species with records in Puerto Rico but none with coordinates in the grid has `"c": []`.

## `vacios.json`
Written by `scripts/11_build_site_data.py` (section 5) from the record grid (step 06, including its raw file of
every cell asked), the record years (step 09) and the species index (step 07). Counts only.
- `zone_cells`: cells of ≈ 2 km (0.02°) touching the Puerto Rico zone that GBIF was asked about; `cells_with_records`.
- `empty`: `[w, s]` south-west corners (EPSG:4326, degrees) of the cells asked that have **no** GBIF record with
  coordinates. "No record in GBIF", not "nothing lives there".
- `last_year`: one value per cell of `grid.json`, same order: the year of the latest dated record. `null` = the cell's
  records have no year (never a made-up year).
- `recent_from_year`: 2018, the first full year after Hurricane María (20 September 2017).
- `by_year`: records with coordinates in the grid, summed per year. `no_year_records`: records with no year.
- `groups`: per taxon group (order of `grid.json` `groups`): `records` (with coordinates in the grid), `species`
  (species index), `species_es` (with a Spanish GBIF name), `species_iucn` (IUCN category other than NE / unknown),
  `threatened` (CR, EN, VU), `datasets` (catalog entries tagged with the group).
- `grid_from`, `years_from`, `species_from`: the source files. The years must come from the same grid (step 11
  stops otherwise).
