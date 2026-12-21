# /// script
# requires-python = ">=3.12,<3.13"     # rasterio 1.5.2 has wheels for 3.12; uv picks a 3.12 interpreter
# dependencies = [
#   "rasterio==1.5.2",           # reads and warps rasters, local and remote (GDAL 3.12)
#   "geopandas==1.2.1",          # vector layers
#   "pyogrio==0.13.0",           # vector reader (reads Arc/Info .e00 too)
#   "shapely==2.2.0",
#   "pyproj==3.8.0",
#   "numpy==2.5.5",
#   "pillow==13.0.0",            # draws and writes the pictures (WebP)
#   "fonttools[woff]==4.69.1",   # PRISM's notice is set in the site's own IBM Plex Sans (woff2 → TrueType for Pillow)
#   "pyyaml==6.0.4",             # reads catalog/layers.yaml (remote file URLs)
#   "requests==2.32.5",          # downloads and STAC records (generic User-Agent)
#   "numcodecs==0.17.1",         # decodes the USGS WRF Zarr chunks (Blosc), fetched one by one
#   "scipy==1.18.1",             # nearest WRF cell for each picture pixel (the WRF grid is curvilinear)
#   "tzdata==2026.6",            # Windows has no time-zone database; needed for America/Puerto_Rico timestamps
# ]
# ///
# =============================================================================
# 13_build_layer_previews.py
# Purpose : Draw a small static picture of each island-wide layer over the archipelago, for the «Capas» page
#           (decision 2026-12-18 13:32: «made once by us where the licence allows»; on 2026-12-18 the project lead
#           chose to draw the layers with no stated licence too, with a note). A picture is a preview, not the data:
#           the site still hosts no layer. Each picture shows one variable of the layer, on the extent and
#           projection of the site's map (site/js/map.js), so the islands sit in the same place in every picture.
#           Land a layer does not cover stays light grey, so coverage gaps show.
# Inputs  : D:\basebiobori_data\raw\layers\<layer id>\…  files downloaded in stage 1 (approved 2026-12-18)
#           remote cloud files, of which only the overview or window needed is read: CHELSA, USGS 3DEP 1/3″,
#                 NCEI CUDEM, ESA WorldCover, Hansen GFC, S2BIOPHYS (URLs from catalog/layers.yaml), NOAA C-CAP 2010
#                 (Planetary Computer, anonymous token); class names of C-CAP and WorldCover from their STAC records;
#                 Sentinel-2 L2A and Landsat 8–9 C2 L2 scenes of 2024–2025 (Planetary Computer STAC, anonymous token)
#           D:\basebiobori_data\raw\layers\daymet-v4r1\zarr\  62 chunks of Daymet V4's Puerto Rico annual Zarr (2026-12-21)
#           D:\basebiobori_data\raw\layers\usgs-3dep-1m\s3_1m_tiles.json  names of the 1 m tiles in USGS's public bucket
#           D:\basebiobori_data\raw\padus_4_1\padus41_fee_pr.geojson  PAD-US 4.1 fee polygons (downloaded 2026-12-17)
#           site/data/pr_costa.geojson, site/data/pr_municipios.geojson (step 01): coast outline and island masks
# Outputs : D:\basebiobori_data\derived\layers\usgs_geology_ofr98-38_pal.gpkg  the four geology .e00 sheets as
#                 polygons with their map unit (built once from arcs and label points; see stage 2)
#           site/img/capas/<layer id>.webp      one picture per layer, PIC_W × PIC_H px (2× the size shown)
#           site/data/capas_imagenes.json        what each picture shows and its legend; read by site/js/capas.js
# Run     : uv run scripts/13_build_layer_previews.py
#           Rerun only on purpose (pictures change only when a layer does). Look at the pictures, then commit.
# CRS     : pictures are plain longitude/latitude (WGS84) stretched like the site's map, x scaled by cos(18.2°).
#           NAD83 and NAD27 sources are warped with their own datum. The geology .e00 sheets name no datum
#           (Clarke 1866, «not specified»), so they may sit up to ~200 m off: under one pixel here.
# =============================================================================
import io
import json
import math
import os
import re
import time
import zipfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import geopandas as gpd
import numpy as np
import pyproj
import pandas as pd
import pyogrio
import rasterio
import rasterio.io
import requests
import shapely
import yaml
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
from rasterio.enums import Resampling
from rasterio.features import rasterize
from rasterio.transform import from_bounds
from rasterio.vrt import WarpedVRT

# %% ⚙️ Settings
# =============================================================================
OVERWRITE_DOWNLOADS = False   # True = download the raw files again
OVERWRITE_PICTURES = True     # True = redraw every picture; False = keep pictures already written
ONLY = []                     # layer ids to draw (empty = all); handy while tuning one picture
CHUNK = 1 << 20               # download chunk, bytes (keeps memory flat on the 8 GB laptop)
TIMEOUT = 120                 # seconds per HTTP request
UA = {"User-Agent": "base-bio-bori-catalog/0.1 (+https://github.com/base-bio-bori/base-bio-bori)"}

EXT = {"w": -68.02, "e": -65.15, "s": 17.84, "n": 18.56}   # the site map's padded archipelago extent (site/js/map.js)
K = math.cos(math.radians(18.2))                              # the site map's x scale, so the islands keep their shape
PIC_W = 960                                                   # px; shown at about 480 px, so 2× for sharp screens
PIC_H = round(PIC_W * (EXT["n"] - EXT["s"]) / ((EXT["e"] - EXT["w"]) * K))
SS = 3                        # vectors and the coastline are drawn at 3× and scaled down, for smooth edges
NOTE_PX = 20                  # PRISM notice text size, px in the picture (≈ 10 px on screen)

# Colours. Text never carries the series colour; legends are drawn by the page in its own text colour.
PAPER = (255, 255, 255, 255)          # sea and outside the layer
LAND = (236, 236, 236, 255)           # land the layer does not cover
COAST = (120, 120, 120, 255)          # coastline drawn over every picture
SEQ = ["#E4EFEC", "#B3D3CB", "#7DB3A6", "#4B9080", "#22685A", "#0B4437"]   # one hue, light → dark (magnitude)
LOSS = ["#F6DCD3", "#E9A48F", "#D2654E", "#A9302A", "#6E1414"]             # one hue, forest loss
SEA = ["#DCEBF5", "#A9CDE6", "#6FA7D0", "#3A7AB3", "#1B4E86"]               # depth below sea level, shallow → deep
RELIEF = ["#EFE8D8", "#D8C7A3", "#B89B6C", "#8A6A40", "#563F22"]            # height above sea level, low → high
FAMILY = {   # land-cover families: every land-cover map's classes are grouped into these (grouping stated on the page)
    "urbano":   ("#8F8F8F", "Urbano", "Developed"),
    "agricola": ("#E3CB84", "Cultivos, pastos y herbazal", "Crops, pasture and grassland"),
    "matorral": ("#B4C77D", "Matorral", "Shrubland"),
    "bosque":   ("#2E7A48", "Bosque", "Forest"),
    "humedal":  ("#3C9A93", "Humedal y manglar", "Wetland and mangrove"),
    "desnudo":  ("#D9C2A2", "Suelo desnudo y arena", "Bare ground and sand"),
    "agua":     ("#8DC1E4", "Agua", "Water"),
}

# %% 📁 Paths
# =============================================================================
PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = Path(r"D:\basebiobori_data\raw\layers")          # raw data live outside the repo, read-only once written
DERIVED_DIR = Path(r"D:\basebiobori_data\derived\layers")
GEOLOGY_GPKG = DERIVED_DIR / "usgs_geology_ofr98-38_pal.gpkg"
PADUS_JSON = Path(r"D:\basebiobori_data\raw\padus_4_1\padus41_fee_pr.geojson")   # PAD-US 4.1 fee layer, PR (2026-12-17)
LAYERS_YAML = PROJECT_ROOT / "catalog" / "layers.yaml"
COAST_JSON = PROJECT_ROOT / "site" / "data" / "pr_costa.geojson"
MUNI_JSON = PROJECT_ROOT / "site" / "data" / "pr_municipios.geojson"
FONT = PROJECT_ROOT / "site" / "fonts" / "ibm-plex-sans-latin-400-normal.woff2"
OUT_IMG = PROJECT_ROOT / "site" / "img" / "capas"
OUT_JSON = PROJECT_ROOT / "site" / "data" / "capas_imagenes.json"

# One row per file: (layer id, url). Sizes from HEAD requests on 2026-12-18; 1.37 GB in all.
DOWNLOADS = [
    ("prism-pr-1963-1995", "https://prism.oregonstate.edu/normals_other/public/pr/grids/ppt/PRISM_ppt_pr_1963-1995_normal_450mM1_annual_asc.zip"),  # 0.15 MB
    ("nccos-benthic-pr-1999", "https://cdn.coastalscience.noaa.gov/datasets/e95/data/shapefiles/p_rico.zip"),                                   # 8.3 MB
    ("usgs-geology-ofr98-38", "https://pubs.usgs.gov/of/1998/of98-038/export/west.e00"),                                                         # 6.6 MB
    ("usgs-geology-ofr98-38", "https://pubs.usgs.gov/of/1998/of98-038/export/central.e00"),                                                      # 12.7 MB
    ("usgs-geology-ofr98-38", "https://pubs.usgs.gov/of/1998/of98-038/export/east.e00"),                                                         # 4.6 MB
    ("usgs-geology-ofr98-38", "https://pubs.usgs.gov/of/1998/of98-038/export/mona.e00"),                                                         # 0.02 MB
    ("usgs-karst-ofr2010-1104", "https://pubs.usgs.gov/of/2010/1104/GIS_data/karstmap.zip"),                                                     # 1.1 MB
    ("usgs-wbd-21", "https://prd-tnm.s3.amazonaws.com/StagedProducts/Hydrography/WBD/HU2/GPKG/WBD_21_HU2_GPKG.zip"),                            # 12.9 MB
    ("usgs-nhd-pr", "https://prd-tnm.s3.amazonaws.com/StagedProducts/Hydrography/NHD/State/GPKG/NHD_H_Puerto_Rico_State_GPKG.zip"),             # 32.7 MB
    ("helmer-forest-formations-2000", "https://www.fs.usda.gov/rds/archive/products/RDS-2023-0022/RDS-2023-0022.zip"),                          # 13.2 MB
    ("helmer-forest-age", "https://www.fs.usda.gov/rds/archive/products/RDS-2023-0004/RDS-2023-0004_Data.zip"),                                 # 204 MB
    ("helmer-forest-types-biomass", "https://www.fs.usda.gov/rds/archive/products/RDS-2023-0045/RDS-2023-0045_Data.zip"),                       # 1,256 MB
    # Second batch, approved by the project lead on 2026-12-18 (about 35–50 MB with the GEBCO and WRF pieces below)
    ("usgs-geology-ofr98-38", "https://pubs.usgs.gov/of/1998/of98-038/export/vieques.e00"),                                                      # 0.16 MB
    ("usfs-tcc-prusvi", "https://data.fs.usda.gov/geodata/rastergateway/treecanopycover/docs/v2025-6/nlcd_tcc_prusvi_2025_v2025-6_wgs84.zip"),  # 9.1 MB
]
# GEBCO_2026: a clip of the picture's extent from the archived global grid, by OPeNDAP at CEDA (≈ 0.3 MB as text).
# The grid is 15″ (1/240°), pixel-centred: row i is at −90 + (i + 0.5)/240, column j at −180 + (j + 0.5)/240.
GEBCO_DAP = "https://dap.ceda.ac.uk/thredds/dodsC/bodc/gebco/global/gebco_2026/ice_surface_elevation/netcdf/GEBCO_2026.nc"
# USGS WRF (doi:10.5066/F7GB23BW): the 2 km domain's monthly Zarr store. The historical run, 1985–2005, is months
# 0–251, in time blocks 0 and 1 of the chunks (150 months each); 8 rainfall chunks ≈ 28 MB, plus the coordinates.
WRF_ZARR = "https://usgs.osn.mghpcc.org/mdmf/gdp/pr_d03_monthly_meta.zarr/"
WRF_VAR = "PRECIP_d03_monthly_CESM"   # rainfall, mm per month, WRF driven by the CESM global model
# Daymet V4 annual totals for Puerto Rico on Planetary Computer (anonymous token; no Earthdata account). That copy is
# V4 (1980–2020), not the V4 R1 of the catalog entry: the caption says so. One chunk per year, 231 × 364 cells of 1 km.
DAYMET_ZARR = "https://daymeteuwest.blob.core.windows.net/daymet-zarr/annual/pr.zarr/"
DAYMET_YEARS = range(1991, 2021)                      # the latest 30-year normal period the copy holds
DAYMET_KEYS = ["x/0", "y/0"] + [f"{v}/{y - 1980}{'.0.0' if v == 'prcp' else ''}" for y in DAYMET_YEARS for v in ("time", "prcp")]
# USGS 3DEP 1 m: the list of tiles over Puerto Rico, from the file names in USGS's public bucket (no elevation read).
# A tile «x61y200» spans easting 610–620 km, northing 1,990–2,000 km (read from one tile's header, 2026-12-21);
# NAD83 UTM 19N (EPSG:26919) for x ≥ 50, 20N (EPSG:26920) below (the newest project names the zone).
S3_1M = "https://prd-tnm.s3.amazonaws.com/"
S3_1M_PREFIX = "StagedProducts/Elevation/1m/Projects/"
# Satellite composites (Landsat, Sentinel-2): per tile or path/row, the N clearest scenes of these years, read remotely
# at the picture's size (GDAL reads only the overviews needed); the per-pixel median removes most clouds.
COMPOSITE_YEARS = "2024-01-01/2025-12-31"
COMPOSITE_N = 12                # clearest scenes per tile; 8 left gaps once clouds and shadows were masked
LANDSAT_QA_BAD = 0b11111     # qa_pixel bits: fill, dilated cloud, cirrus, cloud, cloud shadow
S2_SCL_BAD = [0, 1, 3, 8, 9, 10]  # SCL: no data, saturated, cloud shadow, cloud medium / high probability, cirrus
WRF_KEYS = ["Time/0"] + [f"{v}/{y}.{x}" for v in ("XLAT", "XLONG") for y in (0, 1) for x in (0, 1)] \
    + [f"{WRF_VAR}/{t}.{y}.{x}" for t in (0, 1) for y in (0, 1) for x in (0, 1)]


def now() -> str:
    return datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%Y-%m-%d %H:%M:%S %Z")


def raw(layer_id: str, name: str) -> Path:
    return RAW_DIR / layer_id / name


# %% 1️⃣ Download (resumable: files already written are skipped; each is written to .part, then renamed)
# =============================================================================
for layer_id, url in DOWNLOADS:
    out = raw(layer_id, url.rsplit("/", 1)[1])
    if out.exists() and not OVERWRITE_DOWNLOADS:
        continue
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_suffix(out.suffix + ".part")
    t0 = time.time()
    with requests.get(url, headers=UA, stream=True, timeout=TIMEOUT) as r:
        r.raise_for_status()
        total = int(r.headers.get("content-length", 0))
        done = 0
        with open(part, "wb") as f:
            for block in r.iter_content(CHUNK):
                f.write(block)
                done += len(block)
                if total and done % (50 * CHUNK) < CHUNK:   # a progress line every ~50 MB
                    print(f"{now()} ⬇️  {out.name}: {done / 1e6:,.0f} / {total / 1e6:,.0f} MB", flush=True)
    if total and part.stat().st_size != total:
        raise RuntimeError(f"{out.name}: got {part.stat().st_size:,} bytes, expected {total:,}")
    os.replace(part, out)
    print(f"{now()} 💾 {out} ({out.stat().st_size / 1e6:,.1f} MB, {time.time() - t0:,.0f} s)", flush=True)

gebco_txt = raw("gebco-2026", "gebco_2026_pr_clip.dods.txt")
if not gebco_txt.exists() or OVERWRITE_DOWNLOADS:
    i0, i1 = math.floor((EXT["s"] + 90) * 240), math.ceil((EXT["n"] + 90) * 240)
    j0, j1 = math.floor((EXT["w"] + 180) * 240), math.ceil((EXT["e"] + 180) * 240)
    url = f"{GEBCO_DAP}.ascii?elevation[{i0}:1:{i1}][{j0}:1:{j1}],lat[{i0}:1:{i1}],lon[{j0}:1:{j1}]"
    r = requests.get(url, headers=UA, timeout=TIMEOUT); r.raise_for_status()
    gebco_txt.parent.mkdir(parents=True, exist_ok=True)
    tmp = gebco_txt.with_suffix(".part"); tmp.write_text(r.text, encoding="utf-8"); os.replace(tmp, gebco_txt)
    print(f"{now()} 💾 {gebco_txt} ({gebco_txt.stat().st_size / 1e6:,.2f} MB) from {url}", flush=True)

for key in WRF_KEYS:
    out = raw("usgs-wrf-pr-usvi", "zarr/" + key.replace("/", "__"))
    if out.exists() and not OVERWRITE_DOWNLOADS:
        continue
    r = requests.get(WRF_ZARR + key, headers=UA, timeout=TIMEOUT); r.raise_for_status()
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".part"); tmp.write_bytes(r.content); os.replace(tmp, out)
    print(f"{now()} 💾 {out.name} ({len(r.content) / 1e6:,.2f} MB)", flush=True)
daymet_tok = None
for key in DAYMET_KEYS:   # added 2026-12-21, approved by the project lead (≈ 6 MB)
    out = raw("daymet-v4r1", "zarr/" + key.replace("/", "__"))
    if out.exists() and not OVERWRITE_DOWNLOADS:
        continue
    daymet_tok = daymet_tok or requests.get("https://planetarycomputer.microsoft.com/api/sas/v1/token/daymeteuwest/daymet-zarr", headers=UA, timeout=TIMEOUT).json()["token"]
    r = requests.get(DAYMET_ZARR + key + "?" + daymet_tok, headers=UA, timeout=TIMEOUT); r.raise_for_status()
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".part"); tmp.write_bytes(r.content); os.replace(tmp, out)
tiles_json = raw("usgs-3dep-1m", "s3_1m_tiles.json")
if not tiles_json.exists() or OVERWRITE_DOWNLOADS:
    # The National Map API timed out on this query (2026-12-21); the same tiles are listed in USGS's public bucket
    listing = lambda q: requests.get(S3_1M, headers=UA, timeout=TIMEOUT, params={"list-type": 2, "max-keys": 1000, **q}).text
    projects = re.findall(r"<Prefix>(StagedProducts/Elevation/1m/Projects/PR_[^<]+/)</Prefix>", listing({"prefix": S3_1M_PREFIX + "PR_", "delimiter": "/"}))
    tiles = {}
    for pr_ in projects:
        xml = listing({"prefix": pr_ + "TIFF/"})
        assert "<IsTruncated>false" in xml, f"{pr_}: more than 1,000 files"
        tiles[pr_.split("/")[-2]] = re.findall(r"<Key>[^<]*/([^/<]+\.tif)</Key>", xml)
    tiles_json.parent.mkdir(parents=True, exist_ok=True)
    tmp = tiles_json.with_suffix(".part"); tmp.write_text(json.dumps(tiles, indent=1), encoding="utf-8"); os.replace(tmp, tiles_json)
print(f"{now()} ✅ downloads: {len(DOWNLOADS)} files, the GEBCO clip, {len(WRF_KEYS)} WRF and {len(DAYMET_KEYS)} Daymet chunks, "
      f"the 3DEP 1 m tile names in {RAW_DIR}")

# %% 2️⃣ Geology sheets → one GeoPackage (once)
# =============================================================================
# GDAL's .e00 polygon layer (PAL) takes over 10 minutes for one sheet, because it rebuilds each polygon from its
# arcs. Reading the arcs (ARC) and the label points (LAB, which carry the map unit) takes seconds; the polygons are
# then built with shapely.polygonize and each gets the unit of the label point inside it (Arc/Info's own rule:
# one label per polygon). Tested on east.e00: 1,625 polygons, 1,626 labels (one is the outer «universe» polygon).
GEOLOGY_SHEETS = ["mona", "vieques", "east", "west", "central"]
if not GEOLOGY_GPKG.exists() or set(gpd.read_file(GEOLOGY_GPKG, columns=["sheet"], ignore_geometry=True).sheet) != set(GEOLOGY_SHEETS):
    parts = []
    for sheet in GEOLOGY_SHEETS:
        t0 = time.time()
        e00 = raw("usgs-geology-ofr98-38", f"{sheet}.e00")
        arcs = pyogrio.read_dataframe(e00, layer="ARC")
        labels = pyogrio.read_dataframe(e00, layer="LAB")[["FMATN", "geometry"]]
        polys = gpd.GeoDataFrame(geometry=shapely.get_parts(shapely.polygonize(arcs.geometry.values)), crs=arcs.crs)
        g = gpd.sjoin(polys, labels, how="inner", predicate="contains").drop(columns="index_right")
        g = g[~g.index.duplicated()]   # a polygon with two labels keeps the first (reported below)
        print(f"{now()} 🪨 geology {sheet}: {len(polys):,} polygons, {len(labels):,} labels, {len(g):,} with a unit "
              f"({time.time() - t0:,.0f} s)", flush=True)
        parts.append(g.assign(sheet=sheet).to_crs("EPSG:4326"))   # each sheet has its own projection
    DERIVED_DIR.mkdir(parents=True, exist_ok=True)
    tmp = GEOLOGY_GPKG.with_suffix(".tmp.gpkg")
    gpd.GeoDataFrame(pd.concat(parts, ignore_index=True), crs="EPSG:4326").to_file(tmp, driver="GPKG")
    os.replace(tmp, GEOLOGY_GPKG)
    print(f"{now()} 💾 {GEOLOGY_GPKG}")

# %% 3️⃣ The picture grid, the land mask and the islands
# =============================================================================
T = from_bounds(EXT["w"], EXT["s"], EXT["e"], EXT["n"], PIC_W, PIC_H)   # EPSG:4326 grid of the picture
coast = gpd.read_file(COAST_JSON)
assert coast.crs.to_epsg() == 4326, coast.crs
# all_touched: the small cays (Desecheo is 1.5 km²) still get a pixel
land = rasterize(((g, 1) for g in coast.geometry), out_shape=(PIC_H, PIC_W), transform=T, all_touched=True).astype(bool)
munis = gpd.read_file(MUNI_JSON)
islands = {   # used only to report, per island, how much of it each picture covers (the log is the record)
    "Vieques": rasterize(munis.loc[munis.municipio == "Vieques"].geometry, out_shape=land.shape, transform=T, all_touched=True).astype(bool) & land,
    "Culebra": rasterize(munis.loc[munis.municipio == "Culebra"].geometry, out_shape=land.shape, transform=T, all_touched=True).astype(bool) & land,
    "Mona": rasterize([shapely.box(-68.0, 17.98, -67.75, 18.20)], out_shape=land.shape, transform=T).astype(bool) & land,
    "Desecheo": rasterize([shapely.box(-67.50, 18.37, -67.47, 18.40)], out_shape=land.shape, transform=T).astype(bool) & land,
}
islands["Puerto Rico"] = land & ~np.logical_or.reduce(list(islands.values()))
print(f"{now()} 🗺️  picture {PIC_W} × {PIC_H} px; land {land.sum():,} px; " + ", ".join(f"{k} {v.sum():,}" for k, v in islands.items()))

layers = {L["id"]: L for L in yaml.safe_load(LAYERS_YAML.read_text(encoding="utf-8"))["layers"]}
GDAL_ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.TIF,.vrt",
                GDAL_HTTP_USERAGENT=UA["User-Agent"], VSI_CACHE="TRUE", GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="2")


# %% 4️⃣ Readers and painters (each returns or takes arrays on the picture grid)
# =============================================================================
def warp(path: str, resampling: Resampling, nodata=None, scale: int = 1, bands=1, **open_kw) -> np.ma.MaskedArray:
    """Warp band 1 (or the bands given) of a raster onto the picture grid (× scale). GDAL reads only the overview or
    window it needs."""
    t = from_bounds(EXT["w"], EXT["s"], EXT["e"], EXT["n"], PIC_W * scale, PIC_H * scale)
    with rasterio.open(path, **open_kw) as src:
        nd = src.nodata if nodata is None else nodata
        with WarpedVRT(src, crs="EPSG:4326", transform=t, width=PIC_W * scale, height=PIC_H * scale,
                       resampling=resampling, src_nodata=nd, nodata=nd) as v:
            a = v.read(bands, masked=True)
    if nd is None:                        # no nodata in the file: everything outside the source is 0 after warping
        a = np.ma.masked_equal(a, 0)
    return a


def mosaic(arrays: list[np.ma.MaskedArray]) -> np.ma.MaskedArray:
    """First valid value wins, tile by tile (the tiles do not overlap, except at their edges)."""
    out = arrays[0].copy()
    for a in arrays[1:]:
        take = out.mask & ~a.mask
        out[take] = a[take]
    return out


def fill_seams(a: np.ma.MaskedArray) -> np.ma.MaskedArray:
    """Fill one-pixel gaps left where two tiles meet: a masked pixel with data on both sides (left and right, or
    above and below) takes their mean. Wider gaps (real holes in the data) stay empty."""
    m = np.ma.getmaskarray(a); v = a.filled(0).astype(float); out = a.copy()
    for ax in (0, 1):
        before, after = np.roll(m, 1, ax), np.roll(m, -1, ax)
        seam = m & ~before & ~after
        out[seam] = ((np.roll(v, 1, ax) + np.roll(v, -1, ax)) / 2)[seam]
        m = np.ma.getmaskarray(out)
    return out


def hex2rgb(h: str) -> tuple:
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def ramp(a: np.ma.MaskedArray, lo: float, hi: float, stops: list[str]) -> np.ndarray:
    """Sequential colours: lo → first stop, hi → last stop, linear in between. Returns RGBA; masked = transparent."""
    s = np.array([hex2rgb(h) for h in stops], float)
    x = np.clip((a.filled(lo) - lo) / (hi - lo), 0, 1) * (len(stops) - 1)
    i = np.minimum(x.astype(int), len(stops) - 2)
    f = (x - i)[..., None]
    rgb = s[i] * (1 - f) + s[i + 1] * f
    out = np.zeros(a.shape + (4,), np.uint8)
    out[..., :3] = rgb.round()
    out[..., 3] = np.where(np.ma.getmaskarray(a), 0, 255)
    return out


def classes(a: np.ma.MaskedArray, colour_of: dict) -> np.ndarray:
    """Categorical colours: value → hex. Values not listed stay transparent."""
    out = np.zeros(a.shape + (4,), np.uint8)
    v = a.astype(np.int32).filled(-1)   # byte rasters can't hold −1
    for val, hx in colour_of.items():
        out[v == val] = hex2rgb(hx) + (255,)
    return out


def nice(x: float) -> str:
    """A rounded legend number: 1,234 / 12.3 / 0.12."""
    return f"{x:,.0f}" if abs(x) >= 100 else (f"{x:,.1f}" if abs(x) >= 10 else f"{x:,.2g}")


def to_px(geoms) -> list:
    """Polygon and line coordinates → picture pixels at SS×."""
    sx = PIC_W * SS / (EXT["e"] - EXT["w"]); sy = PIC_H * SS / (EXT["n"] - EXT["s"])
    out = []
    for g in shapely.get_parts(np.asarray(geoms)):
        if g is None or g.is_empty:
            continue
        rings = [g.exterior, *g.interiors] if g.geom_type == "Polygon" else [g]
        out.append([[((x - EXT["w"]) * sx, (EXT["n"] - y) * sy) for x, y, *_ in r.coords] for r in rings])
    return out


def draw_polys(d: ImageDraw.ImageDraw, geoms, fill) -> None:
    """Fill polygons (holes kept) on the SS× canvas: rasterize at SS×, then paint through that mask."""
    geoms = [g for g in geoms if g is not None and not g.is_empty]
    if not geoms:
        return
    t = from_bounds(EXT["w"], EXT["s"], EXT["e"], EXT["n"], PIC_W * SS, PIC_H * SS)
    m = rasterize(((g, 255) for g in geoms), out_shape=(PIC_H * SS, PIC_W * SS), transform=t, dtype="uint8")
    d._image.paste(fill, mask=Image.fromarray(m, "L"))


def draw_lines(d: ImageDraw.ImageDraw, geoms, colour, width: float) -> None:
    for rings in to_px(geoms):
        for r in rings:
            if len(r) > 1:
                d.line(r, fill=colour, width=max(1, round(width * SS)), joint="curve")


def plex(size: int) -> ImageFont.FreeTypeFont:
    tt = TTFont(FONT); buf = io.BytesIO(); tt.flavor = None; tt.save(buf); buf.seek(0)   # woff2 → TrueType in memory
    return ImageFont.truetype(buf, size)


def finish(layer_id: str, rgba: np.ndarray | None, *, sea_data: bool = False, vectors=None, notice: str = "") -> dict:
    """Compose: paper, grey land, the layer (masked to land unless it maps the sea), vectors, coastline; save WebP."""
    base = np.zeros((PIC_H, PIC_W, 4), np.uint8); base[:] = PAPER; base[land] = LAND
    covered = np.zeros(land.shape, bool)
    if rgba is not None:
        keep = rgba[..., 3] > 0
        if not sea_data:
            keep &= land
        base[keep] = rgba[keep]
        covered = keep
    img = Image.fromarray(base, "RGBA").resize((PIC_W * SS, PIC_H * SS), Image.NEAREST)
    d = ImageDraw.Draw(img)
    if vectors:
        vectors(d)
    draw_lines(d, coast.geometry.boundary, COAST, 0.9)
    img = img.resize((PIC_W, PIC_H), Image.LANCZOS)
    if notice:   # PRISM's terms: the notice goes on the map image itself; a white band under the map
        band = round(NOTE_PX * (1.35 * (notice.count("\n") + 1) + 0.8))
        framed = Image.new("RGBA", (PIC_W, PIC_H + band), PAPER); framed.paste(img, (0, 0))
        ImageDraw.Draw(framed).multiline_text((4, PIC_H + round(NOTE_PX * 0.4)), notice, font=plex(NOTE_PX), fill=(90, 90, 90, 255), spacing=round(NOTE_PX * 0.35))
        img = framed
    OUT_IMG.mkdir(parents=True, exist_ok=True)
    out = OUT_IMG / f"{layer_id}.webp"
    tmp = out.with_suffix(".tmp.webp")
    img.convert("RGB").save(tmp, "WEBP", lossless=True, method=6)
    os.replace(tmp, out)
    share = {k: (round(100 * (covered & m).sum() / m.sum()) if m.sum() else None) for k, m in islands.items()} if rgba is not None else {}
    print(f"{now()} 🖼️  {out.name}: {out.stat().st_size / 1024:,.0f} KB; data on " + ", ".join(f"{k} {v}%" for k, v in share.items()), flush=True)
    return {"img": f"img/capas/{layer_id}.webp", "w": img.width, "h": img.height}


def legend_ramp(stops, lo, hi, unit_es, unit_en, lo_label=None, hi_label=None, clip=(False, False)) -> dict:
    """clip: whether lo / hi are percentiles rather than the true minimum / maximum (then shown with ≤ / ≥)."""
    return {"kind": "ramp", "stops": stops, "lo": lo_label or ("≤ " if clip[0] else "") + nice(lo),
            "hi": hi_label or ("≥ " if clip[1] else "") + nice(hi), "unit_es": unit_es, "unit_en": unit_en}


def legend_classes(items: list[tuple]) -> dict:
    """items: (hex, es, en), in the order shown."""
    return {"kind": "classes", "items": [{"c": c, "es": es, "en": en} for c, es, en in items]}


def family_legend(present: set) -> dict:
    return legend_classes([(c, es, en) for k, (c, es, en) in FAMILY.items() if k in present])


def landvals(a: np.ma.MaskedArray) -> np.ndarray:
    return a.compressed() if a.shape != land.shape else a[land & ~np.ma.getmaskarray(a)].compressed()


def url_of(layer_id: str) -> list[str]:
    return layers[layer_id]["code"]["urls"]


def stac_classes(collection: str, asset: str) -> dict:
    j = requests.get(f"https://planetarycomputer.microsoft.com/api/stac/v1/collections/{collection}", headers=UA, timeout=TIMEOUT).json()
    return {c["value"]: c["description"] for c in j["item_assets"][asset]["classification:classes"]}


# %% 5️⃣ One drawing per layer. Each returns (picture fields, «what it shows», legend).
# =============================================================================
def prism_pr_1963_1995():
    p = raw("prism-pr-1963-1995", "PRISM_ppt_pr_1963-1995_normal_450mM1_annual_asc.zip")
    a = warp(f"/vsizip/{p}/PRISM_ppt_pr_1963-1995_normal_450mM1_annual_asc.asc", Resampling.average, nodata=-9999)
    a = a / 100   # stored as mm × 100 (PRISM's metadata, …_annual.xml: «mm*100»)
    v = landvals(a); lo, hi = np.percentile(v, [2, 98])   # 2–98 %: a few extreme cells don't flatten the ramp
    d = datetime.now(ZoneInfo("America/Puerto_Rico")); made = f"{d.day} {d:%b %Y}"   # PRISM's own example: «16 Dec 2025»
    notice = f"Copyright ©{d.year}, PRISM Group, Oregon State University, https://prism.oregonstate.edu,\nmap created {made}."
    pic = finish("prism-pr-1963-1995", ramp(a, lo, hi, SEQ), notice=notice)
    return pic, ("Lluvia anual promedio", "Average annual rainfall"), legend_ramp(SEQ, lo, hi, "mm", "mm", clip=(True, True)), {
        "credit_es": f"Datos: PRISM Group, Oregon State University, https://prism.oregonstate.edu, consultados el {d.day} de "
                     f"{['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'][d.month - 1]} de {d.year}.",
        "credit_en": f"Data: PRISM Group, Oregon State University, https://prism.oregonstate.edu, accessed {made}."}


def chelsa_v2_1():
    a = warp("/vsicurl/" + url_of("chelsa-v2-1")[0], Resampling.average, nodata=None)
    a = np.ma.masked_array(a.data * 0.1 - 273.15, a.mask | ~land)   # file scale 0.1, offset −273.15 → °C (file tags)
    v = landvals(a); lo, hi = np.percentile(v, [2, 98])
    return finish("chelsa-v2-1", ramp(a, lo, hi, SEQ)), ("Temperatura media anual, 1981–2010", "Mean annual temperature, 1981–2010"), legend_ramp(SEQ, lo, hi, "°C", "°C", clip=(True, True)), {}


def usgs_3dep_13():
    a = mosaic([warp("/vsicurl/" + u, Resampling.average) for u in url_of("usgs-3dep-13")])
    a = np.ma.masked_less(a, 0)       # the 1/3″ DEM marks the sea with nodata; a few coastal cells are just below 0
    hi = float(np.percentile(landvals(a), 99.5))
    return finish("usgs-3dep-13", ramp(a, 0, hi, RELIEF)), ("Elevación", "Elevation"), legend_ramp(RELIEF, 0, hi, "m", "m", clip=(False, True)), {}


def ncei_cudem_pr_ninth():
    base = url_of("ncei-cudem-pr-ninth")[0].rsplit("/", 1)[0] + "/"
    vrt = requests.get(url_of("ncei-cudem-pr-ninth")[0], headers=UA, timeout=TIMEOUT).text
    tiles = sorted(set(re.findall(r"<SourceFilename[^>]*>\./([^<]+)</SourceFilename>", vrt)))
    # The VRT of all 26 tiles is too slow to warp (each 3 m tile read in full); each tile's own ×16 overview is enough.
    a = fill_seams(mosaic([warp("/vsicurl/" + base + t, Resampling.average, OVERVIEW_LEVEL=3) for t in tiles]))
    deep = float(np.percentile(a.compressed()[a.compressed() < 0], 2)); high = float(np.percentile(a.compressed()[a.compressed() > 0], 99.5))
    sea = ramp(np.ma.masked_array(-a.data, a.mask | (a.data >= 0)), 0, -deep, SEA)   # depth as a positive number
    up = ramp(np.ma.masked_array(a.data, a.mask | (a.data < 0)), 0, high, RELIEF)
    rgba = np.where(up[..., 3:] > 0, up, sea)
    print(f"{now()} 🌊 CUDEM: {len(tiles)} tiles; depth to {deep:,.0f} m (2nd percentile), height to {high:,.0f} m")
    leg = {"kind": "diverging", "sea": SEA, "land": RELIEF, "lo": "≥ " + nice(-deep), "mid": "0", "hi": "≥ " + nice(high), "unit_es": "m", "unit_en": "m"}
    return finish("ncei-cudem-pr-ninth", rgba, sea_data=True), ("Profundidad y elevación", "Depth and elevation"), leg, {}


def esa_worldcover():
    names = stac_classes("esa-worldcover", "map")
    fam = {10: "bosque", 20: "matorral", 30: "agricola", 40: "agricola", 50: "urbano", 60: "desnudo", 80: "agua", 90: "humedal", 95: "humedal"}
    a = mosaic([warp("/vsicurl/" + u, Resampling.mode) for u in url_of("esa-worldcover")])
    present = {fam[v] for v in np.unique(a.compressed()) if v in fam}
    print(f"{now()} 🌿 WorldCover classes (STAC): " + "; ".join(f"{k} {names[k]} → {fam.get(k, '—')}" for k in sorted(names)))
    rgba = classes(a, {v: FAMILY[f][0] for v, f in fam.items()})
    return finish("esa-worldcover", rgba), ("Cobertura del terreno en 2021, en grupos", "Land cover in 2021, grouped"), family_legend(present), {"grouped": len(names)}


def noaa_ccap_pr_2010():
    names = stac_classes("noaa-c-cap", "data")
    fam = {2: "urbano", 3: "urbano", 4: "urbano", 5: "urbano", 6: "agricola", 7: "agricola", 8: "agricola", 9: "bosque", 10: "bosque",
           11: "bosque", 12: "matorral", 13: "humedal", 14: "humedal", 15: "humedal", 16: "humedal", 17: "humedal", 18: "humedal",
           19: "desnudo", 20: "desnudo", 21: "agua", 22: "humedal", 23: "humedal"}
    tok = requests.get("https://planetarycomputer.microsoft.com/api/sas/v1/token/noaa-c-cap", headers=UA, timeout=TIMEOUT).json()["token"]
    a = warp("/vsicurl/https://ai4edataeuwest.blob.core.windows.net/noaa-c-cap/pr_2010_ccap_hr_land_cover20170214_30m.tif?" + tok, Resampling.mode)
    present = {fam[v] for v in np.unique(a.compressed()) if v in fam}
    print(f"{now()} 🌿 C-CAP classes (STAC): " + "; ".join(f"{k} {names[k]} → {fam.get(k, '—')}" for k in sorted(names)))
    return finish("noaa-ccap-pr-2010", classes(a, {v: FAMILY[f][0] for v, f in fam.items()})), \
        ("Cobertura del terreno en 2010, en grupos", "Land cover in 2010, grouped"), family_legend(present), {"grouped": len(names) - 2}


def helmer_forest_formations_2000():
    z = raw("helmer-forest-formations-2000", "RDS-2023-0022.zip")
    names = dict(line.split("\t", 1) for line in zipfile.ZipFile(z).read("Data/PuertoRico_class_list_cloudf2class.txt").decode("latin-1").splitlines()[1:] if "\t" in line)
    # The point of this map is its forest formations, so forest is split by climate (the publisher's class names).
    dry, moist, cloud = "#A3B86C", "#2E7A48", "#123F2A"
    colour = {1: FAMILY["urbano"][0], 2: FAMILY["urbano"][0], 3: FAMILY["agricola"][0], 4: FAMILY["agricola"][0], 5: FAMILY["agricola"][0],
              6: FAMILY["agricola"][0], 7: dry, 8: dry, 9: dry, 10: dry, 11: dry, 12: dry, 13: moist, 14: moist, 15: moist, 16: moist,
              17: moist, 18: cloud, 29: cloud, 19: FAMILY["humedal"][0], 21: FAMILY["humedal"][0], 22: FAMILY["humedal"][0],
              23: FAMILY["humedal"][0], 24: FAMILY["humedal"][0], 20: FAMILY["desnudo"][0], 25: FAMILY["desnudo"][0],
              26: FAMILY["desnudo"][0], 27: FAMILY["desnudo"][0], 28: FAMILY["agua"][0]}
    print(f"{now()} 🌳 formations: " + "; ".join(f"{k} {v.strip()} → {colour.get(int(k), '—')}" for k, v in names.items()))
    a = warp(f"/vsizip/{z}/Data/PR_Land_Cover_TIFF/IITF_GISciRS44_puertorico_landcov2000_cloudfor2class.tif", Resampling.mode)
    leg = legend_classes([(dry, "Bosque y matorral seco y semicaducifolio", "Dry and semi-deciduous forest and woodland"),
                          (moist, "Bosque siempreverde estacional y húmedo", "Seasonal evergreen and evergreen forest"),
                          (cloud, "Bosque nuboso y de palma de sierra", "Cloud and sierra palm forest"),
                          (FAMILY["humedal"][0], "Humedal y manglar", "Wetland and mangrove"),
                          (FAMILY["agricola"][0], "Agricultura y pastos", "Agriculture and pasture"),
                          (FAMILY["urbano"][0], "Urbano", "Developed")])
    return finish("helmer-forest-formations-2000", classes(a, colour)), ("Formaciones de bosque en 2000, en grupos", "Forest formations in 2000, grouped"), leg, {"grouped": len(names) - 1}


def helmer_forest_age():
    z = raw("helmer-forest-age", "RDS-2023-0004_Data.zip")
    a = warp(f"/vsizip/{z}/Data/prvi_forest_age_class/prvi_forest_age_class_2001.tif", Resampling.mode)
    # Attribute table: class → age at the start of 2001 (years). Class 1 is land mapped as nonforest in 2000: not shown.
    ages = {2: 4.5, 3: 16, 4: 36, 5: 36, 6: 57.5, 7: 57.5}
    stops = {4.5: SEQ[1], 16: SEQ[2], 36: SEQ[4], 57.5: SEQ[5]}
    leg = legend_classes([(stops[4.5], "≈ 4 años", "≈ 4 years"), (stops[16], "≈ 16", "≈ 16"), (stops[36], "≈ 36", "≈ 36"), (stops[57.5], "≥ 57", "≥ 57")])
    return finish("helmer-forest-age", classes(a, {k: stops[v] for k, v in ages.items()})), ("Edad del bosque en 2001", "Forest age in 2001"), leg, {}


def helmer_forest_types_biomass():
    z = raw("helmer-forest-types-biomass", "RDS-2023-0045_Data.zip")
    a = warp(f"/vsizip/{z}/Data/Cubist/Helmer_etal_2018_cubist_aboveground_live_dry_biomass.img", Resampling.average, nodata=-1)
    a = np.ma.masked_array(a.data, np.ma.getmaskarray(a) | ~land)
    hi = float(np.percentile(landvals(a), 98))
    return finish("helmer-forest-types-biomass", ramp(a, 0, hi, SEQ)), ("Biomasa aérea viva", "Aboveground live biomass"), legend_ramp(SEQ, 0, hi, "t/ha", "t/ha", clip=(False, True)), {}


def hansen_gfc_v1_13():
    # Share of each picture cell where forest was lost 2001–2025: lossyear > 0, read at 5× the grid and averaged.
    s = 5
    a = warp("/vsicurl/" + url_of("hansen-gfc-v1-13")[0], Resampling.nearest, nodata=255, scale=s)
    lost = (a.filled(0) > 0).reshape(PIC_H, s, PIC_W, s).mean(axis=(1, 3)) * 100
    share = np.ma.masked_array(lost, ~land | (lost == 0))
    hi = float(np.percentile(share.compressed(), 98))
    leg = legend_ramp(LOSS, 0, hi, "% de la celda", "% of the cell", lo_label="> 0", clip=(False, True))
    return finish("hansen-gfc-v1-13", ramp(share, 0, hi, LOSS)), ("Pérdida de cobertura arbórea, 2001–2025", "Tree cover loss, 2001–2025"), leg, {}


def nccos_benthic_pr_1999():
    shp = f"/vsizip/{raw('nccos-benthic-pr-1999', 'p_rico.zip')}/p_rico.shp"
    # Some rings in this 1999 shapefile do not close, which GEOS refuses. The raw geometry bytes are read instead and
    # shapely closes those rings (on_invalid="fix"); no polygon is dropped, and how many were fixed is printed.
    meta, _, wkb, fields = pyogrio.raw.read(shp)
    geom = shapely.from_wkb(wkb, on_invalid="fix")
    fixed = int(sum(1 for w in wkb if w is not None and shapely.from_wkb(w, on_invalid="ignore") is None))
    g = gpd.GeoDataFrame(dict(zip(meta["fields"], fields)), geometry=geom, crs=meta["crs"])
    print(f"{now()} 🐚 NCCOS: {len(g):,} polygons, {fixed:,} with an unclosed ring closed, {g.geometry.isna().sum():,} empty")
    g = g.loc[g.geometry.notna()].to_crs("EPSG:4326")
    kinds = [("Unconsolidated Sediments", "#E8D9A8", "Sedimento suelto"), ("Submerged Vegetation", "#7FB27A", "Vegetación sumergida"),
             ("Uncolonized Hardbottom", "#B9B4AA", "Fondo duro sin colonizar"), ("Coral Reef and Colonized Hardbottom", "#D2654E", "Arrecife de coral y fondo duro colonizado")]
    mangrove = "#2F6B5E"
    def vec(d):
        for hab, c, _ in kinds:   # big sand and seagrass polygons first, reefs on top
            draw_polys(d, g.loc[g.HABITAT == hab].geometry, hex2rgb(c) + (255,))
        draw_polys(d, g.loc[g.TYPE == "Mangrove"].geometry, hex2rgb(mangrove) + (255,))
    leg = legend_classes([(c, es, hab) for hab, c, es in kinds[::-1]] + [(mangrove, "Manglar", "Mangrove")])
    return finish("nccos-benthic-pr-1999", None, vectors=vec), ("Hábitats del fondo marino", "Seafloor habitats"), leg, {}


def usgs_karst_ofr2010_1104():
    g = gpd.read_file(f"/vsizip/{raw('usgs-karst-ofr2010-1104', 'karstmap.zip')}/karstmap/Puerto_Rico_karst.shp").to_crs("EPSG:4326")
    age = {"K": "Cretácico", "Q": "Cuaternario", "Qb": "Cuaternario", "Qbo": "Cuaternario", "Qr": "Cuaternario",
           "Tcm": "Terciario", "Tl": "Terciario", "Tli": "Terciario", "Tls": "Terciario", "Tm": "Terciario"}
    col = {"Cretácico": ("#4B6C8F", "Cretaceous"), "Terciario": ("#7FA8C9", "Tertiary"), "Cuaternario": ("#C9DDEB", "Quaternary")}
    assert set(g.MAP_UNIT) <= set(age), set(g.MAP_UNIT) - set(age)
    def vec(d):
        for a, (c, _) in col.items():
            draw_polys(d, g.loc[g.MAP_UNIT.map(age) == a].geometry, hex2rgb(c) + (255,))
    leg = legend_classes([(c, f"Roca carbonatada del {a}", f"{en} carbonate rock") for a, (c, en) in col.items()])
    return finish("usgs-karst-ofr2010-1104", None, vectors=vec), ("Rocas del carso, por edad", "Karst rocks, by age"), leg, {}


def usgs_geology_ofr98_38():
    g = gpd.read_file(GEOLOGY_GPKG)
    # Map units start with their age letter (USGS convention): Q Quaternary, T Tertiary, K Cretaceous, J Jurassic.
    eras = {"Q": ("#F2E6A8", "Cuaternario", "Quaternary"), "T": ("#E3B77A", "Terciario", "Tertiary"),
            "K": ("#8FB08A", "Cretácico", "Cretaceous"), "J": ("#6C7FA8", "Jurásico", "Jurassic")}
    first = g.FMATN.astype(str).str.strip().str[:1].str.upper()
    other = "#C9C1D6"
    print(f"{now()} 🪨 geology units by first letter: {first.value_counts().to_dict()}")
    def vec(d):
        for k, (c, *_) in eras.items():
            draw_polys(d, g.loc[first == k].geometry, hex2rgb(c) + (255,))
        draw_polys(d, g.loc[~first.isin(list(eras)) & (g.FMATN.astype(str).str.strip() != "")].geometry, hex2rgb(other) + (255,))
    present = [k for k in eras if (first == k).any()]
    leg = legend_classes([eras[k] for k in present] + ([(other, "Otras unidades", "Other units")] if (~first.isin(list(eras))).any() else []))
    # The Mona and Vieques sheets carry only geologic provinces (PROV), no map units: those islands stay grey.
    return finish("usgs-geology-ofr98-38", None, vectors=vec), ("Unidades geológicas, por edad", "Geologic units, by age"), leg, {
        "units": int(g.FMATN.nunique()),
        "pic_note_es": "Para Mona, Vieques y Culebra el archivo trae solo provincias geológicas, sin unidades: quedan en gris.",
        "pic_note_en": "For Mona, Vieques and Culebra the file has only geologic provinces, no units: they stay grey."}


def usgs_wbd_21():
    p = f"/vsizip/{raw('usgs-wbd-21', 'WBD_21_HU2_GPKG.zip')}/WBD_21_HU2_GPKG.gpkg"
    hu12 = gpd.read_file(p, layer="WBDHU12").to_crs("EPSG:4326"); hu8 = gpd.read_file(p, layer="WBDHU8").to_crs("EPSG:4326")
    def vec(d):
        draw_polys(d, hu12.geometry, hex2rgb(SEQ[0]) + (255,))
        draw_lines(d, hu12.geometry.boundary, hex2rgb(SEQ[3]) + (255,), 0.6)
        draw_lines(d, hu8.geometry.boundary, hex2rgb(SEQ[5]) + (255,), 1.6)
    leg = legend_classes([(SEQ[5], "Cuenca (HU8)", "Subbasin (HU8)"), (SEQ[3], "Subcuenca (HU12)", "Subwatershed (HU12)")])
    leg["kind"] = "lines"
    return finish("usgs-wbd-21", None, vectors=vec), ("Cuencas hidrográficas", "Watersheds"), leg, {"hu12": len(hu12), "hu8": len(hu8)}


def usgs_nhd_pr():
    p = f"/vsizip/{raw('usgs-nhd-pr', 'NHD_H_Puerto_Rico_State_GPKG.zip')}/NHD_H_Puerto_Rico_State_GPKG.gpkg"
    flow = gpd.read_file(p, layer="NHDFlowline", columns=["ftype"]).to_crs("EPSG:4326")
    water = gpd.read_file(p, layer="NHDWaterbody", columns=["ftype"]).to_crs("EPSG:4326")
    blue = hex2rgb(SEA[3]) + (255,)
    def vec(d):
        draw_lines(d, flow.geometry, blue, 0.45)
        draw_polys(d, water.geometry, blue)
    leg = legend_classes([(SEA[3], "Ríos, quebradas y cuerpos de agua", "Streams, rivers and water bodies")]); leg["kind"] = "lines"
    return finish("usgs-nhd-pr", None, vectors=vec), ("Red de ríos y quebradas", "Stream network"), leg, {"flowlines": len(flow)}


def padus_4_1():
    # GAP status labels follow USGS PAD-US definitions (1–2 managed for biodiversity, 3 multiple uses, 4 no known mandate).
    # Reuses the PAD-US 4.1 fee polygons already downloaded for the place search (raw/padus_4_1, 2026-12-17).
    g = gpd.read_file(PADUS_JSON)
    assert g.crs.to_epsg() == 4326, g.crs
    gap = {"1": ("#0B4437", "GAP 1: biodiversidad; las perturbaciones naturales siguen", "GAP 1: biodiversity; natural disturbances proceed"),
           "2": ("#4B9080", "GAP 2: biodiversidad; las perturbaciones se suprimen", "GAP 2: biodiversity; disturbances suppressed"),
           "3": ("#B3D3CB", "GAP 3: usos múltiples", "GAP 3: multiple uses"),
           "4": ("#D9C2A2", "GAP 4: sin mandato conocido", "GAP 4: no known mandate")}
    st = g.GAP_Sts.astype(str).str.strip()
    print(f"{now()} 🛡️  PAD-US: {len(g):,} polygons; GAP status {st.value_counts().to_dict()}")
    def vec(d):
        for k in ["4", "3", "2", "1"]:   # strictest on top where units overlap
            draw_polys(d, g.loc[st == k].geometry, hex2rgb(gap[k][0]) + (255,))
    leg = legend_classes([gap[k] for k in ["1", "2", "3", "4"] if (st == k).any()])
    return finish("padus-4-1", None, vectors=vec), ("Áreas protegidas, por estado GAP", "Protected areas, by GAP status"), leg, {}


def topobathy(a: np.ma.MaskedArray) -> tuple[np.ndarray, dict]:
    """Depth (blues) and height (earth tones) on either side of 0 m, as for CUDEM; ends at the 2nd / 99.5th percentile."""
    v = a.compressed()
    deep = float(np.percentile(v[v < 0], 2)); high = float(np.percentile(v[v > 0], 99.5))
    sea = ramp(np.ma.masked_array(-a.data, np.ma.getmaskarray(a) | (a.data >= 0)), 0, -deep, SEA)
    up = ramp(np.ma.masked_array(a.data, np.ma.getmaskarray(a) | (a.data < 0)), 0, high, RELIEF)
    leg = {"kind": "diverging", "sea": SEA, "land": RELIEF, "lo": "≥ " + nice(-deep), "mid": "0", "hi": "≥ " + nice(high), "unit_es": "m", "unit_en": "m"}
    return np.where(up[..., 3:] > 0, up, sea), leg


def gebco_2026():
    # The OPeNDAP text answer: lon and lat lists, then one line per row: «[i], v, v, …». Parsed, then warped like a file.
    lines = raw("gebco-2026", "gebco_2026_pr_clip.dods.txt").read_text(encoding="utf-8").splitlines()
    nums = lambda line: np.array([float(x) for x in line.split(",")])
    lon = nums(lines[lines.index("lon[690]") + 1]); lat = nums(lines[lines.index("lat[175]") + 1])
    start = next(i for i, l in enumerate(lines) if l.startswith("elevation.elevation["))
    z = np.array([nums(l.split(",", 1)[1]) for l in lines[start + 1:start + 1 + len(lat)]], dtype=np.float32)
    assert z.shape == (len(lat), len(lon)), z.shape
    if lat[0] < lat[-1]:          # rows go south → north in the grid; a raster goes north → south
        z, lat = z[::-1], lat[::-1]
    d = 1 / 240
    t = rasterio.transform.from_origin(lon[0] - d / 2, lat[0] + d / 2, d, d)
    with rasterio.io.MemoryFile() as mem:
        with mem.open(driver="GTiff", width=z.shape[1], height=z.shape[0], count=1, dtype="float32", crs="EPSG:4326", transform=t) as ds:
            ds.write(z, 1)
        a = warp(mem.name, Resampling.bilinear, nodata=-32768)   # 15″ is coarser than the picture: interpolate
    rgba, leg = topobathy(a)
    return finish("gebco-2026", rgba, sea_data=True), ("Profundidad y elevación", "Depth and elevation"), leg, {}


def usgs_wrf_pr_usvi():
    from scipy.spatial import cKDTree
    import numcodecs
    blosc = numcodecs.Blosc()
    def chunk(key, shape, dtype="<f4"):
        return np.frombuffer(blosc.decode(raw("usgs-wrf-pr-usvi", "zarr/" + key.replace("/", "__")).read_bytes()), dtype=dtype).reshape(shape)
    # Full arrays are 110 × 265 (y, x) in chunks of 60 × 145: the edge chunks are stored padded to the full chunk size
    def grid2d(var):
        rows = [np.hstack([chunk(f"{var}/{y}.{x}", (60, 145)) for x in (0, 1)]) for y in (0, 1)]
        return np.vstack(rows)[:110, :265]
    lat, lon = grid2d("XLAT"), grid2d("XLONG")
    days = chunk("Time/0", (504,), "<i4")
    months = [(datetime(1985, 1, 1) + pd.Timedelta(days=int(d))).year for d in days]
    hist = np.array([1985 <= y <= 2005 for y in months])
    assert hist[:252].all() and not hist[252:].any(), "the historical run is not months 0–251"
    # Rainfall chunks are (150 months, 60, 145): join x, then y, then the two time blocks → (300, 120, 290), padded
    blocks = [np.concatenate([np.concatenate([chunk(f"{WRF_VAR}/{t}.{y}.{x}", (150, 60, 145)) for x in (0, 1)], axis=2)
                              for y in (0, 1)], axis=1) for t in (0, 1)]
    pr = np.concatenate(blocks, axis=0)
    pr = pr[:252, :110, :265]                                   # months 0–251 = 1985–2005
    annual = np.nansum(pr, axis=0) / 21                        # mean annual total, mm (21 years)
    n_nan = int(np.isnan(pr).any(axis=0).sum())
    print(f"{now()} 🌧️  WRF: {pr.shape[0]} months; cells with a missing month: {n_nan}; annual mean {np.nanmin(annual):,.0f}–{np.nanmax(annual):,.0f} mm")
    # Nearest model cell for each picture pixel (cells are ≈ 2 km; pixels ≈ 0.3 km), in the picture's stretched units
    tree = cKDTree(np.c_[lon.ravel() * K, lat.ravel()])
    cols, rows = np.meshgrid(np.arange(PIC_W) + 0.5, np.arange(PIC_H) + 0.5)
    px_lon = EXT["w"] + cols * (EXT["e"] - EXT["w"]) / PIC_W; px_lat = EXT["n"] - rows * (EXT["n"] - EXT["s"]) / PIC_H
    _, idx = tree.query(np.c_[px_lon.ravel() * K, px_lat.ravel()])
    a = np.ma.masked_invalid(annual.ravel()[idx].reshape(PIC_H, PIC_W))
    a = np.ma.masked_array(a.data, np.ma.getmaskarray(a) | ~land)
    lo, hi = np.percentile(landvals(a), [2, 98])
    return finish("usgs-wrf-pr-usvi", ramp(a, lo, hi, SEQ)), ("Lluvia anual simulada, 1985–2005 (WRF con CESM)", "Simulated annual rainfall, 1985–2005 (WRF with CESM)"), \
        legend_ramp(SEQ, lo, hi, "mm", "mm", clip=(True, True)), {}


def nrcs_ssurgo_pr():
    # SSURGO itself is vector; gNATSGO (July 2020) is USDA's raster built from it, on Planetary Computer (CC0).
    # Soil organic carbon to 1 m, g C/m² → kg C/m².
    tok = requests.get("https://planetarycomputer.microsoft.com/api/sas/v1/token/soils/gnatsgo", headers=UA, timeout=TIMEOUT).json()["token"]
    items = requests.post("https://planetarycomputer.microsoft.com/api/stac/v1/search", headers=UA, timeout=TIMEOUT,
                          json={"collections": ["gnatsgo-rasters"], "bbox": [EXT["w"], EXT["s"], EXT["e"], EXT["n"]], "limit": 10}).json()["features"]
    a = mosaic([warp("/vsicurl/" + it["assets"]["soc0_100"]["href"] + "?" + tok, Resampling.average, nodata=-9999) for it in items])
    print(f"{now()} 🟤 gNATSGO: {len(items)} tiles: " + ", ".join(it["id"] for it in items))
    a = np.ma.masked_array(a.data / 1000, np.ma.getmaskarray(a) | ~land)
    hi = float(np.percentile(landvals(a), 98))
    return finish("nrcs-ssurgo-pr", ramp(a, 0, hi, RELIEF)), ("Carbono orgánico del suelo hasta 1 m (gNATSGO 2020)", "Soil organic carbon to 1 m (gNATSGO 2020)"), \
        legend_ramp(RELIEF, 0, hi, "kg C/m²", "kg C/m²", clip=(False, True)), {
        "credit_es": "Imagen hecha con gNATSGO (USDA, julio de 2020), el ráster que el USDA construye a partir de SSURGO.",
        "credit_en": "Picture made from gNATSGO (USDA, July 2020), the raster USDA builds from SSURGO."}


def usfs_tcc_prusvi():
    z = raw("usfs-tcc-prusvi", "nlcd_tcc_prusvi_2025_v2025-6_wgs84.zip")
    a = warp(f"/vsizip/{z}/nlcd_tcc_prusvi_wgs84_v2025-6_20250101_20251231.tif", Resampling.average)
    a = np.ma.masked_array(a.data, np.ma.getmaskarray(a) | ~land | (a.data > 100))   # % cover; >100 are the file's codes
    return finish("usfs-tcc-prusvi", ramp(a, 0, 100, SEQ)), ("Cobertura de copa de árboles en 2025", "Tree canopy cover in 2025"), \
        legend_ramp(SEQ, 0, 100, "%", "%"), {}



def s2biophys_v03():
    # 2025 effective leaf area index at 100 m: only the overview the picture needs is read from the 28 GB global COG.
    # Stored ×1000, nodata −9999 (file tags; article). Desecheo, Monito and Caja de Muertos have no value: they stay grey.
    a = warp("/vsicurl/" + url_of("s2biophys-v03")[0], Resampling.average, nodata=-9999)
    a = np.ma.masked_array(a.data / 1000, np.ma.getmaskarray(a) | ~land)
    hi = float(np.percentile(landvals(a), 98))
    return finish("s2biophys-v03", ramp(a, 0, hi, SEQ)), ("Índice de área foliar efectivo en 2025", "Effective leaf area index in 2025"), \
        legend_ramp(SEQ, 0, hi, "m²/m²", "m²/m²", clip=(False, True)), {}


def daymet_v4r1():
    import numcodecs
    blosc = numcodecs.Blosc()
    def chunk(key, shape, dtype="<f4"):
        return np.frombuffer(blosc.decode(raw("daymet-v4r1", "zarr/" + key.replace("/", "__")).read_bytes()), dtype=dtype).reshape(shape)
    x, y = chunk("x/0", (364,)), chunk("y/0", (231,))
    for yr in DAYMET_YEARS:   # time is «days since 1980-07-01 12:00»; chunk i must be year 1980 + i
        assert (datetime(1980, 7, 1) + pd.Timedelta(days=int(chunk(f"time/{yr - 1980}", (1,), "<i8")[0]))).year == yr
    pr = np.stack([chunk(f"prcp/{yr - 1980}.0.0", (231, 364)) for yr in DAYMET_YEARS])
    annual = pr.mean(axis=0)            # NaN (the sea) stays NaN; no land cell lacks a year (checked below)
    n_gap = int((np.isnan(pr).any(axis=0) & ~np.isnan(pr).all(axis=0)).sum())
    # Daymet's own Lambert conformal conic (from the store's grid_mapping attributes): nearest 1 km cell per pixel
    lcc = pyproj.CRS.from_cf({"grid_mapping_name": "lambert_conformal_conic", "standard_parallel": [25.0, 60.0],
                              "longitude_of_central_meridian": -100.0, "latitude_of_projection_origin": 42.5,
                              "false_easting": 0.0, "false_northing": 0.0, "semi_major_axis": 6378137.0, "inverse_flattening": 298.257223563})
    cols, rows = np.meshgrid(np.arange(PIC_W) + 0.5, np.arange(PIC_H) + 0.5)
    px_lon = EXT["w"] + cols * (EXT["e"] - EXT["w"]) / PIC_W; px_lat = EXT["n"] - rows * (EXT["n"] - EXT["s"]) / PIC_H
    X, Y = pyproj.Transformer.from_crs(4326, lcc, always_xy=True).transform(px_lon, px_lat)
    ix = np.rint((X - x[0]) / (x[1] - x[0])).astype(int); iy = np.rint((Y - y[0]) / (y[1] - y[0])).astype(int)
    inside = (ix >= 0) & (ix < x.size) & (iy >= 0) & (iy < y.size)
    a = np.full((PIC_H, PIC_W), np.nan, np.float32)
    a[inside] = annual[iy[inside], ix[inside]]
    a = np.ma.masked_array(a, np.isnan(a) | ~land)
    print(f"{now()} 🌧️  Daymet: {len(DAYMET_YEARS)} years; land cells missing a year: {n_gap}; "
          f"annual mean {np.nanmin(annual):,.0f}–{np.nanmax(annual):,.0f} mm")
    lo, hi = np.percentile(landvals(a), [2, 98])
    return finish("daymet-v4r1", ramp(a, lo, hi, SEQ)), ("Lluvia anual media, 1991–2020 (Daymet V4)", "Mean annual rainfall, 1991–2020 (Daymet V4)"), \
        legend_ramp(SEQ, lo, hi, "mm", "mm", clip=(True, True)), \
        {"credit_es": "Imagen hecha con la copia de Daymet V4 en Planetary Computer (1980–2020), no con V4 R1.",
         "credit_en": "Picture made from the Daymet V4 copy on Planetary Computer (1980–2020), not V4 R1."}


def usgs_3dep_1m():
    # Where a 1 m DEM exists, from the tile names (each a 10 km square), not the elevation itself: at this size 1 m
    # relief would look like the 1/3″ picture. A tile can reach past the lidar's edge, so coverage is approximate.
    tiles = json.loads(raw("usgs-3dep-1m", "s3_1m_tiles.json").read_text(encoding="utf-8"))
    cells = set()
    for names in tiles.values():
        for n in names:
            x, y = map(int, re.search(r"_x(\d+)y(\d+)_", n).groups())
            cells.add((26919 if x >= 50 else 26920, x, y))
    boxes, lines = [], []
    for epsg, side in ((26919, shapely.box(-70, 17, -66, 19)), (26920, shapely.box(-66, 17, -63, 19))):
        sq = gpd.GeoSeries([shapely.box(x * 1e4, (y - 1) * 1e4, (x + 1) * 1e4, y * 1e4) for e, x, y in cells if e == epsg], crs=epsg).to_crs(4326)
        boxes += list(sq)
        lines += list(sq.boundary.intersection(side))   # both zones tile the land near 66° W: draw each grid on its own side
    has = rasterize(((g, 1) for g in boxes), out_shape=land.shape, transform=T).astype(bool) & land
    print(f"{now()} 🛰️  3DEP 1 m: {len(cells)} distinct 10 km tiles in {len(tiles)} lidar projects ({', '.join(sorted(tiles))})")
    rgba = np.zeros((*land.shape, 4), np.uint8); rgba[has] = (*hex2rgb(SEQ[4]), 255)
    # Every island is covered, so a plain fill says little: the 10 km tile grid is drawn on top (land only shows it)
    grid = gpd.GeoSeries(lines, crs=4326).intersection(coast.union_all())
    return finish("usgs-3dep-1m", rgba, vectors=lambda d: draw_lines(d, grid, (255, 255, 255, 255), 0.8)), \
        ("Teselas de elevación a 1 m (cuadros de 10 km)", "1 m elevation tiles (10 km squares)"), \
        legend_classes([(SEQ[4], "Hay modelo de 1 m", "1 m model available"), ("#ECECEC", "No hay", "None")]), {}


def stac_search(collection: str, query: dict) -> list:
    body = {"collections": [collection], "bbox": [EXT["w"], EXT["s"], EXT["e"], EXT["n"]], "datetime": COMPOSITE_YEARS,
            "query": query, "limit": 1000}
    items = requests.post("https://planetarycomputer.microsoft.com/api/stac/v1/search", headers=UA, timeout=TIMEOUT, json=body).json()["features"]
    assert len(items) < 1000, "more than one page of scenes: narrow the search"
    return items


def composite(groups: dict, read) -> np.ma.MaskedArray:
    """groups: tile → scenes. For each tile, the per-pixel median of its COMPOSITE_N clearest scenes (read(scene) →
    3 × H × W masked array); then the tiles mosaicked. Kept per tile so memory stays small."""
    tiles = []
    for tile, scenes in sorted(groups.items()):
        best = sorted(scenes, key=lambda f: f["properties"]["eo:cloud_cover"])[:COMPOSITE_N]
        stack = np.ma.stack([read(f) for f in best])
        tiles.append(np.ma.median(stack, axis=0))
        print(f"{now()} 🛰️  {tile}: median of {len(best)} scenes (cloud {best[0]['properties']['eo:cloud_cover']:.1f}–"
              f"{best[-1]['properties']['eo:cloud_cover']:.1f} %)", flush=True)
    out = tiles[0]
    for t in tiles[1:]:           # first tile with a value wins, band by band
        out = np.ma.where(np.ma.getmaskarray(out), t, out)
    return out


def rgb_picture(rgb: np.ma.MaskedArray, lo: float, hi: float, gamma: float) -> np.ndarray:
    """True colour: each band stretched lo → hi, then a gamma lift; pixels with any band missing stay uncovered."""
    v = np.clip((rgb.filled(0).astype(np.float32) - lo) / (hi - lo), 0, 1) ** (1 / gamma)
    rgba = np.zeros((*land.shape, 4), np.uint8)
    rgba[..., :3] = np.moveaxis((v * 255).round().astype(np.uint8), 0, -1)
    rgba[..., 3] = np.where(np.ma.getmaskarray(rgb).any(axis=0), 0, 255)
    return rgba


def sentinel_2_l2a():
    tok = requests.get("https://planetarycomputer.microsoft.com/api/sas/v1/token/sentinel-2-l2a", headers=UA, timeout=TIMEOUT).json()["token"]
    # Mostly-full scenes only: a scene from an orbit that grazes a tile is cloud-free but nearly empty (first try:
    # one tile came out blank)
    items = stac_search("sentinel-2-l2a", {"eo:cloud_cover": {"lt": 10}, "s2:nodata_pixel_percentage": {"lt": 20}})
    groups = {}
    for f in items:
        groups.setdefault(f["properties"]["s2:mgrs_tile"], []).append(f)
    def read(f):   # «visual» is ESA's true-colour image (8-bit, nodata 0); its scene classification masks clouds
        rgb = warp("/vsicurl/" + f["assets"]["visual"]["href"] + "?" + tok, Resampling.average, nodata=0, bands=(1, 2, 3))
        scl = warp("/vsicurl/" + f["assets"]["SCL"]["href"] + "?" + tok, Resampling.mode, nodata=0)
        bad = np.ma.getmaskarray(scl) | np.isin(scl.filled(0), S2_SCL_BAD)
        return np.ma.masked_array(rgb.data, np.ma.getmaskarray(rgb) | bad[None])
    rgb = composite(groups, read)
    return finish("sentinel-2-l2a", rgb_picture(rgb, 0, 160, 1.3)), ("Color verdadero, mediana de 2024–2025", "True colour, 2024–2025 median"), legend_classes([]), \
        {"credit_es": f"Contiene datos modificados de Copernicus Sentinel (2024–2025). Mediana de las {COMPOSITE_N} escenas más despejadas de cada tesela, sin nubes ni sombras (máscara SCL).",
         "credit_en": f"Contains modified Copernicus Sentinel data (2024–2025). Median of the {COMPOSITE_N} clearest scenes of each tile, clouds and shadows masked (SCL)."}


def landsat_c2_l2():
    tok = requests.get("https://planetarycomputer.microsoft.com/api/sas/v1/token/landsat-c2-l2", headers=UA, timeout=TIMEOUT).json()["token"]
    items = stac_search("landsat-c2-l2", {"eo:cloud_cover": {"lt": 20}, "platform": {"in": ["landsat-8", "landsat-9"]}})
    groups = {}
    for f in items:
        groups.setdefault(f"{f['properties']['landsat:wrs_path']}/{f['properties']['landsat:wrs_row']}", []).append(f)
    def read(f):   # surface reflectance = DN × 0.0000275 − 0.2 (Collection 2 Level-2 scale); nodata 0
        bands = [warp("/vsicurl/" + f["assets"][b]["href"] + "?" + tok, Resampling.average, nodata=0) for b in ("red", "green", "blue")]
        qa = warp("/vsicurl/" + f["assets"]["qa_pixel"]["href"] + "?" + tok, Resampling.nearest, nodata=1)   # bit 0 = fill
        bad = np.ma.getmaskarray(qa) | ((qa.filled(1).astype(np.uint16) & LANDSAT_QA_BAD) > 0)
        rgb = np.ma.stack([b.astype(np.float32) * 0.0000275 - 0.2 for b in bands])
        return np.ma.masked_array(rgb.data, np.ma.getmaskarray(rgb) | bad[None])
    rgb = composite(groups, read)
    return finish("landsat-c2-l2", rgb_picture(rgb, 0, 0.2, 1.3)), ("Color verdadero, mediana de 2024–2025 (Landsat 8–9)", "True colour, 2024–2025 median (Landsat 8–9)"), legend_classes([]), \
        {"credit_es": f"Imágenes Landsat 8–9 cortesía del U.S. Geological Survey. Mediana de las {COMPOSITE_N} escenas más despejadas de cada órbita y fila, sin nubes ni sombras (banda QA).",
         "credit_en": f"Landsat 8–9 imagery courtesy of the U.S. Geological Survey. Median of the {COMPOSITE_N} clearest scenes of each path and row, clouds and shadows masked (QA band)."}

# catalog id → drawing (function names are the ids with «_» for «-»)
DRAW = {fn.__name__.replace("_", "-"): fn for fn in [
    prism_pr_1963_1995, chelsa_v2_1, usgs_3dep_13, ncei_cudem_pr_ninth, esa_worldcover, noaa_ccap_pr_2010,
    helmer_forest_formations_2000, helmer_forest_age, helmer_forest_types_biomass, hansen_gfc_v1_13,
    nccos_benthic_pr_1999, usgs_karst_ofr2010_1104, usgs_geology_ofr98_38, usgs_wbd_21, usgs_nhd_pr, padus_4_1,
    gebco_2026, usgs_wrf_pr_usvi, nrcs_ssurgo_pr, usfs_tcc_prusvi, s2biophys_v03, daymet_v4r1, usgs_3dep_1m,
    sentinel_2_l2a, landsat_c2_l2]}
missing = set(DRAW) - set(layers)
assert not missing, f"no such layer in catalog/layers.yaml: {missing}"

# %% 6️⃣ Draw, and write the legend file
# =============================================================================
previous = json.loads(OUT_JSON.read_text(encoding="utf-8"))["layers"] if OUT_JSON.exists() else {}
result, failed = dict(previous), []
with rasterio.Env(**GDAL_ENV):
    for lid, fn in DRAW.items():
        if (ONLY and lid not in ONLY) or (not OVERWRITE_PICTURES and lid in previous and (OUT_IMG / f"{lid}.webp").exists()):
            continue
        t0 = time.time()
        try:
            pic, (what_es, what_en), leg, extra = fn()
        except Exception as e:   # one layer failing must not stop the others; it is reported at the end
            failed.append((lid, f"{type(e).__name__}: {e}"))
            print(f"{now()} ❌ {lid}: {type(e).__name__}: {e}", flush=True)
            continue
        result[lid] = {**pic, "what_es": what_es, "what_en": what_en, "legend": leg,
                       "no_licence": not layers[lid].get("licence"), **extra}
        print(f"{now()} ✅ {lid} ({time.time() - t0:,.0f} s)", flush=True)

made = datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%Y-%m-%d")
tmp = OUT_JSON.with_suffix(".tmp.json")
tmp.write_text(json.dumps({"made": made, "layers": dict(sorted(result.items()))}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
os.replace(tmp, OUT_JSON)
print(f"{now()} 💾 {OUT_JSON}: {len(result)} of {len(layers)} layers have a picture")
for lid, err in failed:
    print(f"{now()} ⚠️  no picture: {lid}: {err}")
