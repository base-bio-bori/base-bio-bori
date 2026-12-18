# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "pillow==13.0.0",    # read the originals, turn them upright, resize, write WebP with no metadata
#   "shapely==2.2.0",    # which municipio each photo's GPS point falls in
#   "pyyaml==6.0.4",     # catalog/fotos.yaml
#   "tzdata==2026.6",    # America/Puerto_Rico timestamps on Windows
# ]
# ///
# =============================================================================
# 14_build_photos.py
# Purpose : the photo ribbon at the bottom of the homepage (decision 2026-12-18). Makes a small public copy of each
#           photo listed in catalog/fotos.yaml, with ALL metadata removed (the originals carry GPS coordinates,
#           and a photo of a sensitive species must not give away where it was taken), and a caption generalised
#           to the municipio and the year.
# Inputs  : catalog/fotos.yaml (kept by hand: file, alt text, credit, licence, optional species)
#           D:\basebiobori_data\raw\fotos\<file>  the originals (full size, with GPS; never published)
#           site/data/pr_municipios.geojson (step 01): the 78 municipio outlines, EPSG:4326
# Outputs : site/img/fotos/<n>.webp  long side PHOTO_PX, WebP, no EXIF/XMP/ICC metadata
#           site/data/fotos.json     {"made", "photos": [{img, w, h, alt_es, alt_en, place, year, credit, licence,
#                                     species?}, …]}, in the order of catalog/fotos.yaml
# Place   : the municipio whose outline holds the GPS point; a point off the coast takes the nearest municipio within
#           MAX_OFFSHORE_KM; no GPS (or an empty GPS block) → place null, shown as nothing. Never guessed.
# Year    : EXIF DateTimeOriginal (when the photo was taken), else null.
# Run     : uv run scripts/14_build_photos.py   after adding or changing a photo; look at the ribbon, then commit
# =============================================================================

# %% ⚙️ Settings
# =============================================================================
PHOTO_PX = 720           # long side of the public copy, px: the ribbon shows about 240 × 180 px, so 720 covers 2–3×
                         # screens for portraits too, while keeping each file small (≈ 40–90 KB)
WEBP_QUALITY = 78        # lossy WebP; photos, not maps
MAX_OFFSHORE_KM = 2.0    # a photo taken from a boat or the shore may fall just outside a municipio outline
OVERWRITE = True         # True = rebuild every copy; False = keep copies already made

# %% 📁 Paths (anchored to the project root, not the working directory)
# =============================================================================
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
LIST = PROJECT_ROOT / "catalog" / "fotos.yaml"
RAW = Path(r"D:\basebiobori_data\raw\fotos")
MUNIS = PROJECT_ROOT / "site" / "data" / "pr_municipios.geojson"
OUT_IMG = PROJECT_ROOT / "site" / "img" / "fotos"
OUT_JSON = PROJECT_ROOT / "site" / "data" / "fotos.json"

# %% 1. Read the list and the municipios
# =============================================================================
import json
import math
import os
from datetime import datetime
from zoneinfo import ZoneInfo

import yaml
from PIL import Image, ImageOps
from shapely.geometry import Point, shape


def now() -> str:
    return datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%Y-%m-%d %H:%M:%S %Z")


photos = yaml.safe_load(LIST.read_text(encoding="utf-8"))["photos"]
munis = [(f["properties"]["municipio"], shape(f["geometry"])) for f in json.loads(MUNIS.read_text(encoding="utf-8"))["features"]]
missing = [p["file"] for p in photos if not (RAW / p["file"]).exists()]
assert not missing, f"originals not found in {RAW}: {missing}"
print(f"{now()} 📷 {len(photos)} photos listed; {len(munis)} municipios", flush=True)

# %% 2. Place and year from each original's own metadata
# =============================================================================
def gps_point(exif) -> Point | None:
    """The photo's GPS position, or None when the block is missing or empty (some phones write NaN)."""
    g = exif.get_ifd(0x8825)
    try:
        lat = sum(float(v) / 60 ** i for i, v in enumerate(g[2])) * (-1 if g[1] == "S" else 1)
        lon = sum(float(v) / 60 ** i for i, v in enumerate(g[4])) * (-1 if g[3] == "W" else 1)
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return None
    return None if math.isnan(lat) or math.isnan(lon) else Point(lon, lat)


def municipio(p: Point | None) -> str | None:
    if p is None:
        return None
    name, geom = min(munis, key=lambda m: m[1].distance(p))
    km = geom.distance(p) * 111.32 * math.cos(math.radians(p.y))   # degrees → km, rough; only for the cut-off
    return name if km <= MAX_OFFSHORE_KM else None

# %% 3. Public copies with no metadata, and the list for the page
# =============================================================================
OUT_IMG.mkdir(parents=True, exist_ok=True)
out = []
for n, p in enumerate(photos, 1):
    src = Image.open(RAW / p["file"])
    exif = src.getexif()
    taken = exif.get_ifd(0x8769).get(36867)                         # DateTimeOriginal, «YYYY:MM:DD hh:mm:ss»
    place = municipio(gps_point(exif))
    im = ImageOps.exif_transpose(src).convert("RGB")                # upright, then drop the orientation tag with the rest
    im.thumbnail((PHOTO_PX, PHOTO_PX), Image.Resampling.LANCZOS)
    name = f"foto-{n:02d}.webp"
    dst = OUT_IMG / name
    if OVERWRITE or not dst.exists():
        clean = Image.new("RGB", im.size); clean.paste(im)          # a fresh image carries no EXIF, XMP or ICC data
        tmp = dst.with_suffix(".part.webp")
        clean.save(tmp, "WEBP", quality=WEBP_QUALITY, method=6)
        os.replace(tmp, dst)
    check = Image.open(dst)
    assert not check.getexif() and "xmp" not in check.info and "icc_profile" not in check.info, f"metadata left in {dst}"
    rec = {"img": f"img/fotos/{name}", "w": im.width, "h": im.height, "alt_es": p["alt_es"], "alt_en": p["alt_en"],
           "place": place, "year": int(taken[:4]) if taken else None, "credit": p["credit"], "licence": p["licence"],
           "taken": taken}
    if p.get("species"):
        rec["species"] = p["species"]
    out.append(rec)
    print(f"{now()}    {name}  {im.width}×{im.height}  {dst.stat().st_size / 1024:4.0f} KB  {place or '(sin lugar)'}, "
          f"{rec['year'] or '(sin año)'}  ← {p['file']}", flush=True)

# The list's own order is the ribbon's order (chosen by hand for variety); the exact date and time are not published
for r in out:
    del r["taken"]
tmp = OUT_JSON.with_suffix(".json.tmp")
tmp.write_text(json.dumps({"made": now(), "photos": out}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
os.replace(tmp, OUT_JSON)
print(f"{now()} 💾 {OUT_JSON}: {len(out)} photos, {sum(r['place'] is None for r in out)} with no place, "
      f"{sum(r['year'] is None for r in out)} with no year")
print(f"{now()} ✅ done")
