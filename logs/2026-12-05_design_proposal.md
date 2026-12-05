# base-bio-bori — design proposal (draft for discussion)

Working name: **base-bio-bori** — *Base de Datos de Biodiversidad de Borikén*.
v1 drafted 2026-12-05 13:11 AST. v2 drafted 2026-12-05 after feedback: streamline pages,
design around downloads, AI-ready, add traffic-driving features, gaps are central.
❓ = needs your decision · ⚠️ = needs verification. Decisions taken are in `DECISIONS.md`.

---

## 0. Design principles

1. **One job, done fast.** Choose a place + taxa → get the raw data and its citations.
   Every other feature is secondary and reuses the same index.
2. **Spanish first, bilingual everywhere.**
3. **Link, never host.** Every result points to a DOI or source landing page.
4. **Built for people *and* their AI tools.** Every view has a machine-readable twin.
5. **Data gaps are a headline product**, not a footnote.
6. **Sensitive species are protected by design.** Precise coordinates never enter the
   index, so no page, export or AI tool can leak them.

## 1. Pages: 5 in the menu, everything else in the footer

| Menu (ES) | EN | What it does |
|---|---|---|
| **Explorar** (home) | Explore | Map + list of results + basket + download/cite, all on one screen |
| **Especies** | Species | Search box → species page (generated from one template) |
| **Lugares** | Places | Municipality / protected area / watershed / reef pages (one template) |
| **Vacíos y metas** | Gaps & targets | Data-gap maps + alignment with the global biodiversity targets (strategy use) |
| **Acerca de** | About | One page with anchored sections: what it is, how to cite, methods, team & partners, contribute, FAQ |

**Footer:** Privacidad · Términos y licencias · Política de datos sensibles · Accesibilidad ·
API e IA · GitHub · English. These are short and legally necessary, but out of the way.

Species and place pages are thousands of *generated* pages from **two templates**, so they
add reach without adding complexity.

## 2. The main flow: Explorar → download raw data + citations

1. **Where:** click a municipality, protected area, watershed or reef zone, or draw a shape.
2. **What:** search a taxon name, or tap a chip: aves · plantas · corales · peces ·
   anfibios y reptiles · invertebrados · hongos · **invasoras · amenazadas · endémicas**.
3. **Refine** (collapsed by default): years · data type · coordinate precision ≤ X m ·
   open licence only.
4. **Results:** a dataset list with record count inside the selection, DOI, licence,
   precision badge and date range. Duplicates are already removed (§4).
5. **One "Descargar" panel** with tabs:
   - **Ocurrencias:**
     - "Abrir en GBIF" with the area and taxa filters pre-filled, so the user downloads
       there and gets their own DOI.
     - The same for OBIS.
     - An R/Python download script.
     - Direct links for non-aggregated sources (EDI, NCEI, Dryad, …).
   - **Capas ambientales** (Phase 4): links plus clip-to-my-area scripts (STAC / COG /
     Earth Engine IDs) for climate, elevation, soils, land cover, and so on.
   - **Citas:**
     - A citation pack (BibTeX, RIS, CSL-JSON, formatted APA in ES/EN).
     - The attribution each licence requires.
     - A methods paragraph.
     - How to cite this site's catalog version (Zenodo DOI).
   - **Para IA:** see §3.
6. **Every state is a URL**, so a selection can be shared, bookmarked or handed to an AI.

## 3. AI-ready by design

Most users will work with AI assistants or coding agents. Make that path first-class:

- **"Copiar para IA" button** on every result set. It copies a compact Markdown + JSON
  block containing:
  - the selection;
  - the datasets with DOIs, licences and access routes;
  - the download script and the citation pack;
  - instructions: *cite these DOIs; don't merge duplicate sources; don't infer
    sensitive locations*.

  Pasting it into any assistant gives it everything it needs.
- **Remote MCP server** (a Cloudflare Worker). Users connect their assistant (Claude,
  ChatGPT, etc.) directly. It has read-only tools:
  - `buscar_conjuntos(area, taxa, años)`
  - `obtener_citas(ids)`
  - `receta_descarga(ids, lenguaje)`
  - `ficha_especie(nombre)`
  - `capas_ambientales(area)`
  - `vacios(area, taxa)`

  It returns metadata and DOIs only, never raw records.
- **Static open API:** the catalog, the species list and the grid index as JSON/Parquet
  on Cloudflare R2. Licensed CC0, with an OpenAPI description and stable IDs.
- **`llms.txt`** at the site root, plus a Markdown version of every page, so AI crawlers
  and assistants read clean text.
- **Download scripts written for agents:** self-contained R and Python scripts that an AI
  coding agent can run unchanged. The repo gets an `AGENTS.md` explaining how to use the
  catalog and API.
- **Basket export as an RO-Crate** (a standard package for research objects): data links +
  citations + licences + query, all in one file.
- **schema.org `Dataset` markup** on every page, so datasets appear in Google Dataset Search.

## 4. Catalog workflow: rules, not per-entry reviews (unchanged from v1)

| Tier | Size | Maintained by |
|---|---|---|
| **Sources** (`catalog/sources.yaml`) | ~110 | hand-curated |
| **Datasets** (generated Parquet/JSON) | thousands | harvest script + tested inclusion rules; never hand-edited |
| **Overrides** (`catalog/overrides.yaml`) | tens of lines | the only hand-edited dataset file |

- **Inclusion rules:**
  1. Georeferenced records inside the PR land + EEZ polygon. Datasets without records
     need a footprint that intersects PR plus matching metadata.
  2. A DOI or stable URL.
  3. Not a duplicate.
  4. A known licence. "Unknown" is allowed but flagged.
- **Each manual harvest run gets:** a report of counts and reasons, a short borderline
  queue, and a random audit sample of about 50 entries. Merging the PR accepts the run.
- **Duplicates, dataset level:** one entry per dataset, cited by the original publisher's
  DOI, with other routes listed as `access_routes`. Examples: PRCRMP in OBIS and NCEI;
  iNaturalist in GBIF; eBird in GBIF.
- **Duplicates, record level:** match on `occurrenceID`, on `institutionCode` +
  `catalogNumber`, and on taxon + coordinates + date + recorder. Use GBIF clustering ⚠️.
  Counts come only from the canonical copy.

## 5. The index behind the map

- **What it is:** dataset × grid cell × taxon × years → record count. It is metadata
  about where data exist, not the data.
- **Grid:** equal-area cells or H3 hexagons. ❓ Size: e.g. ~5 km² for open taxa.
- **Sensitive taxa** (ESA, DRNA Reg. 6766, IUCN CR/EN/VU, eBird/iNaturalist sensitive
  lists) are indexed **only** at a coarse level (municipality or ~250 km²).
- **Imprecise records:** a record whose uncertainty is larger than a cell moves to the
  coarser level. A record with no stated precision is shown as "precisión desconocida".
- **Serving:** Parquet/PMTiles on R2, queried in the browser with DuckDB-WASM, so there is
  no server to run.

## 6. Features that drive traffic (secondary uses, same index)

Each reuses the index and the two page templates. None needs a new pipeline.

| Feature | Who it attracts | Why it matters |
|---|---|---|
| **Species pages** | students, naturalists, journalists, search engines | status flags (ESA, 6766, IUCN, invasive, endemic), coarse map, datasets, trait links |
| **Place pages** ("¿Qué vive en Cabo Rojo?") for 78 municipalities, state forests, reserves, watersheds, reefs | mayors, teachers, local press, residents | local pride and local search; a strong source of search traffic |
| **Printable species list for an area** | environmental consultants, NGOs, teachers | consultants need species lists for permit reviews. Carries a disclaimer (not a regulatory determination) and generalised sensitive species |
| **Nuevos registros** — first records for PR, newly detected invasives | press, managers, social media | shareable news; early warning for invasives (GBF Target 6) |
| **Endémicas de Borikén** collection | the public, schools | pride; easy to share |
| **Retos de datos** (gap challenges): each gap links to an iNaturalist project or bioblitz target ("no fungi records here yet") | community scientists, schools | brings people back **and fills the gaps** |
| **Estado de los datos** — yearly scorecard | press, policymakers | a recurring news hook; tracks progress toward targets |
| **Embeddable widgets** (place or species summaries) | municipal and NGO websites | backlinks |

Suggested order: species + place pages + gap challenges first. The others later.

## 7. Vacíos y metas: gaps and the strategic plan

- **Gap maps:** sampling effort, inventory completeness, taxon × ecosystem gaps
  (freshwater invertebrates, fungi, deep reefs, Mona…), and time gaps (areas not
  resurveyed since Hurricane María).
- **Status and list gaps:** no GRIIS checklist for PR, no NatureServe PR ranks, Reg. 6766
  only as a 2004 PDF.
- **Target alignment:** each gap and dataset is tagged to the Kunming-Montreal GBF targets
  (e.g. 3 for 30×30, 4 for species recovery, 6 for invasives, 21 for knowledge).
  Exports are structured so they can feed directly into a Puerto Rico biodiversity
  strategy and a submission to the CBD.
  - **Puerto Rico intends to submit with or without the United States.** The site frames
    this as Puerto Rico's own, self-determined plan.
  - ⚠️ Find out how a submission is formally received: the subnational-governments track,
    RegionsWithNature, partner Parties, or a COP side submission. Also check the current
    NBSAP and national-report templates, so exports match them.

## 8. Privacy policy outline (footer page)

- No accounts, no advertising, no tracking cookies, nothing sold or shared.
- ❓ Analytics: none, or Cloudflare Web Analytics (cookieless, aggregate only).
- Cloudflare processes IP addresses transiently for security and delivery; link to its policy.
- Forms collect only what is typed (name and email optional), with purpose, retention
  period and how to request deletion. Submissions that become GitHub issues are **public**;
  the form says so.
- Selections and baskets live in the URL and the user's browser, not on a server.
- The MCP server and API log no queries beyond Cloudflare's standard transient logs ❓.

## 9. Governance & other important details

- ❓ **Partners and advisory group:** DRNA, UPR, USFS IITF, NOAA, Para la Naturaleza,
  Sociedad Ornitológica Puertorriqueña, data holders.
- Agree the sensitive-data policy with DRNA ❓.
- **CARE principles:** credit data creators prominently.
- **Licences:** MIT for code, CC0 for catalog metadata, CC BY 4.0 for site text.
- **Repository files:** `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `CITATION.cff`, `AGENTS.md`.
- **Low bandwidth and mobile first**, partly usable offline (connectivity after hurricanes).
  Meets WCAG 2.1 AA.

## 10. Suggested technical approach (to confirm)

- **Site:** Quarto (or a lightweight static generator) + MapLibre GL + DuckDB-WASM, hosted
  on Cloudflare Pages. Index files on R2. One Worker for the forms and the MCP server.
- **Pipeline:** R + `targets` (or Python + uv), run manually per phase.
- **Derived files outside the repo** ❓ (e.g. `D:\basebiobori_data\`).
- **Index build:** one GBIF download for PR (≈4.3 M records, with its own DOI cited on
  the site), processed in chunks to fit 8 GB RAM, plus OBIS and other sources.
