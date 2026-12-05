# Puerto Rico Biodiversity Portal — Phase 1: Global databases & aggregators

Checked live on 2026-12-05 by four research passes (APIs and live pages). Counts are
snapshots from the query URLs given; re-run them before publishing anything.
Verification codes: **V** = verified live (API or page) · **S** = search snippet only
(site blocked automated access) · **U** = unverified / inferred.

Scope: Puerto Rico incl. Vieques, Culebra, Mona, Desecheo and PR marine waters.
Principle: the portal **links** to sources (DOIs, APIs, landing pages); it never hosts data.

---

## Headline findings

1. **GBIF is the hub, but don't add sources together.** GBIF has **4,281,650** PR records
   (95.2% with coordinates). eBird (1.89 M) and NOAA reef monitoring (~1.05 M) dominate it,
   and iNaturalist, NMNH, BOLD and GenBank-mined records all reappear inside GBIF.
   The portal needs a *primary source vs. aggregator* flag and must never sum counts across sources.
2. **Coordinate precision is mostly unknown.** Only **9.4%** of GBIF PR records carry
   `coordinateUncertaintyInMeters`, and 1.67 M are flagged `COORDINATE_ROUNDED`. iNaturalist
   is better (86% have `positional_accuracy`). NMNH specimens: only 25% georeferenced.
   → The portal should show "precision unknown" explicitly rather than hide it.
3. **Sensitive-species protection is uneven across sources.**
   - FIA: by law, plot coordinates are fuzzed (≤1 mi) and up to 25% of private plots are swapped.
   - iNaturalist: 41,112 PR observations obscured (9,908 by taxon rule).
   - eBird: sensitive species (incl. *Amazona vittata*) are shown only on ~400 km² grid cells.
   - NEON: excludes rare/threatened/endangered species data from its open licence.
   - **But** USGS NAS, OBIS and NOAA NCRMP (which includes ESA-listed corals) publish exact points.
   → The portal must generalise listed species itself, whatever the source does.
4. **Key PR gaps:**
   - **No GRIIS checklist for Puerto Rico** (GRIIS-US covers only the lower 48, AK and HI).
   - NatureServe has **0 PR subnational ranks**.
   - DRNA Regulation 6766 (2004) threatened species list exists **only as a PDF**.
   - No Caribbean Symbiota herbarium portal; UPR herbaria barely publish to GBIF (UPRRP 234, MAPR 380 records).

   These are opportunities: the portal could become the first machine-readable home for these lists.
5. **Retired or dead sources** (don't link them as live):
   - BISON (offline 2021, replaced by GBIF-US).
   - The legacy iDigBio API (now served via idigbio.gbif.us and the GBIF API).
   - CaribNode (HTTP 410).
   - BioNET Caribbean (no response).
   - NOAA NCRMP PR ERDDAP tables (404; NCEI accessions still resolve).
6. **US federal products often omit or under-serve PR.**
   - C-CAP land cover: PR 2010 only, and no Mona.
   - National GAP viewer: mainland only (PR has its own 2001 GAP land cover).
   - Several Planetary Computer collections are CONUS-only.
7. **Licences:** a link-only design suits the restrictive ones.
   - WDPA, IUCN, WoRMS: no redistribution.
   - TRY: data by request.
   - AmphibiaWeb: CC BY-NC.
   - Amphibian Species of the World: all rights reserved.
   - ForestGEO: request form; PIs become co-authors.

---

## A. Species occurrences — aggregators, collections, citizen science

| Source | Taxa / realm | PR records (2026-12-05) | Coordinates & precision | Sensitive handling | Access · licence | Chk |
|---|---|---|---|---|---|---|
| **GBIF** | All · T/F/M | 4,281,650; 4,075,920 with coords | `coordinateUncertaintyInMeters` in 9.4% | publisher-side (`dataGeneralizations`) | API; **DOI per download**; CC0/BY/BY-NC | V |
| **iNaturalist** (place 6848) | All · T/F/M | 557,274 total; 314,325 research grade; 11,199 spp | `positional_accuracy` in 86% | 41,112 obscured | API; only CC0/BY/BY-NC go to GBIF | V |
| **eBird** (via GBIF "EOD") | Birds | 1,894,898 | no uncertainty field in GBIF copy (U) | sensitive spp → ~400 km² cells | EBD by request; GBIF copy | V |
| **OBIS** | Marine | 742,148 (area 276, incl. USVI); 385,168 in PR bbox | `coordinateUncertaintyInMeters`; QC flags | publisher-side | API; CC0/BY/BY-NC | V |
| **PR Coral Reef Monitoring Program** (DRNA/NOAA, in OBIS) | Benthos, fish, inverts | 74,892 occ., 535 taxa, 1999–2020 | site points | none | OBIS/IPT; CC0 (S) | V |
| **iDigBio** | Specimens | n/a — legacy API retired | via GBIF | via GBIF | idigbio.gbif.us / GBIF API | V |
| **Smithsonian NMNH** | All | 68,350 (in GBIF); 25% with coords | GBIF fields | — | GBIF; CC0 (U) | V |
| **NYBG** (in GBIF) | Plants, fungi | 58,194; 37,010 with coords | GBIF fields | — | GBIF | V |
| **SEINet/SERNEC** (shared Symbiota DB) | Plants | 21,964 | `coordinateUncertaintyInMeters` | Symbiota can hide rare-taxon localities (U) | Symbiota API v2; DwC-A | V |
| **MyCoPortal** | Fungi | 27,835 | same | same | same | V |
| **Bryophyte Portal** | Bryophytes | 21,907 | same | same | same | V |
| **Lichen Portal** | Lichens | 12,289 | same | same | same | V |
| **InvertEBase** | Non-insect inverts | 35,647 | same | same | same | V |
| **Ecdysis** | Arthropods | 535 | same | same | same | V |
| **SCAN** | Arthropods | blocked (403) | — | — | Symbiota | U |
| **UPRM Invertebrate Collection** (in GBIF) | Marine inverts | 6,278; 5,335 with coords | GBIF fields | — | GBIF | V |
| **VertNet** | Vertebrates | API down (500/503) | — | — | flows to GBIF | U |
| **Motus** | Birds, bats, insects (radio tags) | stations at Magueyes, Cabo Rojo, Culebra, Arecibo, La Esperanza, Jobos | receiver points | — | project permissions (U) | S |
| **Movebank** | Tracked animals | login needed | GPS accuracy fields | owner-set | API + Data Repository DOIs (U) | U |
| **USGS Nonindigenous Aquatic Species** | Non-native aquatic | 3,160 records, 137 spp | `latLongAccuracy`, `latLongSource` | none | open JSON API; public domain (U) | V |
| **Christmas Bird Count** | Birds | several PR circles | 15-mi count circles | — | download after ToU | S |
| **Reef Check** | Reef indicators | 49 surveys | site | — | Global Reef Tracker | S |

## B. Genetic / sequence resources

| Source | PR coverage | Notes | Chk |
|---|---|---|---|
| **BOLD** | 26,535 specimens; 2,377 BINs; 1,706 spp | v4/v5 APIs; 23,101 also in GBIF | V |
| **GenBank / NCBI** | 438,837 nuccore (text search "Puerto Rico"[country]); BioSample 61,064; SRA 81,436 | many biomedical; `lat_lon` often missing | V |
| **DNA-derived data in GBIF** (eDNA, metabarcoding) | 226,124 | GBIF DOIs | V |
| **MGnify** | 1,046 samples | microbiome; ENA terms | V |
| **GGBN** | country filter broken | portal live | U |

## C. Structured monitoring & inventory programs

| Source | Taxa / realm | PR coverage | Precision / obscuring | Access · licence | Chk |
|---|---|---|---|---|---|
| **USDA FS FIA** (PR & USVI) | Trees · T | plot count not obtained | **fuzzed ≤1 mi + swapping (by law)**; true coordinates via MTA; SDS currently not processing requests | DataMart bulk | V (policy) |
| **NEON Domain 04** | Multi-taxon · T/F | GUAN 87 products, LAJA 77, CUPE 82, GUIL 87 | **RTE species excluded from open licence** | API, release DOIs; CC BY 4.0; login required from 2026-06-30 | V |
| **Luquillo LTER** (EDI) | Multi-taxon, streams | 205 EDI packages | per dataset | EDI DOIs | V |
| **Luquillo ForestGEO plot** | Trees ≥1 cm | 16 ha, since 1992 | exact stem maps | request form, co-authorship | S |
| **NOAA NCRMP** (PR) | Reef fish, benthos, ESA corals | 2014, 2016–17, 2019, 2021 | site points | NCEI accessions (DOI 10.7289/v5t72frz); ERDDAP removed | V |
| **NMFS SEAMAP-C / Caribbean Reef Fish Survey** | Reef fish | 2009–present | station | no restrictions | S |
| **CariCOOS / Caribbean MBON** | Ocean physics, sargassum | 6 buoys, HF radar, models | station / grid | data download page | V |
| **PR Breeding Bird Survey** | Birds | 44 routes since 1997 | route | unclear whether in national BBS release | S |
| **USGS water data** | Hydrology | 202 real-time sites | exact | open API | V |
| **AGRRA / GCRMN** | Reefs | PR not confirmed / synthesis report only | — | — | U/S |

## D. Conservation status & invasive species lists

| Source | PR coverage | Notes | Chk |
|---|---|---|---|
| **USFWS ECOS** | ~79 ESA-listed spp (51 plants, ~27 animals; ~2023 deck) | ranges by county; live count not obtained (JS-only pages) | S |
| **USFWS critical habitat** | polygons incl. PR | public by design; Federal Register text is the legal boundary; MapServer down today | S |
| **PR DRNA Regulation 6766** (2004) | PR CR/EN/VU categories | PDF only; possibly not revised since 2004 | S |
| **DRNA GIS** (gis.otg.pr.gov) | Critical Wildlife Areas 2005; draft SWAP 2025 PDF | shapefiles | S |
| **IUCN Red List spatial** | global ranges | account; no redistribution | S |
| **NatureServe Explorer** | **0 PR subnational ranks** | G-ranks still apply | V |
| **GRIIS** | **no PR checklist** | gap | V |
| **GISD, EDDMapS, CABI ISC, CITES/Species+, USDA PLANTS** | not reachable today | recheck manually | U |

## E. Traits

All of these need a **name join** to a PR species list unless marked Geo.

| Source | Taxa | Access · licence | Chk |
|---|---|---|---|
| **BIEN** (Geo for occurrences/plots) | Plants (New World) | `BIEN` R pkg; v4.2 | V |
| **TRY** | Plant traits | **request model**; per-dataset licences | V |
| **GRooT** | Root traits | GitHub CSV; cite paper | V |
| **GIFT** (Geo: regional checklists) | Plant checklists + traits | `GIFT` R pkg 1.3.5 | V |
| **BAAD** | Woody allometry | CC0 | V |
| **AVONET** | All birds | figshare; CC BY 4.0 | V |
| **EltonTraits 1.0** | Birds, mammals | figshare | S |
| **AmphiBIO** | Amphibians | CC BY 4.0 | V |
| **TetrapodTraits** | Tetrapods | Zenodo v3.0.1; CC BY 4.0 | V |
| **COMBINE / PanTHERIA** | Mammals | CC BY 4.0 / Wiley terms | V |
| **AnimalTraits** | Terrestrial animals | CC0 | V |
| **FishBase / SeaLifeBase** (Geo: country tables) | Fish / other aquatic | `rfishbase` | V |
| **Coral Trait Database** | Corals, 5,112 spp | licence unstated | V |
| **EOL TraitBank** | All | Zenodo dump | S |
| **GloBI** (biotic interactions) | All | API, `rglobi`; versioned Zenodo DOI | V |
| **Open Traits Network** | registry of trait datasets | link target | V |
| *Low PR value:* AusTraits, FishTraits, European/N. American freshwater invertebrate traits | — | no Caribbean freshwater invertebrate trait DB found (a gap) | — |

## F. Taxonomy backbones & checklists

| Source | Role | Notes | Chk |
|---|---|---|---|
| **Catalogue of Life** (ChecklistBank API) | **Recommended single backbone** | all taxa; CC BY; monthly DOI releases (2026 base 10.48580/dgzzv); GBIF backbone derives from it | V |
| **WCVP / POWO**, **World Flora Online** | Plant authorities | WCVP has TDWG regions (PR code to confirm) | V |
| **WoRMS** | Marine authority | no full redistribution | V |
| **ITIS** | US-centric | jurisdiction field incl. PR (U) | V/S |
| **USDA PLANTS** | PR native/introduced status | site JS-only today | S |
| **Catalogue of Seed Plants of the West Indies** (Acevedo-Rodríguez & Strong) | PR+VI 3,270 taxa, 305 endemic | web only | V/S |
| **Caribherp** | Caribbean herps ~1,077 spp | v3.0 (2025) | S |
| **Amphibian Species of the World / AmphibiaWeb / Reptile Database** | Herp authorities | ASW all rights reserved; AmphibiaWeb BY-NC | V/S |
| **Clements/AviList, Avibase** | Birds | Clements v2025 | S |
| **Mammal Diversity Database** | Mammals | v2.5 (2026), Zenodo DOI | V |
| **Eschmeyer's Catalog of Fishes** | Fishes | web only | V |
| **Index Fungorum / MycoBank** | Fungi | non-commercial | S |

## G. Remote sensing & habitat mapping

| Product | Measures | Res. | Time | PR? | DOI / access | Chk |
|---|---|---|---|---|---|---|
| **MODIS MOD13Q1 / MCD12Q1 v6.1** | NDVI/EVI; land cover | 250 / 500 m | 2000– | yes | 10.5067/MODIS/MOD13Q1.061 | V |
| **Landsat C2 L2** | reflectance, LST | 30 m | 1984– | yes | GEE / Planetary Computer | V |
| **Sentinel-2 L2A / Sentinel-1** | multispectral / SAR | 10 m | 2015–/2014– | yes | GEE / Planetary Computer / CDSE | V |
| **GEDI L2A/B, L4B** | canopy height, structure, biomass | 25 m / 1 km | 2019–2025 | yes | 10.3334/ORNLDAAC/2299 | V |
| **ECOSTRESS** | LST, evapotranspiration | 70 m | 2018– | yes (U) | 10.5067/ECOSTRESS/ECO_L2T_LSTE.002 | V |
| **EMIT** | imaging spectroscopy | 60 m | 2022– | targeted; PR not checked | 10.5067/EMIT/EMITL2ARFL.002 | V/U |
| **PACE OCI**, **Copernicus Marine GlobColour** | ocean colour, chl-a, plankton | 4 km | 2024– / 1997– | yes | 10.5067/PACE/OCI/L3M/OC_BGC/3.2 | V/S |
| **ESA WorldCover**, **Dynamic World** | land cover | 10 m | 2020–21 / 2015– | yes | 10.5281/zenodo.7254221; CC BY | V |
| **Hansen GFC v1.13** | forest loss/gain | 30 m | 2000–2025 | yes | CC BY | V |
| **Global Mangrove Watch** v3 / v4 | mangrove extent | 10–30 m | 1996–2020 | yes (U) | 10.5281/zenodo.6894273 | S |
| **Allen Coral Atlas v2** | reef geomorphic/benthic | 5 m | 2018–20 | yes (U) | 10.5281/zenodo.3833242; CC BY | V |
| **NOAA NCCOS benthic habitat** | benthic polygons | 1 acre MMU | **1999 imagery**; NE PR/Culebra 2013–15 (no download listed) | yes | InPort 39071 | V |
| **NOAA Coral Reef Watch** | SST, Degree Heating Weeks, bleaching | 5 km / 750 m PR | 1985– | PR stations | ERDDAP | V |
| **NOAA C-CAP** | land cover incl. wetlands | 30 m | **2010 only** | **no Mona** | Digital Coast | V |
| **PR GAP land cover** (Gould et al.) | 70 ecological classes | 15 m | ~2001 | yes incl. Mona | GEE `USGS/GAP/PR/2001` | V |
| **LANDFIRE PR/USVI** | veg type, cover, disturbance | 30 m | 2016–2024 | yes | landfire.gov | S |
| **IITF forest maps** (Helmer et al.) | forest groups, biomass, height | 28.5 m | 1980–2008 | yes | 10.2737/RDS-2023-0045 | V |
| **WDPA/OECM** (Protected Planet) | protected areas | vector | monthly | yes | **no redistribution; link only** | V |
| **Key Biodiversity Areas** | KBA polygons | vector | — | U | request form | S |
| **Ocean+ Habitats** | coral, mangrove, seagrass, saltmarsh | various | — | yes | UNEP-WCMC | V |
| **GEO BON EBV portal**, **Map of Life**, **Biodiversity Intactness** | EBVs; species habitat index | various | — | global | various | V/S |
| *Access layers:* Google Earth Engine, Microsoft Planetary Computer (STAC), NASA AppEEARS | — | — | — | — | — | V |

*Ancillary layers spotted for Phase 4:* Daymet PR, Copernicus DEM, JRC Global Surface Water,
FWS National Wetlands Inventory, gNATSGO soils, CRW SST.

---

## Implications for the portal design (for discussion — no decisions taken)

- **Organising axis.** Each source fits one of seven *data types* (A–G above). Each type
  can then be filtered by **taxon group** (CoL backbone), **realm/ecosystem**
  (terrestrial / freshwater / marine; then forest types, reefs, mangroves, etc.) and
  **conservation flag** (ESA, DRNA 6766, IUCN, invasive).
- **Per-source metadata the portal should store** (metadata only, never the records):
  - DOI or landing URL, licence, last-checked date.
  - PR record count with its query URL.
  - % of records with coordinates and % with a stated precision.
  - Sensitive-species policy.
  - Primary vs. aggregator flag.
  - Live / retired status.
- **Sensitive species.** Any map the portal draws (e.g. richness grids built from GBIF)
  must generalise ESA-listed, DRNA 6766 and IUCN CR/EN/VU species to a coarse grid
  (e.g. 10 km or municipality), and never show points.
- **Strategy alignment.** The status/invasives gaps (no GRIIS PR list, no NatureServe PR
  ranks, 6766 PDF only) map directly onto **Kunming-Montreal GBF Targets 4 (species
  recovery) and 6 (invasive species)**. They are good candidates for a "known data gaps"
  page in the strategic plan.

## Needs a manual browser check (blocked or JS-only for automated access)
ECOS live count for PR · FIA PR plot count · PR routes in national BBS · AGRRA PR surveys ·
GISD/EDDMapS/CABI/CITES/USDA PLANTS for PR · SCAN, VertNet, Movebank, GGBN counts ·
Allen Coral Atlas PR tiles · NCCOS southwest PR benthic map · licences for MDD, BIEN, GIFT
data, Coral Trait DB, KBA, Copernicus.
