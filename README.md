# base-bio-bori

*Base de Datos de Biodiversidad de Borikén*: a Spanish-first, map-centred index of
Puerto Rico's biodiversity data, covering all taxa and terrestrial, freshwater and marine
realms. It **links** to data in their permanent homes (DOIs, repositories, APIs) and
never hosts raw records. Choose a place and taxa, then get the raw data, its citations
and ready-to-run download scripts. It is built to work with AI assistants as well as people.

**Status:** planning. No code yet. Name and domain are provisional.

## Phases
1. Global databases and aggregators: done, see `logs/2026-12-05_phase1_global_sources.md`.
2. Open repositories (EDI, Dryad, Harvard Dataverse, Zenodo, …).
3. Publications, by taxon.
4. Ancillary layers (climate, geology, soils, elevation, land use).

## Folder structure
```
base-bio-bori/
├── catalog/   source and dataset catalog (metadata only, CC0)
├── scripts/   numbered pipeline (01_, 02_, …), run manually
├── logs/      DECISIONS.md, CHANGELOG.md, research notes, proposals
└── archive/   retired files
```

## Where data and outputs live
- Raw downloads: `D:\basebiobori_data\raw\` (outside the repo; see its README).
- The website: `site/` (static homepage and Explorar page; see «The website» below). Its small display files are in `site/data/` (see its README).
- Derived pipeline files (rebuildable, not served): `D:\basebiobori_data\derived\` (see its README).
- Link-check history (not rebuildable; keep every file): `D:\basebiobori_data\link_checks\`.

## Pipeline (run in order)
1. `uv run scripts/01_prepare_boundaries.py` builds the municipio and coastline layers for the whole archipelago (Islote Monito included), and the Puerto Rico / USVI screening zones used in Phase 2, plus a short polygon of the Puerto Rico zone for GBIF searches and the gazetteer of barrios, protected areas and named natural features for the site's place search.
2. `uv run scripts/02_harvest_repositories.py` saves raw search results from DataONE, Harvard Dataverse, Zenodo, Dryad and PANGAEA; from every other repository that registers dataset DOIs with DataCite (figshare, Mendeley Data, USGS, Smithsonian, KNB, BOLD, EPA, Borealis…); from the USDA Forest Service Research Data Archive (through Crossref) and Neotoma; plus the GBIF dataset lists (by country = PR and by coordinates in the Puerto Rico zone) and the OBIS list, as a dated snapshot. Rerun to resume; add `--max-pages 2` for a quick test.
3. `uv run scripts/03_screen_datasets.py` applies the inclusion rules, joins duplicates and writes `catalog/datasets.jsonl`, plus a report, a borderline queue and an audit sample in `logs/phase2/`.
4. `uv run scripts/04_fetch_licences.py` reads licences from the home metadata of entries that have none: DataONE, Dataverse, DataCite (plus the EML in DataONE for KNB and EDI, and the data.gov page for EPA) and the Forest Service archive. **Then rerun step 3** to put them into the catalog.
5. `uv run scripts/05_check_links.py` checks that every entry's link still works (permanence protection C) and records the result in `D:\basebiobori_data\link_checks\`. **Then rerun step 3.** Rerun the check from time to time; a dead link is recorded, never deleted. A rerun on the same day checks the «no comprobable» links again (`RECHECK_UNSURE`).
6. `uv run scripts/06_build_record_grid.py` counts GBIF records with coordinates in ≈ 2 km cells over Puerto Rico and its waters, by taxon group and by dataset (counts only, no records), into `D:\basebiobori_data\derived\gbif_grid\`. About 30 minutes; resumable. Rerun when the GBIF counts should be refreshed.
7. `uv run scripts/07_build_species_index.py` builds the project's own species index for Puerto Rico from GBIF counts and names: for every species with records in Puerto Rico, its Spanish and English common names, IUCN category, datasets and ≈ 2 km cells (counts only, no records), into `D:\basebiobori_data\derived\gbif_species\`. It also gives each GBIF dataset its taxon groups from its own records. About 3–4 hours (most of it fetching names, ≈ 85 species a minute); resumable. To resume a run on a later day, give its date: `uv run scripts/07_build_species_index.py 2026-12-05`. Rerun after step 6.
8. `uv run scripts/08_build_species_lists.py` (until 2026-12-18 `08_build_sensitive_list.py`) builds two species lists, kept apart. A: the list of sensitive species whose maps the site shows only as ≈ 10 km blocks: any species named, in any category, by the U.S. Endangered Species Act (FWS and NOAA Fisheries), FWS Species of Concern, DRNA Regulation 6766 or DRNA's draft 2025 Wildlife Action Plan, matched to GBIF, into `D:\basebiobori_data\derived\sensitive_lists\`. A few minutes. Regulation 6766's appendix is read from a hand transcription in `D:\basebiobori_data\raw\sensitive_lists\<date>\`. B: the invasive species of Puerto Rico offered as a ready-made list on Explorar (DRNA Regulation 6765 Appendix 2A and its 2024 orders; Rojas-Sandoval & Acevedo-Rodríguez 2015 for plants), into `D:\basebiobori_data\derived\invasive_lists\`; it never changes how a species is mapped. Rerun after step 7, or when a list changes.
9. `uv run scripts/09_build_record_years.py` counts GBIF records with coordinates per ≈ 2 km cell by year (counts only), into `D:\basebiobori_data\derived\gbif_years\`, for the «Cuándo» part of Vacíos y metas. About 25 minutes; resumable. Rerun after step 6.
10. `uv run scripts/10_build_common_names.py` adds Spanish and English common names beside GBIF's, each with its source: Puerto Rican documents transcribed by hand (DRNA's reptile, amphibian and protected-plant sheets; Little & Woodbury's *Rare and Endemic Trees*, 1980; Sea Grant's *Peces de Puerto Rico*, 2011), two lists read from their PDFs (DRNA's decapod crustaceans, 2007; Dennis's USGS marine-fish checklist, 2000), eBird's bird names in «Español (Puerto Rico)» and English (eBird's terms: non-commercial, credit eBird.org), and iNaturalist's taxonomy export, into `D:\basebiobori_data\derived\common_names\`. About 1 minute with its saved GBIF answers (≈ 25 minutes without). Rerun after step 7, or when a source is added.
11. `uv run scripts/11_build_site_data.py` writes `site/data/catalog.json`, `site/data/grid.json`, `site/data/species/`, `site/data/vacios.json`, `site/data/lugares.json` and `site/data/capas.json` (the layers, from `catalog/layers.yaml`), the compact files the website loads. Rerun after every step-3, 6, 7, 8, 9 or 10 run, and after editing `catalog/layers.yaml`.
12. `uv run scripts/12_build_logo.py` draws the logo (`site/img/`, `site/favicon.ico`): the main island's true coastline filled with ≈ 4 km cells coloured by real GBIF record counts, and the name as outlines. Not a routine rerun: the colours follow the counts, so rerun on purpose and look before committing.

## The website (`site/`)
Static files, no build step: `index.html` (homepage), `explorar/index.html` (Explorar), `capas/index.html` (Capas), `vacios/index.html` (Vacíos y metas), `acerca/index.html` (Acerca de), `accesibilidad/index.html` (accessibility statement), and their English mirrors in `en/` (`en/index.html`, `en/explore/`, `en/layers/`, `en/gaps/`, `en/about/`, `en/accessibility/`); `css/site.css`; one script per page shared by both languages (`js/inicio.js`, `js/explorar.js`, `js/capas.js`, `js/vacios.js`, `js/acerca.js`) plus `js/map.js` (the map, shared); self-hosted fonts, `data/`, and `img/` with the logo (stacked and horizontal, light and dark), the icon and the favicon (`favicon.ico` sits at the site root).
- **Hosting:** a Cloudflare Worker (`basebio-bori`) that serves `site/` as static assets, set in `wrangler.jsonc`. Cloudflare's Git integration deploys `main` to basebiobori.org on every merge (`npx wrangler deploy`), and builds every other branch as a preview copy at its own URL (`npx wrangler preview`), shown as the «Workers Builds» check on pull requests. Use Wrangler for Cloudflare work on this project.
- **Security:** `site/_headers` sets a Content Security Policy and related headers on every response (scripts from this site only; outside connections only to `api.gbif.org`). A page that starts using a new outside service must add it there in the same change. How to report a problem: `SECURITY.md`.
- **Checks on pull requests:** `.github/workflows/check-catalog.yml` runs `.github/scripts/check_catalog.py`, which checks every line of `catalog/datasets.jsonl`, and every layer in `catalog/layers.yaml`, against the data dictionary in `catalog/README.md`. Run it locally with `uv run --no-project --with pyyaml==6.0.4 python .github/scripts/check_catalog.py`. When the dictionary changes, change the check's allowed values in the same pull request.
- **Two languages:** Spanish is the default; English pages live under `en/` with English URL names. The scripts read `<html lang>` and pick the text with `BBB.t(es, en)`; the data stay in Spanish and `BBB.tag()` gives the English labels (taxon groups, data types, licence and link states). Filters in the address (`#taxa=corales`) keep the Spanish values, so a shared link works in both languages. Each page links to its counterpart and declares it with `hreflang`. The page text itself is written twice: **when you change a page, change its mirror too.**
- **Accessibility:** the target is WCAG 2.2 AA, and the statement (`accesibilidad/`, `en/accessibility/`) says what is met and what is not. Keep it true: a change that fixes a listed limitation, or adds a new one, updates both statement pages in the same change. House rules that keep the site where the statement says: text contrast ≥ 4.5:1 (no greys lighter than `#6B6B6B` on white), links in running text underlined, every control with a visible focus outline, toggle buttons with `aria-pressed`, and every chart or map with a text or table alternative.
- **Homepage:** a large headline across the page with the lede on one line under it; below it, from 1180 px wide, two columns, each under a title of the same size: the search («Busca una especie, un lugar o un tema», with example searches as the hint inside the field) on the left, and on the right a smoothed heat map of the GBIF record grid (same orange scale, a little see-through) that opens Explorar, so the map is in view on arrival; then «4.3 millones de registros» on a line of its own (narrower windows and phones: one column, same order; the search hint always shows in full, measured from 320 px). Then tiles by taxon group, and a «Capas de toda la isla» box that links to Capas.
- **Search (Explorar):** bilingual (Spanish and English words find each other through `site/data/sinonimos.json`); a municipio name selects it on the map; a species name, scientific or common (Spanish or English, from GBIF, iNaturalist, eBird and Puerto Rican sources, step 10; a Puerto Rican name is shown first, with its source), is looked up first in the project's species index (`site/data/species/`, loaded a slice at a time) and filters the list to the datasets that hold it in Puerto Rico; the map then shows the species' own cells (sensitive species, IUCN CR/EN/VU or on a list of step 8, as ≈ 10 km blocks only). A misspelled name gets «¿Quisiste decir…?» suggestions from the index (Spanish spelling slips and typos, never swapped silently; `site/data/species/words.json`). Names the index lacks (genera, families) are looked up live in GBIF. **Several species at once:** paste a list (up to 150 names) to see, per species, records, datasets, status and whether it was recorded in the chosen place, then the datasets holding any or all of them, with two CSVs (species table with GBIF keys; datasets with one column per species) and a GBIF link (sensitive species left out). **Privacy:** only in the live fallback, and when asked to look up a list's unmatched names in GBIF, are those words sent to `api.gbif.org`; nothing else leaves the browser.
- **Vacíos y metas:** where (land cells of ≈ 2 km with fewer than 100 GBIF records, and the municipios with the lowest median records per cell), what (share of records against share of species, Spanish names and IUCN assessments per group) and when (GBIF records per year, with the 2018 post-María cutoff) data are thin (the «where» map is blue, darker = fewer, so it is not read against the homepage's orange); then the project's roadmap and how the gaps relate to the Kunming-Montreal Global Biodiversity Framework targets.
- **Capas:** the island-wide layers (25, kept by hand in `catalog/layers.yaml`), by theme, with a row of theme pills. Each layer says what it shows, its publisher, resolution, years, CRS, DOI, licence (or «no indicada»), which islands it covers in words (covers / does not cover / not confirmed), notes and where to get it. Five layers that can be read from the cloud (3DEP 1/3″, CUDEM, CHELSA, ESA WorldCover, Hansen) open a panel with R (terra) and Python (rasterio, geopandas) code that clips them to the archipelago or one municipio, with the size of the result; the code reads the municipio outlines from `basebiobori.org/data/pr_municipios.geojson`. Small preview pictures per layer are not made yet.
- **Acerca de:** what the site is, how it works, how to cite, sensitive data, licences, privacy, rules for AI assistants, team and contact (the email is assembled by script on click, never written in the HTML).
- **Licences:** code MIT (`LICENSE`), catalog metadata CC0, the site's own text CC BY 4.0; each dataset keeps its own licence.
- **Explorar:** text search and filters on top (three labelled groups of pills: organism group, species status, data type); the map on the left (record grid, and a place picked by municipio, drawn area or point and radius); on the right the datasets in four groups (records in GBIF in the place, studies in the place, island-wide, no precise location) and **Descargar lista (CSV)** with links, licences and suggested citations.

To try it locally, serve the repository root (browsers block `fetch()` on `file://`) and open `http://127.0.0.1:8765/site/`:
```
uv run --no-project python -m http.server 8765 --bind 127.0.0.1
```
Items set aside until the site works are in `logs/revisit.md`.

## Key records
- `logs/DECISIONS.md`: choices and the reasons for them.
- `logs/CHANGELOG.md`: structural changes.
- `logs/2026-12-05_design_proposal.md`: current draft design.
- `AGENTS.md`: rules for AI assistants and coding agents that use the catalog.

## Licences
Code: MIT. Catalog metadata: CC0 1.0. Site text: CC BY 4.0. Each linked dataset keeps its
own licence.
