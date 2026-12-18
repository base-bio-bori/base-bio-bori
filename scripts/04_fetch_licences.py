# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "tzdata==2026.6",   # Windows has no system time-zone database; needed for America/Puerto_Rico timestamps
# ]
# ///
# =============================================================================
# 04_fetch_licences.py
# Purpose : Phase 2. Read the licence of every catalog entry that has none yet from its HOME
#           record's own metadata: DataONE and Harvard Dataverse (their search results carry no
#           licence), and since 2026-12-18 DataCite and the Forest Service archive too (their
#           search results had none; DataCite records gain licences over time). Each document is
#           saved byte for byte and the licence text pulled out of it. Nothing is guessed: no
#           licence found stays «no indicada», and "public data" or a disclaimer is not read as a
#           licence. A U.S. federal publisher is NOT taken to mean public domain: some of their
#           datasets are by non-federal authors, so only what the record states counts.
# Inputs  : catalog/datasets.jsonl (step 03; uses home_repository, home_id, doi, licence_status)
#           DataONE  https://cn.dataone.org/cn/v2/object/<pid>   the metadata document itself
#                    (EML, ISO 19139, FGDC or schema.org JSON-LD, by member node)
#           Dataverse https://dataverse.harvard.edu/api/datasets/:persistentId/?persistentId=doi:<doi>
#           DataCite  https://api.datacite.org/dois/<doi>   rightsList; for KNB and EDI DOIs with none,
#                     then the EML in DataONE (cn.dataone.org/cn/v2/object/doi:<doi>)
#           Forest Service RDA  https://www.fs.usda.gov/rds/archive/products/<ID>/_metadata_<ID>.xml (FGDC)
#           data.gov  the landing page DataCite points to (EPA datasets), whose "license" field names a licence page
# Outputs : D:\basebiobori_data\raw\phase2_repositories\<RUN_LABEL>\licence_docs\
#             <repo>\<sha1 of id>.xml|json   raw metadata, byte for byte (read-only once written)
#             manifest.csv                   id → file, fetched time, status
#           D:\basebiobori_data\derived\phase2\<RUN_LABEL>\licences.csv
#             one row per home record: format, field, verbatim text, label, status
# Run     : uv run scripts/04_fetch_licences.py          then rerun step 03 to put the
#           licences into catalog/datasets.jsonl
# Resume  : documents already on disk are not fetched again (RESUME = True).
# =============================================================================

# %% ⚙️ Settings
# =============================================================================
from datetime import datetime
from zoneinfo import ZoneInfo

RUN_LABEL = "2026-12-05"       # the harvest snapshot the catalog was screened from
RESUME = True                  # True = reuse documents on disk; False = fetch everything again
ONLY_MISSING = True            # True = only entries whose licence is «no indicada»
TIMEOUT_S = 90
MAX_RETRIES = 5
PAUSE_S = 1.0                  # between requests; DataONE and Dataverse are public, shared services
USER_AGENT = "base-bio-bori-catalog/0.1 (+https://github.com/base-bio-bori/base-bio-bori)"   # no personal contact details
MAX_TEXT = 400                 # licence text kept verbatim up to this many characters

# ISO 19139 and FGDC constraint fields also hold citations, disclaimers and "accessLevel: Public".
# Keep one only if it actually speaks of a licence or rights; never read openness as a licence.
RIGHTS_WORDS = ["licen", "creative commons", "creativecommons", "cc0", "cc-by", "cc by", "public domain",
                "publicdomain", "copyright", "rights reserved", "terms of use", "data use", "data policy", "usage policy",
                "without additional permission"]   # the Forest Service archive's grant: «can be used without additional permissions or fees»
# Texts that state nothing (FGDC "None", "N/A"): kept in the table, but not counted as a licence.
EMPTY_TEXTS = {"none", "none.", "n/a", "na", "unknown", "not applicable", "null", "-"}

# %% 📁 Paths (anchored to the project root, not the working directory)
# =============================================================================
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CATALOG = PROJECT_ROOT / "catalog" / "datasets.jsonl"
DOC_DIR = Path(r"D:\basebiobori_data\raw\phase2_repositories") / RUN_LABEL / "licence_docs"
OUT_TABLE = Path(r"D:\basebiobori_data\derived\phase2") / RUN_LABEL / "licences.csv"

# %% 1. Helpers: timestamps, polite fetch, atomic write, licence label
# =============================================================================
import csv
import hashlib
import io
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET


def now() -> str:
    return datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%Y-%m-%d %H:%M:%S %Z")


def fetch(u: str) -> bytes:
    """GET with retries. Raises after MAX_RETRIES so a failure is never silent."""
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            req = urllib.request.Request(u, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
                return r.read()
        except urllib.error.HTTPError as err:
            if err.code not in (429, 500, 502, 503, 504) or attempt == MAX_RETRIES:
                raise
            wait = int(err.headers.get("Retry-After") or 0) or 2 ** attempt * 5
        except (urllib.error.URLError, TimeoutError):
            if attempt == MAX_RETRIES:
                raise
            wait = 2 ** attempt * 5
        print(f"{now()}    ⏳ retry {attempt}/{MAX_RETRIES - 1} in {wait} s", flush=True)
        time.sleep(wait)
    raise RuntimeError("unreachable")


def write_atomic(path: Path, data: bytes) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def clean(t: str) -> str:
    return re.sub(r"\s+", " ", t or "").strip()


def licence_label(t: str) -> str:
    """Short label for a standard licence; anything else is kept verbatim (trimmed), never guessed.
    Same mapping as step 03, plus the plain-English names EML authors write out."""
    low = t.lower()
    if "publicdomain/zero" in low or "cc0" in low or "waived all rights" in low or "public domain dedication" in low:
        return "CC0-1.0"
    # EPA's licence page (read 2026-12-18): «all data produced by the U.S EPA is by default in the public domain»
    if "pasteur.epa.gov/license" in low:
        return "U.S. public domain (EPA Data License)"
    m = re.search(r"licenses/(by(?:-nc)?(?:-sa|-nd)?)/(\d\.\d)", low) or re.search(r"cc[- ](by(?:-nc)?(?:-sa|-nd)?)[- ](\d\.\d)", low)
    if m:
        return f"CC-{m.group(1).upper().replace(' ', '-')}-{m.group(2)}"
    # Written out: "Creative Commons Attribution 4.0", "…Attribution (CC-BY) 4.0 License",
    # "…Attribution Non Commercial (CC-BY) 4.0" (the words win over the code in brackets),
    # and the same with the spaces lost ("ThisworkislicensedunderaCreativeCommonsAttribution…").
    m = re.search(r"creativecommonsattribution(non-?commercial)?(?:\(cc-?by(?:-nc)?\))?(?:international)?(?:license)?(\d\.\d)", re.sub(r"\s", "", low))
    if m:
        return f"CC-BY{'-NC' if m.group(1) else ''}-{m.group(2)}"
    return t[:MAX_TEXT]


# %% 2. Pull the licence out of each metadata format
# =============================================================================
def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].split(":")[-1]


def from_xml(body: bytes) -> tuple[str, str, str]:
    """→ (format, field, verbatim text). Namespace-agnostic: matches on local tag names."""
    root = ET.fromstring(body)
    fmt = {"eml": "EML", "MD_Metadata": "ISO 19139", "MI_Metadata": "ISO 19139", "metadata": "FGDC"}.get(local(root.tag), local(root.tag))
    els = list(root.iter())
    text_of = lambda e: clean(" ".join(e.itertext()))
    # EML 2.2: <licensed><licenseName/><url/></licensed> is the structured licence; prefer it.
    for e in els:
        if local(e.tag) == "licensed":
            parts = {local(c.tag): text_of(c) for c in e}
            t = " ".join(x for x in [parts.get("licenseName"), parts.get("url")] if x)
            if t:
                return fmt, "licensed", t
    for e in els:
        if local(e.tag) == "intellectualRights" and text_of(e):
            return fmt, "intellectualRights", text_of(e)
    # ISO 19139 (otherConstraints, useLimitation) and FGDC (useconst, accconst): rights wording only, and only the
    # sentence that carries it (these fields run on into citations and disclaimers). FGDC fields were taken whole until
    # 2026-12-18, which read «None. Users are advised…» and an acknowledgement request as licences.
    for field in ["otherConstraints", "useLimitation", "useconst", "accconst"]:
        for e in els:
            if local(e.tag) == field:
                # a sentence ends after a word of 2+ lower-case letters, so «U.S. Government» is not cut
                for sentence in re.split(r"(?<=[a-z]{2}[.;])\s+(?=[A-Z])", text_of(e)):
                    if any(w in sentence.lower() for w in RIGHTS_WORDS):
                        return fmt, field, sentence
    return fmt, "", ""


def from_json(body: bytes, repo: str) -> tuple[str, str, str]:
    if repo == "datagov":    # catalog.data.gov dataset page (HTML): its embedded "license": "<url>"
        m = re.search(rb'"license"\s*:\s*"([^"]+)"', body)
        return "data.gov page", ("license" if m else ""), (m.group(1).decode() if m else "")
    j = json.loads(body)
    if repo == "dataverse":
        lv = j.get("data", {}).get("latestVersion", {})
        lic = lv.get("license")
        if isinstance(lic, dict) and (lic.get("uri") or lic.get("name")):
            return "Dataverse API", "license", clean(f"{lic.get('name', '')} {lic.get('uri', '')}")
        if lv.get("termsOfUse"):
            return "Dataverse API", "termsOfUse", clean(lv["termsOfUse"])
        return "Dataverse API", "", ""
    if repo == "datacite":   # DataCite REST API: attributes.rightsList [{rights, rightsUri}]
        rl = j.get("data", {}).get("attributes", {}).get("rightsList") or []
        t = clean(" ".join(f"{r.get('rights', '')} {r.get('rightsUri', '')}" for r in rl))
        return "DataCite API", ("rightsList" if t else ""), t
    lic = j.get("license")   # schema.org JSON-LD (BCO-DMO, HydroShare, OBIS): a string, an object or a list
    vals = lic if isinstance(lic, list) else [lic]
    t = clean(" ".join(v.get("url") or v.get("@id") or v.get("name") or "" if isinstance(v, dict) else str(v) for v in vals if v))
    return "schema.org", ("license" if t else ""), t


# %% 3. Which home records to read
# =============================================================================
entries = [json.loads(l) for l in CATALOG.read_text(encoding="utf-8").splitlines() if l.strip()]
todo = [e for e in entries
        if e["home_repository"].split(" ")[0] in ("dataone", "dataverse", "datacite", "usfs_rda")
        # «no indicada», or found by this step before: the output table is rebuilt whole each run, so a licence
        # an earlier run found must be read again (from the document on disk) or step 03 would lose it (bug fixed 2026-12-18)
        and (e["licence_status"] == "no indicada" or (e.get("licence_source") or "").endswith("(step 04)") or not ONLY_MISSING)]
assert all(e.get("home_id") for e in todo), "catalog has no home_id: rerun step 03 first"
print(f"{now()} 🚀 licences for {len(todo):,} catalog entries (home DataONE / Dataverse / DataCite / Forest Service"
      f"{', licence «no indicada»' if ONLY_MISSING else ''}) → {DOC_DIR}", flush=True)

# %% 4. Fetch (resumable), parse, record
# =============================================================================
rows, t0, fetched = [], time.time(), 0
for n, e in enumerate(todo, 1):
    repo = e["home_repository"].split(" ")[0]
    sid = e["home_id"]
    # The documents to read, in order; the first that states a licence wins. The first document's file is named after
    # the home id (as before 2026-12-18, so documents already on disk are reused); a second one after id + "|2".
    if repo == "dataverse":
        docs = [("dataverse", "https://dataverse.harvard.edu/api/datasets/:persistentId/?persistentId=" + urllib.parse.quote(
            sid if sid.startswith("doi:") else f"doi:{e['doi']}", safe=":/"))]
    elif repo == "datacite":
        docs = [("datacite", "https://api.datacite.org/dois/" + urllib.parse.quote(sid, safe="/"))]
        if sid.startswith(("10.5063/", "10.6073/")):   # KNB and EDI: the EML in DataONE often states what DataCite lacks
            docs.append(("dataone", "https://cn.dataone.org/cn/v2/object/" + urllib.parse.quote("doi:" + sid.upper(), safe="")))
    elif repo == "usfs_rda":
        rds = sid.split("/")[-1].upper()   # 10.2737/rds-2023-0004 → RDS-2023-0004
        docs = [("usfs_rda", f"https://www.fs.usda.gov/rds/archive/products/{rds}/_metadata_{rds}.xml")]
    else:
        docs = [("dataone", "https://cn.dataone.org/cn/v2/object/" + urllib.parse.quote(sid, safe=""))]
    out_dir = DOC_DIR / repo
    out_dir.mkdir(parents=True, exist_ok=True)
    row = dict(entry_id=e["entry_id"], repo=repo, source_id=sid, url="", file="", format="", licence_field="",
               licence_text="", licence_label="", licence_status="no indicada", fetch_status="", fetched=now())
    for i, (kind, u) in enumerate(docs):
        stem = hashlib.sha1((sid if i == 0 else f"{sid}|{i + 1}").encode()).hexdigest()
        existing = [p for p in out_dir.glob(stem + ".*") if not p.name.endswith(".tmp")]
        row["url"] = u
        try:
            if RESUME and existing:
                path, body = existing[0], existing[0].read_bytes()
                row["fetch_status"] = "reused"
            else:
                body = fetch(u)
                path = out_dir / f"{stem}.{'html' if kind == 'datagov' else 'json' if body.lstrip()[:1] in (b'{', b'[') else 'xml'}"
                write_atomic(path, body)
                row["fetch_status"] = "fetched"
                fetched += 1
                time.sleep(PAUSE_S)
            row["file"] = str(path.relative_to(DOC_DIR))
            if kind == "datagov":
                fmt, field, text = from_json(body, kind)
            else:
                fmt, field, text = from_json(body, kind) if path.suffix == ".json" else from_xml(body)
            if kind == "datacite" and not text:   # landing page on data.gov: its page names the licence (EPA)
                landing = json.loads(body).get("data", {}).get("attributes", {}).get("url") or ""
                if landing.startswith("https://catalog.data.gov/dataset/"):
                    docs.append(("datagov", landing))
            row.update(format=fmt, licence_field=field, licence_text=text[:MAX_TEXT])
            if text and text.lower().strip(" .") not in {x.strip(" .") for x in EMPTY_TEXTS}:
                row.update(licence_label=licence_label(text), licence_status="stated")
                break
        except ET.ParseError as err:          # a document that isn't valid XML: kept on disk, flagged
            row["fetch_status"] = f"parse error: {err}"
        except Exception as err:              # network or HTTP failure: rerun to retry just these
            row["fetch_status"] = f"failed: {type(err).__name__}: {err}"
    rows.append(row)
    if n % 25 == 0 or n == len(todo):
        eta = (time.time() - t0) / max(fetched, 1) * (len(todo) - n) if fetched else 0
        ok = sum(r["licence_status"] == "stated" for r in rows)
        bad = sum(r["fetch_status"].startswith(("failed", "parse")) for r in rows)
        print(f"{now()}    {n:,}/{len(todo):,} | licence found {ok:,} | failed {bad:,} | ETA {eta / 60:.1f} min", flush=True)

# %% 5. Write the table atomically and report
# =============================================================================
OUT_TABLE.parent.mkdir(parents=True, exist_ok=True)
buf = io.StringIO()
w = csv.DictWriter(buf, fieldnames=list(rows[0]))
w.writeheader()
w.writerows(rows)
write_atomic(OUT_TABLE, buf.getvalue().encode("utf-8"))

stated = [r for r in rows if r["licence_status"] == "stated"]
print(f"{now()} 📜 {len(stated):,} of {len(rows):,} home records state a licence; "
      f"{sum(r['fetch_status'].startswith(('failed', 'parse')) for r in rows):,} failed (rerun to retry)")
for lab, k in sorted(((lab, sum(r["licence_label"] == lab for r in stated)) for lab in {r["licence_label"] for r in stated}), key=lambda x: -x[1])[:12]:
    print(f"{now()}    {k:4d}  {lab[:110]}")
print(f"{now()} 💾 wrote {OUT_TABLE}. Next: rerun scripts/03_screen_datasets.py")
print(f"{now()} ✅ done")
