# CHANGELOG — base-bio-bori

Append-only record of structural changes (created, archived, moved, renamed).

## 2026-12-05 13:11 AST — Project created

- Created `D:\basebiobori\` with `scripts/`, `logs/`, `archive/` and `catalog/`.
- Copied the Phase 1 global-sources catalog in from the session's scratch folder as
  `logs/2026-12-05_phase1_global_sources.md`.
- Added `logs/2026-12-05_design_proposal.md`, `logs/DECISIONS.md`, this file and `README.md`.

## 2026-12-05 13:40 AST — Design proposal v2

- Rewrote `logs/2026-12-05_design_proposal.md` as v2 (5-item menu, download-first flow,
  AI section, traffic features, gaps & targets). v1 is superseded; its reasoning is kept
  in `DECISIONS.md`.

## 2026-12-05 14:05 AST — Repository scaffold

- Added `LICENSE` (MIT for code; CC0 for catalog; CC BY 4.0 for text), `.gitignore`,
  `CITATION.cff` and `AGENTS.md`. Updated `README.md` for the `base-bio-bori` org.
- Moved a duplicate root copy of the Phase 1 catalog (created when the app moved the
  session folder; identical to the logs copy) to
  `archive/2026-12-05/phase1_global_sources_rootcopy.md`.

## 2026-12-05 14:30 AST — Style tile

- Added `logs/design/2026-12-05_style_tile.html`: three palette and type options (Bosque
  nublado, Arrecife y manglar, Karst y flamboyán), with live WCAG contrast checks. On
  branch `design/style-tile`.

## 2026-12-05 15:00 AST — Style tile v1 archived; concept «Índice» added

- Moved `logs/design/2026-12-05_style_tile.html` to
  `archive/2026-12-05/style_tile_v1_rejected.html`.
- Added `logs/design/2026-12-05_concept_indice.html` (single-concept homepage mock-up).

## 2026-12-05 15:40 AST — Concept «Índice» v3

- Rewrote `logs/design/2026-12-05_concept_indice.html` in place (v3: no labels, larger
  search, numbers as a sentence). v2 is in git history (commit 7f94a0e).

## 2026-12-05 16:05 AST — Concept «Índice» v3.1

- Highlight is now full-height and translucent (24 %) and wraps cleanly across lines.
  Added a review toggle for "colour the words instead".
- Loosened letter spacing (headline -0.022em; everything else 0).
- Found that the preview has no internet, so IBM Plex never loaded. The previews showed
  the Windows fallback (Segoe UI).

## 2026-12-05 13:55 AST — Self-hosted fonts

- Added `site/fonts/` with four IBM Plex Sans WOFF2 files and `OFL-IBM-Plex.txt`.
- The concept mock-up now loads fonts from `site/fonts/`. Headline line-height is
  1.12, so the highlights no longer overlap.
- Note: the four entries before this one carry wrong times (see DECISIONS.md, 13:55 entry).

## 2026-12-05 14:35 AST — Source counts spreadsheet

- Added `logs/2026-12-05_phase1_source_counts.xlsx`: all Phase 1 sources ranked by Puerto
  Rico count (31 counted, 14 not counted with reasons), plus a "Read me" sheet with caveats.
  Built from the Phase 1 notes by a throwaway scratch script (not kept in the repo).

## 2026-12-05 14:40 AST — First pipeline script and map mock-up

- Added `scripts/01_prepare_boundaries.py`, `site/data/pr_municipios.geojson`,
  `site/data/pr_costa.geojson`, `site/data/README.md`.
- Added `logs/design/2026-12-05_map_concept.html`.
- Created the external data folder `D:\basebiobori_data\` with a README (not in git).
- Updated `README.md` (data locations, pipeline order).

## 2026-12-05 14:31 AST — Map mock-up revised

- `logs/design/2026-12-05_map_concept.html`: «Todo el archipiélago» tab, drag-rectangle
  selection, larimar sea, new panel wording.

## 2026-12-05 14:37 AST — Map mock-up: coordinate filters

- `logs/design/2026-12-05_map_concept.html`:
  - added the «Dibujar un área» lat/long box and the «Coordenadas» point + radius tabs;
  - the sea is now turquoise;
  - the selection code was restructured.

## 2026-12-05 14:44 AST — Homepage: «y más…» under the featured sources

- `logs/design/2026-12-05_concept_indice.html`: added a «y más…» link under the seven
  featured sources, to show they are a sample. It will lead to the full list of sources.

## 2026-12-05 15:03 AST — Screening zones added to step 01

- `scripts/01_prepare_boundaries.py`: new stage 5 writes
  `D:\basebiobori_data\derived\boundaries\screening_zones.gpkg` (pr_zone, usvi_zone,
  us_caribbean_eez). The map layers are unchanged.
- New `D:\basebiobori_data\derived\README.md`. Updated `README.md` and
  `D:\basebiobori_data\README.md`.

## 2026-12-05 15:17 AST — Phase 2 harvest script and first snapshot

- Added `scripts/02_harvest_repositories.py`.
- New snapshot `D:\basebiobori_data\raw\phase2_repositories\2026-12-05\`, with a README
  in `raw\phase2_repositories\`.
- Updated `README.md` (pipeline steps 02–03) and `D:\basebiobori_data\README.md`.

## 2026-12-05 15:52 AST — Phase 2 screening step and first catalog

- Added `scripts/03_screen_datasets.py`, `catalog/datasets.jsonl` (1,827 entries),
  `catalog/overrides.yaml` (empty) and `catalog/README.md` (data dictionary).
- Added `logs/phase2/2026-12-05_screening_report.md`, `_borderline.csv` and
  `_audit_sample.csv`.
- `scripts/02_harvest_repositories.py`: added the GBIF and OBIS reference lists.
- New derived files in `D:\basebiobori_data\derived\phase2\2026-12-05\`, and an updated
  derived README.

## 2026-12-05 16:04 AST — Scope rule change and protected audit sample in step 03
- `scripts/03_screen_datasets.py`: changed the GBIF scope rule (new value `unknown`). It no
  longer overwrites `logs/phase2/<date>_audit_sample.csv` if one exists.
- Reran step 03: `catalog/datasets.jsonl` and the screening report regenerated.
- `logs/phase2/2026-12-05_audit_sample.csv`: added columns `n`, `claude_check`, `claude_note`.
- `catalog/README.md`: documents scope `unknown`.

## 2026-12-05 16:09 AST — Field `menor` added to the catalog
- `scripts/03_screen_datasets.py`: new setting `MENOR_MAX_PR_RECORDS`, new entry field
  `menor`, fossil terms, rules version `phase2-rules-2`. Reran step 03.
- `catalog/README.md`: documents `menor`.

## 2026-12-05 16:19 AST — GBIF coordinate list and series fields
- `scripts/01_prepare_boundaries.py`: new stage 6 writes
  `D:\basebiobori_data\derived\boundaries\pr_zone_gbif.wkt`; new setting `GBIF_WKT_TOLERANCE_M`.
- `scripts/02_harvest_repositories.py`: new list `gbif_geo` (shared `gbif/datasets/` folder for
  registry records). A run with `--repos` now merges into `summary.json` instead of replacing
  it. Harvested `gbif_geo` into the 2026-12-05 snapshot, and rebuilt that snapshot's
  `summary.json` from the manifests.
- `scripts/03_screen_datasets.py`: reads both GBIF lists; new fields
  `pr_georeferenced_records_in_gbif`, `series_id`, `series_title`, `series_size`; rules
  `phase2-rules-3`. Reran: `catalog/datasets.jsonl`, the report and the borderline queue
  were regenerated.
- READMEs updated: project, `catalog/`, `D:\basebiobori_data\derived\`,
  `D:\basebiobori_data\raw\phase2_repositories\`.

## 2026-12-05 16:25 AST — Antimeridian-aware bounding boxes in step 03
- `scripts/03_screen_datasets.py`: new function `box_of`, which replaces two copies of the
  box code in `place`; rules `phase2-rules-4`. Reran step 03: `catalog/datasets.jsonl`, the
  report and the borderline queue were regenerated.

## 2026-12-05 17:08 AST — New step 04_fetch_licences.py; catalog fields home_id, licence_source
- New `scripts/04_fetch_licences.py`. Writes raw documents to
  `D:\basebiobori_data\raw\phase2_repositories\2026-12-05\licence_docs\` and the table to
  `D:\basebiobori_data\derived\phase2\2026-12-05\licences.csv`.
- `scripts/03_screen_datasets.py`: reads `licences.csv` when present; new entry fields
  `home_id` and `licence_source`; the PANGAEA tag regex accepts attributes. Reran.
- READMEs updated: project (step 4), `catalog/`, `D:\basebiobori_data\derived\`,
  `D:\basebiobori_data\raw\phase2_repositories\`.

## 2026-12-05 17:39 AST — New step 05_check_links.py; new data folder link_checks/
- New `scripts/05_check_links.py`, writing `D:\basebiobori_data\link_checks\checks_2026-12-05.csv`.
- `scripts/03_screen_datasets.py`: reads the newest link check; `link_status`, `last_checked`
  and the new `link_detail` come from it. Reran.
- READMEs updated: project (step 5, data locations), `catalog/`, `D:\basebiobori_data\`.

## 2026-12-05 17:51 AST — Wayback step archived before it was merged
- `scripts/06_wayback_snapshots.py` → `archive/2026-12-05/06_wayback_snapshots.py` (never on main).
  Its edits to step 03 and the READMEs were undone.
- `D:\basebiobori_data\wayback\wayback_2026-12-05.csv` (7 rows) kept, not used.
  `D:\basebiobori_data\README.md` says so.

## 2026-12-05 18:07 AST — New step 06_build_site_data.py; the site's first page
- New `scripts/06_build_site_data.py`, writing `site/data/catalog.json`.
- New `site/index.html` and `site/app.js` (Explorar page).
- `scripts/03_screen_datasets.py`: new stage 5c (tags `taxon_groups`, `data_types`, `flags`);
  GBIF rows carry their taxonomic coverage. Reran; `catalog/datasets.jsonl` has the new fields.
- New `logs/revisit.md`: items set aside until the site works.
- READMEs updated: project (step 6, the website), `catalog/`, `site/data/`.

## 2026-12-05 18:33 AST — Step 06 inserted (record grid); site split into homepage and Explorar
- Renumbered: `scripts/06_build_site_data.py` → `scripts/07_build_site_data.py`.
  New `scripts/06_build_record_grid.py`.
  References updated: `README.md`, `site/data/README.md`, the scripts' headers. (The 18:07 entries
  above keep the old name, as written then.)
- New data folders: `D:\basebiobori_data\raw\gbif_grid\<date>\` and `D:\basebiobori_data\derived\gbif_grid\`
  (READMEs updated). New site file `site/data/grid.json`.
- Site: `site/app.js` → `site/js/explorar.js` (rewritten); new `site/explorar/index.html`, `site/js/map.js`
  (shared map code), `site/css/site.css` (shared styles); `site/index.html` is now the homepage only.
- `site/data/catalog.json`: `place_ok` replaced by `coverage` and `gbif`.

## 2026-12-05 19:20 AST — Search files
- New `site/data/sinonimos.json` (search term groups). `site/data/catalog.json` gains `gbif_keys`
  (`scripts/07_build_site_data.py`). READMEs updated: project, `site/data/`.

## 2026-12-06 09:57 AST — Species index step; site-data step renumbered 07 → 08
- Renamed (git mv) `scripts/07_build_site_data.py` → `scripts/08_build_site_data.py`, to make room for the new
  `scripts/07_build_species_index.py`. References updated: `README.md`, `site/data/README.md`,
  `site/index.html`, `site/js/explorar.js`, `D:\basebiobori_data\derived\README.md`.
  Older log entries keep the old name.
- New: `site/data/species/` (meta.json, names/, sp/), `D:\basebiobori_data\raw\gbif_species\2026-12-05\`,
  `D:\basebiobori_data\derived\gbif_species\species_2026-12-05.json`. `catalog.json` gains `taxa_from`.
- READMEs updated: project, `site/data/`, `D:\basebiobori_data\`, `D:\basebiobori_data\derived\`.

## 2026-12-06 14:57 AST — Record-years step; site-data step renumbered 08 → 09; Vacíos and Acerca pages
- Renamed (git mv) `scripts/08_build_site_data.py` → `scripts/09_build_site_data.py`, to make room for the new
  `scripts/08_build_record_years.py`. References updated: `README.md`, `site/data/README.md`,
  `site/js/explorar.js`, `scripts/07_build_species_index.py`, `D:\basebiobori_data\derived\README.md`.
  Older log entries keep the old name.
- New: `site/vacios/index.html`, `site/acerca/index.html`, `site/data/vacios.json` (step 09, section 5),
  `D:\basebiobori_data\raw\gbif_years\2026-12-06\`, `D:\basebiobori_data\derived\gbif_years\years_2026-12-06.json`.
- Navigation: «Especies» and «Lugares» removed from every page; footer links now point to Acerca de anchors.
- Unused: `D:\basebiobori_data\raw\gbif_species\2026-12-06\` (833 lines from a stray rerun that started a
  new date folder; step 07 now takes a run label). Left in place, not read by anything.
- READMEs updated: project, `site/data/`, `D:\basebiobori_data\`, `D:\basebiobori_data\derived\`.

## 2026-12-06 11:37 AST — Logo, icon and favicon
- New: `scripts/10_build_logo.py`; `site/img/` (`logo-apilado.svg`, `logo-apilado-oscuro.svg`, `logo-horizontal.svg`,
  `logo-horizontal-oscuro.svg`, `icono.svg`, `icono-180.png`, `icono-512.png`); `site/favicon.ico`.
- New design records: `logs/design/2026-12-06_logo_concepts.html` (four directions), `logs/design/2026-12-06_logo_B.html`
  (the chosen one, refined).
- All four pages: the text name in the header is replaced by `img/logo-horizontal.svg`; favicon and Apple touch icon
  links added to each `<head>`. `site/css/site.css`: header centred vertically, `.name img` at 36 px.
- README: pipeline step 10 and `site/img/`.
- Deleted merged local branches: design/homepage-y-mas, design/map, design/style-tile, phase2/antimeridian-scope,
  phase2/gbif-coordinates-and-series, phase2/licences, phase2/link-checker, phase2/repositories (all in main).

## 2026-12-06 12:35 AST — English pages
- New: `site/en/index.html`, `site/en/explore/index.html`, `site/en/gaps/index.html`, `site/en/about/index.html`.
- Moved out of the HTML into shared scripts: the homepage script → `site/js/inicio.js`, the Vacíos y metas script →
  `site/js/vacios.js`, the Acerca de script → `site/js/acerca.js`.
- `site/js/map.js`: `BBB.EN`, `BBB.t(es, en)` and `BBB.tag()` (English labels for the Spanish data values); sea labels and
  legends in both languages. `site/js/explorar.js`: every interface string in both languages, CSV headers too.
- The four Spanish pages: the «English» link now opens the English page (it was a disabled placeholder); `hreflang`
  links added to each `<head>`.
- README: the website section lists the English pages and the shared scripts.

## 2026-12-06 13:01 AST — Italic fonts; privacy section
- New: `site/fonts/ibm-plex-sans-latin-300-italic.woff2`, `-400-italic.woff2`, `-500-italic.woff2`; declared in
  `site/css/site.css`.
- `site/acerca/index.html` and `site/en/about/index.html`: privacy section rewritten (subsections; same content in both).
- `site/js/inicio.js`: the homepage search goes to Explorar with `#q=` instead of `?q=` when JavaScript runs.

## 2026-12-06 13:17 AST — Accessibility statement and fixes
- New: `site/accesibilidad/index.html` and `site/en/accessibility/index.html` (accessibility statement, both languages).
- All eight pages: the footer's Accesibilidad / Accessibility link opens the statement (it was a disabled `#`
  placeholder); a skip link and a `<main>` landmark added.
- `site/explorar/index.html`, `site/en/explore/index.html`: place selector changed from tabs to toggle buttons
  (`aria-pressed`); radius units get `aria-pressed`; the result count gets `aria-live="polite"`.
- `site/js/explorar.js`: the map is a group of municipio buttons; areas can be set with two clicks; toggle states kept
  in `aria-pressed`. `site/js/vacios.js`: a folded table of records per year under the chart.
- `site/css/site.css`: colours `--sea-ink`, `--mark-ink` and three greys darkened for contrast; links in running text
  underlined; focus outline rule that reaches every button; skip-link, chart-table and focused-municipio styles.
- README: the website section lists the statement pages and the accessibility house rules.

## 2026-12-16 21:45 AST — Canonical links and sitemap

- Added `<link rel="canonical">` to the ten pages (`site/` and `site/en/`), each pointing to its own
  `https://basebiobori.org/...` address, to fix Search Console's "Duplicate without user-selected
  canonical" (www and non-www both served the pages).
- Added `site/sitemap.xml`: the ten pages with their es/en hreflang pairs.
- Outside the repo: a Cloudflare Single Redirect sends `www.basebiobori.org/*` to
  `https://basebiobori.org/${1}` (301, query string kept).

## 2026-12-17 18:47 AST — OBIS-SEAMAP note; revisit list tidied
- New: `logs/2026-12-17_obis-seamap_note.md` (draft note listing the 21 broken DOIs, for the project lead to send).
- `logs/revisit.md`: struck the «Privacidad page» item (done in the 2026-12-06 privacy rewrite); the OBIS-SEAMAP item
  now points to the note; added a second GitHub owner under Tooling.
- (2026-12-17 18:49) `site/acerca/index.html`, `site/en/about/index.html`: GBIF privacy link changed to
  `https://www.gbif.org/terms/privacy-policy`.

## 2026-12-17 19:27 AST — Step 08 (sensitive-species lists); pipeline renumbered
- New: `scripts/08_build_sensitive_list.py`.
- Renamed (git mv), with every reference updated in scripts, READMEs, site pages and site scripts:
  `scripts/08_build_record_years.py` → `scripts/09_build_record_years.py`;
  `scripts/09_build_site_data.py` → `scripts/10_build_site_data.py`;
  `scripts/10_build_logo.py` → `scripts/11_build_logo.py`.
  Older log entries keep the old numbers.
- `scripts/10_build_site_data.py`: reads the newest `sensitive_<date>.json` (required when the species index
  exists); species name rows gain a 9th field, `lists`; listed species get 0.1° blocks.
- `site/js/explorar.js`: shows the lists beside the IUCN category; «amenazada» → «sensible» in the map legend and
  message. `site/acerca/`, `site/en/about/`: sensitive-data section lists the sources. `site/vacios/`,
  `site/en/gaps/`: roadmap item «Más especies protegidas» removed (done). Footers of the ten pages: «especies
  sensibles» / «sensitive species».
- `site/data/species/` rebuilt (all name and detail files).
- Data outside the repo: `D:\basebiobori_data\raw\sensitive_lists\2026-12-17\` (regulation PDF, its transcription,
  DRNA plant list, draft plan PDF, ECOS and NOAA answers); `D:\basebiobori_data\derived\sensitive_lists\`; the
  derived README gains a section.

## 2026-12-17 19:58 AST — wrangler.jsonc added
- New: `wrangler.jsonc` (Cloudflare Worker config: name, fixed compatibility date, observability, assets `site/`,
  `previews`). README: hosting note under «The website».

## 2026-12-17 20:29 AST — Grid without sensitive species; catalog check; security headers
- `scripts/10_build_site_data.py`: section 3 takes sensitive species out of the 2 km cells and writes `blocks`,
  `cell_block` and `group_records` to `site/data/grid.json`; species details' `c` now index the cells as written.
  Rebuilt `site/data/` (catalog.json unchanged in content; grid.json, species/, vacios.json).
- `site/js/explorar.js` reads the blocks; `site/js/inicio.js` takes group totals from `group_records`.
- New: `.github/scripts/check_catalog.py`, `.github/workflows/check-catalog.yml`, `site/_headers`, `SECURITY.md`.
- Docs: README (security, checks), `catalog/README.md`, `site/data/README.md` (grid.json layout), About and Gaps pages
  in both languages.

## 2026-12-17 20:55 AST — New step 10 (common names); steps renumbered
- New: `scripts/10_build_common_names.py`.
- Renamed (git mv): `scripts/10_build_site_data.py` → `scripts/11_build_site_data.py`;
  `scripts/11_build_logo.py` → `scripts/12_build_logo.py`. References updated in scripts 07, 08, 09, 11, 12, README,
  `site/data/README.md`, `D:\basebiobori_data\derived\README.md`, `site/index.html`, `site/vacios/index.html`,
  `site/js/explorar.js`, `inicio.js`, `vacios.js`. Older log entries keep the old numbers.
- Raw data: `D:\basebiobori_data\raw\common_names\2026-12-17\` (two DRNA PDFs, the USDA PDF, four transcriptions;
  `little_woodbury_1969_transcribed.csv` renamed `little_woodbury_1980_transcribed.csv` to match the printed date) and
  `raw\common_names\inaturalist_2026-12-01\` (the export, plus three extracted files).
- Derived: `D:\basebiobori_data\derived\common_names\`. Site: `site/data/species/` rebuilt with a 10th field.

## 2026-12-17 22:20 AST — Step 10: four more name sources; GBIF match cache
- `scripts/10_build_common_names.py`: new sections 1b (two PDF lists) and 2 (eBird); iNaturalist is now section 3,
  writing section 4. New dependency: pymupdf 2.2.
- Raw data added to `D:\basebiobori_data\raw\common_names\2026-12-17\`: `drna_nomenclatura_vol9.pdf`,
  `dennis_2000_usgs_pr_plateau_fishes.pdf`, `seagrant_libro_de_peces_pr.pdf`, `seagrant_libro_de_peces_transcribed.csv`,
  `ebird_taxonomy_es_PR.csv`, `ebird_taxonomy_en.csv`.
- Derived: `D:\basebiobori_data\derived\common_names\gbif_match_cache_2026-12-17.json` (new). Site:
  `site/data/species/` rebuilt; About, Gaps and Explore texts name the new sources.

## 2026-12-17 22:40 AST — `extent_status` gains `bbox_swapped`
- `scripts/03_screen_datasets.py` swaps published s > n; screening report counts them. `catalog/datasets.jsonl`
  (3 entries), `catalog/README.md`, `.github/scripts/check_catalog.py`, `logs/phase2/2026-12-05_screening_report.md`,
  `site/data/catalog.json` rebuilt.

## 2026-12-17 22:58 AST — Typo-tolerant and list species search; homepage and Vacíos map changes
- New generated file `site/data/species/words.json` (step 11, `scripts/11_build_site_data.py`; `meta.json` gains `fuzzy_min_len`).
- `site/js/explorar.js`: index search split into `indexWords` / `indexRows`; new typo correction and the species-list module.
- `site/explorar/index.html`, `site/en/explore/index.html`: «Buscar varias especies a la vez» panel.
- `site/css/site.css`: list panel styles; desktop hero scaling; `.g3`–`.g5` blue classes. `site/index.html`,
  `site/en/index.html`: a desktop-only line break in the title. `site/js/vacios.js`: «Dónde» uses `.g3`–`.g5`.

## 2026-12-17 23:30 AST — Lists, places, Monito, figshare and Mendeley Data
- `scripts/01_prepare_boundaries.py`: Islote Monito added to Mayagüez (section 1b); new section 7 writes
  `D:\basebiobori_data\derived\boundaries\gazetteer.geojson`. Outputs rewritten: `site/data/pr_municipios.geojson`,
  `site/data/pr_costa.geojson`, `screening_zones.gpkg`, `pr_zone_gbif.wkt`.
- `scripts/02_harvest_repositories.py`: new repository `datacite` (figshare, Mendeley Data) and a `--run-label` option.
  `D:\basebiobori_data\raw\phase2_repositories\2026-12-05\datacite\` added.
- `scripts/03_screen_datasets.py`: reads `datacite` as `figshare` and `mendeley` rows. `catalog/datasets.jsonl`:
  1,833 → 1,854 entries (21 added, none changed).
- `scripts/11_build_site_data.py`: species ids are GBIF keys (every `site/data/species/` file rewritten once); new
  `site/data/species/lists.json` and `site/data/lugares.json` (section 6).
- `site/js/explorar.js`, `site/css/site.css`, `site/explorar/index.html`, `site/en/explore/index.html`: ready-made
  lists, file upload, 1,000-line lists, genus lines, place suggestions. `site/acerca/`, `site/en/about/`: figshare and
  Mendeley Data named among the repositories searched.
- `.github/scripts/check_catalog.py`: accepts `figshare` and `mendeley` as home repositories.
- Raw downloads (outside the repo): `raw/census_tiger_2024/`, `raw/padus_4_1/`, `raw/gnis_2026-11-02/`.
- `site/data/README.md`, `catalog/README.md`, `README.md`, `D:\basebiobori_data\README.md`,
  `D:\basebiobori_data\derived\README.md`, `D:\basebiobori_data\raw\phase2_repositories\README.md`, `logs/revisit.md`.

## 2026-12-18 00:11 AST — More repositories in Phase 2
- `scripts/02_harvest_repositories.py`: `datacite` now covers every DataCite client but those listed in
  `DATACITE_SKIP`; new repositories `usfs_rda` (Crossref) and `neotoma`. Earlier `datacite` pages of 2026-12-17 moved
  to `D:\basebiobori_data\raw\phase2_repositories\2026-12-05\_superseded\` (not deleted).
- `scripts/03_screen_datasets.py`: generic DataCite reader (versions, extents, EDI keys, `datacite (<publisher>)` homes),
  Forest Service and Neotoma readers, «pollen» biodiversity term, licence from another copy. `catalog/datasets.jsonl`:
  1,854 → 1,936 entries.
- `.github/scripts/check_catalog.py`, `site/js/explorar.js`: new home repository names. `site/acerca/`, `site/en/about/`,
  `README.md`, `catalog/README.md`, `site/data/README.md`, `D:\basebiobori_data\README.md`,
  `D:\basebiobori_data\raw\phase2_repositories\README.md`, `logs/revisit.md` updated. `site/data/` rebuilt (step 11).


## 2026-12-18 10:23 AST — Step 08 renamed; invasive-species list; borderline draft
- Renamed `scripts/08_build_sensitive_list.py` → `scripts/08_build_species_lists.py` (now builds the sensitive list
  and the invasive list). References updated in `README.md`, `D:\basebiobori_data\README.md` and
  `D:\basebiobori_data\derived\README.md`; old log entries keep the old name.
- New raw folder `D:\basebiobori_data\raw\invasive_lists\2026-12-18\` (four source PDFs and the hand transcription);
  new derived folder `D:\basebiobori_data\derived\invasive_lists\`.
- New `logs/phase2/2026-12-18_borderline_draft_rulings.csv`. Step 03's borderline CSV gained three columns.
- `site/data/species/lists.json` gains `INVASORAS`; Explorar (both languages) gains the button; About pages gain a section.

## 2026-12-18 11:29 AST — Rulings applied
- `catalog/overrides.yaml`: 647 rulings; two new actions (`same_as`, `keep`) documented in its header.
- `logs/phase2/2026-12-18_borderline_draft_rulings.csv`: the project lead's reviewed version.
- Catalog and `site/data/` rebuilt (steps 04, 05, 03, 11).

## 2026-12-18 11:48 AST — Same-title rulings
- `catalog/overrides.yaml`: 11 more rulings (658 in all). New `logs/phase2/2026-12-18_same_title_draft_rulings.csv`.
- Catalog and `site/data/` rebuilt (steps 03, 11).

## 2026-12-18 12:24 AST — Data cleanup
- `scripts/04_fetch_licences.py`: also reads DataCite, Forest Service and data.gov home records; FGDC rights by sentence.
- `scripts/05_check_links.py`: `RECHECK_UNSURE` setting.
- `scripts/03_screen_datasets.py`: Data MIRRI series. `scripts/11_build_site_data.py`: `alt` field.
- `site/js/explorar.js`, `site/css/site.css`: «ábrelo en …» after a dead link.
- New `logs/design/2026-12-18_layers_brainstorm.md`. READMEs updated. Catalog and `site/data/` rebuilt.

## 2026-12-18 13:49 AST — Layer verification record
- New folder `logs/layers/` with `2026-12-18_layer_candidates.csv` (34 candidate island-wide layers, verified).

## 2026-12-18 14:24 AST — Capas page and catalog/layers.yaml
- New `catalog/layers.yaml` (25 island-wide layers, kept by hand).
- `scripts/11_build_site_data.py`: section 7 writes the new `site/data/capas.json`; PyYAML added to its dependencies.
- `.github/scripts/check_catalog.py`: also checks `catalog/layers.yaml` (section 1b); `.github/workflows/check-catalog.yml`
  installs PyYAML 6.0.4 for it.
- New pages `site/capas/index.html` and `site/en/layers/index.html`, new `site/js/capas.js`; styles in `site/css/site.css`.
- «Capas» / «Layers» added to the menu of all 12 pages; phone menu tightened. Homepage «Capas de toda la isla» box
  now links to the page. `site/sitemap.xml`: the two new pages.
- READMEs: `README.md`, `catalog/README.md` (layers data dictionary), `site/data/README.md` (`capas.json`).

## 2026-12-18 14:38 AST — Homepage hero in two columns
- `site/index.html`, `site/en/index.html`: the hero regrouped into the headline and a `.hero-row` (`.hero-find`:
  lede, search, examples, facts; `.hero-map`: map and legend). IDs unchanged, so `site/js/inicio.js` is untouched.
- `site/css/site.css`: homepage rules replaced (`.facts + .section` rules gone); phone search stacks its button.
- `README.md`: homepage description.

## 2026-12-18 14:46 AST — Homepage: lede and facts moved out of the search column
- `site/index.html`, `site/en/index.html`: `.lede` moved into `.hero` under the headline; `.facts` is now its
  own `<section>` after `.hero-row`.
- `site/css/site.css`: homepage rules updated (lede and facts full width, no wrap on desktop; search aligned with
  the map). `README.md`: homepage description.

## 2026-12-18 14:50 AST — Homepage: search title; examples moved into the field
- `site/index.html`, `site/en/index.html`: `<h2>` added over the search; `<p class="try">` removed; the input's
  placeholder is now the examples.
- `site/css/site.css`: `.try` rules removed (used only on the homepage); shared title style for both columns;
  more space under the headline and above the row. `README.md`: homepage description.

## 2026-12-18 15:44 AST — Layer pictures for Capas (new step 13)
- New `scripts/13_build_layer_previews.py`: downloads layer files to `D:\basebiobori_data\raw\layers\`, builds
  `D:\basebiobori_data\derived\layers\usgs_geology_ofr98-38_pal.gpkg`, writes `site/img/capas/<id>.webp` (16) and
  `site/data/capas_imagenes.json`. No renumbering: it comes after step 12 and feeds only the Capas page.
- `site/js/capas.js`, `site/css/site.css`: each layer with a picture shows it beside its text (under it on phones),
  with its legend. Without `capas_imagenes.json` the page still works, with no pictures.
- `catalog/layers.yaml`: PRISM covers neither Mona nor Desecheo («no»); `site/data/capas.json` rebuilt (step 11).
- READMEs: project (step 13, Capas, `img/capas/`), `D:\basebiobori_data\README.md` (`raw/layers/`),
  `D:\basebiobori_data\derived\README.md` (the geology GeoPackage).

## 2026-12-18 16:18 AST — Layer pictures: 4 more (GEBCO, WRF, SSURGO via gNATSGO, USFS tree canopy)
- `scripts/13_build_layer_previews.py`: second batch of downloads (vieques.e00, USFS TCC zip, a GEBCO OPeNDAP clip,
  17 WRF Zarr chunks) to `D:\basebiobori_data\raw\layers\`; four new drawings; geology now reads five sheets
  (`D:\basebiobori_data\derived\layers\usgs_geology_ofr98-38_pal.gpkg` rebuilt, 8,301 polygons); new pinned deps
  numcodecs 0.17.1 and scipy 1.18.1.
- `site/js/capas.js`: a picture can carry its own note (`pic_note_es` / `pic_note_en` in `capas_imagenes.json`).
- `site/img/capas/`: 20 pictures. READMEs updated (project, `D:\basebiobori_data\README.md`, `derived\README.md`).

## 2026-12-18 16:52 AST — Link check for layers; homepage photo ribbon (new step 14)
- `scripts/05_check_links.py`: also checks the links of `catalog/layers.yaml` (needs pyyaml); `catalog/layers.yaml`:
  Web Soil Survey link → `/app/`; `site/data/capas.json` rebuilt (step 11).
- New `catalog/fotos.yaml` and `scripts/14_build_photos.py`: `site/img/fotos/foto-01…19.webp` (no metadata) and
  `site/data/fotos.json`. The originals moved from `site/img/fotos/` (never committed) to
  `D:\basebiobori_data\raw\fotos\`.
- `site/index.html`, `site/en/index.html`, `site/js/inicio.js`, `site/css/site.css`: the «Desde el campo» / «From the
  field» ribbon. `site/acerca/index.html`, `site/en/about/index.html`: photo licence line.
- READMEs: project (step 14, homepage, licences, `img/fotos/`), `catalog/README.md` (`fotos.yaml`),
  `D:\basebiobori_data\README.md` (`raw/fotos/`).

## 2026-12-18 17:53 AST — Open API (new step 15), llms.txt, site checks in CI
- New `scripts/15_build_api.py` → `site/api/v1/` (index.json, manifest.json, datasets.json, datasets.csv,
  species_lists.json, gaps.json, layers.json, species/0–255.json, datasets/<xx>.json, places/<place>.json,
  places/index/<letter>.json) and `D:\basebiobori_data\derived\api\screening_<date>.csv`.
- New hand-written `site/llms.txt` and `site/api/v1/openapi.yaml`.
- New `.github/scripts/check_site.py` and `.github/workflows/check-site.yml`.
- `site/_headers`: CORS for `/api/*`, `/data/species/names/*`, `/llms.txt`; content types for llms.txt and openapi.yaml.
- `site/acerca/index.html`, `site/en/about/index.html`, `site/js/acerca.js`, `site/css/site.css`: «Para tu asistente
  de IA» box with a copy button, replacing the «En planificación: … servidor MCP» line.
- READMEs: project (step 15, AI assistants), `site/data/README.md` (name files are part of the API),
  `D:\basebiobori_data\derived\README.md` (screening log); `SECURITY.md` (site checks; report instruction-like
  dataset text privately); `logs/2026-12-18_api_and_ai_plan.md` marked decided.

## 2026-12-18 19:20 AST — El Yunque place trimmed; CSV line endings; workflow actions
- `scripts/01_prepare_boundaries.py`: new setting `PADUS_KEEP_NEAR_MAIN_KM` (El Yunque National Forest, 10 km).
  Reran step 01 (gazetteer), step 11 (`site/data/lugares.json`: only El Yunque changed) and step 15 (`site/api/v1/`).
- `scripts/15_build_api.py`: `datasets.csv` written with LF.
- `.github/workflows/check-catalog.yml`, `check-site.yml`: checkout@v7, setup-python@v7.
- `site/data/README.md`: protected-area note.

## 2026-12-21 08:54 AST — Capas: S2BIOPHYS layer
- `catalog/layers.yaml`: new layer `s2biophys-v03` (theme cobertura), after ESA WorldCover.
- `scripts/13_build_layer_previews.py`: new drawing `s2biophys_v03` → `site/img/capas/s2biophys-v03.webp`,
  `site/data/capas_imagenes.json` (21 of 26 layers have a picture).
- Reran step 11 (`site/data/capas.json`; other site data only changed build time, restored) and step 15
  (`site/api/v1/layers.json`, index, manifest).
- Layer counts 25 → 26 in `README.md`, `catalog/README.md`, `site/data/README.md`, `site/llms.txt`, step 15 header.
- `D:\basebiobori_data\raw\s2biophys\laie_mean_100m_2025_pr_window.tif` (coverage check); listed in
  `D:\basebiobori_data\README.md`.

## 2026-12-21 10:26 AST — Four more Capas pictures
- `scripts/13_build_layer_previews.py`: new drawings `daymet_v4r1`, `usgs_3dep_1m`, `sentinel_2_l2a`,
  `landsat_c2_l2` (helpers `stac_search`, `composite`, `rgb_picture`; `warp()` reads several bands); downloads
  Daymet Zarr chunks and lists 1 m tile names from USGS's bucket. Header inputs updated.
- New `site/img/capas/{daymet-v4r1,usgs-3dep-1m,sentinel-2-l2a,landsat-c2-l2}.webp`;
  `site/data/capas_imagenes.json` (25 of 26). Imagery has an empty legend.
- `site/js/capas.js`: `legendHTML` draws nothing for an empty legend.
- Reran step 15 (`site/api/v1/layers.json` picture links, index, manifest).
- `README.md` count 21 → 25 of 26; `D:\basebiobori_data\README.md` lists `raw/layers/daymet-v4r1/` and
  `raw/layers/usgs-3dep-1m/`.
