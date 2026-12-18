# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "tzdata==2026.6",      # Windows has no system time-zone database; needed for America/Puerto_Rico timestamps
#   "pyyaml==6.0.4",       # catalog/layers.yaml (the island-wide layers of the Capas page)
#   "truststore==0.10.5",  # use the operating system's certificate store, as a browser does: Python's own
#                          # store rejected valid chains (BCO-DMO, "self-signed certificate in chain")
# ]
# ///
# =============================================================================
# 05_check_links.py
# Purpose : Permanence protection C (decision 2026-12-05): check that every catalog
#           entry's link still leads somewhere. One polite request per entry; the result
#           is recorded, never acted on: an entry whose link is dead is NOT removed
#           (protection D: it stays in the catalog and is listed as a gap).
# Inputs  : catalog/datasets.jsonl (entry_id, url, doi)
#           catalog/layers.yaml: every link of each island-wide layer (since 2026-12-18): its url, each access
#             link and each cloud file of its clip code. Rows have entry_id «layer:<id>/url», «layer:<id>/access/<n>»
#             or «layer:<id>/file/<n>» (n from 1), so step 03, which matches «bbb-…» ids, ignores them.
# Outputs : D:\basebiobori_data\link_checks\checks_<RUN_LABEL>.csv
#             one row per entry: status, HTTP code, final URL, detail, time.
#             This is HISTORY (a site's state on a given day cannot be re-observed later),
#             so it lives beside the raw data, not in the rebuildable derived\ folder.
#             Step 03 copies the latest run's status into the catalog on its next run.
# Statuses: activo          the page answered 2xx (and is not a bot check)
#           movido          a non-DOI link answered with a PERMANENT redirect (301/308) to
#                           another address: update the link. DOIs redirect by design and are
#                           never «movido».
#           sin acceso      404 / 410, a DOI that doi.org does not know, or a domain that no
#                           longer exists
#           no comprobable  we could not tell: 401/403/429/5xx, timeout, TLS error, bot check.
#                           The site may be fine; check again later. Never counted as dead.
# GBIF    : www.gbif.org answers 403 to automated requests, and we do not pose as a browser.
#           GBIF entries are checked through GBIF's own API instead (api.gbif.org/v1/dataset/<key>):
#           registered → activo; marked deleted → sin acceso; unknown key (404) → sin acceso.
# Run     : uv run scripts/05_check_links.py           then rerun step 03 (datasets); fix a layer link by hand in
#           catalog/layers.yaml, then rerun step 11
# RUN LOG 2026-12-18 16:52 AST: 71 layer links: activo 66, movido 1 (Web Soil Survey → /app/, fixed), no comprobable 4
#           (Daymet's three ORNL DOIs answer 403 to scripts; pubs.usgs.gov timed out). None dead.
# Resume  : rows already in this run's file are skipped (RESUME = True); progress every 50.
# =============================================================================

# %% ⚙️ Settings
# =============================================================================
from datetime import datetime
from zoneinfo import ZoneInfo

RUN_LABEL = datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%Y-%m-%d")   # one file per day
RESUME = True                  # True = skip entries already checked in this run's file; False = check all again
RECHECK_UNSURE = True          # True = on resume, check «no comprobable» rows again (a timeout or 5xx may have passed)
WORKERS = 6                    # threads (I/O-bound); each publisher is still asked at most once per interval
PER_PUBLISHER_INTERVAL_S = 1.0 # min. seconds between requests to one publisher (DOI prefix, or host for plain URLs)
TIMEOUT_S = 30
TRANSIENT_RETRIES = 1          # one more try after a timeout / 429 / 5xx, after RETRY_WAIT_S
RETRY_WAIT_S = 10
USER_AGENT = "base-bio-bori-link-checker/0.1 (+https://github.com/base-bio-bori/base-bio-bori)"   # no personal contact details
GBIF_API_INTERVAL_S = 0.4      # GBIF entries are checked through its API (see check_gbif); same pace as step 02
BOT_CHECK_WORDS = ["captcha", "challenge", "cf-chl", "are you a robot", "access denied"]   # in the final URL or page title

# %% 📁 Paths (anchored to the project root, not the working directory)
# =============================================================================
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CATALOG = PROJECT_ROOT / "catalog" / "datasets.jsonl"
LAYERS = PROJECT_ROOT / "catalog" / "layers.yaml"
OUT_DIR = Path(r"D:\basebiobori_data\link_checks")
OUT_FILE = OUT_DIR / f"checks_{RUN_LABEL}.csv"

# %% 1. Helpers
# =============================================================================
import csv
import json
import os
import re
import socket
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

import truststore
import yaml

truststore.inject_into_ssl()   # every HTTPS request below uses the Windows / macOS / Linux system store

FIELDS = ["entry_id", "url", "link_status", "http_status", "final_url", "redirects", "detail", "checked"]


def now() -> str:
    return datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%Y-%m-%d %H:%M:%S %Z")


_chain = threading.local()   # redirect codes seen by the current thread's request


class Chain(urllib.request.HTTPRedirectHandler):
    """Follow redirects as usual, but remember each status code (to tell 301/308 from 302/303/307)."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _chain.codes.append(code)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


OPENER = urllib.request.build_opener(Chain)
_last, _locks, _guard = {}, {}, threading.Lock()


def wait_turn(key: str, interval: float = PER_PUBLISHER_INTERVAL_S) -> None:
    """At most one request per interval to each publisher."""
    with _guard:
        lock = _locks.setdefault(key, threading.Lock())
    with lock:
        gap = interval - (time.monotonic() - _last.get(key, 0))
        if gap > 0:
            time.sleep(gap)
        _last[key] = time.monotonic()


def publisher(url: str) -> str:
    m = re.match(r"https?://doi\.org/(10\.\d+)/", url)
    return m.group(1) if m else urllib.parse.urlparse(url).netloc   # a DOI prefix is one publisher


def check_gbif(e: dict, row: dict) -> dict:
    api = f"https://api.gbif.org/v1/dataset/{e['home_id']}"
    for attempt in range(TRANSIENT_RETRIES + 1):
        wait_turn("api.gbif.org", GBIF_API_INTERVAL_S)
        try:
            with urllib.request.urlopen(urllib.request.Request(api, headers={"User-Agent": USER_AGENT}), timeout=TIMEOUT_S) as r:
                j = json.loads(r.read())
            row.update(http_status=r.status, final_url=api)
            if j.get("deleted"):
                row.update(link_status="sin acceso", detail=f"GBIF API: dataset deleted on {j['deleted'][:10]}")
            else:
                row.update(link_status="activo", detail="GBIF API: dataset registered")
            break
        except urllib.error.HTTPError as err:
            row.update(http_status=err.code, final_url=api)
            if err.code == 404:
                row.update(link_status="sin acceso", detail="GBIF API: dataset key unknown")
                break
            row.update(link_status="no comprobable", detail=f"GBIF API: HTTP {err.code}")
            if err.code not in (429, 500, 502, 503, 504):
                break
        except Exception as err:
            row.update(link_status="no comprobable", detail=f"GBIF API: {type(err).__name__}: {err}"[:200])
        if attempt < TRANSIENT_RETRIES:
            time.sleep(RETRY_WAIT_S)
    row["checked"] = now()
    return row


def check(e: dict) -> dict:
    url, is_doi = e["url"], e["url"].startswith("https://doi.org/")
    row = dict(entry_id=e["entry_id"], url=url, link_status="", http_status="", final_url="", redirects="", detail="", checked="")
    # Only links that land on gbif.org: GBIF's own DOIs (10.15468) and gbif.org URLs. A GBIF dataset
    # whose DOI belongs to another publisher (PANGAEA, Zootaxa…) is checked at that DOI like any other.
    if e.get("home_repository") == "gbif" and (url.startswith("https://doi.org/10.15468/") or "gbif.org" in url):
        return check_gbif(e, row)
    for attempt in range(TRANSIENT_RETRIES + 1):
        wait_turn(publisher(url))
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml,*/*;q=0.8"})
        transient = False
        _chain.codes = []
        try:
            with OPENER.open(req, timeout=TIMEOUT_S) as r:   # GET, but read only the start of the page
                head = r.read(4096).decode("utf-8", "replace").lower()
                chain = list(_chain.codes)
                row.update(http_status=r.status, final_url=r.url, redirects=" ".join(map(str, chain)))
                title = (re.search(r"<title[^>]*>(.*?)</title>", head, re.S) or [None, ""])[1]
                if any(w in r.url.lower() or w in title for w in BOT_CHECK_WORDS):
                    row.update(link_status="no comprobable", detail="bot check page")
                elif not is_doi and any(c in (301, 308) for c in chain) and r.url.rstrip("/") != url.rstrip("/"):
                    row.update(link_status="movido", detail=f"permanent redirect to {r.url}")
                else:
                    row.update(link_status="activo")
        except urllib.error.HTTPError as err:
            row.update(http_status=err.code, final_url=err.url or "", redirects=" ".join(map(str, _chain.codes)))
            if err.code in (404, 410):
                row.update(link_status="sin acceso",
                           detail="DOI not registered at doi.org" if is_doi and urllib.parse.urlparse(err.url or url).netloc == "doi.org"
                           else f"HTTP {err.code} at the landing page")
            else:
                transient = err.code in (429, 500, 502, 503, 504)
                row.update(link_status="no comprobable", detail=f"HTTP {err.code}")
        except urllib.error.URLError as err:
            reason = err.reason
            if isinstance(reason, socket.gaierror):
                row.update(link_status="sin acceso", detail=f"domain not found: {reason}")
            else:
                transient = isinstance(reason, (TimeoutError, socket.timeout, ConnectionError))
                kind = "TLS error" if isinstance(reason, ssl.SSLError) else type(reason).__name__
                row.update(link_status="no comprobable", detail=f"{kind}: {reason}"[:200])
        except (TimeoutError, socket.timeout, ConnectionError) as err:
            transient = True
            row.update(link_status="no comprobable", detail=f"{type(err).__name__}: {err}"[:200])
        except Exception as err:   # anything else is recorded, never raised: one bad site must not stop the run
            row.update(link_status="no comprobable", detail=f"{type(err).__name__}: {err}"[:200])
        row["checked"] = now()
        if not transient or attempt == TRANSIENT_RETRIES:
            return row
        time.sleep(RETRY_WAIT_S)
    return row


# %% 2. What to check
# =============================================================================
entries = [json.loads(l) for l in CATALOG.read_text(encoding="utf-8").splitlines() if l.strip()]
n_datasets = len(entries)
# The Capas layers: each link is checked on its own, because a layer is only usable if its files still answer.
for L in yaml.safe_load(LAYERS.read_text(encoding="utf-8"))["layers"]:
    entries.append({"entry_id": f"layer:{L['id']}/url", "url": L["url"]})
    entries += [{"entry_id": f"layer:{L['id']}/access/{n}", "url": a["url"]} for n, a in enumerate(L.get("access", []), 1)]
    entries += [{"entry_id": f"layer:{L['id']}/file/{n}", "url": u} for n, u in enumerate((L.get("code") or {}).get("urls", []), 1)]
print(f"{now()} 📚 {n_datasets:,} catalog entries and {len(entries) - n_datasets:,} layer links", flush=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)
done = set()
if RESUME and OUT_FILE.exists():
    with open(OUT_FILE, encoding="utf-8", newline="") as f:
        kept = list(csv.DictReader(f))
    if RECHECK_UNSURE:   # drop the unsure rows from today's file (rewritten atomically) so they are checked again
        unsure = sum(r["link_status"] == "no comprobable" for r in kept)
        kept = [r for r in kept if r["link_status"] != "no comprobable"]
        tmp = OUT_FILE.with_suffix(".csv.tmp")
        with open(tmp, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(kept)
        os.replace(tmp, OUT_FILE)
        print(f"{now()} 🔁 {unsure:,} «no comprobable» rows from earlier today will be checked again", flush=True)
    done = {r["entry_id"] for r in kept}
elif OUT_FILE.exists():
    OUT_FILE.unlink()   # RESUME = False: start this day's file again
todo = [e for e in entries if e["entry_id"] not in done]
print(f"{now()} 🔗 checking {len(todo):,} links ({len(done):,} already checked today) with {WORKERS} workers, "
      f"≤ 1 request / {PER_PUBLISHER_INTERVAL_S:g} s per publisher → {OUT_FILE}", flush=True)

# %% 3. Check, appending each row as it finishes (a crash loses nothing already checked)
# =============================================================================
new_file = not OUT_FILE.exists()
counts, t0 = {}, time.time()
with open(OUT_FILE, "a", encoding="utf-8", newline="") as f, ThreadPoolExecutor(max_workers=WORKERS) as pool:
    w = csv.DictWriter(f, fieldnames=FIELDS)
    if new_file:
        w.writeheader()
    futures = [pool.submit(check, e) for e in todo]
    for n, fut in enumerate(as_completed(futures), 1):
        row = fut.result()
        w.writerow(row)
        f.flush()
        counts[row["link_status"]] = counts.get(row["link_status"], 0) + 1
        if n % 50 == 0 or n == len(todo):
            eta = (time.time() - t0) / n * (len(todo) - n)
            print(f"{now()}    {n:,}/{len(todo):,} | " + ", ".join(f"{k} {v:,}" for k, v in sorted(counts.items()))
                  + f" | ETA {eta / 60:.1f} min", flush=True)

# %% 4. Report
# =============================================================================
with open(OUT_FILE, encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))
total = {}
for r in rows:
    total[r["link_status"]] = total.get(r["link_status"], 0) + 1
print(f"{now()} 📊 {len(rows):,} links: " + ", ".join(f"{k} {v:,}" for k, v in sorted(total.items())))
for r in [r for r in rows if r["link_status"] in ("sin acceso", "movido")][:15]:
    print(f"{now()}    {r['link_status']:10s} {r['detail'][:60]:60s} {r['url']}")
lay = [r for r in rows if r["entry_id"].startswith("layer:")]
print(f"{now()} 🗺️  layer links: {len(lay):,}: " + ", ".join(f"{k} {v:,}" for k, v in sorted(
    {s: sum(r["link_status"] == s for r in lay) for s in {r["link_status"] for r in lay}}.items())))
for r in [r for r in lay if r["link_status"] != "activo"]:   # all of them: few, and each needs a look
    print(f"{now()}    {r['link_status']:14s} {r['entry_id']:40s} {r['detail'][:60]}  {r['url']}")
print(f"{now()} 💾 {OUT_FILE}. Next: rerun scripts/03_screen_datasets.py")
print(f"{now()} ✅ done")
