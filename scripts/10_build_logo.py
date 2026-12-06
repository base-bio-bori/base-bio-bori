# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "fonttools[woff]==4.69.1",   # glyph outlines from the site's own IBM Plex Sans (woff2 needs brotli, pulled in by [woff])
#   "uharfbuzz==0.57.0",         # text shaping (kerning) exactly as a browser does it
#   "pillow==13.0.0",            # PNG icons and favicon.ico
#   "tzdata==2026.6",            # Windows has no time-zone database; needed for America/Puerto_Rico timestamps
# ]
# ///
# =============================================================================
# 10_build_logo.py
# Purpose : Draw the base bio bori logo: the true coastline of Puerto Rico's main island, filled with
#           ≈ 4 km cells coloured by the real number of GBIF records in each (darker = more), cut at
#           the coast, with the coastline in dark orange; and the name, «base bio» bold, «bori» light.
#           Text is turned into outlines, so the files look the same where the font is not installed.
#           Layout rules (chosen with the project lead, 2026-12-06):
#             - stacked: the name is as wide as the island, coast to coast; gap = 0.8 × x-height;
#             - horizontal: name centred on the island, ascenders at 55 % of its height, 0.8 × x-height away;
#             - clear space around any version: one x-height of the name.
# Inputs  : site/data/pr_costa.geojson (US Census 2024 coastline, step 01)
#           site/data/grid.json (GBIF record counts per 0.02° cell, step 09)
#           site/fonts/ibm-plex-sans-latin-600-normal.woff2, ...-300-normal.woff2
# Outputs : site/img/logo-apilado.svg, logo-apilado-oscuro.svg (stacked; light and dark backgrounds)
#           site/img/logo-horizontal.svg, logo-horizontal-oscuro.svg (site header)
#           site/img/icono.svg (favicon and social), icono-180.png (Apple touch), icono-512.png
#           site/favicon.ico (16, 32, 48 px; browsers and crawlers ask for it at the site root)
# Run     : uv run scripts/10_build_logo.py
#           Not part of the routine reruns: the colours follow the record counts, so rerunning after a new
#           grid changes the logo a little. Rerun on purpose, look at the result, then commit.
# =============================================================================
import io
import json
import math
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw

# %% ⚙️ Settings
# =============================================================================
CELL_DEG = 0.04            # cell size, degrees (≈ 4 km): small enough to read as texture, big enough to see the data
OUTLINE_TOL = 0.002        # coastline simplification, degrees (≈ 200 m)
GAP = 0.12                 # space between cells, share of a cell; only where cells are ≥ 4 px on screen (below that, gaps read as grey haze)
NEAR = 0.8                 # gap between island and name, in x-heights of the name
H_TEXT = 0.55              # horizontal version: ascender height of the name / island height
RAMP = ["#FFE3D1", "#FFB98C", "#FF8A45", "#FF6000", "#B84300"]   # fewest → most records (quintiles of land cells); the site's orange
NO_RECORDS = {"light": "#D9D9D9", "dark": "#3A3A3A"}             # a cell with no record is grey, never the lightest orange
COAST = "#B84300"          # coastline: the ramp's darkest orange
INK = {"light": "#0B0B0B", "dark": "#FFFFFF"}
STACKED_W = 600            # nominal width of the stacked island, px (SVG scales; strokes are set for this size)
HORIZ_H = 40               # nominal island height in the horizontal version, px (the header shows it at ~ 34 px)
ICON_FILL = 0.90           # share of the icon's width the island fills
TILE = {"fill": "#FFFFFF", "stroke": "#E6E6E6", "radius": 0.18}   # icon background: white rounded square

# %% 📁 Paths
# =============================================================================
PROJECT_ROOT = Path(__file__).resolve().parents[1]
COAST_FILE = PROJECT_ROOT / "site" / "data" / "pr_costa.geojson"
GRID_FILE = PROJECT_ROOT / "site" / "data" / "grid.json"
FONT_BOLD = PROJECT_ROOT / "site" / "fonts" / "ibm-plex-sans-latin-600-normal.woff2"
FONT_LIGHT = PROJECT_ROOT / "site" / "fonts" / "ibm-plex-sans-latin-300-normal.woff2"
OUT_DIR = PROJECT_ROOT / "site" / "img"
OUT_ICO = PROJECT_ROOT / "site" / "favicon.ico"


def now() -> str:
    return datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%Y-%m-%d %H:%M:%S %Z")


def write_atomic(path: Path, data: bytes) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


OUT_DIR.mkdir(exist_ok=True)

# %% 1. Island: coastline and cells
# =============================================================================
# Main island only (the outlying islands did not read well at logo sizes). Units: x = degrees of
# longitude × cos(18.2°) east of the west tip (keeps the island's shape at its latitude), y = degrees
# south of the north tip.
coast = json.loads(COAST_FILE.read_text(encoding="utf-8"))
rings = [p[0] for p in coast["features"][0]["geometry"]["coordinates"]]


def ring_area(r: list) -> float:
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(r, r[1:] + r[:1]))) / 2


main = max(rings, key=ring_area)
W0, E0 = min(x for x, _ in main), max(x for x, _ in main)
S0, N0 = min(y for _, y in main), max(y for _, y in main)
K = math.cos(math.radians(18.2))
VW, VH = (E0 - W0) * K, N0 - S0


def rdp(pts: list, eps: float) -> list:
    """Douglas-Peucker simplification of an open line."""
    if len(pts) < 3:
        return pts
    (x1, y1), (x2, y2) = pts[0], pts[-1]
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy) or 1e-12
    d = [abs(dy * (x - x1) - dx * (y - y1)) / length for x, y in pts[1:-1]]
    i = max(range(len(d)), key=d.__getitem__)
    return rdp(pts[:i + 2], eps)[:-1] + rdp(pts[i + 1:], eps) if d[i] > eps else [pts[0], pts[-1]]


half = len(main) // 2   # a closed ring starts and ends on one point: simplify its two halves
outline = [((x - W0) * K, N0 - y) for x, y in rdp(main[:half + 1], OUTLINE_TOL)[:-1] + rdp(main[half:], OUTLINE_TOL)]


def inside(x: float, y: float, r: list) -> bool:
    c = False
    for (x1, y1), (x2, y2) in zip(r, r[1:] + r[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


grid = json.loads(GRID_FILE.read_text(encoding="utf-8"))
records: dict = {}
for c in grid["cells"]:   # each 0.02° grid cell goes to the logo cell holding its centre
    k = (int((c[0] + grid["grid_deg"] / 2 - W0) / CELL_DEG), int((c[1] + grid["grid_deg"] / 2 - S0) / CELL_DEG))
    records[k] = records.get(k, 0) + c[2]
ncol, nrow = math.ceil((E0 - W0) / CELL_DEG), math.ceil((N0 - S0) / CELL_DEG)
# Colour classes: quintiles of the cells whose centre is on land (the cells cut by the coast use the same breaks).
land = [records[(i, j)] for i in range(ncol) for j in range(nrow)
        if (i, j) in records and inside(W0 + (i + .5) * CELL_DEG, S0 + (j + .5) * CELL_DEG, main)]
land.sort()
breaks = [land[int(len(land) * f)] for f in (.2, .4, .6, .8)]



def touches_land(i: int, j: int) -> bool:
    """True if the cell overlaps the island: its centre or a corner is on land, or the coast passes through it."""
    w, s_, e, n = W0 + i * CELL_DEG, S0 + j * CELL_DEG, W0 + (i + 1) * CELL_DEG, S0 + (j + 1) * CELL_DEG
    pts = [((w + e) / 2, (s_ + n) / 2), (w, s_), (w, n), (e, s_), (e, n)]
    return any(inside(x, y, main) for x, y in pts) or any(w <= x <= e and s_ <= y <= n for x, y in main)


cells = []   # (column, row from the top, class); class -1 = no record (grey), never 0. Cells all at sea are left out.
for i in range(ncol):
    for j in range(nrow):
        if touches_land(i, j):
            v = records.get((i, j))
            cells.append((i, nrow - 1 - j, -1 if v is None else sum(v >= b for b in breaks)))
CW, CH = CELL_DEG * K, CELL_DEG
TOP = VH - nrow * CH   # the cell grid starts this far above the island's north tip (island units, ≤ 0)
print(f"{now()} 🏝️ main island: {len(outline)} coastline points; {len(cells)} cells of {CELL_DEG}° touch land "
      f"({len(land)} with their centre on land); quintile breaks {breaks} records; grid from {grid['grid_from']}")


def island_svg(x0: float, y0: float, width: float, mode: str, clip_id: str, gap: bool) -> str:
    """Island at (x0, y0), `width` px wide: cells clipped by the coastline, coastline on top."""
    s = width / VW
    g = GAP if gap else 0
    # Cells in their own units (1 = one cell), grouped by colour: small files.
    w1, rx = round(1 - g, 3), f' rx="{.14:.2f}"' if g else ""
    groups = []
    for k, fill in [(-1, NO_RECORDS[mode])] + list(enumerate(RAMP)):
        mine = [(i, j) for i, j, kk in cells if kk == k]
        if not mine:
            continue
        if g:   # separate rounded cells
            groups.append(f'<g fill="{fill}">' + "".join(f'<rect x="{i + g / 2:g}" y="{j + g / 2:g}" width="{w1:g}" height="{w1:g}"{rx}/>' for i, j in mine) + "</g>")
        else:   # touching cells: one path per colour
            groups.append(f'<path fill="{fill}" d="' + "".join(f"M{i} {j}h1v1h-1z" for i, j in mine) + '"/>')
    grid_g = f'<g transform="translate({x0:.2f} {y0 + TOP * s:.2f}) scale({CW * s:.4f} {CH * s:.4f})">{"".join(groups)}</g>'
    d = "M" + " L".join(f"{x0 + x * s:.1f} {y0 + y * s:.1f}" for x, y in outline) + "Z"
    sw = max(.6, min(2.5, width / 110))   # coastline width in px for this size
    return (f'<clipPath id="{clip_id}"><path d="{d}"/></clipPath><g clip-path="url(#{clip_id})">{grid_g}</g>'
            f'<path d="{d}" fill="none" stroke="{COAST}" stroke-width="{sw:.2f}" stroke-linejoin="round"/>')


# %% 2. Name: shaped and turned into outlines
# =============================================================================
fonts = {}
for key, path in (("bold", FONT_BOLD), ("light", FONT_LIGHT)):
    tt = TTFont(path)
    buf = io.BytesIO(); tt.flavor = None; tt.save(buf)   # harfbuzz reads plain TrueType, not woff2
    face = hb.Face(hb.Blob(buf.getvalue()))
    fonts[key] = {"tt": tt, "hb": hb.Font(face), "gs": tt.getGlyphSet(), "order": tt.getGlyphOrder()}
UPEM = fonts["bold"]["tt"]["head"].unitsPerEm
PARTS = [("base bio ", "bold"), ("bori", "light")]   # «base bio» bold, «bori» light, as in the site header


def shaped() -> list:
    """(glyph name, font key, x in font units) for every glyph of the name, with kerning."""
    out, pen_x = [], 0
    for text, key in PARTS:
        b = hb.Buffer(); b.add_str(text); b.guess_segment_properties()
        hb.shape(fonts[key]["hb"], b, {"kern": True, "liga": True})
        for info, pos in zip(b.glyph_infos, b.glyph_positions):
            out.append((fonts[key]["order"][info.codepoint], key, pen_x + pos.x_offset))
            pen_x += pos.x_advance
    return out, pen_x


GLYPHS, ADVANCE = shaped()


def bounds(name: str, key: str):
    bp = BoundsPen(fonts[key]["gs"]); fonts[key]["gs"][name].draw(bp)
    return bp.bounds   # (xMin, yMin, xMax, yMax) or None for a space


XH = fonts["light"]["tt"]["OS/2"].sxHeight                       # x-height, font units
ASC = max(b[3] for n, k, _ in GLYPHS if (b := bounds(n, k)))     # top of the «b» ascenders
DESC = max(0, -min(b[1] for n, k, _ in GLYPHS if (b := bounds(n, k))))   # round letters dip under the baseline
print(f"{now()} 🔤 name: {len(GLYPHS)} glyphs, advance {ADVANCE} units (UPEM {UPEM}); x-height {XH}, ascender {ASC}, under baseline {DESC}")


def name_svg(x: float, baseline: float, size: float, mode: str) -> str:
    s = size / UPEM
    out = []
    for name, key, gx in GLYPHS:
        pen = SVGPathPen(fonts[key]["gs"], ntos=lambda n: f"{n:.2f}".rstrip("0").rstrip("."))   # 0.01 px is plenty
        fonts[key]["gs"][name].draw(TransformPen(pen, (s, 0, 0, -s, x + gx * s, baseline)))
        if pen.getCommands():
            out.append(pen.getCommands())
    return f'<path d="{" ".join(out)}" fill="{INK[mode]}"/>'


def svg_doc(w: float, h: float, body: str, title: str, m: float = 1.5) -> bytes:
    """m: margin so the coastline stroke (centred on the coast) is not cut at the edges."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-m:g} {-m:g} {w + 2 * m:.2f} {h + 2 * m:.2f}" width="{w + 2 * m:.0f}" height="{h + 2 * m:.0f}" role="img">'
            f'<title>{title}</title>{body}</svg>\n').encode("utf-8")


# %% 3. Stacked and horizontal logos
# =============================================================================
for mode, suffix in (("light", ""), ("dark", "-oscuro")):
    # Stacked: the name is as wide as the island.
    size = STACKED_W * UPEM / ADVANCE
    ih = STACKED_W * VH / VW
    base = ih + NEAR * XH * size / UPEM + ASC * size / UPEM
    h = base + DESC * size / UPEM + 1
    body = island_svg(0, 0, STACKED_W, mode, "pr", gap=True) + name_svg(0, base, size, mode)
    write_atomic(OUT_DIR / f"logo-apilado{suffix}.svg", svg_doc(STACKED_W, h, body, "base bio bori"))
    # Horizontal: name centred on the island.
    wm = HORIZ_H * VW / VH
    size = H_TEXT * HORIZ_H * UPEM / ASC
    tx = wm + NEAR * XH * size / UPEM
    base = (HORIZ_H + ASC * size / UPEM) / 2
    w, h = tx + ADVANCE * size / UPEM, max(HORIZ_H, base + DESC * size / UPEM + 1)
    body = island_svg(0, 0, wm, mode, "pr", gap=False) + name_svg(tx, base, size, mode)
    write_atomic(OUT_DIR / f"logo-horizontal{suffix}.svg", svg_doc(w, h, body, "base bio bori"))

# %% 4. Icon: SVG (favicon) and PNGs
# =============================================================================
ICON_PX = 32   # the SVG icon's nominal size: strokes are set for a browser tab
iw = ICON_PX * ICON_FILL
tile = (f'<rect x=".5" y=".5" width="{ICON_PX - 1}" height="{ICON_PX - 1}" rx="{ICON_PX * TILE["radius"]:.1f}" '
        f'fill="{TILE["fill"]}" stroke="{TILE["stroke"]}"/>')
body = tile + island_svg((ICON_PX - iw) / 2, (ICON_PX - iw * VH / VW) / 2, iw, "light", "pr", gap=False)
write_atomic(OUT_DIR / "icono.svg", svg_doc(ICON_PX, ICON_PX, body, "base bio bori", m=0))   # the tile already leaves room


def icon_png(px: int) -> Image.Image:
    """The icon drawn at 4× and scaled down, so edges are smooth."""
    S = 4 * px
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle([2, 2, S - 3, S - 3], radius=S * TILE["radius"], fill=TILE["fill"], outline=TILE["stroke"], width=4)
    w = S * ICON_FILL; s = w / VW; x0, y0 = (S - w) / 2, (S - w * VH / VW) / 2
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0)); dl = ImageDraw.Draw(layer)
    g = GAP if CW * s / 4 >= 4 else 0
    for i, j, k in cells:
        x, y = i * CW, TOP + j * CH
        dl.rectangle([x0 + (x + CW * g / 2) * s, y0 + (y + CH * g / 2) * s, x0 + (x + CW * (1 - g / 2)) * s, y0 + (y + CH * (1 - g / 2)) * s],
                     fill=NO_RECORDS["light"] if k < 0 else RAMP[k])
    poly = [(x0 + x * s, y0 + y * s) for x, y in outline]
    mask = Image.new("L", (S, S), 0); ImageDraw.Draw(mask).polygon(poly, fill=255)
    img.paste(layer, (0, 0), Image.composite(layer, Image.new("RGBA", (S, S)), mask).getchannel("A"))
    sw = max(.6, min(2.5, w / 4 / 110)) * 4
    ImageDraw.Draw(img).line(poly + poly[:1], fill=COAST, width=max(1, round(sw)), joint="curve")
    return img.resize((px, px), Image.LANCZOS)


for px in (180, 512):
    b = io.BytesIO(); icon_png(px).save(b, "PNG", optimize=True)
    write_atomic(OUT_DIR / f"icono-{px}.png", b.getvalue())
b = io.BytesIO(); icon_png(48).save(b, "ICO", sizes=[(16, 16), (32, 32), (48, 48)])
write_atomic(OUT_ICO, b.getvalue())

for f in sorted(OUT_DIR.glob("*")) + [OUT_ICO]:
    print(f"{now()} 💾 {f.relative_to(PROJECT_ROOT)} ({f.stat().st_size / 1024:,.1f} KB)")
print(f"{now()} ✅ done")
