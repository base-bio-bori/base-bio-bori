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
- Small display layers for the site: `site/data/` (see its README).
- Derived pipeline files (rebuildable, not served): `D:\basebiobori_data\derived\` (see its README).
- Link-check history (not rebuildable; keep every file): `D:\basebiobori_data\link_checks\`.

## Pipeline (run in order)
1. `uv run scripts/01_prepare_boundaries.py` builds the municipio and coastline layers for the whole archipelago, and the Puerto Rico / USVI screening zones used in Phase 2, plus a short polygon of the Puerto Rico zone for GBIF searches.
2. `uv run scripts/02_harvest_repositories.py` saves raw search results from DataONE, Harvard Dataverse, Zenodo, Dryad and PANGAEA, plus the GBIF dataset lists (by country = PR and by coordinates in the Puerto Rico zone) and the OBIS list, as a dated snapshot. Rerun to resume; add `--max-pages 2` for a quick test.
3. `uv run scripts/03_screen_datasets.py` applies the inclusion rules, joins duplicates and writes `catalog/datasets.jsonl`, plus a report, a borderline queue and an audit sample in `logs/phase2/`.
4. `uv run scripts/04_fetch_licences.py` reads licences from the home metadata of DataONE and Dataverse entries (their search results carry none). **Then rerun step 3** to put them into the catalog.
5. `uv run scripts/05_check_links.py` checks that every entry's link still works (permanence protection C) and records the result in `D:\basebiobori_data\link_checks\`. **Then rerun step 3.** Rerun the check from time to time; a dead link is recorded, never deleted.

## Key records
- `logs/DECISIONS.md`: choices and the reasons for them.
- `logs/CHANGELOG.md`: structural changes.
- `logs/2026-12-05_design_proposal.md`: current draft design.
- `AGENTS.md`: rules for AI assistants and coding agents that use the catalog.

## Licences
Code: MIT. Catalog metadata: CC0 1.0. Site text: CC BY 4.0. Each linked dataset keeps its
own licence.
