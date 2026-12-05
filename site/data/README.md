# site/data — map layers served by the site

Small, derived, display-only layers. Rebuild them with `uv run scripts/01_prepare_boundaries.py`.

| File | Contents | Features | CRS |
|---|---|---|---|
| `pr_municipios.geojson` | The 78 municipios of Puerto Rico, simplified as a coverage (shared borders stay identical) | 78 (91 polygon parts) | EPSG:4326 (WGS84) |
| `pr_costa.geojson` | Dissolved outline of the whole archipelago | 1 | EPSG:4326 |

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
