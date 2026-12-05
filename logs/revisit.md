# To revisit once the site works

Items deliberately set aside so the site can move forward. Each line says what, why it was
set aside, and where its history is. When one is taken up, move it to `DECISIONS.md` with
the outcome and strike it here.

## Site behaviour
- **Entries with no known extent and the place filter.** Decided 2026-12-05: when a place is
  picked on the map, the 818 entries with no known extent (mostly world collections) are
  hidden from the list, but **included in the raw-data download** when they match the other
  criteria (text, taxon group, data type). Revisit how to show them honestly once the site is
  functional (for example a collapsed «Sin ubicación conocida» group, or using GBIF's
  coordinate counts to place them).

## Permanence
- **Wayback snapshots (protection E).** Shelved 2026-12-05 as a "nice to have": saving every
  landing page anonymously takes about 10 hours. Script in
  `archive/2026-12-05/06_wayback_snapshots.py`; see `DECISIONS.md` 17:51.
- **Rescue copies in Zenodo (protection F).** Deferred since 2026-12-05.
- **OBIS-SEAMAP broken DOIs.** 21 DOIs (prefix 10.82144) land on 404 pages since the
  publisher moved its pages; telling them is the project lead's call. See `DECISIONS.md` 17:39.

## Data and geography
- **Isla Monito** is missing from the Census land layer (it lies inside the 9 nmi zone, so
  screening is unaffected). Find a source that includes it.
- **48 U.S.C. § 749** as the citation for the 9 nmi zone: to verify.
- **Phase 2 second pass:** figshare, OSF, Mendeley Data.

## Tooling
- **CI check** on pull requests: validate every line of `catalog/datasets.jsonl` (required
  fields, allowed values) so a broken catalog can't be merged.
