# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "tzdata==2026.6",   # Windows has no system time-zone database; needed for America/Puerto_Rico timestamps
# ]
# ///
# =============================================================================
# 02_harvest_repositories.py
# Purpose : Phase 2, step 1 of 2. Ask five open repositories for every dataset that
#           mentions Puerto Rico (or, where the repository stores extents, whose
#           bounding box falls in the US Caribbean at a regional scale) and save their
#           answers UNCHANGED, page by page, as a dated, read-only snapshot.
#           Nothing is filtered, merged or judged here; 03_screen_datasets.py does that.
# Inputs  : public search APIs (no keys, no accounts):
#             DataONE (federates LTER, EDI, Dryad, USGS, NCEI, BCO-DMO, …), Harvard
#             Dataverse, Zenodo, Dryad, PANGAEA
#           and three more routes (decisions 2026-12-17):
#             DataCite  every dataset DOI that mentions Puerto Rico, from any repository that registers DOIs with
#                       DataCite (figshare, Mendeley Data, USGS, Smithsonian, KNB, BOLD, EDI, NCEI, EPA, …),
#                       except GBIF's own (the GBIF lists cover them) and the repositories searched directly above
#             USFS RDA  the USDA Forest Service Research Data Archive (its DOIs are Crossref's, not DataCite's)
#             Neotoma   paleoecology datasets (pollen, speleothems) at sites inside Puerto Rico; Neotoma's
#                       records rarely name the island, so it is asked by area
#           OSF (no datasets about Puerto Rico) and Movebank (no public study list without an account) were checked
#           and are not harvested.
#           plus two REFERENCE lists (dataset-level metadata only, no occurrence records),
#           so screening can spot repository datasets that are also published there:
#             GBIF  every dataset with Puerto Rico occurrences (facet on country=PR),
#                   then each dataset's registry record (title, DOI, licence, publisher)
#             GBIF_GEO  every dataset with occurrence COORDINATES inside the Puerto Rico
#                   zone (land + 9 nmi), whatever its country code says (facet on geometry)
#             OBIS  every dataset in OBIS area 276 (Puerto Rico + USVI); carries gbif_uuid
# Outputs : D:\basebiobori_data\raw\phase2_repositories\<RUN_LABEL>\
#             <repo>\page_00001.json …   raw API responses, byte for byte
#             <repo>\manifest.json       query, totals, pages, status, errors
#             gbif\datasets\<key>.json   one GBIF registry record per dataset (both GBIF lists)
#             harvest.log                timestamped progress (watch this during a run)
#             summary.json               one row per repository
# Run     : uv run scripts/02_harvest_repositories.py                      full run
#           uv run scripts/02_harvest_repositories.py --max-pages 2         quick test
#           uv run scripts/02_harvest_repositories.py --repos zenodo dryad  some repos
#           uv run scripts/02_harvest_repositories.py --repos datacite --run-label 2026-12-05
#                                                         add a repository to an earlier snapshot
# Resume  : rerunning skips pages already on disk (RESUME = True), so a failure
#           costs only the page that failed.
# =============================================================================

# %% ⚙️ Settings
# =============================================================================
from datetime import datetime
from zoneinfo import ZoneInfo

RUN_LABEL = datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%Y-%m-%d")  # one snapshot folder per day; set by hand to resume an older run
RESUME = True                  # True = keep pages already on disk; False = fetch everything again into this RUN_LABEL
REPOS = ["dataone", "dataverse", "zenodo", "dryad", "pangaea",   # the "core five" (decision 2026-12-05)
         "datacite", "usfs_rda", "neotoma",                        # decisions 2026-12-17
         "gbif", "gbif_geo", "obis"]                                # reference lists for duplicate checks (decision 2026-12-05)
MAX_PAGES = None               # None = all pages; a small number for a test run (also --max-pages)
TIMEOUT_S = 90                 # per request
MAX_RETRIES = 5                # per page, with exponential backoff; 429 honours Retry-After
USER_AGENT = "base-bio-bori-catalog/0.1 (+https://github.com/base-bio-bori/base-bio-bori)"   # identify ourselves; no personal contact details

PR_PHRASE = '"Puerto Rico"'
# Extent rule for repositories that index bounding boxes (DataONE, PANGAEA):
# keep a dataset if its box INTERSECTS the US Caribbean window AND the box is no bigger than
# the wider Caribbean / western Atlantic. Global and ocean-basin datasets (≈12,000 in DataONE)
# are then kept only if they mention Puerto Rico. Window = screening_zones.gpkg extent, rounded out.
WINDOW = {"w": -68.5, "e": -63.9, "s": 14.9, "n": 21.9}
REGION_LIMIT = {"w": -100, "e": -40, "s": -10, "n": 40}

# Page size and politeness per repository (limits checked against each live API, 2026-12-05).
# DataCite: every client except these. GBIF's DOIs (gbif.gbif, and gbif.col / gbif.co for Plazi and GBIF Colombia,
# all published through GBIF) are in the GBIF lists; Zenodo, Harvard Dataverse and PANGAEA are searched directly
# (DataCite also lists every Zenodo version and every Dataverse file, which would only add noise). Checked 2026-12-17:
# 17,781 dataset DOIs mention Puerto Rico; about 2,600 are left after these.
# Also left out, as out of scope or as copies: ICPSR (gesis.icpsr: social science, and DataLumos, its rescue copies of US
# federal datasets whose originals are harvested here under other DOIs), BindingDB (cdl.ucsd), the Protein Data Bank
# (ryng.eocfuh) and CNGB (cngb.cga; its Puerto Rico entries are human genomes). Checked 2026-12-17.
DATACITE_SKIP = ["gbif.gbif", "gbif.col", "gbif.co", "cern.zenodo", "gdcc.harvard-dv", "pangaea.repository",
                 "gesis.icpsr", "cdl.ucsd", "ryng.eocfuh", "cngb.cga"]
DATACITE_Q = f'{PR_PHRASE} AND NOT client_id:({" OR ".join(DATACITE_SKIP)})'
# Neotoma: datasets at sites inside this box (the archipelago, Mona to Culebra; Neotoma has no Puerto Rico field).
NEOTOMA_BOX = '{"type":"Polygon","coordinates":[[[-68.0,17.8],[-65.2,17.8],[-65.2,18.6],[-68.0,18.6],[-68.0,17.8]]]}'
PAGE_SIZE = {"usfs_rda": 100, "neotoma": 500, "datacite": 500, "dataone": 500, "dataverse": 100, "zenodo": 25, "dryad": 100, "pangaea": 500,   # Zenodo refuses >25 without an account
             "gbif": 1000, "gbif_geo": 1000, "obis": 500}                                                         # GBIF caps facet pages at 1,000
PAUSE_S = {"usfs_rda": 1.0, "neotoma": 1.0, "datacite": 1.0, "dataone": 1.0, "dataverse": 1.0, "zenodo": 2.5, "dryad": 1.0, "pangaea": 1.0,    # Zenodo allows 30 requests/min
           "gbif": 1.0, "gbif_geo": 1.0, "obis": 1.0}
GBIF_DETAIL_PAUSE_S = 0.4      # between the ~1,300 single-dataset registry calls

# %% 📁 Paths
# =============================================================================
from pathlib import Path

RAW_ROOT = Path(r"D:\basebiobori_data\raw\phase2_repositories")   # raw snapshots live outside the repo, read-only once written
RUN_DIR = RAW_ROOT / RUN_LABEL
LOG_FILE = RUN_DIR / "harvest.log"
SUMMARY_FILE = RUN_DIR / "summary.json"
# Puerto Rico zone as a short WKT polygon, written by step 01 (it contains the whole zone, ≤ 1 km extra sea).
GBIF_WKT_FILE = Path(r"D:\basebiobori_data\derived\boundaries\pr_zone_gbif.wkt")

# %% 1. Query definitions: one URL builder, total and item reader per repository
# =============================================================================
import argparse
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

w, e, s, n = WINDOW["w"], WINDOW["e"], WINDOW["s"], WINDOW["n"]
W, E, S, N = REGION_LIMIT["w"], REGION_LIMIT["e"], REGION_LIMIT["s"], REGION_LIMIT["n"]

# DataONE (Solr). Current metadata versions only. Fields listed explicitly: "*" would also return
# the full indexed text, which is huge. DataONE's index has no licence field: licence comes later
# from each dataset's own metadata (NA until then, never guessed).
DATAONE_Q = (f"text:{PR_PHRASE} OR (westBoundCoord:[{W} TO {e}] AND eastBoundCoord:[{w} TO {E}] "
             f"AND southBoundCoord:[{S} TO {n}] AND northBoundCoord:[{s} TO {N}])")
DATAONE_FL = ("id,seriesId,identifier,title,abstract,keywords,author,origin,investigator,contactOrganization,"
              "datePublished,dateUploaded,dateModified,pubDate,beginDate,endDate,"
              "northBoundCoord,southBoundCoord,eastBoundCoord,westBoundCoord,site,"
              "authoritativeMN,datasource,formatId,obsoletes,isPublic,resourceMap,documents,attributeName")

# PANGAEA (Elasticsearch query string), same extent rule on its own field names.
PANGAEA_Q = (f"{PR_PHRASE} OR (westBoundLongitude:[{W} TO {e}] AND eastBoundLongitude:[{w} TO {E}] "
             f"AND southBoundLatitude:[{S} TO {n}] AND northBoundLatitude:[{s} TO {N}])")


def url(base: str, params: dict) -> str:
    return base + "?" + urllib.parse.urlencode(params)


# Stable sort orders everywhere, so page k means the same thing on a resumed run.
REPO_SPECS = {
    "dataone": dict(
        url=lambda i, k: url("https://cn.dataone.org/cn/v2/query/solr/", {
            "q": DATAONE_Q, "fq": "formatType:METADATA", "rows": k, "start": i * k,
            "sort": "id asc", "fl": DATAONE_FL, "wt": "json"}) + "&fq=-obsoletedBy:*",
        total=lambda j: j["response"]["numFound"],
        items=lambda j: j["response"]["docs"],
        query=f"q={DATAONE_Q} | fq=formatType:METADATA, -obsoletedBy:*"),
    "dataverse": dict(   # Harvard Dataverse search API; geospatial extents are not in search results
        url=lambda i, k: url("https://dataverse.harvard.edu/api/search", {
            "q": PR_PHRASE, "type": "dataset", "per_page": k, "start": i * k, "sort": "name", "order": "asc"}),
        total=lambda j: j["data"]["total_count"],
        items=lambda j: j["data"]["items"],
        query=f"q={PR_PHRASE} | type=dataset"),
    "zenodo": dict(      # latest version of each record (Zenodo's default)
        url=lambda i, k: url("https://zenodo.org/api/records", {
            "q": PR_PHRASE, "type": "dataset", "size": k, "page": i + 1, "sort": "oldest"}),
        total=lambda j: j["hits"]["total"],
        items=lambda j: j["hits"]["hits"],
        query=f"q={PR_PHRASE} | type=dataset"),
    "dryad": dict(
        url=lambda i, k: url("https://datadryad.org/api/v2/search", {
            "q": PR_PHRASE, "per_page": k, "page": i + 1}),
        total=lambda j: j["total"],
        items=lambda j: j.get("_embedded", {}).get("stash:datasets", []),
        query=f"q={PR_PHRASE}"),
    "pangaea": dict(     # full records, including the metadata XML (it carries the licence)
        url=lambda i, k: url("https://ws.pangaea.de/es/pangaea/panmd/_search", {
            "q": PANGAEA_Q, "size": k, "from": i * k, "sort": "sf-idDataSet:asc"}),
        total=lambda j: j["hits"]["total"] if isinstance(j["hits"]["total"], int) else j["hits"]["total"]["value"],
        items=lambda j: j["hits"]["hits"],
        query=f"q={PANGAEA_Q}"),
    "datacite": dict(    # DataCite REST API, datasets only, oldest first (a stable order for resuming)
        url=lambda i, k: url("https://api.datacite.org/dois", {
            "query": DATACITE_Q, "resource-type-id": "dataset",
            "page[size]": k, "page[number]": i + 1, "sort": "created"}),
        total=lambda j: j["meta"]["total"],
        items=lambda j: j["data"],
        query=f"query={DATACITE_Q} | resource-type-id=dataset"),
    "usfs_rda": dict(    # Crossref REST API: Forest Service Research Data Archive (prefix 10.2737), datasets
        url=lambda i, k: url("https://api.crossref.org/works", {
            "query": "Puerto Rico", "filter": "prefix:10.2737,type:dataset", "rows": k, "offset": i * k,
            "sort": "created", "order": "asc"}),
        total=lambda j: j["message"]["total-results"],
        items=lambda j: j["message"]["items"],
        query="query=Puerto Rico | filter=prefix:10.2737,type:dataset"),
    "neotoma": dict(     # Neotoma API v2: datasets at sites inside NEOTOMA_BOX
        url=lambda i, k: url("https://api.neotomadb.org/v2.0/data/datasets", {"loc": NEOTOMA_BOX, "limit": k, "offset": i * k}),
        total=lambda j: None,
        items=lambda j: j["data"],
        query=f"datasets loc={NEOTOMA_BOX}"),
    "gbif": dict(        # facet pages: dataset keys + Puerto Rico record counts. No total of datasets is
                         # reported, so paging stops at the first short page.
        url=lambda i, k: url("https://api.gbif.org/v1/occurrence/search", {
            "country": "PR", "limit": 0, "facet": "datasetKey", "facetLimit": k, "facetOffset": i * k}),
        total=lambda j: None,
        items=lambda j: j["facets"][0]["counts"] if j.get("facets") else [],
        query="occurrence/search country=PR, facet=datasetKey (dataset keys + PR record counts)"),
    "gbif_geo": dict(    # same facet, by coordinates: catches datasets whose records sit in Puerto Rico but
                         # carry another or no country code (decision 2026-12-05). Read lazily: only this repo needs the file.
        url=lambda i, k: url("https://api.gbif.org/v1/occurrence/search", {
            "geometry": GBIF_WKT_FILE.read_text(encoding="utf-8"), "hasCoordinate": "true",
            "limit": 0, "facet": "datasetKey", "facetLimit": k, "facetOffset": i * k}),
        total=lambda j: None,
        items=lambda j: j["facets"][0]["counts"] if j.get("facets") else [],
        query="occurrence/search geometry=pr_zone_gbif.wkt, hasCoordinate=true, facet=datasetKey"),
    "obis": dict(        # area 276 = Puerto Rico + USVI in OBIS; the 9 nmi zones split them in screening
        url=lambda i, k: url("https://api.obis.org/v3/dataset", {"areaid": 276, "size": k, "skip": i * k}),
        total=lambda j: j["total"],
        items=lambda j: j["results"],
        query="dataset?areaid=276"),
}

# %% 2. Helpers: timestamped log, polite fetch with retries, atomic write
# =============================================================================
def now() -> str:
    return datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%Y-%m-%d %H:%M:%S %Z")


def log(msg: str) -> None:
    line = f"{now()} {msg}"
    print(line, flush=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def fetch(u: str) -> bytes:
    """GET with retries. Raises after MAX_RETRIES so a failure is never silent."""
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            req = urllib.request.Request(u, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
                return r.read()
        except urllib.error.HTTPError as err:
            if err.code not in (429, 500, 502, 503, 504) or attempt == MAX_RETRIES:
                raise
            wait = int(err.headers.get("Retry-After") or 0) or 2 ** attempt * 5
            log(f"   ⏳ HTTP {err.code}; retry {attempt}/{MAX_RETRIES - 1} in {wait} s")
        except (urllib.error.URLError, TimeoutError) as err:
            if attempt == MAX_RETRIES:
                raise
            wait = 2 ** attempt * 5
            log(f"   ⏳ {type(err).__name__}: {err}; retry {attempt}/{MAX_RETRIES - 1} in {wait} s")
        time.sleep(wait)
    raise RuntimeError("unreachable")


def write_atomic(path: Path, data: bytes) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)   # a half-written file is never left under the final name


# %% 3. Harvest each repository, page by page
# =============================================================================
if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-pages", type=int, default=MAX_PAGES)
    ap.add_argument("--repos", nargs="+", default=REPOS, choices=list(REPO_SPECS))
    ap.add_argument("--run-label", default=RUN_LABEL, help="snapshot folder (a date); an earlier one to add repositories to it")
    args = ap.parse_args()
    RUN_DIR = RAW_ROOT / args.run_label   # each repository's manifest.json keeps its own fetch dates
    LOG_FILE, SUMMARY_FILE = RUN_DIR / "harvest.log", RUN_DIR / "summary.json"

    RUN_DIR.mkdir(parents=True, exist_ok=True)
    log(f"🚀 Phase 2 harvest → {RUN_DIR} | repos: {', '.join(args.repos)} | max pages: {args.max_pages or 'all'} | resume: {RESUME}")
    summary = []

    for repo in args.repos:
        spec, k = REPO_SPECS[repo], PAGE_SIZE[repo]
        out_dir = RUN_DIR / repo
        out_dir.mkdir(exist_ok=True)
        status = dict(repo=repo, query=spec["query"], page_size=k, started=now(), total_reported=None,
                      pages=0, items=0, pages_reused=0, status="running", error=None)
        log(f"📚 {repo}: {spec['query']}")
        t0, i = time.time(), 0
        try:
            while True:
                if args.max_pages and i >= args.max_pages:
                    status["status"] = f"stopped at --max-pages {args.max_pages}"
                    break
                page_file = out_dir / f"page_{i + 1:05d}.json"
                if RESUME and page_file.exists():
                    body = page_file.read_bytes()
                    status["pages_reused"] += 1
                else:
                    body = fetch(spec["url"](i, k))
                    write_atomic(page_file, body)
                    time.sleep(PAUSE_S[repo])
                j = json.loads(body)
                total, items = spec["total"](j), spec["items"](j)
                status["total_reported"] = total
                status["pages"] += 1
                status["items"] += len(items)
                if total is None:   # GBIF facets (both lists), Neotoma: no total, stop at the first short page
                    log(f"   {repo} page {i + 1}: +{len(items)} → {status['items']:,}")
                    if len(items) < k:
                        status["total_reported"] = status["items"]
                        status["status"] = "complete"
                        break
                    i += 1
                    continue
                pages_needed = -(-total // k) if total else 1
                done_frac = status["items"] / total if total else 1
                eta = (time.time() - t0) / max(i + 1 - status["pages_reused"], 1) * (pages_needed - i - 1)
                log(f"   {repo} page {i + 1}/{pages_needed}: +{len(items)} → {status['items']:,}/{total:,} "
                    f"({done_frac:.0%}) ETA {eta / 60:.1f} min")
                if not items or status["items"] >= total:
                    status["status"] = "complete"
                    break
                i += 1
        except Exception as err:   # record and move on to the next repository; never fail silently
            status["status"], status["error"] = "failed", f"{type(err).__name__}: {err}"
            log(f"   ❌ {repo} failed on page {i + 1}: {status['error']} (rerun to resume)")
        # GBIF: one registry record per dataset key found in the facet pages (title, DOI, licence…).
        if repo in ("gbif", "gbif_geo") and status["status"] == "complete":
            det_dir = RUN_DIR / "gbif" / "datasets"   # one shared folder: a dataset in both lists is fetched once
            det_dir.mkdir(parents=True, exist_ok=True)
            keys = [c["name"] for p in sorted(out_dir.glob("page_*.json")) for c in REPO_SPECS[repo]["items"](json.loads(p.read_bytes()))]
            if args.max_pages:
                keys = keys[: args.max_pages * 5]   # test runs fetch only a handful
            fetched = reused = failed = 0
            t1 = time.time()
            for n_done, key in enumerate(keys, 1):
                f = det_dir / f"{key}.json"
                if RESUME and f.exists():
                    reused += 1
                else:
                    try:
                        write_atomic(f, fetch(f"https://api.gbif.org/v1/dataset/{key}"))
                        fetched += 1
                    except Exception as err:   # record, keep going; a rerun retries just the missing ones
                        failed += 1
                        log(f"   ❌ {repo} dataset {key}: {type(err).__name__}: {err}")
                    time.sleep(GBIF_DETAIL_PAUSE_S)
                if n_done % 100 == 0 or n_done == len(keys):
                    eta = (time.time() - t1) / max(fetched + failed, 1) * (len(keys) - n_done)
                    log(f"   {repo} dataset records {n_done:,}/{len(keys):,} (new {fetched}, reused {reused}, failed {failed}) ETA {eta / 60:.1f} min")
            status["dataset_records"] = dict(keys=len(keys), fetched=fetched, reused=reused, failed=failed)
            if failed:
                status["status"] = f"complete facets; {failed} dataset records failed (rerun to retry)"
        status["finished"] = now()
        write_atomic(out_dir / "manifest.json", json.dumps(status, indent=2, ensure_ascii=False).encode("utf-8"))
        summary.append(status)
        icon = "✅" if status["status"] == "complete" else "⚠️"
        log(f"{icon} {repo}: {status['status']}; {status['items']:,} of {status['total_reported'] or 0:,} items in {status['pages']} pages "
            f"({status['pages_reused']} reused)")

    # A run with --repos updates only its own rows: keep the other repositories' rows already in the summary.
    ran = {r["repo"] for r in summary}
    earlier = json.loads(SUMMARY_FILE.read_bytes()) if SUMMARY_FILE.exists() else []
    summary = [r for r in earlier if r["repo"] not in ran] + summary
    write_atomic(SUMMARY_FILE, json.dumps(summary, indent=2, ensure_ascii=False).encode("utf-8"))
    log("🏁 summary: " + " | ".join(f"{r['repo']} {r['items']:,}/{r['total_reported'] or 0:,} {r['status']}" for r in summary))
    # Counts here are raw hits, with duplicates across repositories. They are NOT dataset counts.
