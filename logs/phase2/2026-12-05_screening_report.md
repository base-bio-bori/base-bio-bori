# Phase 2 screening report: 2026-12-05

Generated 2026-12-18 11:28:00 AST by `scripts/03_screen_datasets.py` (rules `phase2-rules-5`).
Snapshot: `D:\basebiobori_data\raw\phase2_repositories\2026-12-05\`.

## Result
- **16,356 search hits → 11,652 distinct datasets** (duplicates joined on DOI, GBIF↔OBIS links, EDI package ids, NEON product codes).
- **2,150 catalog entries** (biodiversity, reaching Puerto Rico): unknown 693, puerto_rico 649, global 524, regional 284.
- **Phase 4 queue:** 3,953 environmental datasets reaching Puerto Rico.
- **Borderline queue:** 11 datasets for human rulings (`logs/phase2/2026-12-05_borderline.csv` → `catalog/overrides.yaml`).
- **Excluded:** 5,549 datasets.
- **Audit sample:** 60 records in `logs/phase2/2026-12-05_audit_sample.csv` (seed 20261205).

## Hits by repository and decision (before joining duplicates)
| repository | borderline | excluded | included | phase4 |
|---|---|---|---|---|
| datacite | 183 | 503 | 251 | 502 |
| dataone | 413 | 2,631 | 745 | 4,805 |
| dataverse | 8 | 2,324 | 1 | 71 |
| dryad | 57 | 39 | 35 | 19 |
| figshare | 0 | 224 | 40 | 15 |
| gbif | 0 | 0 | 1,302 | 0 |
| mendeley | 0 | 26 | 9 | 13 |
| neotoma | 0 | 0 | 12 | 6 |
| obis | 0 | 11 | 127 | 0 |
| pangaea | 68 | 203 | 19 | 1,139 |
| usfs_rda | 0 | 2 | 9 | 16 |
| zenodo | 45 | 311 | 101 | 71 |

## Catalog entries
| | count |
|---|---|
| home repository | gbif 1,287, dataone 447, datacite 163, zenodo 76, obis 53, figshare 39, dryad 35, pangaea 19, neotoma 12, mendeley 9, usfs_rda 9, dataverse 1 |
| also in GBIF | 1,300 |
| also in OBIS | 127 |
| with DOI (permanence tier 1) | 1,776 |
| no DOI (tier 2) | 374 |
| licence stated | 1,977 |
| licence «no indicada» (NA, not guessed) | 173 |
| extent known (bbox) | 1,047 |
| … of which south and north swapped back | 3 |
| extent unknown | 1,103 |
| «menor» (≤ 10 Puerto Rico records in GBIF) | 659 |
| possible duplicate by title | 10 |

## Most common reasons
**Place**
- 3,610 × extent reaches the Puerto Rico zone and the USVI zone
- 3,475 × no extent; only the abstract names …
- 2,837 × extent reaches the Puerto Rico zone
- 1,484 × extent misses Puerto Rico and its waters
- 1,091 × no extent; title/keywords name …
- 1,012 × extent is offshore US Caribbean waters… beyond … nmi of any island
- 741 × extent reaches only the USVI zone
- 648 × no extent and no Puerto Rico place named
- 381 × GBIF: … records with country = PR; … records with coordinates in the Puerto Rico zone; no extent and no Puerto Rico place in the title… so the dataset's reach is unknown
- 307 × GBIF: … records with country = PR; no extent and no Puerto Rico place in the title… so the dataset's reach is unknown

**Topic**
- 8,366 × environmental terms
- 2,553 × other-topic terms
- 2,123 × bio terms
- 1,440 × occurrence or checklist data in GBIF/OBIS
- 1,275 × unclear (bio 0, env 0, other 0)
- 203 × known ancillary product
- 158 × unclear (bio 0, env 0, other 1)
- 100 × unclear (bio 1, env 0, other 0)

## Caveats
- Counts are datasets, not records. Records inside datasets overlap too (e.g. a Dryad dataset later published to GBIF); record-level deduplication is a later step.
- Topic and gazetteer rules are keyword rules; the audit sample measures how often they are wrong.
- DataONE and Dataverse search results carry no licence: those stay «no indicada» until read from each dataset's own metadata.
