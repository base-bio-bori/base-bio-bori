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
#           US Census TIGER/Line 2024 county subdivisions (barrios) for Puerto Rico and area water for
#           Mayagüez (tl_2024_72_cousub, tl_2024_72097_areawater; public domain): only to add Islote Monito,
#           which the 1:500k file leaves out (its barrio polygon minus the water polygons = its land).
#           For the gazetteer (section 7): the TIGER/Line barrios above; USGS PAD-US 4.1 protected areas for Puerto Rico
#           (fee layer, State_Nm = 'PR', fetched from the PAD-US 4.1 map service as GeoJSON; public domain,
#           https://doi.org/10.5066/P96WBCHS); USGS GNIS domestic names for Puerto Rico (DomesticNames_PR_Text.zip;
#           public domain).
#           NOAA Office of Coast Survey, US maritime limits and boundaries (lines; public
#           domain), for the US Caribbean EEZ outline.
# Outputs : site/data/pr_municipios.geojson  78 municipios, EPSG:4326 (for the map)
#           site/data/pr_costa.geojson       dissolved archipelago outline, EPSG:4326 (for the map)
#           D:\basebiobori_data\derived\boundaries\screening_zones.gpkg, EPSG:4326, used by
#           Phase 2 screening to decide whether a dataset's extent reaches Puerto Rico:
#             pr_zone          Puerto Rico land + ZONE_DISTANCE_NM of sea
#             usvi_zone        US Virgin Islands land + the same distance
#             us_caribbean_eez joint PR + USVI EEZ (NOAA draws no line between them)
#           D:\basebiobori_data\derived\boundaries\gazetteer.geojson, EPSG:4326: named places beyond municipios for the
#             site's search: barrios clipped to land, protected areas, and GNIS natural features as a circle of their
#             search radius (kind, municipio, source; lon/lat and radius_km for the GNIS points). Step 11 turns them
#             into grid cells and light outlines for site/data/lugares.json.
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
# Gazetteer (section 7). PAD-US designation types left out: LP = local parks (411, mostly urban plazas and fields).
PADUS_SKIP_TYPES = {"LP"}
# PAD-US units whose place keeps only the parts within N km of the unit's largest part. El Yunque National Forest
# (USFS) also carries two detached parcels 39 and 73 km away (133 ha on the Cayey–Guayama–Salinas line, 37 ha on the
# Florida–Manatí line); kept, they made «El Yunque» search and count records on the south coast. Not a general rule:
# Boquerón's mangrove tracts and the Culebra, Cordillera and Caja de Muertos cays are far-apart parts that ARE the unit.
# The dropped parcels stay inside their municipios' places. Decision 2026-12-18.
PADUS_KEEP_NEAR_MAIN_KM = {"El Yunque National Forest": 10}
# GNIS classes kept, as the site's kind of place, and the radius (km) searched around the GNIS point, which
# marks a spot, not an outline: small things (a cay, a beach, a cape) get the ≈ 2 km cell they are in and its
# neighbours within 0.5 km; a bay or a swamp spreads further. Streams (a point at the mouth) and populated places are left out.
GNIS_KINDS = {"Island": ("island", 0.5), "Bay": ("bay", 1.5), "Beach": ("beach", 0.5), "Swamp": ("swamp", 1.0),
              "Lake": ("lake", 0.5), "Cape": ("cape", 0.5), "Bar": ("reef", 0.5), "Summit": ("summit", 1.0)}

# %% 📁 Paths (anchored to the project root, not the working directory)
# =============================================================================
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = Path(r"D:\basebiobori_data\raw\census_cb_2024\cb_2024_us_county_500k")
RAW_SHP = RAW_DIR / "cb_2024_us_county_500k.shp"
OUT_DIR = PROJECT_ROOT / "site" / "data"
OUT_MUNI = OUT_DIR / "pr_municipios.geojson"
OUT_COAST = OUT_DIR / "pr_costa.geojson"
TIGER_DIR = Path(r"D:\basebiobori_data\raw\census_tiger_2024")
TIGER_COUSUB = TIGER_DIR / "tl_2024_72_cousub" / "tl_2024_72_cousub.shp"
TIGER_WATER_MAYAGUEZ = TIGER_DIR / "tl_2024_72097_areawater" / "tl_2024_72097_areawater.shp"
MONITO_BARRIO = "Isla de Mona e Islote Monito"   # Monito is the part of this barrio north of MONITO_MIN_LAT
MONITO_MIN_LAT = 18.15
PADUS_GEOJSON = Path(r"D:\basebiobori_data\raw\padus_4_1\padus41_fee_pr.geojson")
GNIS_TXT = Path(r"D:\basebiobori_data\raw\gnis_2026-11-02\unzipped\Text\DomesticNames_PR.txt")
NOAA_SHP = Path(r"D:\basebiobori_data\raw\noaa_maritime_limits\unzipped\USMaritimeLimitsNBoundaries.shp")
NOAA_REGION = "Puerto Rico and U.S. Virgin Islands"
DERIVED_DIR = Path(r"D:\basebiobori_data\derived\boundaries")   # derived pipeline files live outside the repo
OUT_ZONES = DERIVED_DIR / "screening_zones.gpkg"
OUT_GBIF_WKT = DERIVED_DIR / "pr_zone_gbif.wkt"
OUT_GAZ = DERIVED_DIR / "gazetteer.geojson"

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

# %% 1b. Islote Monito, which the 1:500k file drops (decision 2026-12-17)
# =============================================================================
# The barrio «Isla de Mona e Islote Monito» (TIGER/Line, full resolution) has two parts: Mona and Monito. Its
# polygons reach into the sea, so the water polygons are taken away to keep only land (Monito ≈ 0.14 km²).
# Both files are NAD83 (EPSG:4269), like the counties.
barrios = gpd.read_file(TIGER_COUSUB)
water = gpd.read_file(TIGER_WATER_MAYAGUEZ)
assert barrios.crs == counties.crs == water.crs, "TIGER and cartographic files are not in the same CRS"
mona_parts = barrios.loc[barrios["NAME"] == MONITO_BARRIO].geometry.explode(index_parts=False)
monito_part = [g for g in mona_parts if g.representative_point().y > MONITO_MIN_LAT]
assert len(monito_part) == 1, f"expected one Monito part in {MONITO_BARRIO}, got {len(monito_part)}"
monito = monito_part[0].difference(water.union_all())
monito_km2 = gpd.GeoSeries([monito], crs=barrios.crs).to_crs(WORK_CRS).area.iloc[0] / 1e6
print(f"{now()} 🏝️  Islote Monito from TIGER/Line: {monito_km2:.3f} km² of land")
assert 0.05 < monito_km2 < 0.3, "Monito's land area is off; check the TIGER files"
i_may = pr.index[pr["NAME"] == "Mayagüez"][0]
pr.loc[i_may, "geometry"] = pr.loc[i_may, "geometry"].union(monito)   # Monito is part of Mayagüez, like Mona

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
assert len(west_parts) >= 3, "Mona, Monito and/or Desecheo missing from Mayagüez"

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

# %% 7. Gazetteer: barrios, protected areas and named natural features (decision 2026-12-17)
# =============================================================================
# So that «Collores», «Bosque Estatal de Guánica» or «Bahía de Jobos» can be picked in the site's search, as
# municipios already can. Everything in metres (WORK_CRS) for the clipping, written in EPSG:4326.
import pandas as pd

land = pr.union_all()                                   # the 78 municipios with Monito, in WORK_CRS
muni_of = dict(zip(pr["GEOID"].str[2:], pr["NAME"]))     # COUNTYFP → municipio
b = barrios.loc[barrios["NAME"] != "Municipio subdivision not defined"].to_crs(WORK_CRS)   # those 38 are water, not barrios
print(f"{now()} 🗺️  barrios: {len(b)} (left out {len(barrios) - len(b)} «Municipio subdivision not defined», all water)")
b = b.assign(geometry=b.geometry.intersection(land))    # TIGER barrios reach into the sea; keep their land, like the municipios
b = b.loc[~b.geometry.is_empty]
areas = [gpd.GeoDataFrame({"name": b["NAME"], "kind": "barrio", "municipio": b["COUNTYFP"].map(muni_of), "source": "Census TIGER/Line 2024"},
                          geometry=b.geometry.values, crs=WORK_CRS)]
pa = gpd.read_file(PADUS_GEOJSON).to_crs(WORK_CRS)
n_pa = len(pa)
pa = pa.loc[~pa["Des_Tp"].isin(PADUS_SKIP_TYPES)]
pa = pa.assign(geometry=pa.geometry.buffer(0)).dissolve(by="Unit_Nm", as_index=False)   # one place per unit (some are split in parcels)
for unit, km in PADUS_KEEP_NEAR_MAIN_KM.items():
    i = pa.index[pa["Unit_Nm"] == unit]
    assert len(i) == 1, f"{unit} not in PAD-US (renamed?)"
    parts = gpd.GeoSeries([pa.at[i[0], "geometry"]], crs=WORK_CRS).explode(index_parts=False)
    main = parts.iloc[parts.area.argmax()]
    near = parts[parts.distance(main) <= km * 1000]
    print(f"{now()} ✂️  {unit}: kept {len(near)} of {len(parts)} parts within {km} km of the main body "
          f"(left out {(parts.area.sum() - near.area.sum()) / 1e4:,.0f} ha)")
    pa.at[i[0], "geometry"] = near.union_all()
munis_pa = [", ".join(sorted(pr.loc[pr.intersects(g), "NAME"]))[:120] for g in pa.geometry]
areas.append(gpd.GeoDataFrame({"name": pa["Unit_Nm"], "kind": "protected", "municipio": munis_pa, "source": "PAD-US 4.1"},
                              geometry=pa.geometry.values, crs=WORK_CRS))
print(f"{now()} 🌳 protected areas: {n_pa} PAD-US parcels → {len(pa)} units (local parks left out)")
areas = pd.concat(areas, ignore_index=True).to_crs(WEB_CRS)

gn = pd.read_csv(GNIS_TXT, sep="|", encoding="utf-8-sig", dtype=str)
gn = gn.loc[gn["feature_class"].isin(GNIS_KINDS)].copy()
gn["lat"], gn["lon"] = gn["prim_lat_dec"].astype(float), gn["prim_long_dec"].astype(float)
n_gn = len(gn)
gn = gn.loc[(gn["lat"] != 0) & (gn["lon"] != 0)]          # GNIS writes 0 for «no coordinates»; never a real place here
gn = gn.drop_duplicates(subset=["feature_name", "county_name", "feature_class"])
radius = [GNIS_KINDS[c][1] for c in gn["feature_class"]]
points = gpd.GeoDataFrame({"name": gn["feature_name"].values, "kind": [GNIS_KINDS[c][0] for c in gn["feature_class"]],
                           "municipio": gn["county_name"].str.replace(" Municipio", "", regex=False).values, "source": "USGS GNIS",
                           "lon": gn["lon"].values, "lat": gn["lat"].values, "radius_km": radius},
                          geometry=gpd.points_from_xy(gn["lon"], gn["lat"]), crs="EPSG:4269").to_crs(WORK_CRS)
points["geometry"] = points.geometry.buffer([r * 1000 for r in radius])   # the circle searched, drawn in metres
points = points.to_crs(WEB_CRS)
print(f"{now()} 📍 GNIS natural features: {n_gn} in the kept classes → {len(points)} with coordinates, one per name, municipio and class")
gb = pd.concat([areas.geometry.bounds, points.geometry.bounds]).agg({"minx": "min", "miny": "min", "maxx": "max", "maxy": "max"})
print(f"{now()} 🧭 gazetteer extent lon {gb['minx']:.3f} to {gb['maxx']:.3f}, lat {gb['miny']:.3f} to {gb['maxy']:.3f} ({WEB_CRS})")
gaz = pd.concat([areas, points], ignore_index=True)
gaz["geometry"] = shapely.set_precision(gaz.geometry.values, 10 ** -COORD_DECIMALS)
tmp = OUT_GAZ.with_suffix(".tmp.geojson")
gaz.to_file(tmp, driver="GeoJSON", COORDINATE_PRECISION=COORD_DECIMALS)
os.replace(tmp, OUT_GAZ)
print(f"{now()} 💾 wrote {OUT_GAZ} ({OUT_GAZ.stat().st_size / 1024:,.0f} KB; {len(areas):,} areas, {len(points):,} GNIS features as circles)")

print(f"{now()} ✅ done")
