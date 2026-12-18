# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "geopandas==1.2.1",
#   "shapely==2.2.0",
#   "pyogrio==0.13.0",
#   "pandas==3.1.2",
#   "pyyaml==6.0.4",
#   "pyproj",
# ]
# ///
# =============================================================================
# 03_screen_datasets.py
# Purpose : Phase 2, step 2 of 2. Turn the raw repository search hits (step 02) into
#           catalog entries by applying the inclusion RULES, not by reviewing records
#           one by one:
#             1. place    does the dataset reach Puerto Rico? (9 nmi zones, gazetteer)
#             2. topic    biodiversity → catalog; environmental → Phase 4 queue; other → out
#             3. dedupe   one entry per dataset, every other copy kept as an access route
#             3b. series  pieces of one work (a paper's supplementary files, an EcoTrends
#                         per-species series) share a series_id; they stay separate entries
#             4. overrides  human rulings from catalog/overrides.yaml win over the rules
#           Anything the rules can't decide goes to a borderline queue; a random audit
#           sample of decided records is drawn for a person to check.
#           No network calls: everything comes from the snapshot on disk.
# Inputs  : D:\basebiobori_data\raw\phase2_repositories\<RUN_LABEL>\  (step 02)
#           D:\basebiobori_data\derived\boundaries\screening_zones.gpkg (step 01)
#           catalog/overrides.yaml                                     (human rulings)
# Outputs : catalog/datasets.jsonl            included entries (metadata only, CC0)
#           D:\basebiobori_data\derived\phase2\<RUN_LABEL>\records_screened.csv
#                                             every hit with every decision and reason
#           D:\basebiobori_data\derived\phase2\<RUN_LABEL>\phase4_queue.csv
#           logs/phase2/<RUN_LABEL>_screening_report.md
#           logs/phase2/<RUN_LABEL>_borderline.csv      for human rulings → overrides.yaml
#           logs/phase2/<RUN_LABEL>_audit_sample.csv    random check of decided records
# Run     : uv run scripts/03_screen_datasets.py
# =============================================================================

# %% ⚙️ Settings
# =============================================================================
RUN_LABEL = "2026-12-05"       # which harvest snapshot to screen
RULES_VERSION = "phase2-rules-5"   # bump when a rule below changes; stored on every entry
                                   # rules-5: tags for the site (taxon groups, data types, flags)
                                   # rules-4: bounding boxes that cross the antimeridian (iNaturalist → global)
                                   # rules-3: GBIF datasets found by coordinates in the PR zone; series_id
                                   # rules-2: GBIF scope «unknown», fossils as biodiversity, «menor» tier
SEED = 20261205                # audit sample: fixed seed so the same sample is drawn on rerun
AUDIT_N_INCLUDED = 40          # audit sample sizes
AUDIT_N_OTHER = 20
GLOBAL_WIDTH_DEG = 60          # a bounding box wider than this is "global" in scope
MENOR_MAX_PR_RECORDS = 10      # «menor» tier: a dataset with this many Puerto Rico records in GBIF or fewer.
                               # Kept in the catalog (still real records), but the site can rank or hide them.
OVERWRITE = True

# Window of the US Caribbean (same as step 02): a box reaching outside it is "regional".
WINDOW = {"w": -68.5, "e": -63.9, "s": 14.9, "n": 21.9}

# Gazetteer. Plain "Puerto Rico" family terms, plus place names unambiguous enough to stand
# alone. Municipio names like Florida, Arroyo, Salinas, Ceiba (a tree genus) or Dorado (a fish)
# are deliberately NOT here: they would match unrelated text.
PR_TERMS = ["puerto rico", "puerto rican", "puertorriqueñ", "puertorrique", "borinquen", "borinquén", "boriken", "borikén"]
PR_PLACES = ["el yunque", "luquillo", "caribbean national forest", "culebra", "vieques", "isla de mona", "mona island",
             "mona passage", "canal de la mona", "desecheo", "caja de muertos", "guánica", "guanica", "la parguera", "cabo rojo",
             "mayagüez", "mayaguez", "río piedras", "rio piedras", "toro negro", "maricao", "guajataca", "carite", "cayo santiago",
             "jobos bay", "bahía de jobos", "arecibo", "aguadilla", "fajardo", "humacao", "guayama", "cordillera central",
             "loíza", "loiza", "lajas", "rincón, pr", "ponce, pr", "san juan, pr", "san juan bay", "bahía de san juan"]
USVI_TERMS = ["virgin islands", "islas vírgenes", "st. croix", "st croix", "saint croix", "st. thomas", "saint thomas",
              "st. john", "saint john", "usvi"]

# Topic vocabularies (word-start stems, English and Spanish). Title + keywords count double.
# "population" is deliberately absent: LTER EcoTrends socio-economic series ("human population",
# "population employment") matched it in the first trial run.
BIO_TERMS = ["species", "taxa", "taxon", "biodivers", "abundance", "occurrence", "vegetation", "plant", "flora",
             "fauna", "seedling", "tree", "pollen",   # pollen (2026-12-17): a pollen sample records the plants of a place (Neotoma)
             "fish", "coral", "reef", "benthic", "benthos", "seagrass", "mangrove", "alga", "macroalga",
             "phytoplankton", "zooplankton", "plankton", "bird", "avian", "insect", "arthropod", "invertebrat", "mollus", "crustace",
             "shrimp", "crab", "snail", "spider", "butterfl", "lepidoptera", "beetle", "coleoptera", "amphibian", "frog", "coqui",
             "coquí", "eleutherodactylus", "reptil", "lizard", "anolis", "snake", "turtle", "mammal", "bats", "rodent", "manatee",
             "dolphin", "whale", "microb", "bacteri", "fungi", "fungal", "lichen", "bryophyt", "moss", "herbari", "specimen",
             "genom", "genetic", "dna", "barcod", "phylogen", "trait", "morpholog", "biomass", "diversity", "invasive",
             "endangered", "threatened species", "ecolog", "larva", "pollinat", "herbivor", "predat", "parasit", "mosquito",
             "litterfall", "leaf litter", "decomposition", "fossil", "paleontolog", "palaeontolog", "paleobio", "fósil", "especie", "peces", "aves", "arrecife", "plantas", "insectos",
             "anfibio", "reptiles", "murciélago", "hongos"]
ENV_TERMS = ["hydrolog", "streamflow", "discharge", "runoff", "precipitation", "rainfall", "temperature", "climat",
             "meteorolog", "weather", "soil", "geolog", "geochem", "sediment", "groundwater", "aquifer", "water quality",
             "water level", "nutrient", "chemistr", "lidar", "elevation", "topograph", "bathymetr", "land cover", "land use",
             "seismic", "earthquake", "geophysic", "aeromagnetic", "magnetic", "gravity", "ocean current", "ctd", "salinity",
             "conductivity", "wave", "tide", "sea level", "landslide", "flood", "hurricane", "erosion", "atmospher", "aerosol",
             "radiation", "evapotranspir", "eddy covariance", "satellite", "remote sensing", "imagery", "lluvia", "suelo", "clima",
             # ship and ocean-physics data (added after the first trial run: cruise records had no topic terms at all)
             "navigation", "underway", "cruise", "oceanograph", "carbon dioxide", "co2", "pco2", "bathythermograph",
             "profiling float", "sonar", "sidescan", "trackline", "seafloor", "multibeam", "magnetometer", "sea surface",
             "ship-based", "mooring", "current meter"]
OUT_TERMS = ["election", "voter", "congress", "household", "income", "poverty", "economic", "economy", "employment", "labor",
             "health", "medical", "patient", "covid", "hospital", "education", "school", "student", "crime", "police",
             "archaeolog", "archeolog", "historic", "language", "linguist", "music", "religio", "opinion", "respondent",
             "tourism", "electricity", "housing", "political", "ipums", "icpsr", "census of population", "salud", "elecciones",
             "economía", "educación", "vivienda",
             # census geography files (added after the first trial run)
             "census tract", "urbanized area", "congressional district", "block group", "zip code", "zcta", "public use microdata",
             # LTER EcoTrends socio-economic series ("Naguabo County, PR (FIPS 72103), study of farmland acres")
             "fips", "farmland", "per capita", "socioeconomic", "socio-economic", "human population"]
# Known ancillary products whose abstracts are full of biology words but which are Phase 4 layers.
# Matched against the title (lowercase). Found in the first trial run: PAD-US alone had 155 copies.
PHASE4_TITLES = ["protected areas database", "hf radar", "surface ocean velocities", "mineral operations"]
SOCIAL_SUBJECTS = {"Social Sciences", "Arts and Humanities", "Law", "Business and Management"}   # Dataverse subjects

# Which copy is the dataset's "home" when the same dataset sits in several repositories:
# the original publisher repository first, aggregators last.
# The Forest Service archive and Neotoma are the original publishers of theirs. Other DataCite repositories («datacite»)
# come last, so a dataset already in the catalog keeps its home and its entry_id (2026-12-17).
# Neotoma's API gives no licence per dataset; its Data Use and Embargo Policy (v.2025, approved by the Neotoma
# Leadership Council 2025-03-27, https://www.neotomadb.org/data/data-use-and-embargo-policy, read 2026-12-18) puts
# all its data under CC BY 4.0, citing Neotoma, the constituent database and the original investigators.
NEOTOMA_LICENCE = "CC-BY-4.0"
HOME_PRIORITY = ["pangaea", "dryad", "zenodo", "figshare", "mendeley", "usfs_rda", "neotoma", "dataverse", "dataone", "gbif", "obis", "datacite"]

# %% 📁 Paths (anchored to the project root)
# =============================================================================
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = Path(r"D:\basebiobori_data\raw\phase2_repositories") / RUN_LABEL
ZONES = Path(r"D:\basebiobori_data\derived\boundaries\screening_zones.gpkg")
DERIVED_DIR = Path(r"D:\basebiobori_data\derived\phase2") / RUN_LABEL
OVERRIDES = PROJECT_ROOT / "catalog" / "overrides.yaml"
OUT_CATALOG = PROJECT_ROOT / "catalog" / "datasets.jsonl"
LOG_DIR = PROJECT_ROOT / "logs" / "phase2"
OUT_REPORT = LOG_DIR / f"{RUN_LABEL}_screening_report.md"
OUT_BORDERLINE = LOG_DIR / f"{RUN_LABEL}_borderline.csv"
OUT_AUDIT = LOG_DIR / f"{RUN_LABEL}_audit_sample.csv"
# Licences read from each home record's own metadata by step 04 (DataONE, Dataverse: their
# search results carry none). Optional: absent on the first run; rerun 03 after 04.
LICENCES = DERIVED_DIR / "licences.csv"
# Link checks by step 05 (history, beside the raw data). The newest checks_<date>.csv is used.
LINK_CHECKS_DIR = Path(r"D:\basebiobori_data\link_checks")

# %% 1. Load every repository's hits into one common table
# =============================================================================
import hashlib
import json
import os
import re
from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo

import geopandas as gpd
import pandas as pd
import shapely
import yaml


def now() -> str:
    return datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%Y-%m-%d %H:%M:%S %Z")


def as_text(v) -> str:
    """Lists and None become plain text; NA stays empty (and is tested as missing, not as '')."""
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ""
    if isinstance(v, (list, tuple)):
        return "; ".join(as_text(x) for x in v if as_text(x))
    if isinstance(v, dict):
        return as_text(v.get("name") or v.get("title") or v.get("id") or "")
    return str(v).strip()


DOI_RE = re.compile(r"10\.\d{4,9}/[^\s\"'<>]+", re.I)


def norm_doi(v) -> str | None:
    """'doi:10.5061/Dryad.X', 'https://doi.org/10.5061/dryad.x' → '10.5061/dryad.x'."""
    m = DOI_RE.search(as_text(v))
    return m.group(0).rstrip(".,;)").lower() if m else None


def has(v) -> bool:
    """True only for a real value. pandas stores missing text as NaN, and NaN is truthy in Python."""
    return v is not None and not (isinstance(v, float) and pd.isna(v)) and v != ""


def num(v) -> float | None:
    try:
        x = float(v)
        return x if pd.notna(x) else None
    except (TypeError, ValueError):
        return None


def licence_label(v) -> str | None:
    """Map a licence URL or code to a short label. Unknown text is kept verbatim, never guessed."""
    t = as_text(v).lower()
    if not t:
        return None
    if "publicdomain/zero" in t or "cc0" in t or "cc-zero" in t or "waived all rights" in t:   # «cc-zero»: Zenodo's id
        return "CC0-1.0"
    m = re.search(r"licenses/(by(?:-nc)?(?:-sa|-nd)?)/(\d\.\d)", t) or re.search(r"cc-(by(?:-nc)?(?:-sa|-nd)?)-(\d\.\d)", t)
    if m:
        return f"CC-{m.group(1).upper()}-{m.group(2)}"
    # OBIS/IPT wording: «licensed under a Creative Commons Attribution Non Commercial (CC-BY-NC) 4.0 License».
    # The words decide, not the code in brackets (one dataset prints «Non Commercial (CC-BY)»).
    m = re.search(r"creative commons attribution(?P<nc>[ -]non[ -]?commercial)?[^0-9]{0,40}?(?P<v>\d\.\d)", t)
    if m:
        return f"CC-BY{'-NC' if m['nc'] else ''}-{m['v']}"
    return as_text(v)[:120]


def pages(repo: str):
    for p in sorted((RAW_DIR / repo).glob("page_*.json")):
        yield json.loads(p.read_bytes())


rows = []

# DataONE: ids are DOIs, EDI package URLs, NEON package ids, UUIDs or hashes.
for j in pages("dataone"):
    for r in j["response"]["docs"]:
        rid = r["id"]
        edi = re.search(r"/eml/([a-z0-9-]+)/(\d+)/\d+", rid)                  # EDI: scope/identifier/revision
        neon = re.match(r"NEON\.D\d+\.([A-Z]+)\.(DP\d\.\d{5}\.\d{3})", rid)   # NEON: site + data product
        rows.append(dict(
            repo="dataone", source_id=rid, member_node=as_text(r.get("authoritativeMN")).replace("urn:node:", ""),
            doi=norm_doi(rid) or norm_doi(r.get("seriesId")),
            url=f"https://search.dataone.org/view/{rid}",
            title=as_text(r.get("title")), abstract=as_text(r.get("abstract")), keywords=as_text(r.get("keywords")),
            authors=as_text(r.get("origin")) or as_text(r.get("author")), subjects="",
            published=as_text(r.get("datePublished") or r.get("pubDate"))[:10],
            begin=as_text(r.get("beginDate"))[:10], end=as_text(r.get("endDate"))[:10],
            w=num(r.get("westBoundCoord")), s=num(r.get("southBoundCoord")), e=num(r.get("eastBoundCoord")), n=num(r.get("northBoundCoord")),
            licence=None,   # DataONE's index has no licence field: NA until read from the dataset's own metadata
            edi_key=f"{edi.group(1)}.{edi.group(2)}" if edi else None,
            neon_key=neon.group(2) if neon else None, neon_site=neon.group(1) if neon else None,
            gbif_key=None, pr_records=None))

# Harvard Dataverse: search results carry no extent and no licence.
for j in pages("dataverse"):
    for r in j["data"]["items"]:
        rows.append(dict(
            repo="dataverse", source_id=r.get("global_id"), member_node=as_text(r.get("name_of_dataverse")),
            doi=norm_doi(r.get("global_id")), url=r.get("url"),
            title=as_text(r.get("name")), abstract=as_text(r.get("description")), keywords=as_text(r.get("keywords")),
            authors=as_text(r.get("authors")), subjects=as_text(r.get("subjects")),
            published=as_text(r.get("published_at"))[:10], begin="", end="",
            w=None, s=None, e=None, n=None, licence=None, edi_key=None, neon_key=None, neon_site=None, gbif_key=None, pr_records=None))

# Zenodo (latest versions).
for j in pages("zenodo"):
    for r in j["hits"]["hits"]:
        m = r.get("metadata", {})
        rows.append(dict(
            repo="zenodo", source_id=str(r["id"]), member_node=as_text(m.get("communities")),
            doi=norm_doi(r.get("doi")), url=r.get("links", {}).get("self_html") or r.get("doi_url"),
            title=as_text(m.get("title")), abstract=re.sub(r"<[^>]+>", " ", as_text(m.get("description"))),
            keywords=as_text(m.get("keywords")), authors=as_text([c.get("name") for c in m.get("creators", [])]), subjects="",
            published=as_text(m.get("publication_date"))[:10], begin="", end="",
            w=None, s=None, e=None, n=None, licence=licence_label(m.get("license", {}).get("id") if isinstance(m.get("license"), dict) else m.get("license")),
            edi_key=None, neon_key=None, neon_site=None, gbif_key=None, pr_records=None))

# Dryad.
for j in pages("dryad"):
    for r in j.get("_embedded", {}).get("stash:datasets", []):
        rows.append(dict(
            repo="dryad", source_id=r.get("identifier"), member_node="",
            doi=norm_doi(r.get("identifier")), url=r.get("sharingLink") or f"https://doi.org/{norm_doi(r.get('identifier'))}",
            title=as_text(r.get("title")), abstract=re.sub(r"<[^>]+>", " ", as_text(r.get("abstract"))),
            keywords=as_text(r.get("keywords")), authors=as_text([f"{a.get('firstName', '')} {a.get('lastName', '')}".strip() for a in r.get("authors", [])]),
            subjects=as_text(r.get("fieldOfScience")), published=as_text(r.get("publicationDate"))[:10], begin="", end="",
            w=None, s=None, e=None, n=None, licence=licence_label(r.get("license")),
            edi_key=None, neon_key=None, neon_site=None, gbif_key=None, pr_records=None))

# PANGAEA: title, keywords and licence come from the record's metadata XML.
for j in pages("pangaea"):
    for h in j["hits"]["hits"]:
        r, x = h["_source"], h["_source"].get("xml", "")
        # Tags may carry attributes (<md:license id="license101">): the first trial missed every PANGAEA licence.
        tag = lambda t: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", (re.search(fr"<md:{t}(?:\s[^>]*)?>(.*?)</md:{t}>", x, re.S) or [None, ""])[1])).strip()
        rows.append(dict(
            repo="pangaea", source_id=h["_id"], member_node="",
            doi=norm_doi(r.get("URI")), url=r.get("URI"),
            title=tag("title"), abstract=tag("abstract"), keywords=as_text(r.get("techKeyword")), authors=as_text(r.get("agg-author")),
            subjects="", published=as_text(r.get("sp-doiRegistrationDate"))[:10],
            begin=as_text(r.get("minDateTime"))[:10], end=as_text(r.get("maxDateTime"))[:10],
            w=num(r.get("westBoundLongitude")), s=num(r.get("southBoundLatitude")), e=num(r.get("eastBoundLongitude")), n=num(r.get("northBoundLatitude")),
            licence=licence_label(tag("license")), edi_key=None, neon_key=None, neon_site=None, gbif_key=None, pr_records=None))

# DataCite (decisions 2026-12-17): every repository that registers dataset DOIs there, except GBIF's and those searched
# directly. figshare and Mendeley Data keep their own names; any other repository is «datacite» with its publisher as the
# member node, as DataONE rows carry theirs. Versions: many repositories give each version its own DOI beside the DOI of
# the whole work (DataCite «IsVersionOf»; figshare «….v2», Mendeley «….2»). One row per work: the version-free DOI's
# record when DataCite has it, else the newest version. EDI records carry their package id, so they meet their DataONE
# copies by EDI key (section 5); titles alone never merge anything.
DATACITE_REPO = {"figshare.ars": "figshare", "bl.mendeley": "mendeley"}
works = {}
for j in pages("datacite"):
    for x in j["data"]:
        a, doi = x["attributes"], x["id"].lower()
        parent_ = next((r["relatedIdentifier"].lower() for r in a.get("relatedIdentifiers") or []
                        if r.get("relationType") == "IsVersionOf" and r.get("relatedIdentifierType") == "DOI" and r.get("relatedIdentifier")), None)
        base = parent_ or (re.sub(r"\.v\d+$", "", doi) if doi.startswith("10.6084/") else re.sub(r"^(10\.17632/[a-z0-9]+)\.\d+$", r"\1", doi))
        ver = 0 if doi == base else (a.get("published") or a.get("created") or "")   # 0 = the work's own record, else newest wins
        if base not in works or ver == 0 or (works[base][0] != 0 and str(ver) > str(works[base][0])):
            works[base] = (ver, x)
# Some repositories (Ag Data Commons, NGEE-Tropics, USGS «Deprecated» releases) mint a new DOI per version without
# linking it. Inside ONE repository, records with the same title and the same creators are taken as versions of one
# work: the newest is kept. Across repositories titles still merge nothing (section 5).
same = {}
for base, (ver, x) in works.items():
    a = x["attributes"]
    k = (x["relationships"]["client"]["data"]["id"],
         re.sub(r"\W+", " ", re.sub(r"\((ver\. [^)]*|deprecated[^)]*)\)", "", as_text([t.get("title") for t in a.get("titles", [])][:1]), flags=re.I).lower()).strip(),
         as_text(sorted(c.get("name") or "" for c in a.get("creators", []))))
    if k not in same or str(a.get("published") or a.get("created") or "") > str(same[k][1]):
        same[k] = (base, a.get("published") or a.get("created") or "")
n_works = len(works)
works = {b: works[b] for b, _ in same.values()}
print(f"{now()} 📚 DataCite: {n_works - len(works):,} unlinked versions folded by repository + title + creators")
num_ = lambda v: num(v) if v not in (None, "") else None
for base, (ver, x) in sorted(works.items()):
    a = x["attributes"]
    client = x["relationships"]["client"]["data"]["id"]
    rights = a.get("rightsList") or []
    lic = next((r.get("rightsIdentifier") for r in rights if r.get("rightsIdentifier")), None) or \
          next((r.get("rightsUri") for r in rights if "creativecommons" in (r.get("rightsUri") or "")), None)
    # Extent: the box around every DataCite geoLocation box and point (numbers may come as text); none = NA.
    xs, ys = [], []
    for g in a.get("geoLocations") or []:
        b, pt = g.get("geoLocationBox") or {}, g.get("geoLocationPoint") or {}
        if all(num_(b.get(k)) is not None for k in ("westBoundLongitude", "eastBoundLongitude", "southBoundLatitude", "northBoundLatitude")):
            xs += [num_(b["westBoundLongitude"]), num_(b["eastBoundLongitude"])]; ys += [num_(b["southBoundLatitude"]), num_(b["northBoundLatitude"])]
        if num_(pt.get("pointLongitude")) is not None and num_(pt.get("pointLatitude")) is not None:
            xs.append(num_(pt["pointLongitude"])); ys.append(num_(pt["pointLatitude"]))
    pub = a.get("publisher")
    pub = pub.get("name") if isinstance(pub, dict) else pub
    edi = re.search(r"packageid=([a-z0-9-]+)\.(\d+)\.\d+", a.get("url") or "") if client == "edi.edi" else None
    rows.append(dict(
        repo=DATACITE_REPO.get(client, "datacite"), source_id=base, member_node=as_text(pub),
        doi=base, url=a.get("url") or f"https://doi.org/{base}",
        title=re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", as_text([t.get("title") for t in a.get("titles", [])][:1]))).strip(),   # titles may carry <b>, <i>
        abstract=re.sub(r"<[^>]+>", " ", as_text([d.get("description") for d in a.get("descriptions", []) if d.get("descriptionType") == "Abstract"])),
        keywords=as_text([k.get("subject") for k in a.get("subjects", [])]), authors=as_text([c.get("name") for c in a.get("creators", [])]),
        subjects="", published=as_text(a.get("published") or a.get("publicationYear"))[:10], begin="", end="",
        w=min(xs) if xs else None, s=min(ys) if ys else None, e=max(xs) if xs else None, n=max(ys) if ys else None,
        licence=licence_label(lic), edi_key=f"{edi.group(1)}.{edi.group(2)}" if edi else None,
        neon_key=None, neon_site=None, gbif_key=None, pr_records=None))
print(f"{now()} 📚 DataCite: {sum(len(j['data']) for j in pages('datacite')):,} DOIs → {len(works):,} works (versions folded)")

# USDA Forest Service Research Data Archive, through Crossref (its DOIs are Crossref's). No extents in Crossref.
for j in pages("usfs_rda"):
    for x in j["message"]["items"]:
        issued = ((x.get("issued") or {}).get("date-parts") or [[None]])[0]
        rows.append(dict(
            repo="usfs_rda", source_id=x["DOI"].lower(), member_node="", doi=norm_doi(x["DOI"]),
            url=((x.get("resource") or {}).get("primary") or {}).get("URL") or x.get("URL"),
            title=as_text((x.get("title") or [""])[:1]), abstract=re.sub(r"<[^>]+>", " ", as_text(x.get("abstract"))),
            keywords=as_text(x.get("subject")), authors=as_text([f"{a.get('given', '')} {a.get('family', '')}".strip() or a.get("name") for a in x.get("author", [])]),
            subjects="", published="-".join(f"{v:02d}" for v in issued if v) if issued and issued[0] else as_text((x.get("created") or {}).get("date-time"))[:10],
            begin="", end="", w=None, s=None, e=None, n=None,
            licence=licence_label(as_text([l.get("URL") for l in x.get("license", [])][:1])),
            edi_key=None, neon_key=None, neon_site=None, gbif_key=None, pr_records=None))

# Neotoma: one row per dataset. Neotoma datasets have no title of their own; the row's title is built from the
# record's site name, dataset type and dataset id, the way Neotoma Explorer names them. The site's point is the extent.
for j in pages("neotoma"):
    for x in j["data"]:
        st = x["site"]
        pt = json.loads(st["geography"]) if st.get("geography") else {}
        lon, lat = (pt.get("coordinates") or [None, None])[:2] if pt.get("type") == "Point" else (None, None)
        for ds in st.get("datasets", []):
            dois = ds.get("doi") or []
            rows.append(dict(
                repo="neotoma", source_id=str(ds["datasetid"]), member_node=as_text(ds.get("database")),
                doi=norm_doi(dois[0]) if dois else None, url=f"https://data.neotomadb.org/{ds['datasetid']}",
                title=f"{st.get('sitename')}: {ds.get('datasettype')} (Neotoma dataset {ds['datasetid']})",
                abstract=as_text([st.get("sitedescription"), st.get("collectionunit"), ds.get("database")]),   # placed by its point, not by text
                keywords=as_text(ds.get("datasettype")), authors=as_text([c.get("contactname") for c in ds.get("datasetpi") or []]),
                subjects="", published="", begin="", end="",
                w=lon, s=lat, e=lon, n=lat, licence=None,   # Neotoma's API gives no licence per dataset: NA, never guessed
                edi_key=None, neon_key=None, neon_site=None, gbif_key=None, pr_records=None))

# GBIF reference list: facet pages give dataset keys + Puerto Rico record counts; registry records give the rest.
gbif_counts = {c["name"]: c["count"] for j in pages("gbif") for c in (j["facets"][0]["counts"] if j.get("facets") else [])}
# Second list (decision 2026-12-05): datasets with occurrence COORDINATES inside the PR zone, whatever
# their country code. A dataset in either list is a GBIF candidate; each count stays NA when absent.
gbif_geo_counts = {c["name"]: c["count"] for j in pages("gbif_geo") for c in (j["facets"][0]["counts"] if j.get("facets") else [])}
geo_only = set(gbif_geo_counts) - set(gbif_counts)
print(f"{now()} 📌 GBIF: {len(gbif_counts):,} datasets by country = PR, {len(gbif_geo_counts):,} by coordinates in the PR zone, "
      f"{len(geo_only):,} only by coordinates")
gbif_alias = {}   # gbif key → extra keys (DOIs and EDI packages named in its identifiers)
for key in sorted(set(gbif_counts) | set(gbif_geo_counts)):
    count = gbif_counts.get(key)   # None = not in the country = PR list
    f = RAW_DIR / "gbif" / "datasets" / f"{key}.json"
    r = json.loads(f.read_bytes()) if f.exists() else {}
    if not r:
        print(f"{now()} ⚠️  no registry record on disk for GBIF dataset {key}; kept with NA metadata")
    blob = json.dumps(r.get("identifiers", [])) + " " + json.dumps(r.get("alternateIdentifiers", []))
    gbif_alias[key] = {f"doi:{d}" for d in {norm_doi(m) for m in DOI_RE.findall(blob)} if d} | \
                      {f"edi:{m.group(1)}.{m.group(2)}" for m in re.finditer(r"(knb-lter-[a-z]+|edi)[./](\d+)", blob)}
    boxes = [g.get("boundingBox") for g in r.get("geographicCoverages", []) if g.get("boundingBox")]
    glob_ = any(b.get("globalCoverage") for b in boxes)
    b = boxes[0] if boxes and not glob_ else None
    rows.append(dict(
        repo="gbif", source_id=key, member_node=as_text(r.get("publishingOrganizationKey")),
        doi=norm_doi(r.get("doi")), url=f"https://www.gbif.org/dataset/{key}",
        title=as_text(r.get("title")), abstract=as_text(r.get("description")),
        keywords=as_text([k for kc in r.get("keywordCollections", []) for k in kc.get("keywords", [])]),
        authors=as_text([f"{c.get('firstName', '')} {c.get('lastName', '')}".strip() or c.get("organization") for c in r.get("contacts", [])[:5]]),
        subjects=as_text(r.get("type")), published=as_text(r.get("pubDate") or r.get("created"))[:10], begin="", end="",
        taxa=as_text([c.get("scientificName") for tc in r.get("taxonomicCoverages", []) for c in tc.get("coverages", [])]),
        w=num(b.get("minLongitude")) if b else (-180 if glob_ else None), s=num(b.get("minLatitude")) if b else (-90 if glob_ else None),
        e=num(b.get("maxLongitude")) if b else (180 if glob_ else None), n=num(b.get("maxLatitude")) if b else (90 if glob_ else None),
        licence=licence_label(r.get("license")), edi_key=None, neon_key=None, neon_site=None, gbif_key=key, pr_records=count,
        pr_geo_records=gbif_geo_counts.get(key)))

# OBIS reference list (area 276 = PR + USVI): extent is a WKT polygon; gbif_uuid links to GBIF.
for j in pages("obis"):
    for r in j["results"]:
        ext = shapely.from_wkt(r["extent"]) if r.get("extent") else None
        bx = ext.bounds if ext is not None and not ext.is_empty else (None,) * 4
        rows.append(dict(
            repo="obis", source_id=r["id"], member_node=as_text([i.get("name") for i in r.get("institutes") or []]),
            doi=norm_doi(r.get("citation_id")), url=f"https://obis.org/dataset/{r['id']}",
            title=as_text(r.get("title")), abstract=as_text(r.get("abstract")), keywords=as_text(r.get("keywords")),
            authors=as_text(r.get("citation")), subjects="", published=as_text(r.get("published"))[:10], begin="", end="",
            w=bx[0], s=bx[1], e=bx[2], n=bx[3], licence=licence_label(r.get("intellectualrights")),
            edi_key=None, neon_key=None, neon_site=None, gbif_key=r.get("gbif_uuid"), pr_records=None))

df = pd.DataFrame(rows)
# A few repositories publish south and north the wrong way round (s > n: worldwide GBIF datasets as s = 90, n = -90;
# a USGS dataset as s = 18.80, n = 17.52). The intent is never in doubt, so s and n are swapped back and the entry's
# extent_status says so («bbox_swapped»), keeping the change visible (DECISIONS 2026-12-17 22:40).
swapped = df["s"].notna() & df["n"].notna() & (df["s"] > df["n"])
df.loc[swapped, ["s", "n"]] = df.loc[swapped, ["n", "s"]].to_numpy()
print(f"{now()} ↕️  {swapped.sum()} hits with south above north as published: s and n swapped back")
print(f"{now()} 📥 {len(df):,} hits loaded: " + ", ".join(f"{k} {v:,}" for k, v in df["repo"].value_counts().items()))
print(f"{now()} 🕳️  NA counts: DOI {df['doi'].isna().sum():,} | extent {df['w'].isna().sum():,} | licence {df['licence'].isna().sum():,}")

# %% 2. Place: does the dataset reach Puerto Rico?
# =============================================================================
zones = {layer: gpd.read_file(ZONES, layer=layer).geometry.iloc[0] for layer in ["pr_zone", "usvi_zone", "us_caribbean_eez"]}
print(f"{now()} 🗺️  zones loaded (EPSG:4326): {', '.join(zones)}")


def matches(text: str, terms: list[str]) -> list[str]:
    t = text.lower()
    return [k for k in terms if re.search(r"(?<![a-záéíóúñü])" + re.escape(k), t)]


def box_of(r) -> tuple:
    """Bounding box → (geometry, width in degrees of longitude, reaches outside WINDOW).
    A west edge greater than the east edge means one of two things (19 hits, 2026-12-05):
      - west ≥ 0 > east: the box CROSSES THE ANTIMERIDIAN and runs east from w round to e.
        iNaturalist's GBIF box (0 → −0.0000002) is the whole globe; the US Hydrologic Units
        (170.9 → −66.9) run from the Aleutians to Maine. Width = 360 − (w − e).
      - both on the same side of 0: the edges were swapped by the publisher (two small Puerto
        Rico boxes, −65.2 → −65.6). Read as min/max."""
    s_, n_ = min(r.s, r.n), max(r.s, r.n)
    if r.w > r.e and r.w >= 0 > r.e:
        geom = shapely.union(shapely.box(r.w, s_, 180, n_), shapely.box(-180, s_, r.e, n_))
        return geom, 360 - (r.w - r.e), True
    w_, e_ = min(r.w, r.e), max(r.w, r.e)
    geom = shapely.box(w_, s_, e_, n_) if (w_ != e_ or s_ != n_) else shapely.Point(w_, s_)
    return geom, e_ - w_, (w_ < WINDOW["w"] or e_ > WINDOW["e"] or s_ < WINDOW["s"] or n_ > WINDOW["n"])


def place(r) -> tuple[str, str, str]:
    """→ (decision, scope, reason). decision: in | out | borderline. scope: puerto_rico | regional | global | unknown | ''."""
    head = f"{r.title} {r.keywords}"
    pr_head = matches(head, PR_TERMS + PR_PLACES)
    pr_body = matches(r.abstract, PR_TERMS + PR_PLACES)
    vi_any = matches(f"{head} {r.abstract}", USVI_TERMS)
    if r.repo == "gbif":   # selected by GBIF itself: records with country = PR, or coordinates in the PR zone
        why = "GBIF: " + "; ".join(
            ([f"{int(r.pr_records):,} records with country = PR"] if pd.notna(r.pr_records) else []) +
            ([f"{int(r.pr_geo_records):,} records with coordinates in the Puerto Rico zone"] if pd.notna(r.pr_geo_records) else []))
        if pd.notna(r.w) and pd.notna(r.e) and pd.notna(r.s) and pd.notna(r.n):
            geom, width, box_out = box_of(r)
            if width > GLOBAL_WIDTH_DEG:
                return "in", "global", why + " in a global dataset"
            return "in", "regional" if (box_out or geom.intersects(zones["usvi_zone"])) else "puerto_rico", why
        # No extent. Most of these are museum and herbarium collections from around the world
        # that hold a few Puerto Rico specimens (audit sample 2026-12-05: 14 of 40 included
        # entries were mislabelled puerto_rico this way). Only the title/keywords can narrow it.
        if pr_head:
            return "in", "regional" if vi_any else "puerto_rico", why + f"; no extent; title/keywords name {pr_head[0]!r}"
        return "in", "unknown", why + "; no extent and no Puerto Rico place in the title, so the dataset's reach is unknown"
    if pd.notna(r.w) and pd.notna(r.e) and pd.notna(r.s) and pd.notna(r.n):
        geom, width, box_out = box_of(r)
        in_pr, in_vi, in_eez = geom.intersects(zones["pr_zone"]), geom.intersects(zones["usvi_zone"]), geom.intersects(zones["us_caribbean_eez"])
        wide = width > GLOBAL_WIDTH_DEG
        # A global extent covers Puerto Rico trivially (e.g. PAD-US, world ocean products). From a
        # repository that is not evidence of Puerto Rico data unless the title/keywords say so.
        # OBIS is different: it was selected because it holds records in area 276.
        if in_pr and wide and r.repo != "obis" and not pr_head:
            return "out", "", "global extent; Puerto Rico not named in title/keywords"
        if in_pr:
            scope = "global" if wide else "regional" if (in_vi or box_out) else "puerto_rico"
            return "in", scope, "extent reaches the Puerto Rico zone" + (" and the USVI zone" if in_vi else "")
        if in_vi:
            return ("borderline", "", "extent reaches only the USVI zone, but the title/keywords name Puerto Rico") if pr_head \
                else ("out", "", "extent reaches only the USVI zone")
        if in_eez:
            return "borderline", "", "extent is offshore US Caribbean waters, beyond 9 nmi of any island"
        return ("borderline", "", "extent misses Puerto Rico, but the title/keywords name it") if pr_head \
            else ("out", "", "extent misses Puerto Rico and its waters")
    # No extent: decide from the text. Missing extent stays "unknown"; it is never assumed.
    if pr_head:
        return "in", "regional" if vi_any else "puerto_rico", f"no extent; title/keywords name {pr_head[0]!r}"
    if pr_body:
        return "borderline", "", f"no extent; only the abstract names {pr_body[0]!r}"
    return "out", "", "no extent and no Puerto Rico place named"


df[["place", "scope", "place_reason"]] = df.apply(lambda r: pd.Series(place(r)), axis=1)
df["extent_status"] = df["w"].notna().map({True: "bbox", False: "unknown"})
df.loc[swapped, "extent_status"] = "bbox_swapped"   # a bbox, with s and n swapped back from the published order
print(f"{now()} 📍 place: " + ", ".join(f"{k} {v:,}" for k, v in df["place"].value_counts().items()))

# %% 3. Topic: biodiversity → catalog; environmental → Phase 4 queue; other → out
# =============================================================================
def score(r, terms: list[str]) -> tuple[int, list[str]]:
    head, body = matches(f"{r.title} {r.keywords}", terms), matches(r.abstract, terms)
    return 2 * len(head) + len(set(body) - set(head)), sorted(set(head) | set(body))


def topic(r) -> tuple[str, str]:
    if r.repo in ("gbif", "obis"):
        return "biodiversity", "occurrence or checklist data in GBIF/OBIS"
    named = [p for p in PHASE4_TITLES if p in r.title.lower()]
    if named:
        return "phase4", f"known ancillary product: {named[0]}"
    (b, bt), (e, et), (o, ot) = score(r, BIO_TERMS), score(r, ENV_TERMS), score(r, OUT_TERMS)
    subj = {x.strip() for x in r.subjects.split(";") if x.strip()}
    if subj and subj <= SOCIAL_SUBJECTS and b < 3:
        return "out", f"Dataverse subject {', '.join(sorted(subj))}"
    if b >= 3 and b >= e:
        return "biodiversity", "bio terms: " + ", ".join(bt[:6])
    if b >= 2 and b > e and o == 0:
        return "biodiversity", "bio terms: " + ", ".join(bt[:6])
    if e >= 2 and e >= b:
        return "phase4", "environmental terms: " + ", ".join(et[:6])
    if o >= 2 and o > b and o > e:
        return "out", "other-topic terms: " + ", ".join(ot[:6])
    return "borderline", f"unclear (bio {b}, env {e}, other {o})"


df[["topic", "topic_reason"]] = df.apply(lambda r: pd.Series(topic(r)), axis=1)
print(f"{now()} 🧬 topic: " + ", ".join(f"{k} {v:,}" for k, v in df["topic"].value_counts().items()))

# %% 4. Human rulings: catalog/overrides.yaml wins over the rules
# =============================================================================
ov = (yaml.safe_load(OVERRIDES.read_text(encoding="utf-8")) or {}).get("overrides") or [] if OVERRIDES.exists() else []
df["override"] = ""
for o in ov:
    hit = (df["repo"] == o.get("repo")) & (df["source_id"] == str(o.get("source_id"))) if o.get("source_id") else df["doi"] == norm_doi(o.get("doi"))
    if not hit.any():
        print(f"{now()} ⚠️  override matched nothing: {o}")
        continue
    act = o["action"]   # include | exclude | phase4 | same_as | keep
    if act in ("same_as", "keep"):   # about duplicates: applied in section 5, decision left to the rules
        df.loc[hit, "override"] = f"{act}: {o.get('note', '')} ({o.get('decided_by', '?')}, {o.get('date', '?')})"
        continue
    df.loc[hit, "place"] = "in" if act in ("include", "phase4") else "out"
    df.loc[hit, "topic"] = {"include": "biodiversity", "phase4": "phase4", "exclude": "out"}[act]
    if act == "include":
        df.loc[hit, "scope"] = o.get("scope", "puerto_rico")
    df.loc[hit, "override"] = f"{act}: {o.get('note', '')} ({o.get('decided_by', '?')}, {o.get('date', '?')})"
print(f"{now()} ✍️  overrides applied: {(df['override'] != '').sum():,} hits from {len(ov)} rulings")

# Combine place and topic. Two rules keep the human queue to cases a person can actually settle:
#  - environmental + place unsure → Phase 4 queue, flagged; Phase 4 re-checks place anyway
#  - Puerto Rico named only in the abstract AND no clear topic → excluded (two weak signals);
#    such records stay in records_screened.csv and in the audit sample's pool
abstract_only = df["place_reason"].str.startswith("no extent; only the abstract")
df["decision"] = "borderline"
df.loc[(df["place"] == "out") | (df["topic"] == "out"), "decision"] = "excluded"
df.loc[abstract_only & (df["topic"] == "borderline") & (df["override"] == ""), "decision"] = "excluded"
df.loc[df["place"].isin(["in", "borderline"]) & (df["topic"] == "phase4"), "decision"] = "phase4"
df.loc[(df["place"] == "in") & (df["topic"] == "biodiversity"), "decision"] = "included"
df["place_unconfirmed"] = (df["decision"] == "phase4") & (df["place"] == "borderline")
print(f"{now()} ⚖️  decisions: " + ", ".join(f"{k} {v:,}" for k, v in df["decision"].value_counts().items()))

# %% 5. Duplicates: one entry per dataset; other copies become access routes
# =============================================================================
# Keys that mean "same dataset": a shared DOI, GBIF↔OBIS links, EDI package ids (any revision),
# NEON data product codes (NEON publishes one package per site per month), and DOIs/EDI ids that a
# GBIF registry record lists as its own identifiers. Titles alone never merge anything.
parent = list(range(len(df)))


def find(i: int) -> int:
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i


owner = {}
for i, r in enumerate(df.itertuples()):
    keys = set()
    if has(r.doi): keys.add(f"doi:{r.doi}")
    if has(r.gbif_key): keys.add(f"gbif:{r.gbif_key}")
    if has(r.edi_key): keys.add(f"edi:{r.edi_key}")
    if has(r.neon_key): keys.add(f"neon:{r.neon_key}")
    if r.repo == "gbif": keys |= gbif_alias.get(r.source_id, set())
    for k in keys:
        if k in owner:
            parent[find(i)] = find(owner[k])
        else:
            owner[k] = i
# Human rulings «same_as» (overrides.yaml): a person judged two entries with the same title to be one dataset.
_ref = (df["repo"] + " " + df["doi"].fillna("").where(df["doi"].fillna("") != "", df["source_id"])).tolist()
_by_ref = {}
for i, x in enumerate(_ref):
    _by_ref.setdefault(x, []).append(i)
n_same = 0
for o in ov:
    if o.get("action") != "same_as":
        continue
    me = df.index[(df["repo"] == o["repo"]) & (df["source_id"] == str(o["source_id"]))]
    for target in o.get("same_as", []):
        for j in _by_ref.get(target, []):
            for i in me:
                if find(i) != find(j):
                    parent[find(i)] = find(j); n_same += 1
        if target not in _by_ref:
            print(f"{now()} ⚠️  same_as target not found: {target} (for {o['repo']} {o['source_id']})")
print(f"{now()} ✍️  same_as rulings: {n_same} merges")
df["group"] = [find(i) for i in range(len(df))]
df["home_rank"] = df["repo"].map({r: k for k, r in enumerate(HOME_PRIORITY)})
print(f"{now()} 🔗 {len(df):,} hits → {df['group'].nunique():,} distinct datasets "
      f"({(df.groupby('group').size() > 1).sum():,} found in more than one place)")

# A group is decided by its best decision: if any copy is included, the dataset is included.
rank = {"included": 0, "phase4": 1, "borderline": 2, "excluded": 3}
df["group_decision"] = df.groupby("group")["decision"].transform(lambda s: min(s, key=rank.get))
# ...unless a person ruled on one of its copies (overrides.yaml): the ruling is about the dataset, so it decides every copy.
_ruled = df[df["override"].str.match(r"^(include|exclude|phase4):")].groupby("group")["decision"].first()
df.loc[df["group"].isin(_ruled.index), "group_decision"] = df["group"].map(_ruled)
print(f"{now()} ✍️  {len(_ruled):,} datasets decided by a ruling on one of their copies")

# Possible duplicates the keys can't prove: same normalised title in different groups → borderline, not merged.
df["title_norm"] = df["title"].str.lower().str.replace(r"[^a-z0-9áéíóúñü ]", " ", regex=True).str.split().str.join(" ")
inc_titles = df[df["group_decision"] == "included"].drop_duplicates("group")
dup_titles = inc_titles[inc_titles["title_norm"].str.len() > 25].groupby("title_norm")["group"].nunique()
dup_titles = set(dup_titles[dup_titles > 1].index)
# Titles a person already ruled on («keep» or «same_as», overrides.yaml) leave the queue.
_ruled = set(df.loc[df["override"].str.startswith(("keep", "same_as")), "title_norm"])
dup_titles -= _ruled
print(f"{now()} 👯 possible duplicates by identical title (not merged, sent to borderline): {len(dup_titles):,} titles")

# %% 6. Build catalog entries for included datasets
# =============================================================================
# Step 04's table: only rows where a licence was actually found in the metadata ("stated").
lic04 = {}
if LICENCES.exists():
    _l = pd.read_csv(LICENCES, dtype=str)
    lic04 = dict(_l.loc[_l["licence_status"] == "stated", ["source_id", "licence_label"]].itertuples(index=False))
    print(f"{now()} 📜 step 04 licences: {len(_l):,} home records read, {len(lic04):,} with a licence")
else:
    print(f"{now()} 📜 no step 04 licence table yet ({LICENCES.name}); DataONE/Dataverse licences stay «no indicada»")

# %% 5c. Tags for the site's filters: taxon groups, data type, and «about» flags (decision 2026-12-05)
# =============================================================================
# Rules, not reviews. Evidence: title + keywords, and for GBIF datasets the registry's dataset type
# and taxonomic coverage. Abstracts are NOT used: they mention too much in passing.
# An entry no rule matches gets an EMPTY list ("sin clasificar"), never a guess.
# Flags say what a dataset is ABOUT (from its own words), not what records it contains.
TAXON_RULES = {   # label shown on the site → word-start stems (English, Spanish, scientific)
    "aves": ["bird", "avian", "aves", "avifauna", "ornitholog", "warbler", "parrot", "cotorra", "seabird", "shorebird", "waterbird"],
    "plantas": ["plant", "planta", "flora", "plantae", "tracheophyta", "magnoliopsida", "liliopsida", "pinopsida", "herbari",
                "tree", "árbol", "seedling", "fern", "helecho", "orchid", "orquídea", "bryophyt", "moss", "musgo", "liana",
                "vegetation", "vegetación", "leaf", "hoja", "xiloteca", "wood collection", "seagrass", "mangrove", "manglar"],
    "corales": ["coral", "anthozoa", "scleractinia", "antipatharia", "octocoral", "gorgonian", "reef-building"],
    "peces": ["fish", "peces", "pez", "pisces", "serranidae", "grouper", "mero", "ichthyolog", "actinopterygii", "chondrichthyes", "elasmobranch", "shark", "tiburón"],
    "anfibios y reptiles": ["amphibia", "amphibian", "anfibio", "frog", "rana", "coquí", "coqui", "eleutherodactylus", "reptil",
                            "lizard", "lagartij", "anolis", "snake", "turtle", "tortuga", "iguana",
                            "herpetolog", "squamata", "testudines", "crocodyl"],
    "mamíferos": ["mammal", "mamífer", "mammalia", "chiroptera", "bats", "murciélago", "rodent", "manatee", "manatí",
                  "dolphin", "delfín", "whale", "ballena", "cetacea", "mammalogy"],
    "invertebrados": ["invertebrat", "insect", "insecta", "entomolog", "arthropod", "arachnid", "spider", "araña", "mollus",
                      "malacolog", "snail", "caracol", "crustace", "shrimp", "camarón", "crab", "cangrejo", "beetle",
                      "coleoptera", "lepidoptera", "butterfl", "mariposa", "hymenoptera", "diptera", "mosquito", "ant ",
                      "annelida", "polychaet", "echinoderm", "sponge", "porifera", "cnidaria", "hydrozoa", "copepod",
                      "isopod", "ostracod", "zooplankton", "nematod", "odonata", "orthoptera", "polyneoptera", "thysanoptera", "hemiptera", "strepsiptera", "thrip", "macroinvertebrat", "benthic invertebrat", "coral", "anthozoa"],
    "hongos": ["fungi", "fungal", "fungus", "hongo", "mycolog", "fungari", "mushroom", "lichen", "líquen", "eumycetozoa", "myxomycet"],
    "microorganismos": ["microb", "bacteri", "archaea", "16s", "18s", "amplicon", "metagenom", "microalga", "phytoplankton",
                        "diatom", "protist", "virus", "edna metabarcoding", "foraminifer"],
}
DATA_TYPE_RULES = {
    "registros": ["occurrence", "specimen", "collection", "herbari", "museum", "voucher", "observation", "record",
                  "registro", "colección", "iNaturalist"],
    "listas de especies": ["checklist", "species list", "lista de especies", "inventory", "inventario", "catalogue of", "catalog of"],
    "muestreos y monitoreo": ["monitoring", "monitoreo", "survey", "census", "censo", "abundance", "abundancia", "transect",
                              "plot", "parcela", "time series", "long-term", "long term", "point count", "visual census", "density"],
    "rasgos": ["trait", "rasgo", "morpholog", "functional", "leaf area", "wood density", "body size", "biomass", "root"],
    "genética": ["genetic", "genétic", "genom", "dna", "adn", "barcod", "sequence", "secuencia", "phylogen", "filogen",
                 "16s", "18s", "amplicon", "metabarcod", "edna", "transcriptom", "microsatellite", "rrna"],
    "movimiento": ["tracking", "telemetry", "telemetría", "satellite tag", "migration", "migración", "movement"],
}
GBIF_TYPE_TO_DATA = {"OCCURRENCE": "registros", "CHECKLIST": "listas de especies", "SAMPLING_EVENT": "muestreos y monitoreo"}
FLAG_RULES = {
    "invasoras": ["invasive", "invasor", "invasiv", "introduced", "non-native", "nonnative", "nonindigenous", "non-indigenous",
                  "exotic", "exótic", "alien species", "especie exótica"],
    "amenazadas": ["threatened", "endangered", "amenazad", "en peligro", "red list", "lista roja", "conservation status",
                   "estado de conservación", "species at risk", "esa-listed"],
    "endémicas": ["endemic", "endémic", "endemism", "endemismo"],
}


def tag(r, rules: dict) -> list[str]:
    text = f"{r.title} {r.keywords} {r.taxa if has(r.get('taxa')) else ''}"
    return [label for label, terms in rules.items() if matches(text, [t.lower() for t in terms])]   # matches() lowercases only the text


df["taxon_groups"] = df.apply(lambda r: tag(r, TAXON_RULES), axis=1)
df["data_types"] = df.apply(lambda r: sorted(set(tag(r, DATA_TYPE_RULES))
                                             | ({GBIF_TYPE_TO_DATA[r.subjects]} if r.repo == "gbif" and r.subjects in GBIF_TYPE_TO_DATA else set())), axis=1)
df["flags"] = df.apply(lambda r: tag(r, FLAG_RULES), axis=1)
_inc = df["group_decision"] == "included"
print(f"{now()} 🏷️  tags on included hits: taxon group {(df.loc[_inc, 'taxon_groups'].str.len() > 0).mean():.0%}, "
      f"data type {(df.loc[_inc, 'data_types'].str.len() > 0).mean():.0%}, a flag {(df.loc[_inc, 'flags'].str.len() > 0).mean():.0%}")

# Step 05's newest link check, by entry_id. An entry not in it (new since that check) stays «sin verificar».
links05 = {}
_runs = sorted(LINK_CHECKS_DIR.glob("checks_*.csv")) if LINK_CHECKS_DIR.exists() else []
if _runs:
    _k = pd.read_csv(_runs[-1], dtype=str)
    links05 = {r.entry_id: r for r in _k.itertuples(index=False)}
    print(f"{now()} 🔗 link checks: {_runs[-1].name}, {len(links05):,} entries")
else:
    print(f"{now()} 🔗 no link checks yet; every entry stays «sin verificar»")

entries = []
for g, grp in df[df["group_decision"] == "included"].groupby("group"):
    grp = grp.sort_values(["home_rank", "source_id"])
    inc = grp[grp["decision"] == "included"]
    home = inc.iloc[0] if len(inc) else grp.iloc[0]
    neon_sites = sorted(grp["neon_site"].dropna().unique())
    routes = [dict(repository=r.repo + (f" ({r.member_node})" if r.repo in ("dataone", "datacite") and r.member_node else ""),
                   id=r.source_id, url=r.url) for r in grp.drop_duplicates(["repo", "source_id"]).itertuples()]
    if has(home.neon_key):   # collapse NEON monthly packages: keep one route per site, not hundreds
        routes = [dict(repository="NEON", id=home.neon_key, url=f"https://data.neonscience.org/data-products/{home.neon_key}")]
    licences = sorted({x for x in grp["licence"].dropna()})
    licence_source = "search results" if licences else None
    if not licences and home.source_id in lic04:   # search results had none: use the home record's own metadata
        licences, licence_source = [lic04[home.source_id]], "home metadata (step 04)"
    elif not licences and (other := sorted(x for x in grp["source_id"] if x in lic04)):   # else another copy's metadata (same dataset)
        licences, licence_source = [lic04[other[0]]], "copy metadata (step 04)"
    elif not licences and home.repo == "neotoma":   # Neotoma: one licence for all its data, from its policy
        licences, licence_source = [NEOTOMA_LICENCE], "repository policy (Neotoma Data Use and Embargo Policy v.2025)"
    entry_key = home.doi if has(home.doi) else \
        f"{home.repo}:{home.neon_key if has(home.neon_key) else home.edi_key if has(home.edi_key) else home.source_id}"
    entries.append({
        "entry_id": (eid := "bbb-" + hashlib.sha1(entry_key.encode()).hexdigest()[:10]),
        "title": re.sub(r"\s+\b(LAJA|GUAN|GUIL|CUPE)\b.*$", "", home.title) if has(home.neon_key) else home.title,
        "doi": home.doi if has(home.doi) else None,
        "url": f"https://doi.org/{home.doi}" if has(home.doi) else home.url,
        "home_repository": f"{home.repo} ({home.member_node})" if home.repo in ("dataone", "datacite") else home.repo,
        "home_id": home.source_id,
        "access_routes": routes,
        "scope": home.scope,
        "extent": {"w": home.w, "s": home.s, "e": home.e, "n": home.n} if pd.notna(home.w) else None,
        "extent_status": home.extent_status,
        "neon_sites": neon_sites or None,
        "place_reason": home.place_reason,
        "topic_reason": home.topic_reason,
        "pr_records_in_gbif": int(grp["pr_records"].dropna().max()) if grp["pr_records"].notna().any() else None,
        "pr_georeferenced_records_in_gbif": int(grp["pr_geo_records"].dropna().max()) if grp["pr_geo_records"].notna().any() else None,
        # «menor» tier (decision 2026-12-05): few Puerto Rico records by either GBIF count (the larger one).
        # null = count unknown (not in GBIF), never assumed small.
        # Tags for the site's filters (stage 5c): union over every copy of the dataset. [] = not classified.
        "taxon_groups": sorted({t for ts in grp["taxon_groups"] for t in ts}),
        "data_types": sorted({t for ts in grp["data_types"] for t in ts}),
        "flags": sorted({t for ts in grp["flags"] for t in ts}),
        "menor": bool(pd.concat([grp["pr_records"], grp["pr_geo_records"]]).max() <= MENOR_MAX_PR_RECORDS)
                 if (grp["pr_records"].notna().any() or grp["pr_geo_records"].notna().any()) else None,
        "in_gbif": bool((grp["repo"] == "gbif").any()),
        "in_obis": bool((grp["repo"] == "obis").any()),
        "licence": licences[0] if len(licences) == 1 else (licences or None),
        "licence_status": "stated" if licences else "no indicada",
        "licence_source": licence_source,
        "authors": home.authors[:300] if has(home.authors) else None,
        "published": home.published if has(home.published) else None,
        "temporal": {"begin": home.begin if has(home.begin) else None, "end": home.end if has(home.end) else None}
                    if (has(home.begin) or has(home.end)) else None,
        "keywords": home.keywords[:400] if has(home.keywords) else None,
        # Permanence (decision 2026-12-05, A–E): tier 1 = trusted repository + DOI; tier 2 = stable platform URL, no DOI.
        "permanence_tier": 1 if has(home.doi) else 2,
        # Link check (protection C) from step 05. A dead link never removes an entry (protection D).
        "link_status": links05[eid].link_status if eid in links05 else "sin verificar",
        "link_detail": (links05[eid].detail if has(links05[eid].detail) else None) if eid in links05 else None,
        "last_checked": links05[eid].checked if eid in links05 else None,
        "wayback_url": None,
        "possible_duplicate_title": home.title_norm in dup_titles,
        "override": home.override if has(home.override) else None,
        "rules_version": RULES_VERSION,
        "source_snapshot": f"phase2_repositories/{RUN_LABEL}",
    })
cat = pd.DataFrame(entries)

# %% 6b. Series: pieces of one work share a series_id (decision 2026-12-05)
# =============================================================================
# Not duplicates: each piece has its own DOI or package and its own content, so each stays an
# entry. series_id lets the site and users show them as one work. Two patterns, from the catalog:
#   - a paper's parts:  "Supplementary material 2 from: <citation>", "TABLE 1 in <title>", "APPENDIX 3 in <title>"
#   - EcoTrends series: "<site> site, station <station>, study of <study> of <taxon> in units of <units> on a <t> timescale"
#     grouped by site + study + units (Inside/Outside of a count circle are one survey) + timescale.
#   - Data MIRRI strains: "MIRRI0040965", one culture-collection strain per DOI (2026-12-18). The bare number says
#     nothing in a list; the series names what they are.
PART_RE = re.compile(r"^(?:supplementary (?:material|data|file|table)s?|table|appendix|figure|fig\.)\s*\d*\s*(?:from|in|for)\s*:?\s*(.+)$", re.I)
ECO_RE = re.compile(r"^(.+?) site, station .+?, study of (.+?) of .+? in units of (.+?) on an? (\w+) timescale$", re.I)


def series_of(title: str) -> tuple[str | None, str | None]:
    if m := PART_RE.match(title):
        work = re.sub(r"\s+", " ", m.group(1)).strip()
        return "paper:" + re.sub(r"[^a-z0-9]+", " ", work.lower()).strip()[:120], work
    if m := ECO_RE.match(title):
        units = re.sub(r"(Inside|Outside)Of", "", m.group(3))
        return f"ecotrends:{m.group(1)}|{m.group(2)}|{units}|{m.group(4)}".lower(), \
               f"EcoTrends, {m.group(1)}: {m.group(2)} ({units}, {m.group(4)})"
    if re.fullmatch(r"MIRRI\d+", title.strip()):
        return "mirri:strains", "Data MIRRI: culture-collection strains"
    return None, None


cat[["series_key", "series_title"]] = [series_of(t) for t in cat["title"]]
sizes = cat.groupby("series_key")["entry_id"].transform("size")
cat.loc[sizes < 2, ["series_key", "series_title"]] = None   # a "series" of one is just an entry
cat["series_id"] = cat["series_key"].map(lambda k: "ser-" + hashlib.sha1(k.encode()).hexdigest()[:10] if isinstance(k, str) else None)
cat["series_size"] = cat.groupby("series_id")["entry_id"].transform("size").where(cat["series_id"].notna())
cat["series_size"] = cat["series_size"].astype("Int64")
cat = cat.drop(columns="series_key")
print(f"{now()} 🧩 series: {cat['series_id'].nunique():,} series covering {cat['series_id'].notna().sum():,} entries")
print(f"{now()} 📗 {len(cat):,} catalog entries | scope: " + ", ".join(f"{k} {v:,}" for k, v in cat["scope"].value_counts().items())
      + f" | licence no indicada {(cat['licence_status'] == 'no indicada').sum():,} | extent unknown {(cat['extent_status'] == 'unknown').sum():,} | menor {(cat['menor'] == True).sum():,}")

# %% 7. Write outputs atomically
# =============================================================================
def write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def jsonable(v):
    if v is None or v is pd.NA or (isinstance(v, float) and pd.isna(v)):   # pd.NA (Int64 columns) would otherwise print as "<NA>"
        return None
    return int(v) if hasattr(v, "dtype") and pd.api.types.is_integer_dtype(v.dtype) else v


cat = cat.sort_values(["home_repository", "title"])
write_atomic(OUT_CATALOG, "\n".join(json.dumps({k: jsonable(v) for k, v in e.items()}, ensure_ascii=False, default=str) for e in cat.to_dict("records")) + "\n")

cols = ["repo", "source_id", "member_node", "doi", "title", "decision", "group_decision", "place", "place_unconfirmed", "scope", "place_reason",
        "topic", "topic_reason", "override", "extent_status", "w", "s", "e", "n", "licence", "url", "group"]
write_atomic(DERIVED_DIR / "records_screened.csv", df[cols].to_csv(index=False))
write_atomic(DERIVED_DIR / "phase4_queue.csv", df[df["group_decision"] == "phase4"].drop_duplicates("group")[cols].to_csv(index=False))

# Borderline queue: undecided groups, plus included entries whose title matches another entry's.
bl = df[df["group_decision"] == "borderline"].drop_duplicates("group").assign(why=lambda d: d["place_reason"].where(d["place"] == "borderline", d["topic_reason"]))
dup = df[(df["group_decision"] == "included") & df["title_norm"].isin(dup_titles)].drop_duplicates("group").assign(why="identical title to another entry: same dataset?")
# «context»: the abstract around its first «Puerto Rico» (else its start), so a ruling can be made without opening
# every landing page; «publisher» says who holds it.
def pr_context(text: str, width: int = 400) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    i = text.lower().find("puerto rico")
    start = max(0, i - width // 2) if i >= 0 else 0
    return ("…" if start else "") + text[start:start + width] + ("…" if len(text) > start + width else "")
# «same_title_as»: for an identical-title row, the other entries with that title (repo + DOI or id), to compare.
ref = lambda d: d["repo"] + " " + d["doi"].fillna("").where(d["doi"].fillna("") != "", d["source_id"])
_same = inc_titles[inc_titles["title_norm"].isin(dup_titles)].assign(ref=ref).groupby("title_norm")["ref"].agg(list).to_dict()
dup = dup.assign(ref=ref)
dup = dup.assign(same_title_as=[" | ".join(x for x in _same.get(t, []) if x != me) for t, me in zip(dup["title_norm"], dup["ref"])])
borderline = (pd.concat([bl, dup])
              .assign(context=lambda d: d["abstract"].map(pr_context), publisher=lambda d: d["member_node"])
              [["repo", "source_id", "doi", "title", "why", "place", "topic", "publisher", "same_title_as", "context", "url"]])
write_atomic(OUT_BORDERLINE, borderline.to_csv(index=False))

# Audit sample: random included entries and random other decisions, for a person to check the rules.
_inc = df[df["group_decision"] == "included"].drop_duplicates("group")
_oth = df[df["group_decision"].isin(["excluded", "phase4"])].drop_duplicates("group")
aud_inc = _inc.sample(min(AUDIT_N_INCLUDED, len(_inc)), random_state=SEED)
aud_oth = _oth.sample(min(AUDIT_N_OTHER, len(_oth)), random_state=SEED)
audit = pd.concat([aud_inc, aud_oth])[["group_decision", "repo", "title", "place_reason", "topic_reason", "url"]].assign(reviewer_agrees="", note="")
# Never overwrite a sample that exists: it may hold a person's review. Delete or archive it
# to draw a fresh one (the fixed seed draws the same rows again if the rules haven't moved them).
if OUT_AUDIT.exists():
    print(f"{now()} 🔒 audit sample exists, kept as is (it may hold a review): {OUT_AUDIT.name}")
else:
    write_atomic(OUT_AUDIT, audit.to_csv(index=False))

# %% 8. Report
# =============================================================================
by_repo = df.pivot_table(index="repo", columns="decision", values="source_id", aggfunc="count", fill_value=0)
by_repo_md = "| repository | " + " | ".join(by_repo.columns) + " |\n|---|" + "---|" * len(by_repo.columns) + "\n" + \
    "\n".join(f"| {i} | " + " | ".join(f"{v:,}" for v in row) + " |" for i, row in by_repo.iterrows())
groups = df.drop_duplicates("group")
report = f"""# Phase 2 screening report: {RUN_LABEL}

Generated {now()} by `scripts/03_screen_datasets.py` (rules `{RULES_VERSION}`).
Snapshot: `D:\\basebiobori_data\\raw\\phase2_repositories\\{RUN_LABEL}\\`.

## Result
- **{len(df):,} search hits → {df['group'].nunique():,} distinct datasets** (duplicates joined on DOI, GBIF↔OBIS links, EDI package ids, NEON product codes).
- **{len(cat):,} catalog entries** (biodiversity, reaching Puerto Rico): {', '.join(f'{k} {v:,}' for k, v in cat['scope'].value_counts().items())}.
- **Phase 4 queue:** {(groups['group_decision'] == 'phase4').sum():,} environmental datasets reaching Puerto Rico.
- **Borderline queue:** {len(borderline):,} datasets for human rulings (`logs/phase2/{RUN_LABEL}_borderline.csv` → `catalog/overrides.yaml`).
- **Excluded:** {(groups['group_decision'] == 'excluded').sum():,} datasets.
- **Audit sample:** {len(audit)} records in `logs/phase2/{RUN_LABEL}_audit_sample.csv` (seed {SEED}).

## Hits by repository and decision (before joining duplicates)
{by_repo_md}

## Catalog entries
| | count |
|---|---|
| home repository | {', '.join(f'{k} {v:,}' for k, v in cat['home_repository'].str.split(' ').str[0].value_counts().items())} |
| also in GBIF | {cat['in_gbif'].sum():,} |
| also in OBIS | {cat['in_obis'].sum():,} |
| with DOI (permanence tier 1) | {(cat['permanence_tier'] == 1).sum():,} |
| no DOI (tier 2) | {(cat['permanence_tier'] == 2).sum():,} |
| licence stated | {(cat['licence_status'] == 'stated').sum():,} |
| licence «no indicada» (NA, not guessed) | {(cat['licence_status'] == 'no indicada').sum():,} |
| extent known (bbox) | {cat['extent_status'].isin(['bbox', 'bbox_swapped']).sum():,} |
| … of which south and north swapped back | {(cat['extent_status'] == 'bbox_swapped').sum():,} |
| extent unknown | {(cat['extent_status'] == 'unknown').sum():,} |
| «menor» (≤ {MENOR_MAX_PR_RECORDS} Puerto Rico records in GBIF) | {(cat['menor'] == True).sum():,} |
| possible duplicate by title | {cat['possible_duplicate_title'].sum():,} |

## Most common reasons
**Place**
{chr(10).join(f'- {v:,} × {k}' for k, v in Counter(re.sub(r"'[^']*'|[\d,]+", "…", x) for x in df['place_reason']).most_common(10))}

**Topic**
{chr(10).join(f'- {v:,} × {k}' for k, v in Counter(re.sub(r':.*', '', x) for x in df['topic_reason']).most_common(8))}

## Caveats
- Counts are datasets, not records. Records inside datasets overlap too (e.g. a Dryad dataset later published to GBIF); record-level deduplication is a later step.
- Topic and gazetteer rules are keyword rules; the audit sample measures how often they are wrong.
- DataONE and Dataverse search results carry no licence: those stay «no indicada» until read from each dataset's own metadata.
"""
write_atomic(OUT_REPORT, report)
print(f"{now()} 💾 wrote {OUT_CATALOG.relative_to(PROJECT_ROOT)}, {OUT_REPORT.relative_to(PROJECT_ROOT)}, borderline, audit, and {DERIVED_DIR}")
print(f"{now()} ✅ done")
