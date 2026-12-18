# Phase 2 screening report: 2026-12-05

Generated 2026-12-17 22:41:22 AST by `scripts/03_screen_datasets.py` (rules `phase2-rules-5`).
Snapshot: `D:\basebiobori_data\raw\phase2_repositories\2026-12-05\`.

## Result
- **14,545 search hits → 10,415 distinct datasets** (duplicates joined on DOI, GBIF↔OBIS links, EDI package ids, NEON product codes).
- **1,833 catalog entries** (biodiversity, reaching Puerto Rico): unknown 693, global 516, puerto_rico 409, regional 215.
- **Phase 4 queue:** 3,553 environmental datasets reaching Puerto Rico.
- **Borderline queue:** 363 datasets for human rulings (`logs/phase2/2026-12-05_borderline.csv` → `catalog/overrides.yaml`).
- **Excluded:** 4,738 datasets.
- **Audit sample:** 60 records in `logs/phase2/2026-12-05_audit_sample.csv` (seed 20261205).

## Hits by repository and decision (before joining duplicates)
| repository | borderline | excluded | included | phase4 |
|---|---|---|---|---|
| dataone | 604 | 2,559 | 655 | 4,776 |
| dataverse | 37 | 2,296 | 1 | 70 |
| dryad | 59 | 39 | 33 | 19 |
| gbif | 0 | 0 | 1,302 | 0 |
| obis | 0 | 11 | 127 | 0 |
| pangaea | 71 | 200 | 20 | 1,138 |
| zenodo | 108 | 270 | 79 | 71 |

## Catalog entries
| | count |
|---|---|
| home repository | gbif 1,292, dataone 375, obis 58, zenodo 54, dryad 33, pangaea 20, dataverse 1 |
| also in GBIF | 1,300 |
| also in OBIS | 127 |
| with DOI (permanence tier 1) | 1,462 |
| no DOI (tier 2) | 371 |
| licence stated | 1,798 |
| licence «no indicada» (NA, not guessed) | 35 |
| extent known (bbox) | 1,015 |
| … of which south and north swapped back | 3 |
| extent unknown | 818 |
| «menor» (≤ 10 Puerto Rico records in GBIF) | 659 |
| possible duplicate by title | 69 |

## Most common reasons
**Place**
- 3,560 × extent reaches the Puerto Rico zone and the USVI zone
- 2,756 × extent reaches the Puerto Rico zone
- 2,527 × no extent; only the abstract names …
- 1,450 × extent misses Puerto Rico and its waters
- 1,002 × extent is offshore US Caribbean waters… beyond … nmi of any island
- 741 × extent reaches only the USVI zone
- 576 × no extent and no Puerto Rico place named
- 489 × no extent; title/keywords name …
- 381 × GBIF: … records with country = PR; … records with coordinates in the Puerto Rico zone; no extent and no Puerto Rico place in the title… so the dataset's reach is unknown
- 307 × GBIF: … records with country = PR; no extent and no Puerto Rico place in the title… so the dataset's reach is unknown

**Topic**
- 7,786 × environmental terms
- 2,359 × other-topic terms
- 1,575 × bio terms
- 1,440 × occurrence or checklist data in GBIF/OBIS
- 914 × unclear (bio 0, env 0, other 0)
- 202 × known ancillary product
- 126 × unclear (bio 0, env 0, other 1)
- 43 × unclear (bio 1, env 0, other 0)

## Caveats
- Counts are datasets, not records. Records inside datasets overlap too (e.g. a Dryad dataset later published to GBIF); record-level deduplication is a later step.
- Topic and gazetteer rules are keyword rules; the audit sample measures how often they are wrong.
- DataONE and Dataverse search results carry no licence: those stay «no indicada» until read from each dataset's own metadata.
