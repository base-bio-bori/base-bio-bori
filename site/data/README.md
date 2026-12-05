# site/data — files served by the site

Small, derived, display-only files. Rebuild the map layers with `uv run scripts/01_prepare_boundaries.py`
and the catalog file with `uv run scripts/06_build_site_data.py`.

| File | Contents | Features | CRS |
|---|---|---|---|
| `pr_municipios.geojson` | The 78 municipios of Puerto Rico, simplified as a coverage (shared borders stay identical) | 78 (91 polygon parts) | EPSG:4326 (WGS84) |
| `pr_costa.geojson` | Dissolved outline of the whole archipelago | 1 | EPSG:4326 |
| `catalog.json` | Compact copy of `catalog/datasets.jsonl` for the Explorar page (see below) | 1,833 entries (2026-12-05) | boxes in EPSG:4326 |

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
(data dictionary in `catalog/README.md`). Written by `scripts/06_build_site_data.py`.

Layout: `{"built": "<YYYY-MM-DD HH:MM:SS AST>", "rules_version": "…", "fields": [...], "entries": [[...], ...]}`.
Each entry is an array in the order of `fields` (about half the size of objects).

| Field | Type | Meaning | Missing value |
|---|---|---|---|
| `id` | text | `entry_id` of the catalog | never missing |
| `title`, `url` | text | Title; DOI link or landing page | never missing |
| `repo` | text | `home_repository` | never missing |
| `scope` | text | `puerto_rico`, `regional`, `global`, `unknown` | never missing |
| `box` | array | Extent `[w, s, e, n]`, decimal degrees WGS84, 3 decimals | `null` = extent unknown |
| `place_ok` | boolean | The box is known, does not cross the antimeridian and is at most 60° wide, so it says where in Puerto Rico the data are. When a place is picked, only these entries are listed; the others still go in the download if they match the other filters | never missing |
| `taxa`, `types`, `flags` | list | `taxon_groups`, `data_types`, `flags` of the catalog | `[]` = no tag found (not "none of these") |
| `years` | array | `[first, last]` year of the temporal coverage; else the publication year twice | `[null, null]` = no year given |
| `published` | integer | Publication year, for the suggested citation | `null` = not given (the citation says «s. f.») |
| `pr_records` | integer | The larger of `pr_records_in_gbif` and `pr_georeferenced_records_in_gbif` | `null` = not in GBIF (never 0) |
| `menor` | boolean | «Menor» tier | `null` = count unknown |
| `licence` | text | Short licence label or verbatim text; `varias` for several | `no indicada` = none stated (not "free to use") |
| `authors`, `keywords` | text | Trimmed to 160 and 200 characters | `""` = not given |
| `series` | text | `series_title` | `null` = not part of a series |
| `link` | text | `link_status` | never missing |
