# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "tzdata==2026.6",      # Windows has no system time-zone database; needed for America/Puerto_Rico timestamps
#   "truststore==0.10.5",  # operating-system certificate store (same reason as step 05)
# ]
# ///
# =============================================================================
# 10_build_common_names.py
# Purpose : Add Spanish and English common names, beyond GBIF's, to the species of the index (step 07).
#           GBIF has a Spanish name for about a fifth of Puerto Rico's species, and few local ones
#           («carpintero de Puerto Rico», «coquí guajón»). Sources chosen by the project lead (DECISIONS 2026-12-17):
#             1. Puerto Rican documents, transcribed by hand from the page images (names exactly as printed):
#                - DRNA, Hojas de Nuestro Ambiente P-025 «Los reptiles de Puerto Rico» (Feb 2008)
#                - DRNA, Hojas de Nuestro Ambiente P-021 «Los anfibios de Puerto Rico» (Oct 2007)
#                - DRNA, Hojas de Nuestro Ambiente P-018 «Las plantas vulnerables y en peligro de extinción» (Jul 2007)
#                - Little & Woodbury (1980), Rare and Endemic Trees of Puerto Rico and the Virgin Islands,
#                  USDA Forest Service Conservation Research Report 27
#             2. iNaturalist's taxonomy export (Spanish and English names; a name tagged with country PR is marked)
#           Every name keeps its source. Nothing here replaces GBIF's names; step 11 shows these beside them.
# Inputs  : D:\basebiobori_data\raw\common_names\<SOURCE_DATE>\*_transcribed.csv   (hand transcriptions)
#           D:\basebiobori_data\raw\common_names\inaturalist_<INAT_DATE>\inaturalist-taxonomy.dwca.zip
#           D:\basebiobori_data\derived\gbif_species\species_<date>.json            (step 07, the newest)
#           GBIF API /species/match, for the scientific names of the transcribed documents (a few hundred)
# Outputs : D:\basebiobori_data\derived\common_names\common_names_<SOURCE_DATE>.json
#             {"built", "sources": [...], "species": {"<GBIF key>": {"es": [[name, source], …], "en": [...]}}, "unmatched": [...]}
#           D:\basebiobori_data\derived\common_names\common_names_<SOURCE_DATE>_transcribed.csv  (every transcribed name, its match)
# Run     : uv run scripts/10_build_common_names.py   (about 5 minutes: GBIF matching, and reading iNaturalist's 400 MB taxa.csv)
# =============================================================================

# %% ⚙️ Settings
# =============================================================================
from datetime import datetime
from zoneinfo import ZoneInfo

SOURCE_DATE = "2026-12-17"     # folder of the transcribed documents
INAT_DATE = "2026-12-01"       # date of iNaturalist's export (its files are stamped with it)
MIN_CONFIDENCE = 90            # GBIF match confidence below this, or a FUZZY match, is reported for review (still used if ≥ this)
MIN_INTERVAL_S = 0.25          # pause between GBIF requests (a few hundred names)
INAT_RANKS = {"species"}       # iNaturalist names of subspecies and varieties are not given to the whole species
INAT_LANGUAGE_FILES = {        # file in the export → our language. «Español (Latinoamérica)» is a second Spanish lexicon
    "VernacularNames-spanish.csv": "es",
    "VernacularNames-espanol-latinoamerica.csv": "es",
    "VernacularNames-english.csv": "en",
}
# Names left out on purpose, with why. Everything else transcribed is used as printed.
SKIP_OTHER_NAMES = {
    "macoucoua": "Little & Woodbury 460 Ilex guianensis: neither Spanish nor English (likely an Antillean French name)",
    "wattapania": "Little & Woodbury 389 Sabinea florida: neither Spanish nor English",
}
# Printed scientific names GBIF can't place, mapped to the spelling another official source prints for the same species.
# Only clear misprints; every other unmatched name stays unmatched (listed in the output).
NAME_FIXES = {
    "Buxus vali": "Buxus vahlii",   # DRNA 2007 plant sheet; Regulation 6766 Appendix 1 prints «Buxus vahlii» (Vahl's Boxwood)
}
# The four documents: file → (source code shown on the site, citation, URL, the kingdom GBIF should match in)
DOCUMENTS = {
    "drna_reptiles_transcribed.csv": ("DRNA 2008", "DRNA, Hojas de Nuestro Ambiente P-025, «Los reptiles de Puerto Rico», febrero 2008",
                                      "https://www.drna.pr.gov/wp-content/uploads/2015/04/Los-reptiles-de-Puerto-Rico.pdf", "Animalia"),
    "drna_anfibios_transcribed.csv": ("DRNA 2007", "DRNA, Hojas de Nuestro Ambiente P-021, «Los anfibios de Puerto Rico», octubre 2007",
                                      "https://www.drna.pr.gov/wp-content/uploads/2015/04/Los-anfibios-de-Puerto-Rico.pdf", "Animalia"),
    "drna_plantas_transcribed.csv": ("DRNA 2007", "DRNA, Hojas de Nuestro Ambiente P-018, «Las plantas vulnerables y en peligro de extinción», julio 2007",
                                     "(copy in D:\\basebiobori_data\\raw\\sensitive_lists\\2026-12-17\\drna_plantas_vulnerables_peligro.pdf)", "Plantae"),
    "little_woodbury_1980_transcribed.csv": ("Little y Woodbury 1980", "Little, E. L. Jr. y R. O. Woodbury (1980). Rare and Endemic Trees of Puerto Rico "
                                             "and the Virgin Islands. USDA Forest Service, Conservation Research Report 27",
                                             "https://data.fs.usda.gov/research/pubs/iitf/misc_iitf_1981_little001.pdf", "Plantae"),
}
INAT_SOURCE = "iNaturalist"
INAT_PR_SOURCE = "iNaturalist (Puerto Rico)"   # names iNaturalist tags with country PR

# %% 📁 Paths
# =============================================================================
import csv
import hashlib
import io
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

import truststore

truststore.inject_into_ssl()
sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
DOC_DIR = Path(r"D:\basebiobori_data\raw\common_names") / SOURCE_DATE
INAT_ZIP = Path(r"D:\basebiobori_data\raw\common_names") / f"inaturalist_{INAT_DATE}" / "inaturalist-taxonomy.dwca.zip"
SPECIES_DIR = Path(r"D:\basebiobori_data\derived\gbif_species")
OUT_DIR = Path(r"D:\basebiobori_data\derived\common_names")
OUT = OUT_DIR / f"common_names_{SOURCE_DATE}.json"
OUT_CSV = OUT_DIR / f"common_names_{SOURCE_DATE}_transcribed.csv"
USER_AGENT = "base-bio-bori-common-names/0.1 (+https://github.com/base-bio-bori/base-bio-bori)"   # no personal contact details
GBIF_API = "https://api.gbif.org/v1"


def now() -> str:
    return datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%Y-%m-%d %H:%M:%S %Z")


def norm(t: str) -> str:   # for comparing names only (no accents, lowercase, words); the printed form is what is kept
    t = unicodedata.normalize("NFD", t or "")
    t = "".join(ch for ch in t if unicodedata.category(ch) != "Mn").lower()
    return " ".join("".join(ch if ch.isalnum() else " " for ch in t).split())


def tidy(t: str) -> str:   # spaces only: collapse runs, trim. Spelling, accents and capitals stay as printed
    return " ".join((t or "").split())


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


spx_files = sorted(SPECIES_DIR.glob("species_*.json"))
assert spx_files, f"no species index in {SPECIES_DIR}: run step 07 first"
SPX = json.loads(spx_files[-1].read_text(encoding="utf-8"))
by_name = {}   # canonical name in the index → GBIF key (index species are accepted species)
for k, sp in SPX["species"].items():
    if sp["name"]:
        by_name.setdefault(sp["name"], k)
print(f"{now()} 🧬 species index {spx_files[-1].name}: {len(SPX['species']):,} species")

names = {}     # GBIF key → {"es": [[name, source]], "en": [...]}, in source order (documents first)


def add(key: str, lang: str, name: str, source: str) -> bool:
    lst = names.setdefault(key, {"es": [], "en": []})[lang]
    if not name or any(norm(n) == norm(name) for n, _ in lst):
        return False   # same name already there (from an earlier, more local source)
    lst.append([name, source])
    return True


# %% 1. Transcribed Puerto Rican documents → GBIF keys
# =============================================================================
# Scientific names are as printed, misspellings included («Eleutherdactylus karlschmidti»). GBIF's matcher, told the
# kingdom, finds the intended species; FUZZY matches and low confidence are listed for review, never silently trusted.
rows, cache = [], {}
for fname, (src, _, _, kingdom) in DOCUMENTS.items():
    with (DOC_DIR / fname).open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            sci = tidy(r["scientific_name_as_printed"])
            sci = NAME_FIXES.get(sci, sci)
            sci = re.sub(r"\s*\(\?\)\s*", " ", sci).strip()   # «Eugenia (?) corozalensis»
            sci = re.sub(r"^([A-Z])\. ", "", sci) if re.match(r"^[A-Z]\. ", sci) else sci            # «M. fucata»: genus missing
            rows.append({"file": fname, "source": src, "kingdom": kingdom, "page": r["pdf_page"], "entry": r["entry_number"],
                         "printed": r["scientific_name_as_printed"], "query": sci,
                         "es": tidy(r["spanish_name_as_printed"]), "en": tidy(r["other_name_as_printed"]), "note": r["note"]})
print(f"{now()} 📄 {len(rows)} transcribed rows from {len(DOCUMENTS)} documents")

for r in rows:
    if " " not in r["query"]:   # a genus alone, or a name whose genus was abbreviated: can't be placed
        r.update(key=None, review="UNMATCHED (no full name printed)", gbif_name=None, gbif_match=None, gbif_confidence=None)
        continue
    q = (r["query"], r["kingdom"])
    if q not in cache:
        time.sleep(MIN_INTERVAL_S)
        cache[q] = json.loads(fetch(f"{GBIF_API}/species/match?" + urllib.parse.urlencode({"name": q[0], "kingdom": q[1]})))
    m = cache[q]
    key = None
    if m.get("matchType") in ("EXACT", "FUZZY") and m.get("speciesKey"):
        key = str(m["speciesKey"])   # a variety or subspecies counts for its species, as in step 08
    elif m.get("matchType") == "HIGHERRANK" and m.get("rank") == "SPECIES" and m.get("speciesKey"):
        key = str(m["speciesKey"])
    r.update(key=key, gbif_name=m.get("canonicalName"), gbif_match=m.get("matchType"), gbif_confidence=m.get("confidence"))
    r["review"] = ("UNMATCHED" if key is None else
                   "NAME FIXED" if tidy(r["printed"]) in NAME_FIXES else
                   "FUZZY" if m.get("matchType") == "FUZZY" or (m.get("confidence") or 0) < MIN_CONFIDENCE else
                   "NOT IN INDEX" if key not in SPX["species"] else "")

n_doc = {"es": 0, "en": 0}
for r in rows:
    if not r["key"] or r["key"] not in SPX["species"]:
        continue   # names for species with no Puerto Rico records in GBIF have nowhere to show
    if r["es"]:
        n_doc["es"] += add(r["key"], "es", r["es"], r["source"])
    if r["en"] and r["en"].lower() not in SKIP_OTHER_NAMES:
        n_doc["en"] += add(r["key"], "en", r["en"], r["source"])
print(f"{now()} 🔗 documents: {sum(1 for r in rows if r['key'])} rows matched to GBIF, "
      f"{sum(1 for r in rows if r['review'] == 'FUZZY')} fuzzy (review), {sum(1 for r in rows if r['review'].startswith('UNMATCHED'))} unmatched, "
      f"{sum(1 for r in rows if r['review'] == 'NOT IN INDEX')} not in the index; names added: {n_doc}")

# %% 2. iNaturalist names → GBIF keys, by exact scientific name
# =============================================================================
# The export's taxa.csv (≈ 400 MB) is read as a stream, keeping only species-rank taxa whose name is in our index.
# Names are matched by exact canonical name: iNaturalist and GBIF taxonomies differ, and a fuzzy match on 300,000
# names would join the wrong species. Species iNaturalist names differently simply get no iNaturalist name.
assert INAT_ZIP.exists(), f"missing {INAT_ZIP}"
inat_to_key = {}
with zipfile.ZipFile(INAT_ZIP) as z:
    with z.open("taxa.csv") as f:
        for t in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8", newline="")):
            if t["taxonRank"] in INAT_RANKS and t["scientificName"] in by_name:
                inat_to_key[t["id"]] = by_name[t["scientificName"]]
    print(f"{now()} 🌿 iNaturalist: {len(inat_to_key):,} of our {len(by_name):,} species found by exact name")
    n_inat = {"es": 0, "en": 0}
    n_pr = {"es": 0, "en": 0}
    for fname, lang in INAT_LANGUAGE_FILES.items():
        pending = []   # names tagged PR go before the others, whatever the file order
        with z.open(fname) as f:
            for v in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8", newline="")):
                key = inat_to_key.get(v["id"])
                if key is None:
                    continue
                name = tidy(v["vernacularName"])
                is_pr = "PR" in {c.strip() for c in (v["countryCode"] or "").split(",")}
                pending.append((not is_pr, name, key, is_pr))
        for _, name, key, is_pr in sorted(pending, key=lambda x: x[0]):
            if add(key, lang, name, INAT_PR_SOURCE if is_pr else INAT_SOURCE):
                n_inat[lang] += 1
                n_pr[lang] += is_pr
print(f"{now()} 🏷️ iNaturalist names added: {n_inat} (tagged Puerto Rico: {n_pr})")

# %% 3. Write
# =============================================================================
names = {k: v for k, v in names.items() if v["es"] or v["en"]}
payload = {
    "built": now(), "species_index_from": spx_files[-1].name,
    "rule": "names beside GBIF's, each with its source; documents first, then iNaturalist tagged PR, then iNaturalist (DECISIONS 2026-12-17)",
    "sources": [{"source": src, "citation": cit, "url": url, "transcription": f"raw/common_names/{SOURCE_DATE}/{fname}",
                 "sha256_transcription": hashlib.sha256((DOC_DIR / fname).read_bytes()).hexdigest()}
                for fname, (src, cit, url, _) in DOCUMENTS.items()]
               + [{"source": INAT_SOURCE, "citation": f"iNaturalist taxonomy export (Darwin Core Archive), {INAT_DATE}",
                   "url": "https://www.inaturalist.org/taxa/inaturalist-taxonomy.dwca.zip",
                   "sha256": hashlib.sha256(INAT_ZIP.read_bytes()).hexdigest(),
                   "rights": "the export's own statement: taxonomic information is not creative work (eml.xml)"}],
    "unmatched": [{"file": r["file"], "page": r["page"], "printed": r["printed"], "es": r["es"]} for r in rows if r["key"] is None],
    "species": names,
}
OUT_DIR.mkdir(parents=True, exist_ok=True)
tmp = OUT.with_suffix(".tmp")
tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
os.replace(tmp, OUT)
cols = ["file", "page", "entry", "printed", "query", "kingdom", "es", "en", "review", "gbif_match", "gbif_confidence", "gbif_name", "key", "note"]
tmp = OUT_CSV.with_suffix(".tmp")
with tmp.open("w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
    w.writeheader()
    w.writerows(rows)
os.replace(tmp, OUT_CSV)
n_es = sum(1 for v in names.values() if v["es"])
n_en = sum(1 for v in names.values() if v["en"])
print(f"{now()} ✅ {OUT} ({OUT.stat().st_size / 1024 / 1024:,.1f} MB): {len(names):,} species with names "
      f"(Spanish {n_es:,}, English {n_en:,}); review list {OUT_CSV}")
