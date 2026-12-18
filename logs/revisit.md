# To revisit once the site works

Items deliberately set aside so the site can move forward. Each line says what, why it was
set aside, and where its history is. When one is taken up, move it to `DECISIONS.md` with
the outcome and strike it here.

## Site behaviour
- ~~**Grid cell size and sensitive species.**~~ Done 2026-12-17: sensitive species out of the 2 km cells, mostly-sensitive
  datasets in 0.1° blocks (DECISIONS 20:29). Still open: showing individual points when a selection is small.
- **Grid by dataset and group together.** Counts in the place are per dataset (all groups); the
  grid colours follow the chosen group. Per-dataset-per-group counts would need a larger file.
- **Years filter on the grid.** Not built; GBIF facets by year per cell would double the requests.
- **Entries with no known extent and the place filter.** (Mostly solved 18:33: GBIF datasets are now placed by the record grid; the rest are in a collapsed «Sin ubicación precisa» group.) Decided 2026-12-05: when a place is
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
  Decided 2026-12-17 to tell them; the project lead sent the note (`logs/2026-12-17_obis-seamap_note.md`) the same day. Awaiting reply.

## Data and geography
- **Isla Monito** is missing from the Census land layer (it lies inside the 9 nmi zone, so
  screening is unaffected). Find a source that includes it.
- ~~**48 U.S.C. § 749** as the citation for the 9 nmi zone~~: verified 2026-12-17 (DECISIONS 22:30): «three marine
  leagues» from Puerto Rico «and the adjacent islands», added by Pub. L. 96-205 (1980). The law says leagues, not miles.
- **Phase 2 second pass:** figshare, OSF, Mendeley Data.

## Tooling
- ~~**CI check** on pull requests~~: built 2026-12-17 (DECISIONS 20:29).
- ~~**Three catalog extents with south above north**~~ (swapped and flagged 2026-12-17, DECISIONS 22:40) (bbb-29b2357f97, bbb-c42cb509de, bbb-ca03a92ba6), as their
  home repositories published them. The check warns. Decide whether step 03 swaps them, sets them to null, or
  keeps them.
  Checked 2026-12-17 (DECISIONS 22:30): all three are plainly swapped. Two are worldwide GBIF datasets published as
  s = 90, n = -90; the USGS Hurricane María one as s = 18.80, n = 17.52. Recommendation: step 03 swaps s and n when
  s > n and flags the entry (`extent_note`), so the true extent is used and the change is visible.
- **HSTS** for basebiobori.org (Cloudflare zone setting; hard to undo quickly). Not set.
- ~~GitHub private vulnerability reporting~~: turned on 2026-12-17 by the project lead's request. ~~Secret scanning~~ and push protection: turned on the same evening.
- **A second owner for the GitHub organisation,** so the project doesn't depend on one account (DECISIONS 2026-12-17).

## Search (long term; see DECISIONS for the short-term version)
- ~~Species index for Puerto Rico~~ and ~~per-species maps~~: built 2026-12-06 (steps 07, 08; DECISIONS). Still open:
  - ~~**Puerto Rican common names**~~: step 10, 2026-12-17 (DECISIONS 20:55). Still open: Regulation 6766's name column
    (Spanish and English mixed); ~~a Puerto Rican bird list and fish and invertebrate names~~ (added 2026-12-17: eBird
    «Español (Puerto Rico)», Sea Grant, Dennis 2000, DRNA crustaceans; DECISIONS 22:20); 42 unmatched names (most
    printed only to genus; checked 22:30: none can be joined without guessing, each GBIF synonym points to two or more
    species, e.g. *Sabinea florida* → *Poitea florida* or *P. punicea*; needs a specialist); land invertebrates (17% have a Spanish name), fungi (4%) and plants (40%) still lack
    local sources; the Sociedad Ornitológica Puertorriqueña's checklist, if it publishes one, to compare with eBird's.
  - ~~**Typo-tolerant species search**~~ Done 2026-12-17 (DECISIONS 22:58). Still open: a one-letter slip in a genus
    that is itself a word start (rare); measure how often «¿Quisiste decir…?» is wrong once people use it. Plan as written:
    Today a misspelled name («jilgero», «coki», «Eleuterodactylus»)
    finds nothing in the index and falls through to GBIF's live search. Best for the user, in order:
    1. Keep the as-you-type suggestions exact-first: exact name, then names starting with what's typed, then by records.
    2. When that finds nothing (and only then), show the closest names in the data under a plain heading,
       «¿Quisiste decir…?» / «Did you mean…?», never silently swapping the query, so nobody lands on the wrong species
       without seeing it. Closest = edit distance on accent-free words (1 typo for words of 4–7 letters, 2 for longer;
       swapped letters count as one), ranked by distance, then records.
    3. Spanish-aware spelling equivalents before measuring distance: b/v, s/c/z, ll/y, silent h, g/j before e/i,
       qu/k («coki» → «coquí»), so common spelling slips cost nothing.
    4. Typos in the first letters break today's slicing (files by first three letters). Needs a small vocabulary file
       of every name word (one download, cached) to correct words before picking the slice; check its size.
    5. Scientific names: tolerate Latin endings (-us/-a/-um) and one-letter genus slips, as GBIF's matcher does.
    6. Accessible: keyboard selection, the number of suggestions announced to screen readers (aria-live), the
       matched part shown in bold.
    No logging of what people type (privacy), so test with a fixed list of real misspellings instead.
  - ~~**ESA and DRNA Regulation 6766 sensitive lists** on top of IUCN CR/EN/VU.~~ Done 2026-12-17 (step 08; DECISIONS 19:27).
  - **Sensitive lists to watch:** DRNA's final Wildlife Action Plan (replaces the 2025 draft), a revised Regulation 6766,
    and PRSWAP «Bispirina brunnea» (unmatched: ask DRNA which species it is). Rerun step 08 when one changes.
  - **Records identified only to genus or family** aren't in the index (live GBIF covers those names).
  - **Index size in git:** 15.4 MB per rebuild. Consider publishing `site/data/species/` with the deploy instead.
- **Gazetteer:** barrios, forests and reserves, bays, cays and other place names beyond municipios.
- **The 233 non-GBIF datasets with wide or unknown extents:** read their files for species and
  coordinates where the licence allows, or help their publishers into GBIF.
- ~~**Privacidad page:** say that species searches send the words typed to api.gbif.org.~~ Done in the privacy rewrite (DECISIONS 2026-12-06 13:01).
- ~~**Search several species from a list**~~ Done 2026-12-17 (DECISIONS 22:58). Follow-ups: ready-made lists to load
  (ESA, DRNA Regulation 6766, the Wildlife Action Plan's species, an invasive-species list such as GRIIS Puerto Rico);
  uploading a CSV file; lists longer than 150; genera as a line (all species of the genus). Original request: paste or upload a species list (scientific
  or common names) and get the datasets holding any or all of them, with the per-species counts, and the
  map of where each was recorded. Needs: matching each line to the index (and reporting the lines that
  match nothing or several taxa), an any/all switch, and a CSV with one column per species.
- **Species search vs. group search** (asked 2026-12-05): tell apart someone looking for one species
  («coquí», *Eleutherodactylus coqui*), who wants where it was recorded (its occurrences: cells, record
  counts per dataset), from someone looking at a group or theme («ranas», «aves», «arrecife»), who wants
  the datasets. Today a species chosen from the suggestions switches to the species view, and words
  alone search dataset text. Open questions: what a genus or family (*Eleutherodactylus*, «coquís») should
  show; whether a name that is both (a common name used for a group) should offer both views side by
  side; how the page says which view it is in.
