# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "geopandas==1.2.1",
#   "shapely==2.2.0",
#   "pyogrio==0.13.0",
#   "pyproj",
# ]
# ///
# =============================================================================
# 01_prepare_boundaries.py
# Purpose : Build the light-weight municipality and coastline layers the site's map
#           draws, for the WHOLE archipelago (Isla Grande, Vieques, Culebra, Mona,
#           Desecheo, Caja de Muertos and the cays).
# Inputs  : US Census cartographic boundary file, counties, 1:500k, 2024
#           (cb_2024_us_county_500k.shp; public domain). Puerto Rico's 78 municipios
#           are the county-equivalents with STATEFP = "72".
#           Raw download lives OUTSIDE the repo (see RAW_DIR below).
#           NOAA Office of Coast Survey, US maritime limits and boundaries (lines; public
#           domain), for the US Caribbean EEZ outline.
# Outputs : site/data/pr_municipios.geojson  78 municipios, EPSG:4326 (for the map)
#           site/data/pr_costa.geojson       dissolved archipelago outline, EPSG:4326 (for the map)
#           D:\basebiobori_data\derived\boundaries\screening_zones.gpkg, EPSG:4326, used by
#           Phase 2 screening to decide whether a dataset's extent reaches Puerto Rico:
#             pr_zone          Puerto Rico land + ZONE_DISTANCE_NM of sea
#             usvi_zone        US Virgin Islands land + the same distance
#             us_caribbean_eez joint PR + USVI EEZ (NOAA draws no line between them)
#           D:\basebiobori_data\derived\boundaries\pr_zone_gbif.wkt, EPSG:4326: the PR zone,
#             grown by GBIF_WKT_TOLERANCE_M then simplified, short enough for a GBIF
#             occurrence search URL (step 02 asks GBIF which datasets have points in it)
# Run     : uv run scripts/01_prepare_boundaries.py
# =============================================================================

# %% ⚙️ Settings
# =============================================================================
SIMPLIFY_TOLERANCE_M = 50      # max deviation in metres; 25 m only cut vertices 6 % (source is already 1:500k). 50 m is under 2 px at municipio zoom
COORD_DECIMALS = 5             # 5 decimals ≈ 1 m at 18° N; enough for display, keeps files small
WORK_CRS = "EPSG:32161"        # NAD83 / Puerto Rico & Virgin Is. (metres); simplification needs a projected CRS
WEB_CRS = "EPSG:4326"          # what MapLibre expects (GeoJSON spec)
MIN_EXPECTED_MUNICIPIOS = 78
ZONE_DISTANCE_NM = 9           # 9 nmi = 3 marine leagues, Puerto Rico's jurisdiction over its submerged lands (48 U.S.C. § 749, as amended by Pub. L. 96-205 in 1980: «three marine leagues» from the coastline of Puerto Rico and the adjacent islands; verified 2026-12-17). Chosen by the user over 12 nmi to limit overlap with the USVI
NM_TO_M = 1852                 # international nautical mile
USVI_STATEFP = "78"
GBIF_WKT_TOLERANCE_M = 1000    # GBIF search polygon: grow then simplify by this much (errs outward, never inward)
OVERWRITE = True               # False = skip if the outputs already exist

# %% 📁 Paths (anchored to the project root, not the working directory)
# =============================================================================
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = Path(r"D:\basebiobori_data\raw\census_cb_2024\cb_2024_us_county_500k")
RAW_SHP = RAW_DIR / "cb_2024_us_county_500k.shp"
OUT_DIR = PROJECT_ROOT / "site" / "data"
OUT_MUNI = OUT_DIR / "pr_municipios.geojson"
OUT_COAST = OUT_DIR / "pr_costa.geojson"
NOAA_SHP = Path(r"D:\basebiobori_data\raw\noaa_maritime_limits\unzipped\USMaritimeLimitsNBoundaries.shp")
NOAA_REGION = "Puerto Rico and U.S. Virgin Islands"
DERIVED_DIR = Path(r"D:\basebiobori_data\derived\boundaries")   # derived pipeline files live outside the repo
OUT_ZONES = DERIVED_DIR / "screening_zones.gpkg"
OUT_GBIF_WKT = DERIVED_DIR / "pr_zone_gbif.wkt"

# %% 1. Load and check
# =============================================================================
import os
from datetime import datetime
from zoneinfo import ZoneInfo

import geopandas as gpd
import shapely


def now() -> str:
    return datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%Y-%m-%d %H:%M:%S %Z")


if not OVERWRITE and OUT_MUNI.exists() and OUT_COAST.exists() and OUT_ZONES.exists():
    print(f"{now()} ⏭️  outputs exist and OVERWRITE=False; nothing to do")
    raise SystemExit(0)

counties = gpd.read_file(RAW_SHP)
print(f"{now()} 📥 read {len(counties):,} US counties; CRS = {counties.crs.to_string()}")

# Keep Puerto Rico only (STATEFP 72). This is an explicit, intended row filter.
pr = counties.loc[counties["STATEFP"] == "72", ["GEOID", "NAME", "geometry"]].copy()
print(f"{now()} 🏝️  kept {len(pr)} Puerto Rico municipios (dropped {len(counties) - len(pr):,} non-PR rows)")
assert len(pr) == MIN_EXPECTED_MUNICIPIOS, f"expected {MIN_EXPECTED_MUNICIPIOS} municipios, got {len(pr)}"

# %% 2. Archipelago check: every island must be present before we touch the geometry
# =============================================================================
pr = pr.to_crs(WORK_CRS)
b = pr.total_bounds
print(f"{now()} 🧭 reprojected to {WORK_CRS}; bounds (m) = {b.round(0).tolist()}")


def island_parts(gdf: gpd.GeoDataFrame) -> int:
    return int(gdf.geometry.explode(index_parts=False).shape[0])


parts_before = island_parts(pr)
print(f"{now()} 🔢 polygon parts before simplification: {parts_before}")

# Named checks for the islands that federal products most often drop.
# Mona and Desecheo belong to the municipio of Mayagüez; Vieques and Culebra are municipios.
names = set(pr["NAME"])
for muni in ["Vieques", "Culebra"]:
    assert muni in names, f"missing municipio {muni}"
# centroids are computed in the projected CRS (metres), then converted to lon/lat for the test
mayaguez_parts = pr.loc[pr["NAME"] == "Mayagüez"].geometry.explode(index_parts=False)
west_parts = mayaguez_parts[mayaguez_parts.centroid.to_crs(WEB_CRS).x < -67.40]   # Mona (~-67.9) and Desecheo (~-67.48)
print(f"{now()} 🏝️  Mayagüez parts west of 67.40° W (Mona, Monito, Desecheo): {len(west_parts)}")
assert len(west_parts) >= 2, "Mona and/or Desecheo missing from Mayagüez"

# %% 3. Simplify as a coverage so shared borders stay identical and no gaps open
# =============================================================================
simplified = shapely.coverage_simplify(pr.geometry.values, tolerance=SIMPLIFY_TOLERANCE_M)
pr_s = pr.copy()
pr_s["geometry"] = simplified
parts_after = island_parts(pr_s)
print(f"{now()} ✂️  coverage_simplify({SIMPLIFY_TOLERANCE_M} m): parts {parts_before} → {parts_after}")
assert parts_after == parts_before, "simplification dropped island parts; lower SIMPLIFY_TOLERANCE_M"
assert pr_s.geometry.is_valid.all(), "invalid geometry after simplification"

area_before = pr.area.sum() / 1e6
area_after = pr_s.area.sum() / 1e6
print(f"{now()} 📐 land area {area_before:,.1f} km² → {area_after:,.1f} km² ({(area_after / area_before - 1) * 100:+.2f}%)")

# %% 4. Dissolve to an archipelago coastline, reproject to WGS84 and write atomically
# =============================================================================
coast = gpd.GeoDataFrame({"name": ["Puerto Rico"]}, geometry=[pr_s.union_all()], crs=WORK_CRS)

# NAD83 → WGS84: datums differ by ~1 m here, below COORD_DECIMALS precision. Stated, not ignored.
muni_web = pr_s.to_crs(WEB_CRS).rename(columns={"NAME": "municipio", "GEOID": "geoid"})
coast_web = coast.to_crs(WEB_CRS)
wb = muni_web.total_bounds
print(f"{now()} 🌐 output CRS {WEB_CRS}; extent lon {wb[0]:.3f} to {wb[2]:.3f}, lat {wb[1]:.3f} to {wb[3]:.3f}")
assert -68.0 < wb[0] < -67.8 and -65.3 < wb[2] < -65.1, "extent does not span Mona to Culebra"

for gdf in (muni_web, coast_web):
    gdf["geometry"] = shapely.set_precision(gdf.geometry.values, 10 ** -COORD_DECIMALS)

OUT_DIR.mkdir(parents=True, exist_ok=True)
for gdf, path in ((muni_web, OUT_MUNI), (coast_web, OUT_COAST)):
    tmp = path.with_suffix(".tmp.geojson")
    gdf.to_file(tmp, driver="GeoJSON", COORDINATE_PRECISION=COORD_DECIMALS)
    os.replace(tmp, path)
    print(f"{now()} 💾 wrote {path.relative_to(PROJECT_ROOT)} ({path.stat().st_size / 1024:,.0f} KB, {len(gdf)} features)")

# %% 5. Screening zones: Puerto Rico vs US Virgin Islands, by distance to land
# =============================================================================
# NOAA has no Puerto Rico EEZ of its own: the region is "Puerto Rico and U.S. Virgin Islands"
# with no line between them. Rather than draw a line ourselves, Phase 2 tests a dataset's
# extent against each island group's land + ZONE_DISTANCE_NM of sea (decision 2026-12-05).
# Land comes from the UNsimplified Census polygons, so the zones don't inherit display shortcuts.
dist_m = ZONE_DISTANCE_NM * NM_TO_M
usvi = counties.loc[counties["STATEFP"] == USVI_STATEFP, ["NAME", "geometry"]].to_crs(WORK_CRS)
print(f"{now()} 🏝️  USVI land: {len(usvi)} county-equivalents ({', '.join(sorted(usvi['NAME']))})")
assert len(usvi) == 3, "expected St. Croix, St. John and St. Thomas"

pr_zone = pr.union_all().buffer(dist_m)
usvi_zone = usvi.union_all().buffer(dist_m)
overlap_km2 = pr_zone.intersection(usvi_zone).area / 1e6
print(f"{now()} 🌊 zones at {ZONE_DISTANCE_NM} nmi ({dist_m / 1000:.1f} km): PR {pr_zone.area / 1e6:,.0f} km², "
      f"USVI {usvi_zone.area / 1e6:,.0f} km², overlap {overlap_km2:,.0f} km² (datasets there become «regional»)")

# US Caribbean EEZ from NOAA's EEZ lines. They merge into ONE open line whose two ends sit east of
# St. Thomas/St. John (~65 km apart), where NOAA switches to territorial-sea segments against the
# BVI. We close it with a straight segment there; this is far from Puerto Rico and does not
# affect any Puerto Rico test. Stated, not hidden.
noaa = gpd.read_file(NOAA_SHP)
eez_lines = noaa.loc[(noaa["REGION"] == NOAA_REGION) & (noaa["EEZ"] == 1)].to_crs(WORK_CRS)
merged = shapely.line_merge(shapely.union_all(eez_lines.geometry.values))
assert merged.geom_type == "LineString", f"EEZ lines no longer merge into one line ({merged.geom_type}); re-check the NOAA file"
gap_km = shapely.Point(merged.coords[0]).distance(shapely.Point(merged.coords[-1])) / 1000
eez = shapely.Polygon(list(merged.coords) + [merged.coords[0]])
print(f"{now()} 🧭 EEZ: {len(eez_lines)} NOAA lines → 1 polygon, closed across a {gap_km:.0f} km gap east of St. Thomas; "
      f"{eez.area / 1e6:,.0f} km² (includes land)")
assert eez.is_valid and gap_km < 80, "EEZ polygon invalid or the closing gap grew; re-check"

# Sanity checks, in the projected CRS: well-known places, converted from lon/lat.
probe = gpd.GeoSeries.from_xy([-66.10, -67.94, -65.30, -64.93, -64.75], [18.45, 18.10, 18.32, 18.34, 17.75], crs=WEB_CRS).to_crs(WORK_CRS)
san_juan, mona, culebra, st_thomas, st_croix = probe
assert pr_zone.contains(san_juan) and pr_zone.contains(mona) and pr_zone.contains(culebra), "PR zone misses San Juan, Mona or Culebra"
assert not usvi_zone.contains(san_juan) and not pr_zone.contains(st_croix), "zones reach the wrong island group"
assert all(eez.contains(q) for q in probe), "EEZ polygon misses a known place"
# Isla Monito is missing from the Census land, but it lies ~5 km from Mona, well inside the 9 nmi zone.

zones = gpd.GeoDataFrame(
    {"zone": ["pr_zone", "usvi_zone", "us_caribbean_eez"],
     "definition": [f"Puerto Rico land (Census 2024, 1:500k) + {ZONE_DISTANCE_NM} nmi",
                    f"US Virgin Islands land (Census 2024, 1:500k) + {ZONE_DISTANCE_NM} nmi",
                    "NOAA EEZ lines for Puerto Rico and U.S. Virgin Islands, closed east of St. Thomas"]},
    geometry=[pr_zone, usvi_zone, eez], crs=WORK_CRS).to_crs(WEB_CRS)
zb = zones.total_bounds
print(f"{now()} 🌐 zones in {WEB_CRS}; extent lon {zb[0]:.2f} to {zb[2]:.2f}, lat {zb[1]:.2f} to {zb[3]:.2f}")

DERIVED_DIR.mkdir(parents=True, exist_ok=True)
tmp = OUT_ZONES.with_suffix(".tmp.gpkg")
tmp.unlink(missing_ok=True)
for i, row in zones.iterrows():   # one layer per zone, so screening can read just the one it needs
    zones.loc[[i]].to_file(tmp, layer=row["zone"], driver="GPKG")
os.replace(tmp, OUT_ZONES)
print(f"{now()} 💾 wrote {OUT_ZONES} ({OUT_ZONES.stat().st_size / 1024:,.0f} KB, layers: {', '.join(zones['zone'])})")

# %% 6. A short polygon of the PR zone for GBIF searches by coordinates
# =============================================================================
# GBIF takes a WKT polygon in the URL, so the zone must be short (well under ~2,000 characters).
# Grow it by the tolerance, then simplify by the same tolerance: simplification moves edges by at
# most that much, so the result still CONTAINS the whole zone. It errs outward (≤ 1 km of extra sea),
# never inward. GBIF wants counter-clockwise outer rings.
from shapely.geometry.polygon import orient
gz = pr_zone.buffer(GBIF_WKT_TOLERANCE_M).simplify(GBIF_WKT_TOLERANCE_M)
assert gz.contains(pr_zone), "simplified GBIF polygon cuts into the PR zone"
gz = gpd.GeoSeries([gz], crs=WORK_CRS).to_crs(WEB_CRS).iloc[0]
parts = [orient(q, 1.0) for q in (gz.geoms if gz.geom_type == "MultiPolygon" else [gz])]
gbif_wkt = shapely.to_wkt(shapely.MultiPolygon(parts) if len(parts) > 1 else parts[0], rounding_precision=4)
assert len(gbif_wkt) < 1800, f"GBIF polygon too long for a URL ({len(gbif_wkt)} characters)"
tmp = OUT_GBIF_WKT.with_suffix(".tmp")
tmp.write_text(gbif_wkt, encoding="utf-8")
os.replace(tmp, OUT_GBIF_WKT)
print(f"{now()} 💾 wrote {OUT_GBIF_WKT} ({len(parts)} polygons, {sum(len(q.exterior.coords) for q in parts)} vertices, {len(gbif_wkt):,} characters)")

print(f"{now()} ✅ done")
