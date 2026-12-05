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
# Outputs : site/data/pr_municipios.geojson  78 municipios, EPSG:4326
#           site/data/pr_costa.geojson       dissolved archipelago outline, EPSG:4326
# Run     : uv run scripts/01_prepare_boundaries.py
# =============================================================================

# %% ⚙️ Settings
# =============================================================================
SIMPLIFY_TOLERANCE_M = 50      # max deviation in metres; 25 m only cut vertices 6 % (source is already 1:500k). 50 m is under 2 px at municipio zoom
COORD_DECIMALS = 5             # 5 decimals ≈ 1 m at 18° N; enough for display, keeps files small
WORK_CRS = "EPSG:32161"        # NAD83 / Puerto Rico & Virgin Is. (metres); simplification needs a projected CRS
WEB_CRS = "EPSG:4326"          # what MapLibre expects (GeoJSON spec)
MIN_EXPECTED_MUNICIPIOS = 78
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

# %% 1. Load and check
# =============================================================================
import os
from datetime import datetime
from zoneinfo import ZoneInfo

import geopandas as gpd
import shapely


def now() -> str:
    return datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%Y-%m-%d %H:%M:%S %Z")


if not OVERWRITE and OUT_MUNI.exists() and OUT_COAST.exists():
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

print(f"{now()} ✅ done")
