# catalog/ — the base-bio-bori catalog (metadata only, CC0 1.0)

The catalog **links** to datasets in their permanent homes. It never holds the data.
Each linked dataset keeps its own licence; the catalog metadata itself is CC0.

## Files
| File | What | Written by |
|---|---|---|
| `datasets.jsonl` | One catalog entry per dataset (one JSON object per line) | `scripts/03_screen_datasets.py`; do not edit by hand |
| `overrides.yaml` | Human rulings that win over the screening rules | people (from `logs/phase2/<date>_borderline.csv` and the audit sample) |
| `layers.yaml` | The island-wide layers (climate, relief, sea, soils, geology, water, protected areas, land cover, forests, imagery): 26 checked by hand (25 on 2026-12-18, S2BIOPHYS on 2026-12-21) | people (record: `logs/layers/2026-12-18_layer_candidates.csv`); checked by `.github/scripts/check_catalog.py` |
| `fotos.yaml` | The homepage photos: file, alt text (Spanish, English), credit, licence, optional species; the list's order is the ribbon's order. Only this list is CC0; **the photos are not** (each belongs to its photographer; see `licence`) | people; read by `scripts/14_build_photos.py`, which adds the municipio and year from each photo's own metadata |

## `datasets.jsonl`: data dictionary
| Field | Type | Meaning | Missing value |
|---|---|---|---|
| `entry_id` | text | Stable id: `bbb-` + 10 hex characters (a hash of the DOI, or of repository + id) | never missing |
| `title` | text | Title from the dataset's home repository. NEON titles have the site and date removed | never missing |
| `doi` | text | DOI, lowercase, without `https://doi.org/` | `null` = no DOI (permanence tier 2) |
| `url` | text | `https://doi.org/<doi>` when there is a DOI, otherwise the home landing page | never missing |
| `home_repository` | text | Where the dataset lives: `dryad`, `zenodo`, `figshare`, `mendeley` (Mendeley Data), `usfs_rda` (USDA Forest Service Research Data Archive), `neotoma`, `pangaea`, `dataverse`, `dataone (<member node>)`, `gbif`, `obis`, or `datacite (<publisher>)` for any other repository found through DataCite | never missing |
| `home_id` | text | The dataset's id in its home repository (DataONE pid, Dataverse DOI, GBIF key, …). Used by step 04 to read the home record's own metadata | never missing |
| `access_routes` | list | Every place the same dataset was found (`repository`, `id`, `url`). Fallbacks if the home goes dark | never empty |
| `scope` | text | `puerto_rico` (the extent stays within Puerto Rico's waters), `regional` (also covers the USVI or the wider Caribbean), `global` (a global dataset with Puerto Rico records), `unknown` (a GBIF dataset with Puerto Rico records but no extent and no Puerto Rico place in its title: usually a collection from many regions; its reach can't be told from the metadata) | never missing |
| `extent` | object | Bounding box `{w, s, e, n}` in decimal degrees, WGS84 (EPSG:4326) | `null` = extent unknown |
| `extent_status` | text | `bbox`; `bbox_swapped` = the source published south above north and step 03 swapped s and n back; or `unknown` | never missing |
| `neon_sites` | list | NEON site codes in Puerto Rico (GUAN, LAJA, GUIL, CUPE) | `null` = not NEON |
| `place_reason` / `topic_reason` | text | Why the rules included it (auditable) | never missing |
| `pr_records_in_gbif` | integer | Records with country = PR in GBIF, from the GBIF facet count | `null` = not in GBIF |
| `pr_georeferenced_records_in_gbif` | integer | Records in GBIF whose coordinates fall in the Puerto Rico zone (land + 9 nmi), whatever their country code | `null` = no records with coordinates in the zone, or not in GBIF |
| `menor` | boolean | «Menor» tier: `true` when the dataset has 10 or fewer Puerto Rico records in GBIF, by the larger of the two counts above (`MENOR_MAX_PR_RECORDS` in step 03). Still real data, kept in the catalog; the site may rank it lower | `null` = record count unknown (not in GBIF), never assumed small |
| `series_id` | text | `ser-` + 10 hex characters. Entries that are pieces of one work share it: a paper's supplementary files, tables and appendices, or an EcoTrends per-species series. Each piece stays its own entry with its own DOI or package | `null` = not part of a series |
| `series_title` | text | The work the pieces belong to: the paper's citation or title, or the EcoTrends site, study and units | `null` = not part of a series |
| `series_size` | integer | Number of catalog entries in the series | `null` = not part of a series |
| `taxon_groups` | list | Broad groups for the site's filters: `aves`, `plantas`, `corales`, `peces`, `anfibios y reptiles`, `mamíferos`, `invertebrados`, `hongos`, `microorganismos`. From words in the title, keywords and (GBIF) taxonomic coverage (`TAXON_RULES` in step 03). An entry can have several | `[]` = no group word found; **not** "no organisms" |
| `data_types` | list | `registros`, `listas de especies`, `muestreos y monitoreo`, `rasgos`, `genética`, `movimiento`. From words, plus the GBIF dataset type (occurrence, checklist, sampling event) | `[]` = not found |
| `flags` | list | Themes: `invasoras`, `amenazadas`, `endémicas`, when the title or keywords say so | `[]` = not stated (not "no such species") |
| `in_gbif`, `in_obis` | boolean | Also published in GBIF / OBIS | never missing |
| `licence` | text or list | Short label (e.g. `CC0-1.0`, `CC-BY-4.0`), or the stated text verbatim if it isn't a standard licence | `null` = not stated in the harvested metadata |
| `licence_status` | text | `stated` or `no indicada`. «No indicada» means not found, **not** "free to use" | never missing |
| `licence_source` | text | Where the licence was read: `search results` (step 02), `home metadata (step 04)` when the search results carried none and the home record states one (DataONE, Dataverse, DataCite, Forest Service archive, data.gov), `copy metadata (step 04)` when only another copy of the same dataset (an access route) states it, or `repository policy (…)` when the repository puts all its data under one licence and says so in a named policy (Neotoma) | `null` = no licence found |
| `authors`, `published`, `temporal`, `keywords` | text / object | As given by the home repository (trimmed to 300 and 400 characters) | `null` = not given |
| `permanence_tier` | integer | 1 = trusted repository with a DOI; 2 = stable platform URL, no DOI; 3 = web page or PDF only | never missing |
| `link_status` | text | From the newest link check (step 05): `activo`, `movido` (permanent redirect: the link needs updating), `sin acceso` (404/410, unknown DOI, domain gone, or GBIF dataset deleted), `no comprobable` (could not tell: blocked, bot check, server error; **not** dead), or `sin verificar` (not checked yet). A dead link never removes an entry | never missing |
| `link_detail` | text | Why, in a few words (e.g. `HTTP 404 at the landing page`, `bot check page`) | `null` = plain success, or not checked |
| `last_checked` | text | Time of that check (AST) | `null` = not checked yet |
| `wayback_url` | text | Internet Archive snapshot (protection E, not built yet) | `null` = not yet |
| `possible_duplicate_title` | boolean | Another entry has the same title: it may be the same dataset under a different id | never missing |
| `override` | text | The human ruling applied, if any | `null` = rules only |
| `rules_version`, `source_snapshot` | text | Which rules and which harvest produced the entry | never missing |

Every pull request that changes this file is checked against this dictionary by
`.github/scripts/check_catalog.py` (GitHub Actions, «Check catalog»). Change the check's allowed values in the
same pull request as the dictionary.

## `layers.yaml`: data dictionary
Layers are kept apart from `datasets.jsonl`: most dataset fields (GBIF counts, taxon groups, place_reason) mean
nothing for a layer, and the layer fields mean nothing for a dataset (decision 2026-12-18). Two layers are also
dataset entries (Forest Service RDS-2023-0004 and RDS-2023-0045); `site/data/capas.json` links them by DOI (`entry`).
The file's header says the same in more detail.

| Field | Type | Meaning | Missing |
|---|---|---|---|
| `id` | text | Short slug, never reused | never missing |
| `theme` | text | `clima`, `relieve`, `mar`, `suelos`, `geologia`, `agua`, `areas_protegidas`, `cobertura`, `bosques`, `imagenes` | never missing |
| `title` | text | The publisher's own title | never missing |
| `about_es`, `about_en` | text | One plain sentence on what the layer shows | never missing |
| `publisher` | text | Who makes it | never missing |
| `doi` | text | Lowercase, without `https://doi.org/` | left out = no DOI |
| `url` | text | Where to start: the DOI, or the landing page when there is none or it is broken | never missing |
| `licence` | text | As the publisher states it. Same rule as step 04: only the home record counts, and a disclaimer is not a licence | left out = not stated (the site says «no indicada»; never guessed) |
| `licence_where` | text | Where the licence, or its absence, was read | never missing |
| `years`, `resolution`, `crs` | text | As the source states them (`crs` with the vertical datum for heights) | `no indicada` / `no indicado` = the source does not say |
| `scope` | text | `puerto_rico` (made for Puerto Rico or the Caribbean) or `global` | never missing |
| `islands` | object | `puerto_rico`, `vieques`, `culebra`, `mona`, `desecheo`, `cayos`: `si`, `no` or `?` (not confirmed: the source does not say). Layers need not cover Mona and Desecheo (decision 2026-12-18) | never missing; `?` is not `no` |
| `access` | list | `{label, url}`: where and how to get it | never empty |
| `code` | object | Only for rasters readable from the cloud: `urls` (tiles covering the archipelago), `mask` (`true` = cut to the area's outline; `false` = to its bounding box, for layers that include the sea), `res_deg` and `dtype_bytes` (read from the files; only for the size estimate), optional `note_es` / `note_en` | left out = no clip code |
| `note_es`, `note_en` | text | A caveat shown with the layer | left out = none |
| `checked` | date | When the record was checked | never missing |

## How entries are made (Phase 2)
1. **Harvest:** `scripts/02_harvest_repositories.py` saves the raw search results of DataONE,
   Harvard Dataverse, Zenodo, Dryad and PANGAEA. It also saves the GBIF and OBIS dataset
   lists, used to spot duplicates. GBIF is asked twice: for datasets with records tagged
   country = PR, and for datasets with record coordinates inside the Puerto Rico zone.
   Every GBIF dataset in either list is a catalog entry.
2. **Screen:** `scripts/03_screen_datasets.py` applies the rules in order.
   - **Place:** the extent must reach Puerto Rico land + 9 nmi.
     - Extent reaches the USVI only: excluded.
     - Global extent: needs Puerto Rico named in the title or keywords.
     - No extent: Puerto Rico must be named in the title or keywords.
   - **Topic:** biodiversity goes to the catalog; environmental datasets go to the Phase 4
     queue; other topics are excluded.
   - **Duplicates:** copies are joined on a shared DOI, GBIF↔OBIS links, EDI package ids and
     NEON product codes. Titles alone never merge two entries.
   - **Series:** pieces of one work get a shared `series_id`. They are not merged.
   - **Overrides:** your rulings in `overrides.yaml` win over all the rules.
3. **Licences:** `scripts/04_fetch_licences.py` reads the licence from the home metadata of
   entries that have none (DataONE, Dataverse, DataCite, Forest Service archive, data.gov). Then rerun step 03 to put them in the catalog.
4. **Links:** `scripts/05_check_links.py` checks every entry's link and records the result in
   `D:\basebiobori_data\link_checks\`. Then rerun step 03.
5. **People:** check the borderline queue and the audit sample in `logs/phase2/`, and write
   rulings into `overrides.yaml`.

## Caveats
- **Sensitive species:** the catalog lists datasets, not records. Precise locations of
  sensitive species are never recovered or shown; see `AGENTS.md`.
- **Duplicate records:** counts are datasets. Records inside different datasets can still
  overlap; record-level deduplication is a later step.
- **Licences:** when the search results carry no licence, step 04 reads each home record's own
  metadata (EML, ISO 19139, FGDC, schema.org, the Dataverse or DataCite API, or the data.gov page).
  A U.S. federal publisher is not taken to mean public domain: only what the record states counts
  (EPA's records name EPA's licence page, which says public domain; NCEI and most USGS records
  carry disclaimers only, so they stay `no indicada`).
  - Standard licences get a short label (`CC-BY-4.0`, `CC0-1.0`, …).
  - Data policies are kept verbatim: LTER and EcoTrends data access policies, the NEON data
    usage policy and similar. They are use conditions, not open licences. Read them before
    reuse.
  - Disclaimers, citations and "accessLevel: Public" are not read as licences.
  - 35 entries state none (27 NCEI ISO records with disclaimers only, 2 FGDC «None», 3 EML
    with no rights field, 3 OBIS).
- **Keyword rules make mistakes.** The audit sample measures how often for inclusion. The
  tags are keyword rules too: about 80% of entries get a taxon group and a data type; the
  rest have none, and a filter by group leaves them out.
