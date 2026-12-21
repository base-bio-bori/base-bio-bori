# DECISIONS — base-bio-bori

Append-only. Reverse a decision with a new entry; never rewrite old ones.

## 2026-12-05 13:11 AST — Project scope, identity and first ground rules

- **Purpose:** a Spanish-first, map-centred portal that indexes Puerto Rico biodiversity
  data. It links to sources by DOI/URL and never hosts raw data. One use is building a
  biodiversity strategic plan aligned with global goals.
- **Phases:**
  1. Global databases and aggregators. Done 2026-12-05, see `2026-12-05_phase1_global_sources.md`.
  2. Repositories (EDI, Dryad, Harvard Dataverse, …).
  3. Publications, by taxon.
  4. Ancillary layers (climate, geology, soils, elevation, land use).
- **Identity:** a distinct project, not a sibling of ACG Atlas. Its GitHub practices are
  borrowed: public and forkable, YAML/text catalog under version control, review by
  pull request, CI tests, Cloudflare Pages.
- **No scheduled (weekly) harvesting.** Reason: too many records to check by hand every
  week. Harvests are run manually per phase.
- **Spanish first.** Spanish is the default site language; English is the mirror.
- **True duplicate records are never included.** This applies to datasets and to
  records.
- **Sensitive species:** precise coordinates of threatened/endangered species are never
  shown.
- **Working name:** base-bio-bori (Base de Datos de Biodiversidad de Borikén). The final
  name and domain are deferred; no need to decide yet.
- **Location:** the project lives on `D:\basebiobori` because C: has limited space.
- **Rejected:** ACG Atlas's per-entry `pending/approved/excluded` review. Reason: it
  doesn't scale to thousands of datasets. A rule-based alternative is proposed in
  `2026-12-05_design_proposal.md` and is awaiting a decision.

## 2026-12-05 13:40 AST — Streamlined site, download-first, AI-ready; strategy framing; GitHub org

- **Primary use case:** downloading raw occurrence records and ancillary datasets, with
  their citations. Every other feature is secondary.
- **Keep it simple.** Five menu items (Explorar, Especies, Lugares, Vacíos y metas,
  Acerca de). Policy pages go in the footer. Reason: the 13-page draft was too much;
  this should be very easy to use.
- **AI integration is a first-class requirement.** Reason: most users will work with AI
  in some form. v2 of the proposal includes: a "Copiar para IA" export, a remote MCP
  server, a static open API, `llms.txt` and agent-ready scripts.
- **Species pages: yes.** They aren't the primary use, but they drive traffic. Other
  traffic-driving secondary features are to be considered: place pages, gap challenges,
  new records.
- **Data gaps are a headline product.** They tie directly into the strategic plan.
- **Strategy framing:** Puerto Rico intends to submit a biodiversity strategy aligned with
  the Kunming-Montreal GBF, with or without the United States, as an act of
  self-determination. The site frames the plan as Puerto Rico's own. The formal
  submission route still needs checking.
- **GitHub:** create a dedicated organization now, not a personal repo. Reason: shared
  ownership, an identity independent of any one person, room for several repos.
- **Global CLAUDE.md:** added the rule to use the `cf` CLI (`cf.cmd`) unless the project
  has a Wrangler config. Approved by the user.

## 2026-12-05 14:05 AST — GitHub org name; MCP server must cost the owner no AI tokens; visual design direction

- **GitHub org:** `base-bio-bori` (hyphenated for readability). Repo:
  `base-bio-bori/base-bio-bori`, public.
- **The MCP server makes no AI calls and holds no AI keys.** It is a plain lookup service
  on a Cloudflare Worker: it receives a structured query from the *user's* assistant and
  returns catalog metadata (dataset list, DOIs, citations, scripts). All AI reasoning
  happens in the user's own assistant, on the user's own account. The owner's only cost
  is Cloudflare requests: keep the server within the Workers free tier, add a rate limit,
  and serve from cached static files ⚠️ (check the current free-tier limits before launch).
  Rejected: any server-side "ask the catalog" chatbot, because it would spend the
  owner's tokens on every user question.
- **Visual design:** modern and natural, with generous white space. Typography chosen on
  design fundamentals: good Spanish diacritics, tabular numerals for data, variable fonts,
  AA contrast. Fonts are self-hosted from the site's own domain on Cloudflare, so there
  are no third-party font requests (fast, and consistent with the no-tracking privacy
  policy). Palette and font options are presented in a style tile for the user to choose.

## 2026-12-05 15:00 AST — Rejected the first style tile; proposed concept «Índice»

- **Rejected:** all three options in the first style tile (cream paper, serif display
  type, rounded pills, earthy green and terracotta). Reason: they look like the generic
  AI-made aesthetic.
- **Proposed (awaiting decision):** concept «Índice». The site as a field index: part
  herbarium label, part nautical chart. Its moves:
  - pure white and black ink, hairline rules, square corners;
  - IBM Plex Sans + Plex Mono;
  - one luminous highlighter colour, used only for selection and gaps (default:
    bioluminescent-bay cyan);
  - an editorial headline that names the gaps: «Todo lo que sabemos sobre la vida en
    Borikén, y dónde aún no sabemos.»;
  - real numbers as the hero, including the 9.4 % precision gap.

## 2026-12-05 15:40 AST — Concept «Índice» v3; target adopter: PR Science, Technology & Research Trust

- **v3 design changes:**
  - Removed every small uppercase mono label. Reason: the user said they give away an AI look.
  - Kept the headline type.
  - Made the search a large boxed field with a «Buscar» button, plus plain-language
    examples («Prueba con coquí, Cabo Rojo…»).
  - Numbers are written as a sentence.
  - One typeface (IBM Plex Sans).
- **Target adopter:** the PR Science, Technology & Research Trust (prsciencetrust.org).
  Checked its site on 2026-12-05. It runs a **Puerto Rico Center for Tropical
  Biodiversity**, whose stated goals include:
  - "a database to enable the sharing of such information on biological/data collections";
  - a searchable curated collection of specimens or environmental genomic data;
  - links with analogous efforts in the Caribbean;
  - a legal framework for biodiversity resources and benefit sharing.

  The portal directly serves the database and Caribbean-links goals. The genetic sources
  (BOLD, GenBank, eDNA in GBIF) matter for its bioprospecting and benefit-sharing work.
- **Trust visual identity** (computed CSS, 2026-12-05):
  - colours: charcoal rgb(40,42,51) #282A33, orange rgb(255,96,0) #FF6000, yellow
    #FFAE03, teal #39C0C4;
  - fonts: Open Sans, Inter, Accountant-Pro;
  - site default language: English.
- **Implication (proposed, not decided):** make the highlighter orange (close to the
  Trust's #FF6000) and the ink charcoal (#282A33). The site then sits comfortably beside
  the Trust's brand if adopted, while keeping its own identity.

## 2026-12-05 13:55 AST — Correction to earlier timestamps; fonts self-hosted; headline wording

- **Correction:** the headers of the four entries before this one (and the matching
  CHANGELOG entries) carry wrong times: 14:05, 15:00, 15:40 and 16:05 AST. The times
  were estimated, not read from the clock. All of that work happened between 13:11 and
  13:55 AST on 2026-12-05. Old entries are left unchanged, because the logs are
  append-only.
- **Typeface: IBM Plex Sans,** self-hosted from `site/fonts/` (weights 300/400/500/600,
  Latin subset with all Spanish characters, about 95 KB in total). Source: Fontsource
  5.3.0 on jsDelivr.
  - **Licence:** SIL Open Font License 1.1 (`site/fonts/OFL-IBM-Plex.txt`). It allows
    free use on websites, including commercial use, and redistribution, as long as the
    licence travels with the files.
  - The OFL forbids selling the fonts on their own, and renaming modified versions with
    the reserved name. Neither applies here. No fee and no permission are needed.
  - **Rendering:** WOFF2 is supported by all current browsers. `font-display: swap`
    shows text right away in the system font until Plex loads.
  - **Why the earlier previews looked wrong:** the browser pane has no internet, so
    Plex never loaded and Windows' Segoe UI showed instead. Previews now go through a
    local web server.
- **Headline wording:** «la biodiversidad de Puerto Rico» replaces «la vida en Borikén».
  Reason: official terminology that institutions (the Trust, DRNA, CBD) accept.
  «Borikén» stays in the project name.
- **Front page:** removed the coordinate-precision clause from the facts sentence.
  Reason: too much detail for the front page. It belongs on Vacíos y metas.

## 2026-12-05 14:10 AST — Tagline, accent treatment, list heading

- **Tagline:** «Lo que sabemos sobre la biodiversidad de Puerto Rico, y lo que aún falta
  por conocer.» It replaces «Todo lo que sabemos… y dónde aún no sabemos». Reasons:
  - "Todo" overclaimed; the site indexes published data, not all knowledge.
  - "dónde aún no sabemos" was vague (know what?) and implied only spatial gaps. The
    user pointed out that gaps are about *what* (taxa, ecosystems) as much as *where*.
- **Accent:** an orange underline (#FF6000, close to the PR Science Trust's orange)
  replaces the highlight band. Text selection is a light 18 % tint, so copied text stays
  readable. The review-only colour control is removed.
- **List heading:** «Algunas de las fuentes que enlazamos» replaces «Arrecifes y especies
  acuáticas en toda la isla». Reason: the list includes iNaturalist (all taxa), so the
  old heading was wrong.

## 2026-12-05 14:20 AST — Brush-stroke accent; tagline wording; source ordering rule

- **Accent:** the gap phrase gets a hand-drawn orange brush stroke (an inline SVG,
  tapered and uneven, stretched under each line). Reason: the plain underline looked like
  a link.
- **Tagline (user's wording):** «Lo que sabemos sobre la biodiversidad de Puerto Rico, y
  lo que aún nos falta por conocer.»
- **Source ordering rule:** Puerto Rico publishers come first (e.g. DRNA/NOAA PRCRMP, UPR
  Mayagüez), then everyone else. Within each group, sources are ordered by record count,
  largest first. Reason: highlight local data holders while keeping big sources such as
  iNaturalist visible. Added UPR Mayagüez Invertebrate Collection (6,278 GBIF records,
  Phase 1 count) to the homepage sample.

## 2026-12-05 14:45 AST — Featured sources on the homepage

- **Seven featured sources**, chosen for a mix of Puerto Rico and global publishers and
  for a range of taxa and realms. Each shows its unit, because sources count different
  things. Puerto Rico publishers come first, then global; each group is ordered by count:
  - PR Coral Reef Monitoring Program (DRNA/NOAA): reef corals, fish, invertebrates.
  - UPR Mayagüez Invertebrate Collection: marine invertebrates.
  - Luquillo LTER: forest, streams, climate.
  - eBird: birds.
  - iNaturalist: all taxa, community.
  - NYBG herbarium: plants and fungi.
  - BOLD: DNA barcodes, which also serve the Trust's bioprospecting interest.
- **Dropped from the homepage:** USGS Nonindigenous Aquatic Species. Invasive species
  stay reachable through the «especies invasoras» search example and the flag filters.

## 2026-12-05 14:50 AST — Homepage design signed off (for now)

- **Signed off by the user:** concept «Índice», as in
  `logs/design/2026-12-05_concept_indice.html` (commit 5c63ad3). Minor edits will come later.
- **Pending minor edit:** add «y más…» under the featured-sources list, to make clear it
  is only a sample.
- **Next:** map design.

## 2026-12-05 14:40 AST — Map concept «Carta»; data location; archipelago rule

- **Map concept «Carta» (nautical chart):**
  - no third-party basemap: a white island, a thin black coast, grey municipio borders,
    the sea in fine horizontal lines;
  - orange only for selection; record density will be grey shading, with empty places
    left white;
  - text-only layer tabs (Municipios · Cuencas · Áreas protegidas · Arrecifes · Cuadrícula);
  - click selects, shift-click selects several.
  - The mock-up is in `logs/design/2026-12-05_map_concept.html`. Production will use
    MapLibre GL with self-hosted vector tiles on R2.
- **Archipelago rule (user):** always include Vieques, Culebra, Mona, Desecheo, Caja de
  Muertos and the cays. Scripts assert that islands survive every crop and simplification.
  Known gap: Isla Monito is missing from the Census 1:500k file; find a finer source later.
- **Raw data location:** `D:\basebiobori_data\raw\`, outside the repo (approved by the user).
- **Boundaries source:** US Census cartographic boundaries 2024, 1:500k (public domain).
  Simplified as a coverage at 50 m (25 m only cut vertices 6 %).
- **Python environment:** inline script metadata (PEP 723) with pinned versions, run with
  `uv run`. No project-wide environment yet.

## 2026-12-05 14:31 AST — Map: start with the whole archipelago; larimar sea; «Selecciona»

- **Correction:** the entry above headed 14:40 was written before 14:31. Its header time
  was estimated, not read from the clock.
- **Default is everything (user):** most users want all the data first.
  - The first map tab is now «Todo el archipiélago», and it is on when the page opens.
  - Panel links: «Seleccionar todo» and «Borrar selección».
  - Dragging a rectangle selects every municipio it touches; Shift + drag adds to the selection.
- **Sea:** the horizontal hatching is gone, because it carried no information (Tufte's
  data-ink ratio). The sea is now a flat larimar wash (#8FD0E0 at 28 % opacity), and the
  sea labels use a deeper blue (#4E93A8).
- **Wording:** «Toca» (touch only) became «Selecciona», which works for mouse and touch.

## 2026-12-05 14:37 AST — Map: filter by coordinates (box, point + radius); turquoise sea

- **The drawn box is a lat/long filter, not a municipio picker (user):** selecting by
  municipio over-reaches. A box around Mona returned all of Mayagüez.
  - Records are now kept by their own coordinates.
  - The panel shows the box edges (3 decimals, about 100 m) and its approximate size.
  - It says that records without coordinates are left out.
- **Point + radius search (user), on a new «Coordenadas» tab:**
  - Paste a point, or click the map.
  - The radius can be in miles (the default, for general users) or km (for scientists),
    and the panel shows the other unit too.
  - The parser reads:
    - decimal degrees in either order, with or without N/S/E/W (or Spanish O);
    - degrees-minutes-seconds and degrees-decimal-minutes;
    - Spanish decimal commas;
    - «Lat:/Lon:» labels;
    - Google Maps links.
  - Anything it has to guess (a reversed order, a positive west longitude) is shown to
    the user. Points outside Puerto Rico and its waters (16.5–20.5° N, 64–69° W) are refused.
- **Sea colour (user):** the larimar blue read as a typical encyclopedia atlas. It is now
  a light Caribbean turquoise: #4FCFBF at 22 % opacity, with labels in #2A8F84.
- **Code:** the selection logic was rewritten around a single `mode`
  (all / muni / area / point), replacing three overlapping flags.

## 2026-12-05 14:50 AST — Phase 2 scope (repositories)

- Plan and live API counts are in `logs/2026-12-05_phase2_plan.md`.
- **Geography:** Puerto Rico plus regional datasets that include Puerto Rico, flagged
  «regional». Rejected «Puerto Rico only», because it would drop the Caribbean-wide
  surveys that hold Puerto Rico data.
- **Boundary for extent tests:** NOAA maritime limits (public domain), not Marine
  Regions (CC BY). The coordinate window used for probing wrongly includes the US Virgin
  Islands. The download is pending approval.
- **First pass, the core five:** DataONE (3,214 hits; it federates LTER, EDI, Dryad,
  USGS, NCEI, BCO-DMO and others), Harvard Dataverse (2,404), Zenodo (528), Dryad direct
  (150) and PANGAEA (53). figshare, OSF and Mendeley come later.
- Not usable directly:
  - EDI's anonymous search returns HTTP 403; its records arrive through DataONE instead.
  - ScienceBase answers with a bot check, which we will not get around; USGS records
    arrive through DataONE.
- **Topics:** biodiversity only. Environmental datasets go to a Phase 4 queue; social
  science and similar topics are excluded.
- **Sources going dark:** six options (A–F) are written up for the user's decision.

## 2026-12-05 14:58 AST — Sources going dark: protections A–E adopted; NOAA boundaries downloaded

- **Permanence (user): adopt A–E now; decide F later.** Details are in
  `logs/2026-12-05_phase2_plan.md` §5.
  - A: a preservation tier for every entry.
  - B: fallback `access_routes`, ranked by permanence.
  - C: a link checker recording `last_checked`, HTTP status and `status`.
  - D: never delete a dark entry; list it as a gap.
  - E: Wayback Machine snapshots of landing pages for tier 2 and 3 sources.
  - F (rescue copies in Zenodo) is deferred until Phase 2 shows how many tier 3 sources
    exist. It would change the link-only rule.
- **NOAA maritime limits downloaded (user approved):** stored in
  `D:\basebiobori_data\raw\noaa_maritime_limits\`; SHA-256 is in that folder's README.
- **Finding:** NOAA has no Puerto Rico EEZ of its own.
  - The region is «Puerto Rico and U.S. Virgin Islands», with no line between them.
  - The boundary with the Dominican Republic is a unilateral US claim, not a treaty.
  - A Puerto Rico / USVI split would therefore be a line we draw, not an official one.
    How to handle this is put to the user.

## 2026-12-05 15:03 AST — Puerto Rico vs USVI by distance to land (9 nmi); derived files location

- **Method (user):** a dataset's extent is tested against Puerto Rico land + 9 nmi and
  USVI land + 9 nmi. No line between the two is drawn, because NOAA has none.
  - Reaches the Puerto Rico zone only: include.
  - Reaches both zones: include, flagged «regional».
  - Reaches the USVI zone only: exclude.
  - Reaches neither, but inside the joint EEZ: borderline queue.
  - Rejected: a median line, which would be our own invented boundary.
- **Distance (user): 9 nmi** (3 marine leagues; 48 U.S.C. § 749, citation still to verify),
  not 12 nmi. Result: the Puerto Rico zone is 22,097 km², the USVI zone 5,518 km², and they
  overlap by 423 km² between Culebra and St. Thomas.
- **EEZ outline:** NOAA's 11 EEZ lines merge into one open line. It was closed with a
  straight segment across a 65 km gap east of St. Thomas, which does not affect any
  Puerto Rico test.
- **Derived files location (user):** `D:\basebiobori_data\derived\`, outside the repo,
  with a README.
- Built in `scripts/01_prepare_boundaries.py`, a boundaries step that already existed,
  rather than a new script. All its checks passed.

## 2026-12-05 15:17 AST — Phase 2 harvest method and first snapshot

- **What the harvest keeps:** raw API responses only, byte for byte, as a dated snapshot.
  Nothing is filtered in step 02; all judgement happens in step 03, so the rules can
  change without fetching again.
- **Extent rule** for repositories that index bounding boxes (DataONE, PANGAEA): keep a
  dataset if it mentions "Puerto Rico", **or** if its box intersects the US Caribbean
  window and is no larger than −100 to −40° E, −10 to 40° N.
  - Global and ocean-basin datasets are kept only when they mention Puerto Rico.
  - In DataONE, ≈18,900 datasets intersect the window; ≈12,000 of them are excluded by
    the size limit.
- **API limits found and respected:**
  - Zenodo: at most 25 records per page anonymously, and 30 requests a minute.
  - DataONE's index has no licence field.
  - Dataverse search results carry no extents.
- **Snapshot of 2026-12-05:** 13,105 search hits, all five repositories complete, no
  repeated or missing IDs within any repository, 104 MB.
  - DataONE 8,594, Harvard Dataverse 2,404, PANGAEA 1,429, Zenodo 528, Dryad 150.
  - These are hits, not datasets: they include duplicates across repositories, and
    topics that are not biodiversity.
- **Dependency:** `tzdata` pinned, because Windows has no time-zone database.

## 2026-12-05 15:52 AST — Phase 2 screening rules (phase2-rules-1) and first catalog

- **GBIF and OBIS reference lists (user approved).** Dataset-level metadata only: 1,294
  GBIF datasets with country = PR, and 138 OBIS datasets in area 276. They are used to
  join duplicates, and they start the Phase 1 dataset-level entries.
- **Rules,** in `scripts/03_screen_datasets.py`:
  - **Place.**
    - The 9 nmi zones decide whenever there is a bounding box.
    - A global extent from a repository counts only if Puerto Rico is named in the title
      or keywords.
    - With no extent, Puerto Rico must be named in the title or keywords. If it is named
      only in the abstract, the record goes to borderline.
    - Gazetteer: "Puerto Rico" and related terms, plus unambiguous place names.
      Ambiguous municipio names (Florida, Arroyo, Salinas, Ceiba, Dorado…) are left out
      on purpose.
  - **Topic.**
    - Keyword scores for biology, environment and other topics, with title and keywords
      counting double.
    - Dataverse social-science subjects are excluded.
    - A short list of known ancillary products (PAD-US, HF radar) goes straight to Phase 4.
  - **Combining place and topic.**
    - Environmental with place unsure: Phase 4 queue, flagged `place_unconfirmed`.
    - Abstract-only mention with an unclear topic: excluded.
  - **Duplicates.**
    - Joined on a shared DOI, GBIF↔OBIS `gbif_uuid`, EDI package id (any revision), NEON
      data product code (one entry per product, sites listed), and identifiers listed in
      GBIF registry records.
    - Identical titles are flagged and sent to borderline, never merged automatically.
    - The home copy is the original publisher repository; aggregators come last.
- **Rules tuned from trial runs, on evidence:**
  - "population" removed from the biology terms. It let in the LTER EcoTrends human
    socio-economic series.
  - Cruise and ocean-physics terms added to the environmental list.
  - Census geography terms added to the out-of-scope list.
  - PAD-US (155 copies) and HF radar products sent to Phase 4.
  - Borderline went from 2,425 to 363 datasets.
- **Result:** 14,537 hits → 10,409 distinct datasets → **1,827 catalog entries**.
  - By scope: 1,100 Puerto Rico, 213 regional, 514 global.
  - Phase 4 queue: 3,553. Borderline: 363. Excluded: 4,738.
  - Licence not stated (NA, never guessed): 390. Extent unknown: 813.
- **Finding:** none of the 239 Luquillo LTER and EDI datasets are in GBIF. This catalog
  is the only place they appear alongside GBIF data.
- **Known issue:** iNaturalist's GBIF dataset is scoped «regional», not «global»: its GBIF
  registry record has a small bounding box. To fix with an override or a rule.

## 2026-12-05 16:04 AST — Audit sample reviewed; new scope «unknown» for GBIF datasets with no extent
- **Audit (first pass by Claude, 60 records, seed 20261205):** no include, exclude or
  Phase 4 decision was wrong. 14 of 40 included entries had the wrong scope; 3 need a
  ruling from the project lead; 2 are unsure. Verdicts are in `claude_check` /
  `claude_note` in `logs/phase2/2026-12-05_audit_sample.csv`. The human columns stay empty.
- **Cause:** a GBIF dataset with no extent was labelled `puerto_rico` by default. Most are
  museum and herbarium collections from around the world holding a few Puerto Rico
  specimens (Kew, Tropicos, iBOL, university herbaria).
- **Decision:** GBIF datasets with no extent get scope `unknown`, unless the title or
  keywords name a Puerto Rico place (then `puerto_rico`, or `regional` if the USVI is also
  named). GBIF datasets with an extent now use the USVI zone test, like the other repositories.
  Rejected: inferring scope from the share of records in Puerto Rico. The harvest has
  only the Puerto Rico count, not each dataset's total.
- **Result:** still 1,827 entries. By scope: unknown 688, global 514, puerto_rico 409,
  regional 216. All 14 flagged entries are fixed (13 `unknown`, 1 `regional`).
- **Also:** step 03 no longer overwrites an existing audit sample, because it may hold a
  person's review. The rerun had wiped the check columns; they were restored.
- **Open, for the project lead:** a minimum Puerto Rico record count or a «menor» tier;
  grouping split entries (supplementary files, per-species EcoTrends series); whether fossils
  are in scope; #24 Queensland Museum Corals; #59 Fragmentation layer (Phase 4?).

## 2026-12-05 16:09 AST — «Menor» tier for small datasets; fossils are in scope (rules phase2-rules-2)
- **Decided by the project lead:** datasets with few Puerto Rico records get a «menor» tier
  instead of being dropped. Fossils (paleontology) are in scope for biodiversity.
- **Menor:** new field `menor` = `true` when the dataset has 10 or fewer Puerto Rico records
  in GBIF (`MENOR_MAX_PR_RECORDS = 10`, my choice; the audit's low-value cases had 1–6).
  `null` when the count is unknown (not in GBIF); never assumed small. Result: 657 of 1,827
  entries are «menor».
- **Fossils:** added fossil and paleontology stems (English and Spanish) to the biodiversity
  terms. No decision changed: the 18 fossil datasets that reach Puerto Rico were already
  included; the 2 excluded ones lie outside Puerto Rico. 2 more (nannofossil abundance) are
  borderline on place.
- Rules version bumped to `phase2-rules-2`; it also covers the 16:04 scope change.
- Still open: grouping split entries; #24 Queensland Museum Corals; #59 Fragmentation layer.

## 2026-12-05 16:19 AST — GBIF datasets found by coordinates; split entries grouped as series (rules phase2-rules-3)
- **Asked by the project lead:** make sure every GBIF dataset with coordinates in Puerto Rico
  is included, and group split entries.
- **Coordinates:** the GBIF list was built only from `country = PR`. A second GBIF query now
  asks which datasets have occurrence coordinates inside the Puerto Rico zone (land + 9 nmi),
  whatever their country code. It uses a polygon grown and then simplified by 1 km, so it
  contains the whole zone (`pr_zone_gbif.wkt`, from step 01).
  - Found 754 datasets. 746 were already in the country list; 8 were not, led by USVI-TCRMP
    (14,656 records in the zone, in the PR–USVI overlap) and LACM Echinoderms (75).
  - Result: all 754 are in the catalog. Records in the zone, by country code: PR 3,948,951;
    VI 18,849; others a few hundred.
  - New field `pr_georeferenced_records_in_gbif`. `menor` now uses the larger of the two
    counts.
  - Not done: the 548 datasets in the country list with no coordinates in the zone stay
    included, because country = PR is enough evidence.
- **Series:** pieces of one work share a `series_id` and stay separate entries, because each
  has its own DOI or package and its own content (not duplicates; never merged).
  - Paper parts («Supplementary material N from:», «TABLE N in», «APPENDIX N in»).
  - EcoTrends per-species series, grouped by site + study + units + timescale.
  - Result: 8 series covering 110 entries (all 95 EcoTrends series in 4 groups, plus 15
    paper parts in 4 papers).
  - Rejected: grouping by Zenodo related identifiers; the title patterns cover every case
    the audit found.
- **Totals:** 1,833 entries (was 1,827). By scope: unknown 693, global 515, puerto_rico 409,
  regional 216. 659 «menor».

## 2026-12-05 16:25 AST — Bounding boxes that cross the antimeridian; iNaturalist is «global» (rules phase2-rules-4)
- **Problem:** iNaturalist Research-grade Observations was scoped «regional». Its GBIF
  registry box runs west 0 → east −0.0000002, which is the whole globe going east round the
  antimeridian. The rule took min/max of west and east, so it measured a width of 0°.
- **Scale:** 19 harvested hits have west > east. Two kinds:
  - west ≥ 0 > east: crosses the antimeridian (iNaturalist, US Hydrologic Units from the
    Aleutians to Maine, ocean compilations).
  - both edges on the same side of 0: edges swapped by the publisher (for example two small
    Puerto Rico boxes, −65.2 → −65.6).
- **Decision:** a rule, not an override, because the bug was general. Crossing boxes are read
  as two boxes either side of 180°, with width 360 − (west − east). Swapped boxes are read as
  min/max, as before. The rule lives in one place (`box_of`), used by both the GBIF and the
  general place rules.
- **Result:** iNaturalist «regional» → «global». Two Phase 4 records changed place only, not
  their decision: Mineral Resources Data System (a narrow box at the antimeridian, before
  misread as global) and HF radar surface velocities. Still 1,833 entries; global 516,
  regional 215.

## 2026-12-05 17:08 AST — Licences read from home metadata (new step 04); PANGAEA licence bug fixed
- **Problem:** 390 entries had licence «no indicada». 367 were DataONE or Dataverse, whose
  search results carry no licence; 20 were PANGAEA.
- **Decision:** a new step, `04_fetch_licences.py`, runs after screening. It fetches only the
  home record of each DataONE / Dataverse entry that lacks a licence (367 requests, not the
  ~11,000 harvested hits), saves it byte for byte, and pulls out the licence text.
  - Step 03 reads the resulting table on its next run, so the run order is 01, 02, 03, 04,
    then 03 again.
  - Rejected: fetching every DataONE hit in step 02 (about 3 hours, mostly for datasets that
    are then excluded); writing licences into the catalog from step 04 (the catalog has one
    writer, step 03).
- **What counts as a licence:**
  - EML `licensed` (EML 2.2), then `intellectualRights`.
  - ISO 19139 / FGDC constraints only when they speak of a licence or rights.
  - schema.org `license`; the Dataverse API `license`.
  - Disclaimers, «Cite as», "accessLevel: Public" and a bare «None» are not licences.
  - LTER, EcoTrends and NEON data policies are kept verbatim, not relabelled as an open
    licence.
- **Result:** 335 of 367 home records state a licence; 0 fetch failures. Catalog «no indicada»
  390 → 35.
  - Main labels: CC-BY-4.0 141, EcoTrends policy 95, LTER policies 64, NEON policy 11,
    CC0-1.0 9, CC-BY-3.0 7, CC-BY-NC-4.0 2.
  - The 35 that remain: 27 NCEI (disclaimers only), 2 FGDC «None», 3 EML with no rights
    field, 3 OBIS.
- **PANGAEA bug:** the tag regex in step 03 expected a bare `<md:license>`, but PANGAEA writes
  `<md:license id="…">`, so every PANGAEA licence was missed. Fixed. All 20 PANGAEA entries now
  state a licence (CC-BY-4.0 15, CC-BY-3.0 5).
- No entry id, DOI, title, URL or scope changed.

## 2026-12-05 17:39 AST — Link checker built (permanence protection C, step 05); first check
- **Statuses:** `activo`, `movido`, `sin acceso` and `sin verificar`, plus a new one,
  **`no comprobable`**, for answers that say nothing about the dataset (403, 429, 5xx,
  timeouts, TLS errors, bot-check pages).
  - Without it, a site that blocks robots would be marked dead.
  - DOIs redirect by design, so a DOI link is never «movido». Only a plain URL with a
    permanent redirect (301/308) is.
- **GBIF:** www.gbif.org answers 403 to automated requests. Rejected: sending a browser
  User-Agent, which would be posing as a person. Instead, entries whose link lands on gbif.org
  (GBIF DOIs, prefix 10.15468: 1,139 entries) are checked through the GBIF API (registered,
  deleted, or unknown key). GBIF entries with another publisher's DOI (153) are checked at
  that DOI.
- **Certificates:** Python's bundled store rejected BCO-DMO's valid chain. The checker uses the
  operating system's store (`truststore`), the same one a browser trusts.
- **Where results live:** `D:\basebiobori_data\link_checks\checks_<date>.csv`, as history
  (not in the rebuildable `derived\`). Step 03 copies the newest status into the catalog
  (new field `link_detail`). A dead link never removes an entry (protection D).
- **First check (1,833 links):** activo 1,779; no comprobable 33 (24 bot-check pages, 5 HTTP
  403, 4 connection refused); sin acceso 21.
  - All 21 dead links are OBIS-SEAMAP DOIs (prefix 10.82144). The site is up, but its
    `/dataset/<n>` pages return 404: the publisher appears to have moved its pages without
    updating the DOIs.
  - 20 of the 21 have another route through GBIF or OBIS, so protection B covers them; 1 has
    only its DataONE copy.
- **Open:** tell OBIS-SEAMAP about its broken DOIs (the user's call); rerun the check from time
  to time; Wayback snapshots (protection E) are still to build.

## 2026-12-05 17:51 AST — Wayback snapshots (protection E) shelved as a "nice to have"
- **Decided by the project lead:** don't build Wayback snapshots now. Keep them for a later
  version of the site; site functionality comes first (the map on the homepage, searching the
  map by other attributes).
- **Why:** saving every landing page through anonymous Save Page Now would take about 10
  hours (about 35 s per capture, roughly half the working pages needing one).
- **What was tried:** a lookup-then-save script, stopped after 7 entries (1 page captured, 1
  existing snapshot found). The script is kept in `archive/2026-12-05/06_wayback_snapshots.py`
  for when this comes back. Its design: look up first, save only pages that work today, and
  never save dead or blocked pages.
- **Status of the other protections:** A, B, C and D are in place; E is now deferred along
  with F. The catalog field `wayback_url` stays, empty.

## 2026-12-05 18:07 AST — The website's Explorar page: map, search, filters and download
- **Asked by the project lead:** the map didn't load on the homepage and the map couldn't be
  searched by other attributes. Built it as a real site in `site/` (static, no build step),
  from the «Índice» homepage and «Carta» map mock-ups in `logs/design/`.
- **Filters chosen by the project lead:** text search, taxon groups and data type. Themes
  (invasive, threatened, endemic) are shown too, because the homepage already promised
  «especies invasoras».
- **Tags (new step 03 stage 5c):** `taxon_groups`, `data_types` and `flags` come from
  word-start stems in the title, keywords and, for GBIF, the taxonomic coverage, plus the GBIF
  dataset type. Keyword rules, like the screening rules: about 80% of included entries get a
  group and a data type; 2% a theme. Untagged entries drop out when a group is chosen; the page
  says so. Rejected for now: tagging from GBIF species lists (thousands of API calls).
- **Place test:** catalog extents are boxes, so the test is box against box (municipio bbox,
  drawn box) or box against circle (point and radius). A box for the whole island touches
  every municipio, so island-wide datasets show up in each one: honest, since they cover it.
- **Entries whose place can't be told** (no extent, wider than 60° of longitude, or crossing
  the antimeridian: 1,333 of 1,833): decided by the project lead to hide them from the list
  when a place is picked, but **include them in the download** when they match the other
  filters. The page counts them under the result total. How to show them better is in
  `logs/revisit.md`.
- **Order:** most Puerto Rico records in GBIF first; entries not in GBIF after, by title.
  A missing count shows as «—, no está en GBIF», never 0.
- **Download:** a CSV made in the browser (nothing is sent anywhere): link, repository,
  licence, link status, authors, years, record count, tags, series, why it is included (in the
  place / place unknown) and a suggested citation, plus the catalog version to cite.
- **Kept out for now:** a drawn area or point in the shareable address (only text and chips
  are kept in `#…`); the other menu pages (Especies, Lugares, …) are not built.

## 2026-12-05 18:33 AST — Homepage and Explorar split; the map shows a GBIF record grid; datasets grouped by coverage
- **Asked by the project lead:** the first Explorar page put everything on the homepage. Keep the
  homepage for impact (a map preview that opens a separate Explorar page); make the list exportable
  as CSV; think about how remote sensing and island-wide data fit, since they have no single point.
- **Pitch agreed:** not a GBIF viewer. The map does two jobs: where the records are (GBIF only,
  said on the map) and what data exist for a place (every source in the catalog).
- **Record grid (new step 06):** counts of GBIF records with coordinates per 0.02° cell (≈ 2 km),
  by taxon group and by dataset, from GBIF's occurrence search facets, one request per cell
  (4,965 cells touching the Puerto Rico zone).
  - **Changed from what was proposed:** a GBIF download with the project lead's account was
    proposed for this. The facet counts give the same counts per cell without an account, without
    downloading any record, and with nothing to host but counts; so the download is not needed.
  - **Cell size ≈ 2 km:** finer than 5 km (too coarse for an island 35 km across), 4× fewer requests
    than 1 km, and only broad groups are counted, so no species location is shown. Revisit when the
    sensitive-species list exists.
  - **Degrees, not a projected grid:** GBIF asks for latitude/longitude ranges; at 18° N the cell
    area varies by < 0.5% across the archipelago, so cells stay comparable. Nothing is measured on them.
  - **Peces** is approximated as Chordata minus its non-fish classes (bony fish have no class in the
    GBIF backbone). **Corales** = Anthozoa (includes sea anemones).
  - Rejected: plotting every record (about 4 million points: too heavy for a browser, false
    precision since most records state no coordinate uncertainty, and a risk for sensitive species);
    GBIF's live map tiles (cannot use our groups or link cells to catalog entries).
- **Four groups instead of hiding entries:** once a place is picked, each dataset goes to
  - «Registros en este lugar»: in GBIF with records in the selected cells (with that count);
  - «Estudios en este lugar»: not in GBIF, extent < 1° wide touching the place;
  - «Cubren toda la isla»: not in GBIF, extent 1–5° wide touching the place (island-wide surveys now,
    environmental layers in Phase 4);
  - «Sin ubicación precisa»: not in GBIF with a wider or unknown extent, or in GBIF with no records
    with coordinates. Collapsed, but in the CSV.
  A GBIF dataset whose grid records are all elsewhere is left out: we know it has none there.
  This replaces `place_ok` (decision 18:07) and shrinks the «unknown place» set, since most of the
  818 entries with no extent are GBIF datasets that the grid now places.
- **Remote sensing:** almost none is in the catalog yet. About 198 of the 3,553 datasets in the
  Phase 4 queue have remote-sensing words in their titles (land cover, Landsat, lidar). They belong
  with the island-wide layers, not on the record grid; the homepage says «Próximamente».
- **CSV:** the existing download was renamed «Descargar lista (CSV)», moved next to the result count,
  and now has the group and the records in the place.

## 2026-12-05 19:07 AST — Explorar map shows what was searched for, not record counts
- **Asked by the project lead:** no orange counts on Explorar; show the municipios as in the
  original map, and the searched-for data. The count grid stays on the homepage only.
- **Now:** with no filter, the plain municipio map. With a text or chip filter, the map marks
  the ≈ 2 km cells where the matching GBIF datasets have records (presence, one colour) and a
  dot for each matching site study. A hint under the map says how to pick several municipios
  (hold Mayús / Shift).
- **Known limit:** a dataset's cells show all its records, not only the group searched for (a
  museum collection tagged «anfibios» also marks where its birds were collected). Searching by
  species fixes this; see the proposal that follows this entry.

## 2026-12-05 19:20 AST — Search: bilingual words, place names, and species through GBIF (short term)
- **Asked by the project lead:** «pájaro» found nothing while «bird» did; «coquí» found 2 datasets
  though GBIF holds 4,823 *Eleutherodactylus coqui* records in Puerto Rico in 32 datasets; «isabela»
  found nothing. Spanish matters; common names must link to scientific names, in Spanish and English.
- **Bilingual words:** new hand-written `site/data/sinonimos.json`, 63 term groups (Spanish, English,
  scientific). Each word typed is expanded through its group and matched at the start of a word (so
  «ave» no longer hits «wave»). Filler words are ignored. Tested: pájaro / bird 100, rana / frog 133,
  hongos / fungi 158, arrecife / reef 112, manglar / mangrove 4, tortuga / turtle 12.
- **Place names:** a municipio name in the box selects it on the map (Mona, Desecheo and Caja de
  Muertos select a box around the island). A name that is also a species is offered as both
  («manatí»: the municipio is selected and the manatee is suggested).
- **Species, live from GBIF:** the words typed are matched against GBIF's backbone, by scientific
  name and by common name; only taxa with GBIF records in Puerto Rico are offered, with Spanish and
  English common names. Choosing one filters the list to the catalog entries GBIF says hold it in
  Puerto Rico (plus entries whose own text names it), with its record count per dataset.
  - **Why live:** nothing to build or host; one to a dozen small requests, about a second.
  - **Costs:** depends on GBIF being up (the page says so when it isn't, and the text search keeps
    working); the words typed go to `api.gbif.org` (stated in the README; the Privacidad page must say
    it too). Common-name coverage is GBIF's: «pájaro carpintero» returns nothing, and Puerto Rican
    names can be missing or attached to other taxa. The species index (long term) fixes both.
  - **Known limits:** with a place picked, the species count is still for all of Puerto Rico (the grid
    is per dataset, not per species); the map marks the matching datasets' cells, not the species'.
- **Rejected for now:** a hand-made list of Puerto Rican common names. It must come from a real
  source (DRNA lists, field guides) and belongs in the species index.

## 2026-12-05 19:21 AST — Correction to 19:20
- `sinonimos.json` has 59 term groups, not 63.

## 2026-12-06 09:57 AST — Our own species index; dataset groups from records; threatened species as 0.1° blocks
- **Asked by the project lead:** build the species index (long-term task 1), and find why «corales» listed
  plant herbaria (UNAM and others).
- **Cause of the corales error:** step 03 tags groups from keywords and GBIF taxonomic coverage. The stem
  «coral» matched plant names such as the orchid *Corallorhiza*, so herbaria became «corales».
  **Fix:** GBIF entries now take their groups from their own Puerto Rico records (new step 07). A group
  counts when it has at least 10 of the dataset's species-level records, or at least 1% of them. Non-GBIF
  entries keep keyword groups. `catalog.json` gains `taxa_from` (`registros` / `palabras`).
  - **Rejected:** also patching the step-03 keyword rule. It would be a second, competing way of tagging
    the same GBIF datasets. Keyword tags still apply to the 533 non-GBIF entries (67 of them «corales»).
  - **Checked:** no herbarium is left in «corales» (98 entries: 31 from records, 67 from keywords). The
    UNAM collections are now «invertebrados», the herbaria «plantas».
- **Species index (step 07):** GBIF facets and names for every species with records in Puerto Rico in a
  catalog GBIF dataset, or with coordinates in a grid cell. 23,239 species. 5,000 have a Spanish GBIF
  name and 9,618 an English one. 17,570 have cells. No facet list was truncated.
- **Threatened species:** IUCN CR, EN and VU (392 species) appear on the site as 0.1° blocks (≈ 10 km)
  only, never as ≈ 2 km cells (AGENTS.md rule 3). With a place picked, the page doesn't say whether a
  threatened species is in it. ESA and DRNA Regulation 6766 lists are still to add (revisit).
- **Site files (step 08):** name slices keyed by the first **3** letters of each name word, with filler
  words skipped.
  - **Rejected:** 2 letters gave slices up to 410 KB («de», «co»). With 3 letters the median slice is 1 KB
    («coquí» loads 6 KB) and the largest is 113 KB («black», «gray»), before compression.
  - Total 15.4 MB in 3,012 files, committed with the site like `catalog.json`. **Cost:** every rebuild adds
    up to that much to the git history. If that grows, move `site/data/species/` out of git and publish it
    with the deploy (revisit).
- **Search order on Explorar:** the index first (nothing leaves the browser), then live GBIF only when the
  index has no match (genera, families, names it lacks). Shared links carry the GBIF key and the name.
- **Run notes:**
  - GBIF answered HTTP 429 late in stage B at about 12 requests a second, so the pace was eased to about
    10 a second, with 5 retries.
  - `iucnRedListCategory` answers HTTP 204 (empty) when it has no category. That is now read as `null` (not
    assessed or unknown, never "least concern").
  - The run crossed midnight, so the run label can now be given on the command line to resume.
  - A restart without it began a partial `D:\basebiobori_data\raw\gbif_species\2026-12-06\` (833 datasets),
    which is unused. Left in place.

## 2026-12-06 10:11 AST — Homepage heat map; Explorar filters decluttered
- **Asked by the project lead:** a smoothed heat map on the homepage instead of the pixelated grid (same
  colours, a little see-through, so the outline shows). Explorar felt cluttered.
- **Heat map** (`site/js/map.js` drawHeat, homepage only):
  - log10 of records per ≈ 2 km cell, smoothed with a Gaussian (σ 0.7 cells) as a normalized convolution.
  - A cell with records keeps 60% of its own value. Pure averaging (σ 0.9) erased the hot spots: no pixel
    was darker than the middle orange, though 540 cells hold more than 1,000 records.
  - Opacity fades only at the edges and peaks at 0.85. Continuous legend.
  - **Cost, stated on the page:** colour spreads about one cell past where records are. Explorar keeps the
    exact cells.
- **Explorar filters:** chosen by the project lead from three options. Organism groups stay visible as soft
  pills (no outlines, pale fill, black when chosen); theme and data type go under «Más filtros», which
  shows how many of its filters are on and opens itself when one is. Counts are smaller and lighter.
  - **Rejected:** three dropdowns (cleanest, but hides every option until clicked); keeping all three rows
    with lighter pills (smallest change, but still three rows of options).

## 2026-12-06 10:12 AST — Explorar filters all visible again, in three columns; sharper heat map
- **Reverses part of the previous entry.** The project lead wants theme and data type visible, not under
  «Más filtros», with the pills better organized.
- **Layout:** three labelled columns separated by thin rules: «Grupo de organismos», «Especies»
  (Invasoras / Amenazadas / Endémicas, shortened because the heading says «Especies») and «Tipo de
  datos». They stack under 900 px. «Más filtros» is removed.
- **Heat map:** the project lead found it too fuzzy. Smoothing σ 0.7 → 0.45 cells, upscale 8× → 16×,
  final blur 0.35 → 0.15 cell.

## 2026-12-06 10:17 AST — Homepage heat map rebuilt for sharpness and contrast
- **Asked by the project lead:** sharper still; the homepage map is the first impression.
- **Cause of the fuzz:** stretching a small image with bilinear smoothing, then blurring it. More pixels
  alone would not have helped.
- **Now:**
  - Opacity and value (premultiplied) are interpolated between cell centres with Catmull-Rom, then each
    pixel is coloured from the ramp. No blur.
  - Drawn at the screen's own resolution (image width on screen × pixel density, 8–32 px per cell).
  - Smoothing σ 0.55 cells; a cell keeps 55% of its own value. At σ 0.4 and 70% it looked speckled.
- **Contrast:** opacity also follows the count. 1–10 records get 30% of the maximum and 10,000+ get the
  full 0.85, so sparse areas show the map and municipio lines and hot spots stand out. A flat opacity laid
  a peach haze over the whole island. The legend bar fades the same way.
- **Checked:** at about 4.5× size (no pixels, no blur) and at a normal laptop width.

## 2026-12-06 14:57 AST — Especies and Lugares tabs dropped; Vacíos y metas and Acerca de built
- **Tabs:** «Especies» and «Lugares» are gone from the navigation on every page. Asked by the project lead:
  the search bar in Explorar already finds species and places, so separate pages would duplicate it.
  Navigation is now Explorar · Vacíos y metas · Acerca de.
- **Vacíos y metas, chosen by the project lead:** gaps as where, what and when; metas as both the project
  roadmap and the Kunming-Montreal Global Biodiversity Framework targets.
  - **Where:** a cell of the zone that GBIF has no record with coordinates for. "No record in GBIF", never
    "nothing lives there". With real data, 987 of 4,965 cells are empty but only 2 of them are on land, so a
    table of municipios by empty cells said nothing. It ranks municipios by the **median** records per cell
    instead (a typical cell, not pulled up by a few heavily visited places). A cell counts for the municipio
    holding its centre.
  - **What:** per group, share of records against share of species, plus Spanish names, IUCN assessments and
    threatened species. Shows the imbalance (birds 48% of records, 2% of species) without ranking groups.
  - **When:** year of the last record per cell. Cutoff 2018, the first full year after Hurricane María
    (20 Sept 2017), because the storm changed habitats island-wide and older records may not describe
    today. Cells with records but no dated one are their own class, never given a year. A recent record
    can be one common species, and the page says so.
  - **New pipeline step** `08_build_record_years.py`: one GBIF facet query (year) per cell with records,
    counts only. Rejected: downloading occurrences to get years (far bigger, and the site only needs
    counts).
  - **GBF targets mapped:** 1 and 3 (spatial planning, 30 × 30) → Dónde; 4 (threatened species) → Qué;
    6 (invasive species) → the Invasoras filter; 21 (data for decision-making) → the catalog itself and
    Cuándo. Only targets the page actually informs; no claim about measuring progress.
- **Acerca de:** one page with anchors (qué es, cómo funciona, citar, sensibles, licencias, privacidad, IA,
  equipo). Footer links on every page point to its anchors.
  - **Licence of the site's own text:** CC BY 4.0, chosen by the project lead. Catalog metadata stays CC0,
    code MIT, each dataset its own.
  - **Team:** Catherine Hulshof as lead, linking biodiversityresearchlab.com, as asked.
  - **Email:** asked for, but safe from harvesters. It is not in the HTML at all: the script builds it from
    reversed, XOR-ed character codes only when someone clicks «Mostrar correo». Rejected: plain mailto
    (harvested), an image (not accessible), a contact form (needs a server).

## 2026-12-06 15:05 AST — Vacíos y metas: land only, records per year as the «Cuándo» figure
Asked by the project lead after a first look. This changes the «where» and «when» parts of the previous
entry.
- **Dónde, land only:** the empty cells were almost all at sea, on the edge of the marine search
  rectangle: an artefact of where the search zone ends, not a biological gap. The map now shows land
  cells (centre inside a municipio) with fewer than 100 GBIF records, in three classes (< 25, 25–49,
  50–99; darker = fewer). With real data: 597 of 1,899 land cells (31 %); median 188 records per cell.
  The thresholds are round numbers near the land quartiles (10 % = 35, 25 % = 76, 50 % = 188), set in
  the page's `FEW` setting. Rejected: keeping the sea with a coastal buffer (still an arbitrary edge).
  Coastal cells whose centre falls in the sea are left out, and the page says so.
- **Municipio table:** the column it is sorted by (median records per cell) comes first.
- **Qué table:** sorted by number of species, largest first. Headers say «% de todos los registros» and
  «% de todas las especies», with a one-line key above the table explaining how to read the two bars.
- **Cuándo:** the map of last year per cell was dropped; it was not informative. The records-per-year
  chart is now the figure (taller), with the headline from it: 58 % of dated records are from 2018 on,
  more than all earlier years combined (that sentence is only shown when the data say it). The share of
  cells last recorded before 2018 stays in the note. The note also says the latest year is incomplete,
  since records reach GBIF months or years later.

## 2026-12-06 11:37 AST — Logo: Puerto Rico's coastline filled with record-count cells
- **Correction to two earlier entries today:** the entries headed «2026-12-06 14:57 AST» and «2026-12-06 15:05 AST»
  were really written at 10:57 and 11:05 AST. The `date` command in Git Bash ignored the time zone and printed
  UTC. Times now come from Python with America/Puerto_Rico.
- **Chosen by the project lead** from four directions (`logs/design/2026-12-06_logo_concepts.html`): A) the site's
  orange swash under «bori», B) the island as cells coloured by records, C) the island's outline as the underline,
  D) «bbb». B won, then was refined on `logs/design/2026-12-06_logo_B.html`.
- **What it is:** the true coastline of the main island (Census 2024, simplified to ≈ 200 m), filled with ≈ 4 km
  cells coloured by real GBIF record counts in quintiles (darker = more), cut at the coast; the coastline in the
  ramp's darkest orange (#B84300, softer than black). Name: «base bio» bold, «bori» light, as in the site header.
- **Tried and dropped:** the whole archipelago (Mona, Desecheo, Vieques, Culebra, cays): the small islands read as
  noise at logo sizes, so main island only. Cells without an outline: at header and icon sizes the island was hard
  to recognise; the outline fixes that. A black coastline: too heavy. A 3 × 3 block of cells as the icon: readable
  but not recognisably Puerto Rico; the outlined island holds its shape down to 16 px.
- **Layout rules** (computed from the font, not by eye): stacked, the name is exactly as wide as the island and
  sits 0.8 x-height below it; horizontal, ascenders at 55 % of the island's height, centred, 0.8 x-height away;
  clear space one x-height. Cells get gaps only where they are ≥ 4 px on screen; smaller gaps read as grey haze.
- **Files:** text turned into outlines (fontTools + harfbuzz shaping), so the logo renders the same without the
  font. New step `scripts/10_build_logo.py`; it is not rerun routinely, because a logo should not drift with
  every data update. Rerunning after a new grid changes the colours slightly; do it on purpose.

## 2026-12-06 12:35 AST — English pages: a mirror under /en/
- **Decided by the project lead:** English pages as hand-written mirrors under `site/en/`, the English text translated
  closely from the Spanish and published without a separate wording review. Spanish stays the default (decision of
  2026-12-05: «Spanish is the default site language; English is the mirror»).
- **URLs:** English names under `/en/`: `/en/`, `/en/explore/`, `/en/gaps/`, `/en/about/`, as ACG Atlas does
  (English home at `/en/`, English page names). Each page links to its counterpart and declares both with `hreflang`
  (absolute `https://basebiobori.org/` URLs; update them if the site moves to bori.basebio.org).
- **One script per page for both languages:** the Vacíos, homepage and Acerca scripts moved out of the HTML into
  `site/js/` so the English pages run the same code; text is chosen by `<html lang>`. Data values stay in Spanish
  (the catalog tags are the keys), with English labels in `map.js`; URL filters keep the Spanish values.
- **Rejected:** a build step that generates both languages from one source (how ACG Atlas does it with Quarto). It keeps
  the prose in step, but the site has no build step and only four pages; all numbers and interface text already come
  from the shared scripts. Revisit if keeping the two copies of the prose in step becomes a chore. Also rejected: a
  language toggle on one page (no English URLs to share or index).

## 2026-12-06 13:01 AST — Privacy section rewritten to describe what really happens; italic fonts
- **Asked by the project lead:** check that the privacy policy meets industry standards. The old three bullets were
  true but incomplete: they did not name who is responsible or how to reach them, the host, the security cookies,
  log retention, the IP address sent to GBIF, links to other sites, people's rights, children, or a date.
- **Checked against the live setup, not assumed:**
  - Cloudflare Web Analytics: not on basebiobori.org.
  - Worker logs (Workers Logs): on, every request, with query strings kept; at most 7 days.
  - Bot Fight Mode with JavaScript detections: on. The injected script and cookies are `__cf_bm` (30 minutes of
    inactivity) and `cf_clearance`, which Cloudflare's documentation calls strictly necessary.
  - Network Error Logging: Cloudflare says reports keep no client IP.
  - Outside requests: only the GBIF live fallback.
- **New section** (Acerca de and About), with the same content in both languages: summary, who is responsible, what is
  processed and why (hosting, security cookies, searches, GBIF lookups, downloads, email), links to other sites,
  rights (GDPR and U.S. state laws; reply within 30 days), children, last updated date with the GitHub history.
  No consent banner, because the only cookies are strictly necessary security cookies.
- **Homepage search moved after «#»:** with JavaScript on, homepage searches open `explorar/#q=…`, so the words are
  never sent to the server and cannot reach the logs. Without JavaScript, the form still works with `?q=`, and the
  policy says so.
- **Not changed (account settings, the project lead's call):** Worker logs keep query strings
  (`redact_query_string: false`), and Bot Fight Mode is on. Turning on redaction would add protection for
  people without JavaScript; turning off persisted logs would remove the 7-day log line from the policy.
- **Unverified link:** `https://www.gbif.org/privacy` sits behind a Cloudflare bot check that scripts can't pass. Check
  it by hand.
- **Italic fonts:** IBM Plex Sans italic 300, 400 and 500, the weights set in italic (lede and map labels, citation
  titles, scientific names). Before this, browsers slanted the upright letters. Source: Fontsource
  `@fontsource/ibm-plex-sans` 5.3.1 (OFL-1.1), the same package as the four upright files.

## 2026-12-06 13:17 AST — Accessibility: WCAG 2.2 AA as the target, audit, fixes and a statement
- **Target:** WCAG 2.2 level AA, the standard most accessibility laws and funders point to. The statement says the
  site **partially meets** it, because known limitations remain; claiming full conformance would be untrue.
- **How it was checked:** a scripted check in the browser on all eight pages, Spanish and English (text contrast,
  links in running text, accessible names, visible focus, target size, headings, landmarks, focusable elements
  inside `role="img"`, ARIA tab misuse), plus keyboard runs and the 1280/375/320 px layout check. Not done: testing
  with screen readers or with users with disabilities; the statement says so.
- **Found and fixed:**
  - Links in the text of Acerca de and Vacíos y metas had no underline and the text colour: invisible as links (1.4.1).
    Now underlined.
  - Text below 4.5:1: sea labels (`--sea-ink` #2A8F84, 3.9:1 → #1F7168, 5.8:1); greys #8A8A8A and #8C8C8C (placeholder,
    format hints, chip counts; 3.0–3.4:1 → #6B6B6B); hover colour `--mark-ink` #D24E00 (4.35:1 → #C04800, 5.0:1) (1.4.3).
  - No focus outline on Explorar's place buttons, radius units, «Todo el archipiélago / Borrar selección» and the
    remove-filter buttons: their `all: unset` beat the global `button:focus-visible` rule. The global rule now uses
    `:is(...)`, which outranks them; focused municipios also change fill (2.4.7).
  - Explorar's map was `role="img"` with focusable municipios inside, which screen readers hide. In Explorar it is now
    a `role="group"` of municipio buttons with `aria-pressed` (4.1.2).
  - The place selector used `role="tab"` without tab panels or arrow keys; now toggle buttons with `aria-pressed`, as
    are the radius units (4.1.2).
  - Drawing an area needed a drag; two clicks on opposite corners now do the same (2.5.7).
  - The result count changed silently; it is now announced (`aria-live="polite"`) (4.1.3).
  - The records-per-year chart had no text alternative; its numbers are now in a folded table under it (1.1.1).
  - No `<main>` landmark and no skip link on any page; both added (2.4.1, 1.3.1).
- **Left as known limitations (in the statement, each with an alternative):** colour-only record maps; small municipio
  targets; drawing an area needs a pointer; hover boxes can't be reached by keyboard; dataset titles (mostly English)
  have no `lang` marked, since their language isn't recorded in the catalog; no screen-reader testing yet.
- **Rejected:** removing the footer link until a statement existed. A short honest statement is more useful than
  none, and it gives people a way to report problems.
- **Needs the project lead's confirmation:** the reply time in the statement (10 working days).

## 2026-12-17 18:47 AST — Quick decisions: reply time, log redaction, OBIS-SEAMAP, account security
- **Accessibility reply time confirmed** by the project lead: 10 working days, as published on both statement pages
  (open since 2026-12-06 13:17). No page changes.
- **Worker log redaction: left off**, the project lead's call. Logs keep query strings for at most 7 days; only
  searches made without JavaScript put words there. The privacy section already says so, so it stays as it is.
- **OBIS-SEAMAP broken DOIs: tell them.** Rechecked 2026-12-17: all 21 DOIs (prefix 10.82144) still resolve to
  `seamap.env.duke.edu/dataset/<n>` pages answering 404, while the homepage is up and now links only to models, the
  IPT and the OBIS mapper. The dataset pages look retired rather than moved. Claude drafted a note
  (`logs/2026-12-17_obis-seamap_note.md`) for the project lead to send from their own email to the contact address on
  the OBIS-SEAMAP homepage. 20 of the 21 entries have another route through GBIF or OBIS; one (SEATAG - Guadeloupe &
  Saint-Martin) has only its DataONE copy.
- **Account security:** two-factor login is on for the project lead's GitHub and Cloudflare accounts. The GitHub
  organisation has one owner; a second owner is recommended so the project doesn't depend on one account. Open.
- **Still to do by hand:** check `https://www.gbif.org/privacy` (linked from the privacy section) in a browser; it
  sits behind a bot check that scripts can't pass.

## 2026-12-17 18:49 AST — GBIF privacy link corrected
- Checked by hand by the project lead: `https://www.gbif.org/privacy` doesn't work; GBIF's privacy policy is at
  `https://www.gbif.org/terms/privacy-policy`. Both privacy sections (Acerca de and About) now link there. This
  closes the "check by hand" items of 2026-12-06 13:01 and 2026-12-17 18:47.

## 2026-12-17 19:27 AST — Sensitive species: every list, every category (step 08)
- **Rule, set by the project lead:** protect biodiversity first and speak for non-human species. A species is
  sensitive (its map shown only as 0.1° ≈ 10 km blocks) if ANY of these lists names it, in ANY category, official
  or not: IUCN CR/EN/VU (as before); the U.S. Endangered Species Act (Endangered, Threatened, Proposed); FWS Species
  of Concern; DRNA Regulation 6766 (all categories, including DD and LR); and the Species of Greatest Conservation
  Need in DRNA's draft 2025 Puerto Rico State Wildlife Action Plan (all categories, including DD and LR).
  Narrower options (ESA E/T only; leaving out Species of Concern) were offered and declined.
- **Is Regulation 6766 current?** Checked 2026-12-17 at the project lead's request: no amendment or successor
  found; a December 2022 federal rule (Eugenia woodburyana) still cites it as current law, and 2026 planning
  documents still refer to it. Its Article 3.06 requires a review of the list every 5 years; none is published.
  The draft Wildlife Action Plan (posted 18 Feb 2026, comments closed 20 Mar 2026) is DRNA's newest assessment, so
  it is used too, as a draft. When DRNA publishes the final plan or a revised regulation, swap the source.
- **Sources:**
  - ESA: FWS ECOS species export filtered by current range state PR (74 E/T/proposed, 66 Species of Concern), plus
    NOAA Fisheries' Puerto Rico list (17 marine species: sea turtles, corals, Nassau grouper, queen conch, giant
    manta, two sharks, sperm whale). ECOS's range data leave out most NOAA species (e.g. elkhorn coral), hence both.
  - Regulation 6766: the State Department registry copy (app.estado.gobierno.pr, 3.8 MB, scanned 2004). Its text
    layer is too garbled to parse, so Appendix 1 was transcribed by hand from the page images (a subagent, then
    checked here): 132 entries, the same total as the draft plan's Table 10; every plant also appears in DRNA's own
    plant list (drna.pr.gov). Printed spellings kept; the clean name fixes only OCR spacing.
  - Draft plan: drna.pr.gov PDF (14.5 MB, 345 pp.); the SGCN table (pp. 49–63) parsed in the script: 351 species,
    category totals equal to its Table 11.
- **Matching:** GBIF backbone species/match. Subspecies, varieties and populations (DPS) mark the whole species
  (the map can't tell them apart). «Hippocampus spp.» marks every seahorse in the index. Three names fixed by hand
  in the script (two plovers listed under the new genus Anarhynchus; «Aurodendron», misspelt in the regulation).
  Left unmatched: PRSWAP «Bispirina brunnea» («Magnificent Feather Duster»): the common name points to
  Sabellastarte magnifica and the scientific name to Bispira brunnea, so it is not guessed.
- **Result (build 2026-12-17):** 423 species on a list, 402 with Puerto Rico records. Sensitive species on the site:
  392 → 665 (273 added). The Vacíos «Amenazadas» column stays IUCN CR/EN/VU, as its note says.
- **Pipeline renumbered** so the new step runs after the species index: see CHANGELOG.
- **OBIS-SEAMAP:** the project lead sent the note (`logs/2026-12-17_obis-seamap_note.md`) on 2026-12-17. Awaiting
  reply; if they send new DOIs, update the 21 entries.

## 2026-12-17 19:58 AST — Wrangler config in the repo; previews for pull requests
- **Problem:** the «Workers Builds» check failed on every pull request (#12, #13, #15, #17). Cloudflare builds
  non-main branches with `npx wrangler preview`, which needs a Wrangler config with a `previews` block; the repo
  had no config. Production was never affected: `npx wrangler deploy` generated a config on each run.
- **Chosen (project lead):** commit `wrangler.jsonc` with the settings the deploy generated (worker `basebio-bori`,
  assets `site/`, observability on), a fixed `compatibility_date` (2026-12-16; the generated one moved with each
  deploy's date) and an empty `previews` block. Each pull request now gets a preview copy to check before merging;
  preview URLs are reachable by anyone with the link, acceptable for a public catalog.
- **Rejected:** turning off non-production branch builds in the Cloudflare dashboard (no previews, and a settings
  change outside the repo).
- Checked with `npx wrangler@4.176.0 deploy --dry-run`: reads the same 3,069 files as production. The preview step
  itself is tested by this pull request's own build.

## 2026-12-17 20:29 AST — Record grid: sensitive species taken out of the 2 km cells
- **Question (revisit «Grid cell size and sensitive species»):** each species' own map was already generalised to
  0.1°, but the general grid still counted records per ≈ 2 km cell by broad group and by dataset. Could those
  counts point at one of the 665 sensitive species?
- **Measured (2026-12-05 grid and species index, 2026-12-17 sensitive list):**
  - cell × group pairs where sensitive species made up ≥ 50 % of the group's records in the cell: aves 491,
    anfibios y reptiles 666, corales 404, mamíferos 359, peces 259, plantas 131, invertebrados 65. In 1,517 pairs
    *every* species of the group recorded in the cell was sensitive;
  - 89 of 595 sensitive species with cells had ≥ 50 % of their cells «exposed» that way (all the bats, e.g.
    *Stenoderma rufum* 27 of 28 cells; *Eleutherodactylus juanariveroi* 4 of 4);
  - by dataset: 122 GBIF datasets have ≥ 50 % of their Puerto Rico records from sensitive species (e.g. a seabird
    tracking dataset, 100 %), so their cells on the Explorar map showed where those species were.
  So yes: coarser cells per group would not have been enough, because the dataset layer leaks on its own.
- **Decision (step 10):** sensitive species' records are taken out of each cell's `total` and `groups`; cells left
  empty are dropped (90); GBIF datasets with ≥ 25 % sensitive records (`SENSITIVE_DATASET_SHARE`, 190 datasets)
  leave the cells for 0.1° blocks (176 blocks), the same size as the species maps. Island-wide totals per group
  (homepage tiles) keep sensitive records (`group_records`), since a total says nothing about where.
- **Why 25 %:** it takes in the reef monitoring compilations (24–35 % sensitive, mostly listed corals) and every
  small specialised dataset, and leaves eBird (21 %; 1.9 million records of many bird species), whose cell
  counts don't single out any species. Highest share left in the cells after the change: 23.9 %.
- **Accepted residual risk:** a small dataset under 25 % with a sensitive record still shows its cells, and a cell's
  count for it includes that record. Exact protection would need per-dataset-per-species counts per cell, which the
  grid doesn't have (GBIF facets by dataset, not by dataset and species).
- **Rejected:** coarser cells for some groups only (the dataset layer would still leak); dropping all datasets with
  any sensitive record (eBird and the big reef programmes would vanish from the place filter).
- Vacíos y metas: cell counts now exclude sensitive species (the page says so); totals by year still include them.
- Checked locally: Explorar with «corales» and a place, homepage tiles, Vacíos; no console errors.

## 2026-12-17 20:29 AST — Catalog check on pull requests; security headers; SECURITY.md
- **Catalog check:** `.github/scripts/check_catalog.py` (standard library only) checks every line of
  `catalog/datasets.jsonl` against `catalog/README.md`: all 40 fields present and no others, types, allowed values,
  null only where the dictionary allows it, unique `entry_id`, DOI and URL shape, licence null ⇔ «no indicada»,
  series fields together. Run by `.github/workflows/check-catalog.yml` on pull requests and pushes to main that touch
  `catalog/`, with read-only permissions. Tested on a broken copy (6 kinds of error, all caught).
  - It found 3 entries whose extent has south above north, as their home repositories published it
    (bbb-29b2357f97, a Puerto Rico box with the latitudes swapped; bbb-c42cb509de and bbb-ca03a92ba6, global boxes
    written s = 90, n = −90). Kept as published and reported as **warnings**, not failures: fixing them is a change
    to the data in step 03, for the project lead to decide (revisit.md).
- **Security headers** in `site/_headers` (Workers static assets read it; it is not served: `/_headers` → 404):
  CSP with scripts from this site only, `connect-src` this site + `api.gbif.org`, no framing, no plugins; plus
  `nosniff`, `strict-origin-when-cross-origin` referrer, a Permissions-Policy that turns off camera, microphone,
  geolocation and payment, and COOP same-origin. `style-src` allows `'unsafe-inline'` because three scripts write
  `style=""` attributes into small HTML pieces; styles can't run code. Checked with `wrangler dev`: headers on pages and
  data files; all pages load with no console errors; GBIF fetch allowed, another host blocked, injected inline
  script did not run.
  - **Not added: HSTS.** Browsers remember it for its max-age, so a mistake can't be undone quickly; it belongs in
    the Cloudflare zone settings, the project lead's call.
- **SECURITY.md:** what to report (including a sensitive species' location shown too precisely), how (GitHub private
  vulnerability reporting), reply within 10 working days (the time chosen 2026-12-17 for the project's replies).
  Private vulnerability reporting was off; turned on at the project lead's request the same evening (GitHub API, confirmed `enabled: true`). Secret scanning and push protection (a push containing a known token type is blocked) turned on too, also at the project lead's request. Scanning for generic secrets (non-provider patterns: passwords, private keys without a known format) was requested too, but GitHub ignores it on this organisation's free plan: the API answers 200 and the setting stays `disabled`. It is part of GitHub's paid Secret Protection. Dependabot alerts and security updates turned on as well (project lead's request). They watch dependency manifests; today the repository has none that GitHub reads (scripts pin their packages inline, PEP 723), so expect few or no alerts, though the `actions/checkout` and `actions/setup-python` versions in the workflow are covered.

## 2026-12-17 20:55 AST — Common names: Puerto Rican documents and iNaturalist (new step 10)
- **Why:** GBIF gives a Spanish name for 5,000 of 23,239 species, few of them local. The project lead asked for
  names in Spanish **and** English from real sources.
- **Sources (project lead's choice):** DRNA's reptile (P-025, 2008), amphibian (P-021, 2007) and protected-plant
  (P-018, 2007) sheets; Little & Woodbury, *Rare and Endemic Trees of Puerto Rico and the Virgin Islands* (USDA
  Forest Service, 1980); iNaturalist's taxonomy export (2026-12-01, 81.6 MB, downloaded with the project lead's OK).
  - The USDA file downloaded as «Common Trees» is in fact *Rare and Endemic Trees* (title page: November 1980).
  - SEPRI's protected-species summary was also chosen, but its link is dead (404): not used.
  - iNaturalist descriptions were considered and rejected: they are Wikipedia excerpts. Its structured name table
    is used instead (language, and a country tag; 1,090 Spanish names tagged Puerto Rico).
  - iNaturalist's licence: the export's `eml.xml` says taxonomic information is not creative work. Names are
    credited anyway.
- **Transcription:** the four documents' text layers are broken (no spaces or accents), so they were transcribed
  from page images by a subagent, names exactly as printed. Spot-checked against the images: Little & Woodbury PDF
  p.12 (top half, 17 entries) and the DRNA plant table p.2 (top half): all match, accents and misprints included.
- **Matching:** documents by GBIF `species/match` with the kingdom; FUZZY matches (18, all spelling variants such as
  «portoricencis») kept and listed for review; one fix by another official source («Buxus vali» → *Buxus vahlii*, as
  Regulation 6766 prints it). iNaturalist by exact canonical name at species rank only (no fuzzy joins across
  taxonomies). Left out: «macoucoua» and «wattapania» (neither Spanish nor English).
- **How the site uses them:** names beside GBIF's, never replacing them. Each species' list is ordered: Puerto Rican
  sources first (DRNA, Little & Woodbury, iNaturalist tagged PR), then GBIF, then iNaturalist's other names; the
  first is the one shown, with its source («nombre: DRNA 2007»). Accent-only duplicates merged, accented spelling kept.
- **Result:** 6,958 names GBIF lacked (3,095 Spanish, 3,863 English); 605 species get their first Spanish name
  (5,000 → 5,605) and 218 their first English name. Name files 15.7 → 22.8 MB in all; a search still loads one slice.
- **Search:** «pájaro carpintero» found nothing because GBIF *had* «Carpintero de Puerto Rico» but the search
  required the word «pájaro». Species search now drops words that only name a kind of organism (pájaro, ave,
  árbol, planta, pez; bird, tree, plant, fish) when another word is given.
- **Not used yet:** Regulation 6766's common-name column mixes Spanish and English in one cell with no fixed order
  («Erubia», «Vahl's Boxwood»); splitting it would be guessing.
- Checked locally: «pájaro carpintero», «san pedrito», «guajón», «culebrón», «demonio de Puerto Rico», «roble
  cimarrón», «woodpecker» (English page); choosing a species works; no console errors.

## 2026-12-17 22:20 AST — Common names for birds, fish and crustaceans: eBird, Sea Grant, Dennis 2000, DRNA vol. 9
- **Asked:** sources for birds (the group with the most records), fish and invertebrates. The project lead chose all
  four offered: eBird's «Español (Puerto Rico)» names, DRNA's *Nomenclatura de los organismos acuáticos y marinos*
  vol. 9 (decapod crustaceans, Grana Raffucci 2007), Dennis (2000) USGS checklist of Puerto Rico Plateau marine fishes
  (Spanish names from Erdman 1983; CC BY 4.0, Zenodo 5770763) and Sea Grant's *Peces de Puerto Rico* (5th ed., 2011).
- **How each is read:** eBird from its API (taxonomy, locales `es_PR` and `en`; no key needed). DRNA vol. 9 and Dennis
  from their PDFs' text layer in step 10 (each character's position and font decide the column; counts printed for
  checking). Sea Grant transcribed from page images (95 fishes), checked against the PDF's caption text and spot-checked
  against a page image.
- **eBird and GBIF name some birds differently** (GBIF *Saurothera vieilloti*, eBird *Coccyzus vieilloti*). 35 of our
  436 birds weren't found by name; GBIF's synonym list joins them when exactly one synonym is an eBird name (424 of
  436 birds joined in all, 23 of them this way or by hand).
  *Euphonia musica* is mapped by hand to eBird's *Chlorophonia sclateri* (Puerto Rican Euphonia, «Jilguero»): GBIF's
  synonym would have given eBird's Hispaniolan Euphonia after eBird's split, wrong for Puerto Rico's records.
- **Where eBird has no Puerto Rican Spanish name it returns the English one;** identical names are not counted as
  Spanish (38 birds).
- **Dennis prints «English, Spanish, …» on one line with nothing to tell extra English names apart.** All 197 entries
  with more than one name were read one by one; 23 extra English names are listed in `USGS_LATER_ENGLISH`. Left out,
  not guessed: «grand ecaille» (French), «crevalle» (language unclear), «voraz» (Spanish word printed where the English
  name goes).
- **Wrong GBIF fuzzy matches rejected by hand:** «Crangon packardii» (GBIF offered an amphipod genus) and «Axiopsis
  inaequalis» (another genus). The other fuzzy matches are misprints GBIF corrected correctly («Farfantepenaus»).
- **Sea Grant prints no licence;** only the names are used (facts), never its text or drawings. «Cornuda o Martillo»
  read as two names.
- **eBird's terms:** API Terms (2021-10-19) allow non-commercial websites with credit to eBird.org; the Data Access
  Terms (2020-11-09) say data derived from eBird are passed on under the same terms. So the eBird names in
  `site/data/species/` are labelled as under eBird's terms, not CC0, and the About pages credit eBird with a link.
  **Open for the project lead:** keep them on these terms, or ask eBird (ebird@cornell.edu) for wider permission.
- **Search change:** the words that name a kind of organism («pájaro», «árbol», «pez»…) are now dropped only when the
  whole phrase finds nothing, because some names keep them («pájaro bobo»).
- **GBIF match cache:** step 10 saves GBIF's answers (`gbif_match_cache_<date>.json`), so reruns take under a minute
  instead of ~22. Considered and not done (project lead, 22:05): a local lookup first, GBIF only for misses; a lookup
  alone would lose 277 of 1,313 matched species (misprints and old synonyms).
- **Result:** 8,402 species with a name from step 10 (Spanish 5,289, English 7,678). Species with a Spanish name, by
  group: birds 96%, fish 80%, mammals 86%, amphibians and reptiles 72%, plants 40%, corals 20%, invertebrates 17%,
  fungi 4%. Checked locally: «comeñame», «jilguero», «pájaro bobo», «mucarito», «garza ganadera», «chillo», «juey
  común», «langosta», «puerto rican owl», «blue land crab»; no new console errors.

## 2026-12-17 22:30 AST — Three checks from the revisit list: zone citation, swapped extents, unmatched names
- **48 U.S.C. § 749 verified** (law.cornell.edu): the section, amended by Pub. L. 96-205 (1980), defines the waters
  under Puerto Rico's control as reaching «three marine leagues» from the coastline of «the island of Puerto Rico and
  the adjacent islands». A marine league is 3 nautical miles, so 9 nmi; the law itself says leagues. Comment in
  `scripts/01_prepare_boundaries.py` updated; the zone is unchanged.
- **Three extents with south above north:** all plainly swapped as published (two worldwide GBIF datasets with
  s = 90, n = -90; the USGS Hurricane María dataset with s = 18.80, n = 17.52). Not changed: whether step 03 swaps,
  nulls or keeps them is the project lead's call. Recommended: swap and flag.
- **42 unmatched common-name rows:** none can be joined without guessing. Where GBIF knows the printed name, it points
  to two or more accepted species (*Sabinea florida* → *Poitea florida* or *P. punicea*; *Psychotria nutans* →
  *Eumachia nutans* or a laurel; *Maytenus cymosa*, *Sida eggersii*, *Calyptranthes zuzygium* likewise); the rest
  GBIF lacks. «Rana castebiana» is a misprint of *Rana catesbeiana*, but the DRNA sheet prints no common name for it,
  so nothing would be gained. Left unmatched; a specialist could resolve them.

## 2026-12-17 22:40 AST — Extents published with south above north are swapped back and flagged
- **Project lead's ruling** on the 22:30 recommendation: swap and flag. Step 03 swaps s and n whenever a source
  publishes s > n (before the place screening, so it uses the true extent) and sets `extent_status` to
  `bbox_swapped`. The source's intent is never in doubt (s = 90, n = -90 on worldwide datasets; Puerto Rico's
  latitudes reversed on the USGS one), and the flag keeps the change visible. Rejected: nulling them (loses a real
  extent) and keeping them (the site and any user reading the box would get an impossible extent).
- Three entries changed (bbb-29b2357f97, bbb-c42cb509de, bbb-ca03a92ba6); no inclusion decision, scope or coverage
  class changed. The catalog check now accepts `bbox_swapped` and fails on any remaining s > n.

## 2026-12-17 22:58 AST — Typo-tolerant species search, species-list search, homepage map in view, a blue map for gaps
Done without the project lead's input, as asked («use your best judgement»), on the plans in `logs/revisit.md`.
- **Typo-tolerant search** (revisit plan, points 1–6). Suggestions stay exact-first; only when the index has no
  such name does the page offer the closest names under «¿Quisiste decir…?» / «Did you mean…?», never replacing
  the query, with a button to ask GBIF for the words as typed. Closeness: Spanish spelling folds first (b/v, s/c/z,
  silent h, ll/y/i, g/j and c/qu/k before e/i, doubled letters; a folded-equal spelling costs 0.5), then edit
  distance with adjacent swaps = 1 (1 for words of 4–7 letters, 2 for 8+, which also covers Latin endings);
  closest, then most recorded. When every word exists but not together («Anolis cristatella»), each is
  re-checked. Family and order names (-idae, -aceae, -formes…) go straight to GBIF: the index holds species only.
  New file `site/data/species/words.json` (step 11): 41,196 name words of 4+ letters with the records of their
  most-recorded species, 667 KB (≈ 200 KB compressed), loaded only on the first search that finds nothing.
  Tested on real misspellings (no logging of searches): jilgero, coki, Eleuterodactylus coqui, mucarrito, pájaro
  vovo, iguanna, zumbadorsito, Anolis cristatella, red taled hawk all reach the intended species; matched word
  starts are in bold; ↓/↑/Esc move through the suggestions; the count is in the announced heading.
- **Several species from a list.** Most likely user: someone holding a checklist (a manager's invasive species
  or species of conservation need, an assessor's project list, a site checklist) who wants, per species, whether
  there are data, how many records, where and in which datasets, then the datasets covering most of the list.
  A researcher after the records themselves is best served by a GBIF download (citable, DOI), so the page hands
  over the GBIF keys (species CSV) and a GBIF search link for the list. Rejected: building it around bulk record
  download (the catalog links, it does not host). Design: paste names (lines, `;` or `,`, a spreadsheet column;
  up to 150); each line is matched in the index, nothing sent: exact scientific name, or an exact common name no
  other species starts with, is taken; several fits (a shared common name, a genus) or a close spelling are offered
  in a menu and never taken silently (one button takes every first option of the «several» lines); lines with no
  match stay visible, and a button asks GBIF `/species/match` for them (synonyms, old names: Herpestes
  auropunctatus → H. javanicus, Epicrates inornatus → Chilabothrus inornatus; exact matches taken and labelled,
  fuzzy ones offered). Results: datasets with any / with all of the species, most of the list first; the map shows
  where any was recorded (sensitive species in 0.1° blocks only); with a place chosen, how many of the list's
  species have records there and, per species, yes / no records / sensitive (not matched). The GBIF link leaves
  sensitive species out and says so. CSVs: the species table, and the dataset list with one column per species
  (GBIF records in PR; «texto» = named in the entry's text, no count; empty = not held). The list is kept in the
  address (`#lista=…`, scientific names) so it can be shared.
- **Homepage map in view on desktop.** Same order and type; on screens 900 px and wider the hero scales with the
  window's height (title up to 48 px, set in two lines broken after the first clause; gaps in vh) and short
  windows get a slimmer header. The map now starts at 558 px in a 1440 × 789 window (was 1,705 px at 1440 × 900),
  508 px in 1024 × 600, and shows whole in 1920 × 960. Phones unchanged. Rejected: map beside the title (a
  3.8 : 1 map in a column is too small) and moving the facts below the map (changes the order).
- **Vacíos «Dónde» map in blue**, darker = fewer records (#8DBFE6 / #3F7FC0 / #173F78; L* 75 / 52 / 27), so it can't
  be read against the homepage's orange (darker = more). Blue rather than teal: the map's sea is pale larimar
  teal, and coastal cells in a similar hue would melt into it.

## 2026-12-17 23:30 AST — Ready-made lists, place search, Islote Monito, figshare and Mendeley Data; index stays in git
Asked: do revisit items 1–6 without input, keeping the pages plain.
- **Ready-made lists in the «several species» panel:** ESA, DRNA Regulation 6766 and the Wildlife Action Plan
  (2025 draft), as a quiet «O carga una lista:» line. FWS species of concern left out of the buttons (a federal
  watch list, not a protection; fewer choices keep the panel plain). Names on a list with no GBIF records in Puerto Rico
  are listed as such («sin registros en GBIF en Puerto Rico»), never dropped. Shared as `#lista=@ESA`.
- **Invasive species:** not added. Searched for an official list: GRIIS has no Puerto Rico checklist in GBIF;
  US-RIIS covers the contiguous states, Alaska and Hawaii, not Puerto Rico; the closest is a plants-only alien flora
  paper. Assembling an unofficial list from several papers is a scientific choice for the project lead, so it is
  left open in revisit.
- **List follow-ups:** a CSV/TSV/text file is read in the browser (never sent): the column named scientific name /
  nombre científico / species / especie / taxon / name / nombre, else the first. Up to 1,000 lines (all 128 detail
  files together are ≈ 3.3 MB, so a long list stays light). A genus alone on a line can stand for all its species
  in the index («Todas las especies de Anolis (19)»); with «all», a genus line is met by any of its species; the CSV
  writes one line per species.
- **Index in git (item 5):** kept in git. Moving it to R2 needs an account change; building it at deploy needs the
  data inputs, which live outside the repo. Churn came from ids being ranks (one new species renumbered everything):
  ids are now GBIF keys, so later rebuilds rewrite only the files that changed. This build rewrites all of them once.
- **Islote Monito:** the Census 1:500k file leaves it out. Taken from TIGER/Line 2024 (barrio «Isla de Mona e Islote
  Monito» minus Mayagüez water areas): 0.139 km², against published figures near 0.15 km². The zone grows by ≈ 170 km²
  of sea north-west of Mona; rescreening changed no decision.
- **Gazetteer:** barrios (TIGER/Line), protected areas (PAD-US 4.1; GNIS has no forest or reserve class for Puerto Rico)
  and GNIS natural features (islands and cays, bays, beaches, swamps, lagoons, points, reefs, hills). Offered as
  suggestions under the search box («Lugares: …»), never chosen on their own, because names repeat (five barrios
  called Collores) and overlap (Guánica is a municipio, a barrio and a forest). Choosing one selects the grid cells
  its shape touches, as a municipio does, and outlines it. GNIS gives a point, not an outline, so a feature is a small
  circle (0.5 km; 1 km swamps and summits; 1.5 km bays): stated on the page. Rejected: auto-selecting gazetteer names
  (wrong place too often); streams (the GNIS point is the mouth) and populated places (the barrios cover them).
  A typed name that is exactly a place no longer triggers «¿Quisiste decir…?» species guesses.
- **Phase 2 second pass:** figshare and Mendeley Data through the DataCite API (one public API, no key; both register
  every dataset there). OSF checked the same way: 42 items mention Puerto Rico, none a dataset (pre-registrations,
  preprints, social-science projects), so it is not harvested. Mendeley Data's own search API refused anonymous
  requests. Added to the 2026-12-05 snapshot (its own manifest dates), so screening reads one snapshot. 714 DOIs fold
  to 332 works (each version has its own DOI); screening includes 21 (18 figshare, 3 Mendeley Data), 56 go to the
  borderline queue. Institutional figshare portals (each its own DataCite client) are not included yet.

## 2026-12-18 00:11 AST — Repositories: all of DataCite, the Forest Service archive and Neotoma
Asked: make sure the common environmental and biodiversity repositories are included (Dryad, EDI, Borealis, Harvard's…).
- **Checked first.** A census of DataCite (17,781 dataset DOIs mention Puerto Rico; 12,586 are GBIF's) against the
  2026-12-05 snapshot, matching by DOI, EDI package id and title. Already covered: EDI and LTER (612 of 616, through
  DataONE), Dryad (direct and DataONE), Harvard Dataverse (direct), PANGAEA, Zenodo, HydroShare, Texas Data Repository,
  BCO-DMO, NCEI and NEON (DataONE). Borealis: 7 of 9 already there (through DataONE); the other 2 are not ecology.
  Gaps: USGS data releases (179 not reached), Smithsonian NMNH (23), EPA (31), KNB (bird surveys), BOLD (4), Climate
  Adaptation Science Centers, NGEE-Tropics, and the USDA Forest Service Research Data Archive, which registers DOIs with
  Crossref and so never shows in DataCite (18 of its 27 Puerto Rico datasets missing). Neotoma names sites, not the
  island, so a text search can't find it (15 sites by area).
- **Decided:** step 02 asks DataCite for every client except GBIF's (in the GBIF lists), those searched directly
  (Zenodo, Harvard Dataverse, PANGAEA: DataCite lists every version and file) and these, out of scope or copies:
  ICPSR (social science, and DataLumos, rescue copies of federal datasets under new DOIs, which would list each dataset
  twice), BindingDB, the Protein Data Bank and CNGB (human genomes). Plus Crossref for the Forest Service archive and
  Neotoma by area. Replaces the figshare + Mendeley-only DataCite query of 23:30 (its pages kept in `_superseded/`).
- **Versions:** DataCite «IsVersionOf» links fold versions; within one repository, records with the same title and
  creators are taken as unlinked versions (477 folded; Ag Data Commons, NGEE-Tropics and USGS «Deprecated» releases do
  this). Across repositories titles still merge nothing.
- **Homes:** other DataCite repositories («datacite (<publisher>)», as DataONE nodes are shown) come last in
  HOME_PRIORITY, so no existing entry changes home or entry_id. The Forest Service archive and Neotoma rank with the
  original publishers: one entry («Seedling census…») moved its home from ESS-DIVE to the Forest Service archive (same
  DOI, same entry_id). When the home's metadata has no licence, another copy's (step 04) is used: «copy metadata (step 04)».
- **Screening term:** «pollen» added to the biodiversity terms (a modern pollen sample records a place's plants). It
  changed only Neotoma's 12 pollen samples and one tDAR palynology study; Neotoma's speleothems stay out (paleoclimate).
- **Not added:** OSF (no datasets), Movebank (no public study list without an account), NCBI/GenBank (sequence
  records, a different kind of data; GBIF and BOLD cover the barcode datasets), iDigBio and VertNet (their records
  reach GBIF), IUCN Red List assessments in Crossref (assessments, not datasets; the species index already carries IUCN).
- **Result:** 1,854 → 1,936 entries (82 added: 62 through DataCite, 12 Neotoma, 7 Forest Service, 1 tDAR); none removed,
  no entry_id changed; 187 entries gained access routes.


## 2026-12-18 10:23 AST — Invasive-species list assembled from two sources; Neotoma licence; borderline rulings drafted
- **Invasive species (user asked to build the list):** no official list covers Puerto Rico, so one is assembled. A
  species is on it when either source names it invasive in Puerto Rico; each species keeps its sources.
  - Animals: DRNA Regulation 6765 (2004), Appendix 2A «animales invasores (dañinos)», plus Administrative Orders
    2024-05 (Boa constrictor, Malayopython reticulatus, Xenochrophis vittatus, Python regius, Thamnophis sirtalis
    added) and 2024-06 (Iguana iguana declared invasive). Hand transcription; «cocodrilos y caimanes» read as
    Crocodylidae and Alligatoridae; conditions kept (cats only in reserves, refuges and state forests).
  - Plants: Rojas-Sandoval & Acevedo-Rodríguez (2015), Biol. Invasions 17:149–163, Table S2, rows coded PR or PRVI
    (175 of 176; Erythrina variegata is printed «VI» and left out).
  - Rejected as evidence of invasion: Appendix 2B (an import ban; many plants not in PR), federal injurious-wildlife
    and noxious-weed lists (not about PR), the freshwater-fish review (no per-species status in PR), Zimmerman et al.
    2021 (El Yunque only; could be added later as a third source).
  - Built in step 08 (renamed `08_build_species_lists.py`) as list B, written to its own file. It never feeds the
    sensitive list: an invasive species is mapped like any other. Result: 196 GBIF species, 194 with PR records.
  - Offered on Explorar as a ready-made list «especies invasoras» (code `INVASORAS`); sources on the About pages.
  - Known gap: invertebrates, fish and marine species are barely covered. Said on the About pages.
- **Neotoma licence:** CC BY 4.0 for every Neotoma dataset, from its Data Use and Embargo Policy v.2025 (approved
  2025-03-27; https://www.neotomadb.org/data/data-use-and-embargo-policy, read 2026-12-18). Step 03 records it as
  `repository policy (…)`. 12 entries.
- **Link check (step 05, 2026-12-18), all 1,936 entries:** activo 1,871, no comprobable 43, sin acceso 22 (12 GBIF,
  9 OBIS-SEAMAP through DataONE, 1 CASC DataCite DOI). Recorded only; no entry removed (protection D).
- **Borderline queue:** rulings drafted by Claude for all 647 rows from title, publisher and abstract excerpt, in
  `logs/phase2/2026-12-18_borderline_draft_rulings.csv`: include 240, exclude 253, phase4 57, same dataset 53,
  different 7, unsure 37. **Not applied:** they go into `catalog/overrides.yaml` only after the project lead
  confirms them. Step 03's borderline CSV now carries `publisher`, `same_title_as` and `context` (abstract excerpt).
  Open: «same dataset» rulings need a merge action in overrides (step 03 has include / exclude / phase4 only).

## 2026-12-18 11:29 AST — Borderline rulings applied (647); rulings decide every copy; step 04 licence fix; OBIS licence wording
- **Rulings (project lead):** reviewed Claude's drafts in `logs/phase2/2026-12-18_borderline_draft_rulings.csv`,
  changing the 37 «unsure» rows to include or exclude and confirming the rest. Written to `catalog/overrides.yaml`:
  include 251, exclude 269, phase4 57, same_as 53, keep 17. For the 11 includes turned from «unsure», the scope was
  chosen by Claude from the title (marked «[scope chosen by Claude]» in the note).
- **New override actions:** `same_as` (merge with the listed entries; the best home is kept, the others become access
  routes) and `keep` (a separate dataset despite an identical title; off the queue). An `exclude` on an
  identical-title copy drops that copy, as ruled.
- **A ruling decides the dataset, not one copy:** a ruling on one copy now sets the decision of its whole group.
  Before, an excluded copy left the dataset undecided when another copy was still borderline.
- **Result:** 1,936 → 2,150 entries (251 added; 37 gone: 29 merged into other entries as access routes, 8 excluded
  copies); no entry_id of a kept entry changed. Queue: 647 → 11 (new identical-title pairs between newly included
  entries and existing ones; to rule next).
- **Rejected:** taking an entry's DOI from another copy when its home has none. It would give 133 LTER entries the DOI
  of one EDI revision, possibly an old one. Entries keep their home's DOI.
- **Step 04 bug fixed:** its licence table is rebuilt whole each run but only covered entries still «no indicada»,
  so a rerun dropped licences found earlier (306 lost in the first run today, restored). It now also rereads
  (from disk) every home whose licence it found before.
- **Licence wording:** OBIS/IPT sentences («Creative Commons Attribution Non Commercial (CC-BY-NC) 4.0 License») are
  now read as CC codes, by the words, not the bracketed code (one dataset prints «Non Commercial (CC-BY)»). About 100
  entries go from free text to codes; where copies disagree both licences show (e.g. Metagenomics Cabo Rojo
  Salterns: CC-BY-4.0 and CC-BY-NC-4.0).
- **Link check of the 251 new entries:** catalog now activo 2,006, no comprobable 122, sin acceso 22.
- Known: 1 entry lost its copy-derived licence (Seedling census and natural enemy survey, Forest Service RDA).

## 2026-12-18 11:48 AST — Same-title pairs ruled (11); «cc-zero» read as CC0
- **Rulings (project lead confirmed Claude's drafts, `logs/phase2/2026-12-18_same_title_draft_rulings.csv`):** four
  datasets are one dataset in several repositories, merged (`same_as`): the La Parguera sea fan health surveys
  (two DataONE copies of BCO-DMO 3720), «Geographic shifts in the effects of habitat size…» (Dryad/Zenodo, UBC
  Abacus, Borealis), «The effects of food web structure…» (UBC Abacus, Borealis) and «Specific leaf area is lower on
  ultramafic…» (Dryad, Taylor & Francis figshare). «Nannofossil abundance of Hole 4-28» stays two entries (`keep`):
  two PANGAEA DOIs, likely different sample series (low confidence; no abstract).
- **Result:** 2,150 → 2,145 entries; borderline queue empty.
- **Home of a merged entry** is chosen by the existing repository order, so the two drafts that named Dryad as home
  ended up with Borealis and figshare as home; Dryad stays an access route. Not changed: the order is the catalog rule.
- **Licence:** Zenodo's id «cc-zero» is now read as CC0-1.0 (96 entries tidied: 85 had it beside CC0-1.0 as if a
  second licence).

## 2026-12-18 11:52 AST — Homepage: bigger title, fewer notes
- Title on wide screens up to 52px (was 48px max; about 20% larger at 1366×768), still two lines in Spanish and English,
  map top still in view at 1280×720 and up. The facts line reads «4.3 millones de registros, de la montaña al arrecife».
- Removed as redundant: «Haz clic en el mapa…» (the «Explorar el mapa» button), the GBIF-only note under the map (the
  legend says «Registros en GBIF»), the counting note under the groups, and «Las ubicaciones de especies sensibles se
  generalizan» from the footer of every page (the Acerca page explains it; the footer links to it).

## 2026-12-18 12:24 AST — Data cleanup: licences from more home records, unsure links rechecked, dead links point to a copy
- **Licences (step 04 widened):** entries with no licence whose home is DataCite or the Forest Service archive are now
  read too: DataCite's own record (rightsList, which gains licences over time), the EML in DataONE for KNB and EDI
  DOIs, the Forest Service FGDC metadata, and for EPA the data.gov page DataCite points to. «no indicada» 171 → 149.
  - Forest Service (8, incl. the seedling census that lost its licence today): «These data were collected using
    funding from the U.S. Government and can be used without additional permissions or fees.» Kept verbatim.
  - EPA (13): each record names https://pasteur.epa.gov/license/sciencehub-license.html, which says EPA data are «by
    default in the public domain» (17 U.S.C. § 105). Labelled «U.S. public domain (EPA Data License)».
  - IEDA (1, CC-BY-SA-4.0 now in DataCite), KNB (2, intellectualRights).
  - **Not done, on purpose:** no licence inferred from a U.S. federal publisher. Some datasets at NCEI or USGS are by
    non-federal authors, and their records carry disclaimers only. They stay «no indicada».
  - **Fixed:** FGDC use constraints were read whole and always counted, so «None. Users are advised…» and an
    acknowledgement request (USGS) were shown as licences. Now only a sentence with rights wording counts (2 back to
    «no indicada»).
  - Left: Data MIRRI 89 (the host its DOIs point to, 147.156.5.176:8080, does not answer), NCEI 31, USGS 8,
    BOLD 3, OBIS 3, others 15.
- **Links:** step 05 can recheck the «no comprobable» links of the day (`RECHECK_UNSURE`). 9 USGS/CASC links that
  failed with HTTP 500 now work (no comprobable 122 → 113). Left: Data MIRRI 89 (timeouts), BCO-DMO 14 (bot check;
  the site works in a browser), 403 6, NC State Museum 4 (connection refused).
- **Dead links (22):** the site now offers a copy of the same dataset held by an aggregator, «ábrelo en GBIF» (20)
  or DataONE (1). Not another page of the same publisher: the CASC entry's ScienceBase item is gone too, so it has
  none. The OBIS-SEAMAP DOIs (21) stay as they are; the publisher was told on 2026-12-17.
- **Data MIRRI:** the 89 culture-collection strains (titles like «MIRRI0040965») are grouped as a series, «Data
  MIRRI: culture-collection strains», so a list shows what they are. Titles unchanged (as published).
- **Island-wide layers:** design brainstorm in `logs/design/2026-12-18_layers_brainstorm.md`; no decision yet.

## 2026-12-18 13:32 AST — Island-wide layers: first design choices
From the brainstorm (`logs/design/2026-12-18_layers_brainstorm.md`), chosen by the project lead:
- **Own page,** «Capas de toda la isla», reached from the homepage section and one line on Explorar. Not a result
  group in Explorar: layers are the same for every place picked.
- **A curated set of about 25–40,** the best one or two per theme, each checked by hand for coverage of every island
  (Puerto Rico, Vieques, Culebra, Mona, Desecheo, cays), DOI and licence. Common global products included, marked.
- **Getting your area:** copyable R and Python code that reads a cloud-served layer remotely and clips it to the
  archipelago, a municipio or the Explorar selection; other layers get steps to download from the source.
- **A small static picture of each layer** over the archipelago, made once by us where the licence allows (chosen
  over none; recommended was none at first). It is a preview image, not the data: the site still hosts no layer.
- Still proposed, not yet confirmed: layers as entries of the same catalog with a few layer fields (G1); the theme
  chips in the brainstorm; no live map from source map services (a third-party request from the visitor's browser).

## 2026-12-18 13:49 AST — Island-wide layers: 34 candidates verified, 25 to keep
- **How:** four subagents (climate; relief and sea; soils, geology, water and protected areas; land cover, forests
  and imagery) read each publisher's pages, metadata, DataCite/Crossref records, STAC APIs and tile indexes, without
  downloading data. Claude spot-checked the key claims (licences in DataCite or ScienceBase, DOIs, PRISM terms, the
  SSURGO and C-CAP coverage at Mona and Desecheo, CUDEM tiles). Record: `logs/layers/2026-12-18_layer_candidates.csv`
  (one row per layer: DOI, licence and where it is stated, resolution, CRS and datum, access, coverage per island
  with the kind of evidence, verdict).
- **Keep (25):** PRISM PR 1963–1995, Daymet V4 R1, CHELSA v2.1, USGS WRF 2 km projections; 3DEP 1 m and 1/3″,
  NCEI CUDEM topobathy 1/9″, NCCOS benthic habitats (1999), GEBCO_2026; SSURGO, USGS geology OFR 98-38, USGS karst
  map, WBD, NHD HR, PAD-US 4.1; C-CAP 2010, PR GAP land cover, Kennaway & Helmer forest formations (RDS-2023-0022),
  the two Helmer maps already in the catalog, USFS tree canopy cover 1985–2025, ESA WorldCover, Hansen GFC, Landsat
  C2 L2, Sentinel-2 L2A. **Alternatives (9):** WorldClim 2.1 (non-commercial), USGS 1 km bias-corrected rainfall
  (misses the outer islands), NEPR 2015 benthic map, NGS 2019 topobathy (misses Mona), Allen Coral Atlas, gSSURGO,
  NHDPlus HR, PACAT 2018, NLCD 2001 PR.
- **What the site must say, layer by layer (archipelago rule):** Mona and Desecheo are often not covered or
  unknown. Confirmed gaps: C-CAP (neither), SSURGO (Desecheo), karst map (Vieques, Culebra). Small cays are unknown
  everywhere. Coverage by bounding box only is shown as «sin confirmar», not «sí».
- **Licences:** stated for 15 of the 25; 4 rest on an agency-wide policy (USGS public domain for 3DEP; NASA data
  policy for Daymet), recorded as such, the Neotoma precedent; unclear for C-CAP and PR GAP; not stated for the
  NCCOS benthic map, the geology and karst maps, WBD and NHD. They stay as found.
- **Found problems:** the CUDEM DOIs land on a 404 NCEI page (the data are in NOAA's S3 bucket); the NCCOS benthic
  map's InPort download link is dead (a CDN copy works); USGS 3DEP tile metadata says NAVD88 for Puerto Rico, while
  the project reports say PRVD02.
- **Previews:** PRISM's terms require its copyright notice, URL and date on any map image.
- **Next:** confirm Mona/Desecheo pixels where only a bounding box is known (read a few pixels from the COGs);
  settle the C-CAP and PR GAP licences; then the layer fields in the catalog and the page.

## 2026-12-18 13:51 AST — Layers need not cover Mona and Desecheo
- **Project lead:** it is fine if a layer does not cover Mona or Desecheo; they are often too small for these
  products. No layer is dropped for it, and no pixel check is run to confirm them. Each layer still states its
  coverage per island (yes / no / unconfirmed), so users can see it. Replaces «confirm Mona/Desecheo pixels» in the
  previous entry's next steps. The site's own maps and extents still always include every island.

## 2026-12-18 14:24 AST — C-CAP and PR GAP licences settled; layers in their own catalog file; the Capas page
- **C-CAP 2010: no licence stated.** NOAA's own records (InPort 48300 and its ISO file on data.noaa.gov) give only
  «Access Constraints: None» and a disclaimer («not for use in litigation…»). data.gov shows CC0, but that label is
  not in NOAA's record, so by the step-04 rule (only the home record counts; a disclaimer is not a licence) the
  layer shows «no indicada», with a note that data.gov marks it CC0.
- **PR GAP land cover: no licence stated.** Its only copy online is Earth Engine's (USGS/GAP/PR/2001). The catalog
  marks it «proprietary» and links to generic USGS wording («Most USGS information resides in the public domain»),
  but the map was made by the Forest Service (IITF; Gould et al. 2008), and no record from its makers states a
  licence. Planetary Computer's «gap» collection is the national GAP/LANDFIRE map, not this one, so it is not
  listed as access.
- **Layers sit in `catalog/layers.yaml`, not in `datasets.jsonl`** (the brainstorm's G1 recommended the same
  file). Reason: most dataset fields (GBIF counts, taxon groups, place_reason, home_repository, link checks by step
  05) mean nothing for a hand-checked layer, and the layer fields (resolution, CRS, islands) mean nothing for a
  dataset; forcing them into one file would fill each with nulls. It is still the catalog (CC0, in `catalog/`,
  checked on every pull request), so most of G1's single source of truth is kept. The two layers that are also
  datasets (RDS-2023-0004, RDS-2023-0045) are linked by DOI in `capas.json`. Not yet: layer links are not in the
  step-05 link check.
- **«Capas» is a menu item** (Explorar · Capas · Vacíos y metas · Acerca de), between Explorar and Vacíos. To keep
  the five links on one line on phones down to 360 px, the phone menu is 13 px with 8 px gaps (measured on all 12
  pages).
- **Clip code for 5 layers only:** those whose files can be read remotely without downloading them whole (3DEP
  1/3″, CUDEM 1/9″, CHELSA bio1, ESA WorldCover 2021, Hansen lossyear). R uses terra (`vrt` of `/vsicurl/` tiles,
  `crop(…, mask = TRUE)`); Python uses rasterio `merge(bounds=…)` + `geometry_mask`. Layers that include the sea
  (CUDEM) are cut to the area's bounding box, since municipio outlines stop at the coast. The generated code was run
  as the page writes it, in both languages, on Culebra, for all five. Two things found doing so:
  basebiobori.org answers Python's built-in downloader (`Python-urllib`) with HTTP 403, so the Python code reads
  the municipio outlines with `requests` instead (R/GDAL, curl and requests are let through); and terra writes
  byte layers as wider integers and drops their colour table unless told `datatype = "INT1U"`, so the R code says so
  for byte layers.
- **CUDEM 1/9″ stops at 65.25° W:** the bucket has no tiles east of it (65 files, listing not truncated), so the
  eastern tip of Culebra and Culebrita, 1.8 of the municipio's 30.7 km², are not covered. Said in the layer's note;
  Culebra stays «sí».
- **Previews not made yet:** they need a download of each layer to draw it (and PRISM's copyright notice, URL and
  date on its picture). Left for a separate step, with the downloads named first.
- **Rejected:** a live map of each layer (third-party requests from the visitor's browser; decision F3 in the
  brainstorm); clip code for vector layers or STAC collections (too varied for one template; their access links say
  how).

## 2026-12-18 14:38 AST — Homepage: larger headline, search and map side by side
- **Project lead:** make the headline big for impact, and put the search and the map on one row, without losing the
  search hint inside the field.
- **Layout:** the headline across the page (up to 88 px; three lines in both languages from 900 to 2560 px wide);
  below it, from 1180 px, two columns (search, examples and «4.3 millones» left; map and legend right). Below
  1180 px the map goes under the search, full width: the map is about 4 times wider than tall, so in a column of a
  narrower window it would be under 130 px high. Measured: map fully in view on arrival from 1180 px (1280×720 to
  2560×1440); 90–92 % in view at 900×700 and 1024×768.
- **Search hint kept in full:** 18 px text at most in the narrower column (fits 1180–2560 px); on phones the
  «Buscar» button goes under the field and the text scales with the screen (fits from 320 px). Measured with the
  page's own font, both languages.
- «lo que» / «what we» joined by a non-breaking space, so the highlighted phrase never starts with a lone word at a
  line's end.

## 2026-12-18 14:46 AST — Homepage: the lede and the record count on lines of their own
- **Project lead:** «Te llevamos a los datos originales…» and «4.3 millones de registros…» were wrapped inside the
  search column. Each now has a full line: the lede under the headline, then white space, then the search-and-map
  row, then the record count.
- On desktops both lines never wrap (one line each from 900 to 2560 px, both languages, measured). On phones they
  wrap as normal text. The search box now starts level with the top of the map, under the map's title.
- Measured: the map fully in view on arrival at every desktop size from 900×700 to 2560×1440; the record count
  also in view from 1180×720 up.

## 2026-12-18 14:50 AST — Homepage: matching titles over the search and the map
- **Project lead:** more white space under the headline; «Busca una especie, un lugar o un tema» becomes a title over
  the search, the same size and on the same line as «Dónde están los registros…»; the examples line goes inside the
  field; white space between the lede and the search-and-map row.
- The examples are now the field's hint: «Prueba con coquí, El Yunque o corales» / "Try coquí, El Yunque or corals".
  «Luquillo» and «especies invasoras» dropped: with them the hint did not fit the field (measured), and a hint
  cannot hold links. The invasive-species list is still one click away on Explorar.
- Measured, both languages: the two titles on one line, level, at every width from 1180 px; the hint fits from
  320 to 2560 px; the map fully in view on arrival on desktops. The extra white space puts «4.3 millones…» just
  below the fold on some laptop windows (e.g. 1366×768); it is in view at 1440×900 and 1920×1080.

## 2026-12-18 15:44 AST — Layer pictures on Capas: 16 of 25 drawn
- **Downloads approved by the project lead** (2026-12-18): groups A (remote reads), B (92 MB of small files) and C
  (the two Helmer archives, 1.46 GB); 1.37 GB in `D:\basebiobori_data\raw\layers\`. Layers with no stated licence
  get a picture too, with «La fuente no indica licencia» under it (project lead's choice).
- **What a picture is:** one variable of the layer, 960 × 254 px (shown at about half), on the site map's extent and
  stretch (lon/lat, x × cos 18.2°), so the islands sit in the same place in every picture. Land the layer does not
  cover stays light grey, so gaps show (C-CAP and PRISM leave Mona and Desecheo grey). The legend is HTML under the
  picture, in both languages; the picture has no text, except PRISM's notice, which its terms require on the image
  itself («Copyright ©<year>, PRISM Group, Oregon State University, https://prism.oregonstate.edu, map created
  <date>»), with the data access date in the caption.
- **Colours:** magnitudes in one hue, light → dark (teal for most; earth tones for height, blues for depth, red for
  tree-cover loss). Ramp ends are the 2nd and 98th percentiles (99.5th for height), shown as «≤» / «≥», so a few
  extreme cells don't flatten the picture. Land cover (C-CAP, WorldCover, Helmer formations) is grouped into the same
  few families (urban, crops and pasture, shrubland, forest, wetland and mangrove, bare, water), said under each
  picture; the forest formations keep three forest groups by climate (dry, moist, cloud), the point of that map.
  Class names come from each publisher (STAC records for C-CAP and WorldCover; the class list in RDS-2023-0022).
- **What each shows:** PRISM annual rainfall; CHELSA mean annual temperature (file scale 0.1, offset −273.15);
  3DEP 1/3″ elevation; CUDEM depth and elevation; WorldCover 2021 and C-CAP 2010 land cover; Helmer forest
  formations, forest age (2001) and aboveground biomass (t/ha); Hansen tree-cover loss 2001–2025 as the share of
  each picture cell lost (Hansen's term «tree cover loss», which includes storm damage, not «deforestation»);
  NCCOS seafloor habitats; karst rocks and geologic units by age; WBD HU8 and HU12 watersheds; NHD streams and
  water bodies; PAD-US 4.1 by GAP status (the fee polygons already downloaded on 2026-12-17).
- **Found while drawing:** the PRISM rainfall grid is stored as mm × 100 (its metadata: «mm*100»), so a first
  legend read 787–2,787 as 78,725–278,689 mm; corrected. The PRISM grid ends at 67.32° W (its own header), so it
  covers neither Mona nor Desecheo: `layers.yaml` changed from «?» to «no» for both. The geology Mona sheet has
  provinces, no map units, so Mona stays grey there. Five NCCOS polygons have unclosed rings; closed by shapely,
  none dropped. GDAL's .e00 polygon reader took over 10 minutes per sheet; polygons are built from arcs and labels
  instead (seconds).
- **No picture yet (9):** Daymet, USGS WRF, GEBCO, SSURGO, USFS tree canopy cover (routes found, need approval to
  download); PR GAP (only on Earth Engine, needs an account); 3DEP 1 m (would look like the 1/3″ picture); Landsat
  and Sentinel-2 (a cloud-free composite is a project of its own). The geology picture lacks Vieques and Culebra:
  their sheet (`vieques.e00`, 0.16 MB) was not in the approved list.
- **Rejected:** colours from each file's own colour table (C-CAP's is garish and differs from NOAA's usual one;
  families read the same across maps); legends baked into the pictures (not bilingual, unreadable at half size).

## 2026-12-18 16:18 AST — Layer pictures: second batch, 20 of 25 drawn
- **Downloads approved by the project lead** (2026-12-18, «Yes, download them»): `vieques.e00` (0.16 MB), USFS tree
  canopy cover 2025 (9.1 MB), a GEBCO_2026 clip by OPeNDAP (0.68 MB as text), and 17 chunks of the USGS WRF Zarr store
  (28.3 MB). SSURGO is drawn from gNATSGO (July 2020, CC0), read remotely: nothing stored.
- **GEBCO:** depth and elevation on the same two ramps as CUDEM (blues below 0 m, earth tones above), interpolated
  (bilinear) because its 15″ cells are coarser than the picture.
- **USGS WRF:** mean annual rainfall of the historical run, 1985–2005 (months 0–251, checked against the store's own
  time axis), WRF driven by CESM (one of the two driving models in the store; CNRM not drawn). Its grid is curved, so
  each picture pixel takes the nearest model cell (≈ 2 km); no interpolation, so the blocks show the model's real
  resolution. No month is missing. The model grid covers the sea and Desecheo, so Desecheo has colour here although
  `layers.yaml` says WRF does not cover it as an island; left as is (the picture shows the grid, the entry describes
  the island).
- **SSURGO:** soil organic carbon to 1 m (gNATSGO `soc0_100`, g C/m² ÷ 1000 → kg C/m²), the one gNATSGO variable
  most readers will recognise; the caption says it is gNATSGO 2020, not the live SSURGO. Mona is only 8 % covered and
  Desecheo not at all; they show grey.
- **Tree canopy cover:** % cover 2025, 0–100 on one teal ramp; values above 100 (the file's codes) left out.
- **Geology:** the Vieques sheet (it also covers Culebra) has only provinces (PROV), no map units, like Mona. A note
  under the picture now says so in both languages; those islands stay grey.
- **Still no picture (5):** Daymet (needs an Earthdata Login account, the project lead's to create), PR GAP (Earth
  Engine only), 3DEP 1 m (same look as 1/3″), Landsat and Sentinel-2 (a composite is a project of its own).

## 2026-12-18 16:50 AST — Homepage photo ribbon «Desde el campo»
- **What:** one row of photos between the Capas box and the footer, at their own shapes (no cropping), scrolled
  sideways by arrows (desktop), swipe, keys or the scroll bar; images load only when near view. Asked for by the
  project lead: "a ribbon row of 4 or 5 fotos". 19 photos by the project lead now; contributors later, through the
  same hand-kept list (`catalog/fotos.yaml`) with a credit and licence per photo.
- **Licence:** all rights reserved (project lead's choice), stated under the ribbon and on Acerca de, and in the
  README, because the repository is MIT and the site text CC BY: the photos are under neither.
- **Location privacy:** all 19 originals carry GPS. The public copies are fresh images with no EXIF, XMP or ICC data
  (checked by the script on every file); the caption says only the municipio (from the photo's own GPS, point in
  the Census outlines) and the year. Two photos have an empty GPS block: no place shown, not guessed. Municipio
  level is far coarser than the generalisation used for sensitive species. Originals moved (project lead's choice)
  from `site/img/fotos/` to `D:\basebiobori_data\raw\fotos\`, so they can never be deployed by mistake.
- **Alt text** in both languages was written from what each photo shows, naming no species; the project lead
  should correct it and may add species names (`species`, shown in italics) where they identified them.
- **Order:** the list's own order, mixed by hand (opening with the frog); newest-first was tried and opened with
  three near-identical mountain views.
- **Rejected:** an auto-playing carousel (moves under the reader, an accessibility problem; WCAG 2.2.2); cropping
  every photo to one shape (cuts the portraits); a lightbox (more code for little gain at this stage).

## 2026-12-18 16:52 AST — Link check covers the Capas layers
- Step 05 now also checks every link of `catalog/layers.yaml`: each layer's url, each access link and each cloud
  file of its clip code (71 links), in the same file and with the same rules as the datasets; rows are named
  `layer:<id>/…`, which step 03 ignores. A layer link is fixed by hand, not by script, like the rest of
  `layers.yaml`.
- First run (2026-12-18): 66 activo, 1 movido (Web Soil Survey → `/app/`, fixed), 4 no comprobable (Daymet's
  three ORNL DOIs answer 403 to scripts, as ORNL does; pubs.usgs.gov timed out, though it served the geology files
  the same day). None dead. The Capas page does not show link states yet; that can come later if links start to fail.

## 2026-12-18 17:53 AST — Open API for AI assistants: static files and llms.txt, no MCP, no server code
- **What:** `site/llms.txt` (a guide for assistants) and `site/api/v1/` (index, datasets JSON/CSV, species,
  species lists, places, gaps, layers, OpenAPI description, checksums), built by new step 15 from what the site
  already serves. A person pastes one sentence into their assistant (box with a copy button on Acerca de / About).
  Plan: `logs/2026-12-18_api_and_ai_plan.md`.
- **No MCP server, local or remote** (project lead: "i dont want to build an mcp, just something to make it easy for
  someone's ai to use"). Replaces the MCP and R2 parts of the 2026-12-05 design proposal.
- **Cost:** none, whatever the traffic. Cloudflare: "Requests to static assets are free and unlimited", no egress
  charges, and only requests that run Worker code count (docs read 2026-12-18). The Worker stays assets-only; CI
  (`.github/scripts/check_site.py`) fails any change that adds `main` or `run_worker_first`. R2 dropped.
- **Sensitive species:** the API shows nothing finer than the site. Species files carry no places (the site's
  species files carry 10 km blocks; the API carries none); place files carry no species; datasets made mostly of
  sensitive species are listed for a place only as `datasets_nearby_10km`. Checked by step 15 and by CI. A test
  assistant pointed out that joining a species' datasets with a place's nearby list says "within ≈ 10 km": that is
  the chosen generalisation (0.1° blocks are the smallest unit), now stated in `llms.txt` as the allowed level.
- **Prompt injection:** `llms.txt` is a guide, not a guard. Third-party text (title, keywords, authors, series) is
  cleaned (HTML, control and invisible characters, lengths) and screened for instruction-like text; a flagged entry
  keeps its id, DOI and licence, its text is withheld and logged for review. Patterns live once, in step 15; CI
  rereads them. Tested: 6 of 6 sample attacks caught, 0 of 7 ordinary titles with words like «instructions»,
  «system», «prior» flagged. Current catalog: 22 cleanings (one zero-width space, HTML entities), 0 withheld.
- **Shape, from two tests with a fresh assistant given only the sentence:** many web tools cut pages at ≈ 100 KB, so
  every lookup file is small (largest 52 KB): species by GBIF key mod 256, datasets by id prefix, one file per place
  with a letter index. Bulk files (datasets.json/.csv) for code. The site's own name index
  (`data/species/names/`) turns a name into a GBIF key, so 61 MB of copies were avoided. First layout rejected:
  each species copied into every name file (89 MB); places grouped by municipio (up to 182 KB).
- **Rejected:** a remote MCP Worker (would count requests; needs a plan check); R2 (bills operations); a server-side
  "ask the catalog" chatbot (already rejected 2026-12-05: it would spend the owner's tokens).

## 2026-12-18 17:56 AST — Open API: municipios for non-sensitive species
- A second test assistant could not answer "is <species> in <place>?", and over-applied the sensitive-species
  rule to refuse. Non-sensitive species now carry `municipios`: the municipios where they have GBIF records (from
  the site's own ≈ 2 km cells, Explorar's rule). That is coarser than what Explorar already shows. Sensitive species
  get no place of any kind, as before; step 15 and CI both check it. `llms.txt` now has a recipe for the question,
  says what `sensitive` means (the draft Wildlife Action Plan names several common bats), and warns that fossil,
  sequence and specimen collections are not sightings.
- Coquí: 77 municipios; Puerto Rican parrot: none.

## 2026-12-18 19:20 AST — El Yunque place: only the forest, not two detached parcels
- PAD-US 4.1 maps "El Yunque National Forest" (USFS) as one feature with 7 parts: the forest (≈ 11,200 ha), four small
  parcels beside it, and two detached parcels 39 and 73 km away (133 ha on the Cayey–Guayama–Salinas line; 37 ha on
  the Florida–Manatí line). PAD-US doesn't say what those two are; not guessed. Kept, they made the «El Yunque» place
  list 13 municipios and take in grid cells on the south coast and the north-central region.
- Step 01 now keeps, for named units only (`PADUS_KEEP_NEAR_MAIN_KM`), the parts within 10 km of the largest part.
  El Yunque: 5 of 7 parts, 169 ha left out; municipios 13 → 8 (Canóvanas, Ceiba, Fajardo, Juncos, Las Piedras,
  Luquillo, Naguabo, Río Grande); grid cells 48 → 44. The left-out parcels stay in their municipios' places.
- **Rejected:** a general rule dropping far-apart parts. Of 164 units, 188 parts lie > 5 km from their unit's main
  body, nearly all real: Boquerón's mangrove tracts, the Culebra refuge, La Cordillera and Caja de Muertos cays,
  Mona's Monito. A general cut would remove cays, and every island has to stay in.

## 2026-12-18 19:20 AST — API checksum fix; GitHub actions on Node 24
- The first site check on main failed: step 15 wrote `datasets.csv` with CRLF, git stored it with LF, so the deployed
  file no longer matched `manifest.json`. Step 15 now writes LF. Live API files were otherwise unaffected.
- `actions/checkout` v4 → v7 and `actions/setup-python` v5 → v7 in both workflows (both run on node24; GitHub had
  warned that Node 20 actions are deprecated).

## 2026-12-21 08:54 AST — S2BIOPHYS added to Capas (26th layer)
- **What:** Specker et al. 2026 (One Earth, doi:10.1016/j.oneear.2026.101932): yearly global maps of effective leaf
  area index (LAIe), FAPAR and FCOVER from Sentinel-2, 2019–2025, with uncertainty. 20 m on Earth Engine only;
  100 m (42 Zenodo records, ≈ 28 GB each) and 1 km (doi:10.5281/zenodo.19366930) as Cloud-Optimized GeoTIFFs.
  CC BY 4.0 on every Zenodo record. Published 2026-12-18, after the layer candidates were reviewed. Asked for by
  the project lead.
- **Coverage, checked** (project lead approved reading the Puerto Rico window, 1.6 MB, of the 2025 LAIe map): Puerto
  Rico 97.6 % of land with a value, Mona 96.8 %, Vieques 93.9 %, Culebra 88.0 %. Desecheo, Monito, Caja de Muertos
  and the smaller cays have no value in any year 2019–2025 (probably tiles not processed; the article doesn't say).
  About 12 % of El Yunque's summits have no 2025 value (clouds).
- **Theme:** `cobertura` (Land cover), not `bosques`: the maps describe all vegetation, not only forest.
- **Picture and clip code:** the 2025 LAIe map at 100 m, read remotely (only the overview or window needed). Other
  variables and years are a file swap, said in the code note.
- **Caveats shown:** near-peak greenness, not a yearly mean; validated only with field data from the US, Europe and
  Australia; cloud gaps; no data on the small islands.

## 2026-12-21 10:26 AST — Capas pictures for Daymet, 3DEP 1 m, Sentinel-2 and Landsat; PR GAP left without one
Updates the 2026-12-18 list of layers still without a picture. The project lead approved the downloads
(2026-12-21: "Yes, all of them") and chose to leave PR GAP without a picture.
- **Daymet:** mean annual rainfall 1991–2020, from Daymet **V4** (1980–2020) annual Zarr on Planetary Computer,
  62 small chunks (1.5 MB). The catalog entry is V4 R1, which Planetary Computer doesn't carry; at this size the two
  versions look alike. The picture's credit says so. Every land cell has all 30 years; 841–3,498 mm a year.
- **3DEP 1 m:** a coverage picture (10 km tile grid), not elevation: at 960 px, 1 m relief would look like the 1/3″
  picture. Tile names come from USGS's public bucket (prd-tnm.s3.amazonaws.com, 10 lidar projects, 217 distinct
  tiles). **Rejected:** The National Map products API, which timed out (504) on every page size tried. A tile
  «x61y200» spans easting 610–620 km and northing 1,990–2,000 km (read from one tile's header); x ≥ 50 is UTM 19N,
  below is 20N. The tiles reach every island, Mona and Desecheo included, but a tile can reach past the lidar's edge,
  so coverage is approximate. Both zones tile the land near 66° W; each grid is drawn on its own side.
- **Sentinel-2 and Landsat:** true-colour medians of 2024–2025 per tile (Sentinel-2 MGRS tile, Landsat path/row): the
  12 clearest scenes (Sentinel-2 < 10 % cloud and < 20 % no-data; Landsat < 20 % cloud), clouds and shadows masked
  with each product's own flags (Sentinel-2 SCL classes 0, 1, 3, 8, 9, 10; Landsat qa_pixel bits 0–4), then tiles
  mosaicked. **Rejected:** a median of 8 scenes without masks (first try): one Sentinel-2 tile came out blank
  (scenes from an orbit grazing the tile) and cloud remnants showed over the east. Every island has data.
  No legend: the picture is the image. Credits name Copernicus and USGS.
- **PR GAP:** no picture. The only public file found is the national GAP Land Cover v2.2 for Puerto Rico
  (ScienceBase 527d09f1e4b0850ea0518313, gap2001lc_v2_2_PR.zip, 10.1 MB); the PRGAP item (560c3b2de4b058f706e5411e)
  is metadata only. The project lead chose not to draw PR GAP from the national file.
- 25 of the 26 layers have a picture.
