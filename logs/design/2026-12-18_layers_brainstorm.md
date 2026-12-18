# Island-wide layers: design brainstorm (2026-12-18)

A draft for discussion, not a decision. The decisions go to `logs/DECISIONS.md` once the
project lead has chosen. The source names below are **candidates to verify**: none has been
checked yet for coverage, version, DOI or licence.

## 1. What a "layer" is, and why it needs its own treatment

A layer is a **continuous surface over the whole archipelago**: every place has a value
(elevation, rainfall, soil type, land cover, depth). That makes layers unlike the catalog's
datasets in three ways:

- **Place doesn't filter them.** Picking El Yunque or Culebra on Explorar returns the same
  layers every time, so showing them in the place results only repeats them.
- **Users choose them on different grounds:** what is measured, the resolution (10 m or 1 km),
  the years, and whether the layer actually reaches Mona, Desecheo, Culebra, Vieques and the cays.
- **The hard part is getting a piece of the layer,** not finding it: the files are large and
  the national products are cut to state or tile boundaries.

What is **not** a layer: station or plot series (a rain gauge, a buoy, a CTD cast). Those are
most of the 3,953 records in the Phase 4 queue (`phase4_queue.csv`: 1,111 titles mention
"temperature", mostly ocean stations). They stay a separate question.

## 2. Who comes for layers, and what they need

| Who | Arrives wanting | Needs from us |
|---|---|---|
| Researcher fitting a species model (e.g. coquí) | climate, elevation and land cover, aligned, whole archipelago | the best layer per theme, its resolution and years, how to clip it, how to cite it |
| DRNA or municipal planner | land cover or forest change for a municipio | a plain description, the years, a download that doesn't need GIS skills |
| Student or teacher | "how much does it rain in El Yunque?" | a quick look, not a 2 GB file |
| AI assistant or script | machine-readable access | stable links (COG, STAC, Earth Engine id), licence, citation |

What they have in common: **"which layer for X, at what resolution, for which years, and does
it cover the whole archipelago?"**, then **"give me my area, and the citation."**

## 3. Design principles (from the site so far)

- One question per screen; no new controls that aren't used.
- Link, don't host: we point to each layer's home and never mirror the data.
- Missing stays missing: "covers Mona: unknown" is not "yes".
- The archipelago is the unit: every layer says which islands it covers.
- Spanish first, English mirror; product names stay as published.

## 4. Decisions to make

### A. Where layers live
- **A1. Their own page, `Capas` (recommended).** Reached from the homepage section that
  already says «Próximamente», and with one line from Explorar. The top menu stays at three
  items: Capas could replace nothing and sit under Explorar as a tab, or be a fourth menu item.
- A2. Inside Explorar as another result group. Rejected in principle: layers don't change
  with the place, so the group would be the same for every selection.

### B. How many layers
- **B1. A curated set of about 25–40 (recommended),** the best one or two per theme, each
  reviewed by hand. A short list is easy to scan, and a choice between "PRISM 450 m" and
  "WorldClim 1 km" is the help users need.
- B2. Everything harvested (hundreds). Comprehensive, but it recreates the problem that the
  catalog's screening solves.

### C. Themes (the filter; at most one row of chips)
Clima · Relieve · Suelos y geología · Cobertura del terreno · Bosques · Mar (batimetría,
hábitats bentónicos) · Agua (cuencas, ríos) · Imágenes de satélite. Possibly Huracanes.

### D. What one layer shows (a row that opens)
Collapsed: name · what it measures · resolution · years · source · licence.
Opened:
- one-paragraph description in plain language;
- **islands covered:** Puerto Rico · Vieques · Culebra · Mona · Desecheo · cays, each yes / no / unknown;
- format and access: file download, cloud-optimised GeoTIFF, STAC, Earth Engine id;
- CRS and nodata, when the source states them;
- citation and DOI, and the attribution the licence requires;
- "Ir a la fuente" (the home page) and "Copiar código" (D2 below).

### E. Getting just your area
- **E1. Copyable R and Python snippets (recommended)** that read the layer remotely and clip it
  to an area, so nothing large is downloaded. The area is a menu: «Todo el archipiélago»
  (default) or one municipio; when the user arrives from an Explorar selection, it is used.
  Works only for layers served as COG/STAC; others get "download from the source" steps.
- E2. A clipping service on our side. Rejected: the site is static and hosts no data.

### F. A preview
- **F1. None at first (recommended):** the description, resolution and coverage carry the
  choice; a preview can come later.
- F2. A small static picture of each layer over the archipelago, made once by us. Useful, but
  it is a derived image (licence allows it for most layers) and a build step per layer.
- F3. A live map from the source's map service (WMS). Rejected: a third-party request from the
  visitor's browser (the privacy section would change) and it breaks when the source does.

### G. How layers enter the catalog
- **G1. The same catalog, marked as layers (recommended):** one source of truth with the same
  DOI, licence and link checks; a few layer fields added (resolution, islands covered, access
  type, CRS). Some layers are already entries (Forest Service forest age map RDS-2023-0004;
  forest types and biomass RDS-2023-0045).
- G2. A separate hand-kept list. Simpler to start, but two lists to keep in step.

### H. Global products
Many studies of Puerto Rico use global layers (WorldClim, CHELSA, ESA WorldCover, Hansen forest
change). **Include the commonly used ones, marked «global»** next to the Puerto Rico-specific
ones, so users can see what is finer.

### I. Gaps
Themes with no good layer for the whole archipelago (likely: soils on Mona, recent land
cover, bathymetry around Mona and Desecheo) go to «Vacíos y metas».

## 5. Candidate sources (to verify; nothing below has been checked)

- Clima: PRISM for Puerto Rico; Daymet v4 (covers Puerto Rico); WorldClim; CHELSA.
- Relieve: USGS 3DEP lidar and DEMs; NOAA NCEI coastal DEMs (topobathy) for Puerto Rico.
- Suelos y geología: NRCS SSURGO / gSSURGO; USGS digital geologic map of Puerto Rico.
- Cobertura del terreno: NOAA C-CAP; Puerto Rico Gap Analysis land cover; Forest Service
  (IITF) land-cover and forest-type maps; ESA WorldCover.
- Bosques: Forest Service forest age and forest types/biomass maps (already in the catalog);
  Hansen Global Forest Change.
- Mar: NOAA NCCOS benthic habitat maps of Puerto Rico; NOAA bathymetry.
- Agua: USGS NHD / watershed boundaries (HUC).
- Imágenes: Landsat Collection 2 and Sentinel-2 through public STAC catalogues.

## 6. A proposed first version

1. Curate about 25 layers across the themes, verifying each (coverage by island, DOI,
   licence, access).
2. One page, «Capas de toda la isla»: theme chips, a list of rows that open, no map.
3. «Copiar código» in R and Python for COG/STAC layers, with the area menu.
4. Homepage section links to the page; Explorar gets one line pointing to it.
5. Layers in `catalog/datasets.jsonl`, marked as layers, in the CSV and the AI copy.
