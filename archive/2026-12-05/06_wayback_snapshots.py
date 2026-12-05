# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "tzdata==2026.6",      # Windows has no system time-zone database; needed for America/Puerto_Rico timestamps
#   "truststore==0.10.5",  # use the operating system's certificate store, as a browser does (see step 05)
# ]
# ///
# =============================================================================
# 06_wayback_snapshots.py
# Purpose : Permanence protection E (decision 2026-12-05): make sure every catalog entry's
#           landing page has a copy in the Internet Archive's Wayback Machine, so that if
#           a site goes dark people can still read what the dataset was, who made it and
#           how to cite it. (A landing page is not the data itself: rescue copies of data
#           are protection F, deferred.)
#             1. look up the newest existing snapshot (Wayback availability API, read-only)
#             2. if there is none, or it is older than MAX_SNAPSHOT_AGE_DAYS, and the page
#                works today (link check «activo»), ask Save Page Now to capture it
#           Dead or blocked pages are only looked up, never saved: a capture of a 404 or a
#           bot check is worthless, while an older good snapshot is exactly what we want.
# Inputs  : catalog/datasets.jsonl, and the newest D:\basebiobori_data\link_checks\checks_*.csv
#           (step 05: tells which pages work today, and where each link really lands)
# Outputs : D:\basebiobori_data\wayback\wayback_<RUN_LABEL>.csv, one row per entry.
#           History, like the link checks. Step 03 copies the newest snapshot into the catalog.
# Run     : uv run scripts/06_wayback_snapshots.py      then rerun step 03.
#           Saving is slow on purpose (anonymous Save Page Now, one capture at a time):
#           watch the progress lines; rerun to resume.
# =============================================================================

# %% ⚙️ Settings
# =============================================================================
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

RUN_LABEL = datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%Y-%m-%d")
RESUME = True                  # True = skip entries already done in today's file; False = start today's file again
SAVE_MISSING = True            # False = look up only, never ask the Archive to capture anything
MAX_SNAPSHOT_AGE_DAYS = 365    # a snapshot older than this is refreshed (if the page works today)
LOOKUP_INTERVAL_S = 1.0        # between availability lookups
SAVE_INTERVAL_S = 15           # between captures; anonymous Save Page Now is rate-limited and shared by everyone
SAVE_TIMEOUT_S = 180           # a capture takes ~20 s; slow sites take longer
LOOKUP_TIMEOUT_S = 60
MAX_RETRIES = 4                # on 429 / 5xx / timeout, with growing waits
USER_AGENT = "base-bio-bori-wayback/0.1 (+https://github.com/base-bio-bori/base-bio-bori)"   # no personal contact details

# %% 📁 Paths (anchored to the project root, not the working directory)
# =============================================================================
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CATALOG = PROJECT_ROOT / "catalog" / "datasets.jsonl"
LINK_CHECKS_DIR = Path(r"D:\basebiobori_data\link_checks")
OUT_DIR = Path(r"D:\basebiobori_data\wayback")
OUT_FILE = OUT_DIR / f"wayback_{RUN_LABEL}.csv"

# %% 1. Helpers
# =============================================================================
import csv
import json
import socket
import time
import urllib.error
import urllib.parse
import urllib.request

import truststore

truststore.inject_into_ssl()

FIELDS = ["entry_id", "landing_url", "link_status", "action", "wayback_url", "wayback_timestamp", "detail", "done"]


def now() -> str:
    return datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%Y-%m-%d %H:%M:%S %Z")


def get(url: str, timeout: int) -> urllib.request.addinfourl:
    """GET with retries on 429 / 5xx / timeouts. Raises after MAX_RETRIES so a failure is never silent."""
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": USER_AGENT}), timeout=timeout)
        except urllib.error.HTTPError as err:
            if err.code not in (429, 500, 502, 503, 504, 520, 523) or attempt == MAX_RETRIES:
                raise
            wait = int(err.headers.get("Retry-After") or 0) or 60 * attempt
        except (urllib.error.URLError, TimeoutError, socket.timeout, ConnectionError):
            if attempt == MAX_RETRIES:
                raise
            wait = 30 * attempt
        print(f"{now()}    ⏳ retry {attempt}/{MAX_RETRIES - 1} in {wait} s", flush=True)
        time.sleep(wait)
    raise RuntimeError("unreachable")


def lookup(url: str) -> tuple[str, str]:
    """Newest good (HTTP 200) snapshot → (wayback_url, timestamp), or ('', '') if none."""
    with get("https://archive.org/wayback/available?url=" + urllib.parse.quote(url, safe=""), LOOKUP_TIMEOUT_S) as r:
        snap = json.loads(r.read()).get("archived_snapshots", {}).get("closest") or {}
    if snap.get("available") and snap.get("status") == "200":
        return snap["url"].replace("http://web.archive.org", "https://web.archive.org"), snap["timestamp"]
    return "", ""


def save(url: str) -> tuple[str, str]:
    """Ask Save Page Now for a capture. The answer redirects to the new snapshot: /web/<timestamp>/<url>."""
    with get("https://web.archive.org/save/" + url, SAVE_TIMEOUT_S) as r:
        final = r.url
    ts = final.split("/web/", 1)[1].split("/", 1)[0] if "/web/" in final else ""
    return (final, ts) if ts[:14].isdigit() else ("", "")


def landing(e: dict, chk: dict | None) -> str:
    """Where the link really lands (from step 05). GBIF entries were checked through the API, so their
    landing page is rebuilt as the public dataset page."""
    if chk and chk.get("final_url", "").startswith("https://api.gbif.org/"):
        return f"https://www.gbif.org/dataset/{e['home_id']}"
    return (chk or {}).get("final_url") or e["url"]


# %% 2. What to do
# =============================================================================
entries = [json.loads(l) for l in CATALOG.read_text(encoding="utf-8").splitlines() if l.strip()]
runs = sorted(LINK_CHECKS_DIR.glob("checks_*.csv"))
assert runs, "no link check yet: run step 05 first (it says which pages work and where links land)"
with open(runs[-1], encoding="utf-8", newline="") as f:
    checks = {r["entry_id"]: r for r in csv.DictReader(f)}
OUT_DIR.mkdir(parents=True, exist_ok=True)
done = set()
if RESUME and OUT_FILE.exists():
    with open(OUT_FILE, encoding="utf-8", newline="") as f:
        done = {r["entry_id"] for r in csv.DictReader(f)}
elif OUT_FILE.exists():
    OUT_FILE.unlink()
todo = [e for e in entries if e["entry_id"] not in done]
cutoff = (datetime.now(timezone.utc) - timedelta(days=MAX_SNAPSHOT_AGE_DAYS)).strftime("%Y%m%d%H%M%S")
print(f"{now()} 🏛️  Wayback for {len(todo):,} entries ({len(done):,} already done today), link check {runs[-1].name}; "
      f"save missing: {SAVE_MISSING}, refresh snapshots older than {MAX_SNAPSHOT_AGE_DAYS} days → {OUT_FILE}", flush=True)

# %% 3. Look up, save where needed, append each row as it finishes
# =============================================================================
new_file = not OUT_FILE.exists()
counts, t0, saves = {}, time.time(), 0
with open(OUT_FILE, "a", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=FIELDS)
    if new_file:
        w.writeheader()
    for n, e in enumerate(todo, 1):
        chk = checks.get(e["entry_id"])
        status = chk["link_status"] if chk else "sin verificar"
        url = landing(e, chk)
        row = dict(entry_id=e["entry_id"], landing_url=url, link_status=status, action="", wayback_url="", wayback_timestamp="", detail="", done="")
        try:
            snap, ts = lookup(url)
            time.sleep(LOOKUP_INTERVAL_S)
            fresh = bool(ts) and ts >= cutoff
            if fresh:
                row.update(action="existing", wayback_url=snap, wayback_timestamp=ts)
            elif SAVE_MISSING and status == "activo":
                try:
                    new, new_ts = save(url)
                    saves += 1
                    time.sleep(SAVE_INTERVAL_S)
                    if new:
                        row.update(action="saved", wayback_url=new, wayback_timestamp=new_ts)
                    else:   # capture failed: keep the older snapshot if there is one
                        row.update(action="save failed", wayback_url=snap, wayback_timestamp=ts, detail="Save Page Now returned no snapshot")
                except Exception as err:
                    row.update(action="save failed", wayback_url=snap, wayback_timestamp=ts, detail=f"{type(err).__name__}: {err}"[:200])
            else:
                why = "not saved: link is " + status if status != "activo" else "not saved: SAVE_MISSING is False"
                row.update(action="existing (old)" if ts else "none", wayback_url=snap, wayback_timestamp=ts, detail=why)
        except Exception as err:   # lookup failed after retries: record it; a rerun tomorrow retries
            row.update(action="lookup failed", detail=f"{type(err).__name__}: {err}"[:200])
        row["done"] = now()
        w.writerow(row)
        f.flush()
        counts[row["action"]] = counts.get(row["action"], 0) + 1
        if n % 25 == 0 or n == len(todo):
            eta = (time.time() - t0) / n * (len(todo) - n)
            print(f"{now()}    {n:,}/{len(todo):,} | " + ", ".join(f"{k} {v:,}" for k, v in sorted(counts.items()))
                  + f" | ETA {eta / 60:.0f} min (rough: depends on how many need saving)", flush=True)

# %% 4. Report
# =============================================================================
with open(OUT_FILE, encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))
total = {}
for r in rows:
    total[r["action"]] = total.get(r["action"], 0) + 1
with_snap = sum(bool(r["wayback_url"]) for r in rows)
print(f"{now()} 📊 {len(rows):,} entries: " + ", ".join(f"{k} {v:,}" for k, v in sorted(total.items()))
      + f" | with a snapshot: {with_snap:,}")
print(f"{now()} 💾 {OUT_FILE}. Next: rerun scripts/03_screen_datasets.py")
print(f"{now()} ✅ done")
