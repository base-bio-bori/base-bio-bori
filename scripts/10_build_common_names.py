# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "tzdata==2026.6",      # Windows has no system time-zone database; needed for America/Puerto_Rico timestamps
#   "truststore==0.10.5",  # operating-system certificate store (same reason as step 05)
#   "pymupdf==2.2",        # reads the two PDF lists' text with each character's position and font (bold, italic)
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
#             2. Two Puerto Rican lists read from their PDFs' own text layer (DECISIONS 2026-12-17 22:20):
#                - Grana Raffucci (2007), DRNA «Nomenclatura de los organismos acuáticos y marinos de Puerto Rico
#                  e Islas Vírgenes», vol. 9: crustáceos decápodos (crabs, shrimps, lobsters)
#                - Dennis (2000), USGS checklist of shallow-water marine fishes of the Puerto Rico Plateau
#                  (Spanish names from Erdman 1983, «Common names of fishes in Puerto Rico»)
#             3. eBird / Clements bird names in «Español (Puerto Rico)» and English, from eBird's API
#             4. iNaturalist's taxonomy export (Spanish and English names; a name tagged with country PR is marked)
#           Every name keeps its source. Nothing here replaces GBIF's names; step 11 shows these beside them.
# Inputs  : D:\basebiobori_data\raw\common_names\<SOURCE_DATE>\*_transcribed.csv   (hand transcriptions)
#           D:\basebiobori_data\raw\common_names\<SOURCE_DATE>\drna_nomenclatura_vol9.pdf, dennis_2000_usgs_pr_plateau_fishes.pdf
#           D:\basebiobori_data\raw\common_names\<SOURCE_DATE>\ebird_taxonomy_es_PR.csv, ebird_taxonomy_en.csv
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
# FUZZY matches checked by hand and found wrong (another genus, another animal): treated as unmatched
REJECT_MATCHES = {
    "Crangon packardii": "DRNA vol. 9 shrimp; GBIF offers Crangonyx packardi, a freshwater amphipod",
    "Axiopsis inaequalis": "DRNA vol. 9 shrimp; GBIF offers Axinopsis inaequalis, another genus",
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
    # Transcribed from the page images (captions checked against the PDF's caption text). The book prints no licence;
    # only the names are used (facts), never its text or drawings.
    "seagrant_libro_de_peces_transcribed.csv": ("Sea Grant 2011", "Fradera vda. de Hernández, V. (comp.) (2011). Peces de Puerto Rico, "
                                                "5.ª edición. Programa Sea Grant, Universidad de Puerto Rico. ISBN 1-881719-18-9",
                                                "https://bigfishinitiative.com/wp-content/uploads/2024/06/Libro_de_peces_de_PR_espanol_reduced.pdf",
                                                "Animalia"),
}
# Lists read from the PDF's text layer: file → (source code, citation, URL, kingdom). Names are taken as printed.
PDF_LISTS = {
    "drna_nomenclatura_vol9.pdf": ("DRNA 2007 (crustáceos)", "Grana Raffucci, F. A. (2007). Nomenclatura de los organismos acuáticos y "
                                   "marinos de Puerto Rico e Islas Vírgenes. Volumen 9: Crustáceos decápodos. DRNA",
                                   "https://www.drna.pr.gov/wp-content/uploads/2015/04/Vol.-9-Nomenclatura-de-los-organismos-acu%C3%A1ticos-y-marinos-de-PR-e-Islas-V%C3%ADrgenes.pdf",
                                   "Animalia"),
    "dennis_2000_usgs_pr_plateau_fishes.pdf": ("Dennis 2000 (Erdman 1983)", "Dennis, G. D. (2000). Annotated checklist of shallow-water marine "
                                               "fishes from the Puerto Rico Plateau. USGS. Spanish names from Erdman, D. S. (1983), "
                                               "Common names of fishes in Puerto Rico, CODREMAR Tech. Rept. 3(2). CC BY 4.0",
                                               "https://doi.org/10.5281/zenodo.5770763", "Animalia"),
}
V9_COLUMNS = (324, 504, 648)   # x (points) where vol. 9's Spanish, English and comment columns start; names go by each character's x
# Dennis (2000) prints each fish's names on one line, «English, Spanish, Spanish…». Most give one English name, then
# Spanish ones; a few add more English (or other) names, with nothing in the type to tell them apart. These were read
# one by one (all 197 entries with more than one name, 2026-12-17) and are listed here; every other later name is Spanish.
USGS_LATER_ENGLISH = {
    "Jenkinsia lamprotaenia": {"blue fry", "sweethead fry"}, "Synodus foetens": {"galliwasp"},
    "Cephalopholis cruentata": {"butter socks"}, "Liopropoma mowbrayi": {"cave bass"}, "Liopropoma rubre": {"peppermint bass"},
    "Heteropriacanthus cruentatus": {"bleareye"}, "Decapterus macarellus": {"robin"}, "Decapterus punctatus": {"round robin", "cigar-fish"},
    "Trachinotus goodei": {"cobbler", "gaff-top pompano"}, "Lutjanus analis": {"virgin snapper"}, "Lutjanus jocu": {"dogtooth snapper"},
    "Lutjanus mahogoni": {"burntail"}, "Lutjanus synagris": {"pot snapper"}, "Mulloidichthys martinicus": {"queen mullet"},
    "Pareques acuminatus": {"cubbyu"}, "Pomacanthus arcuatus": {"flatfish"}, "Lachnolaimus maximus": {"eaglemouth"},
    "Acanthurus coeruleus": {"blue doctor"}, "Katsuwonus pelamis": {"ocean bonito"}, "Balistes vetula": {"oldwife"},
}
USGS_SKIP = {   # (species, name) left out, with why
    ("Megalops atlanticus", "grand ecaille"): "French, neither Spanish nor English",
    ("Caranx hippos", "crevalle"): "could be the English or the Spanish name; not guessed",
    ("Pristipomoides macrophthalmus", "voraz"): "printed where the English name goes but reads as Spanish; not guessed",
}
USGS_NOT_NAMES = r"\d|\[|collection|pers\.? comm|\bobs\."   # a last line with these is a record, not names
# eBird / Clements taxonomy (non-commercial use with attribution to eBird.org: eBird API Terms 2021-10-19, Data Access Terms 2020-11-09)
EBIRD_FILES = {"es": "ebird_taxonomy_es_PR.csv", "en": "ebird_taxonomy_en.csv"}   # fetched from api.ebird.org on SOURCE_DATE
EBIRD_SOURCE = "eBird"
EBIRD_PR_SOURCE = "eBird (Puerto Rico)"   # the «Español (Puerto Rico)» name set
# GBIF names eBird can't reach through GBIF's synonyms correctly. GBIF still lumps the Puerto Rican euphonia into
# «Euphonia musica»; its synonym «Chlorophonia musica» is eBird's Hispaniolan Euphonia after eBird's split. Puerto Rico's
# records are the island's endemic, eBird's «Chlorophonia sclateri» (Puerto Rican Euphonia, «Jilguero»).
EBIRD_NAME_FIXES = {"Euphonia musica": "Chlorophonia sclateri"}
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
# GBIF's answers, kept so a rerun doesn't ask again (≈ 1,800 names, ≈ 20 minutes). Delete the file to ask afresh.
MATCH_CACHE = OUT_DIR / f"gbif_match_cache_{SOURCE_DATE}.json"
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
rows = []
cache = {tuple(k.split("|")): v for k, v in json.loads(MATCH_CACHE.read_text(encoding="utf-8")).items()} if MATCH_CACHE.exists() else {}
for fname, (src, _, _, kingdom) in DOCUMENTS.items():
    with (DOC_DIR / fname).open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            sci = tidy(r["scientific_name_as_printed"])
            sci = NAME_FIXES.get(sci, sci)
            sci = re.sub(r"\s*\(\?\)\s*", " ", sci).strip()   # «Eugenia (?) corozalensis»
            sci = re.sub(r"^([A-Z])\. ", "", sci) if re.match(r"^[A-Z]\. ", sci) else sci            # «M. fucata»: genus missing
            other = r.get("other_name_as_printed", r.get("english_name_as_printed", ""))   # Sea Grant's column is «english»
            # Sea Grant prints a few pairs as «Cornuda o Martillo»: two names joined by «o» (or), kept apart
            for es in re.split(r" o ", tidy(r["spanish_name_as_printed"])) if "seagrant" in fname else [tidy(r["spanish_name_as_printed"])]:
                rows.append({"file": fname, "source": src, "kingdom": kingdom, "page": r["pdf_page"], "entry": r.get("entry_number", ""),
                             "printed": r["scientific_name_as_printed"], "query": sci, "es": es, "en": tidy(other), "note": r["note"]})
                other = ""   # the English name goes with the first of the pair only
print(f"{now()} 📄 {len(rows)} transcribed rows from {len(DOCUMENTS)} documents")

# %% 1b. Two lists read from their PDFs' text layer
# =============================================================================
# Both print one species per entry with its names in fixed places; the text layer keeps each character's position and
# font, so the names are read where the page puts them. Counts are printed for checking against the page images.
import pymupdf

# DRNA vol. 9: a four-column table. An entry starts with a bold scientific name in the first column; its Spanish and
# English names (comma-separated, sometimes over two lines) sit in columns 2 and 3. Synonyms are italic; family headers
# are in capitals; comment paragraphs run across the page in plain type and end the entry, so their words never count.
src, _, _, kingdom = PDF_LISTS["drna_nomenclatura_vol9.pdf"]
entries, cur = [], None
with pymupdf.open(DOC_DIR / "drna_nomenclatura_vol9.pdf") as doc:
    for page in doc:
        by_y = {}   # visual line (top y, points) → characters [(x, char, font flags)]
        for b in page.get_text("rawdict")["blocks"]:
            for l in b.get("lines", []):
                for s in l["spans"]:
                    y = round(s["bbox"][1])
                    y = next((k for k in by_y if abs(k - y) <= 2), y)   # spans of one line can sit a point apart
                    # a character's middle decides its column: first letters start a hair left of the column line
                    by_y.setdefault(y, []).extend(((c["bbox"][0] + c["bbox"][2]) / 2, c["c"], s["flags"]) for c in s["chars"])
        for y in sorted(by_y):
            chars = sorted(by_y[y])
            col = ["".join(c for x, c, f in chars if lo <= x < hi) for lo, hi in
                   ((0, V9_COLUMNS[0]), (V9_COLUMNS[0], V9_COLUMNS[1]), (V9_COLUMNS[1], V9_COLUMNS[2]))]
            first = next(((c, f) for x, c, f in chars if x < V9_COLUMNS[0] and c.strip()), None)
            sci = tidy(col[0])
            if first and first[1] & 16 and re.match(r"^[A-Z][a-z]+ [a-z]", sci):   # bold: a new species
                if cur: entries.append(cur)
                bold = tidy("".join(c for x, c, f in chars if x < V9_COLUMNS[0] and f & 16)).rstrip("( ")
                cur = {"page": page.number + 1, "printed": bold, "es": col[1], "en": col[2]}
            elif first and not (first[1] & 2) and not sci.startswith("Sinónimo"):   # header, comment or page furniture
                if cur: entries.append(cur)
                cur = None
            elif cur:
                cur["es"] += " " + col[1]
                cur["en"] += " " + col[2]
    if cur: entries.append(cur)
n0 = len(rows)
for i, e in enumerate(entries, 1):
    for lang in ("es", "en"):
        for name in (tidy(n) for n in e[lang].split(",")):
            if name:
                rows.append({"file": "drna_nomenclatura_vol9.pdf", "source": src, "kingdom": kingdom, "page": e["page"], "entry": i,
                             "printed": e["printed"], "query": e["printed"], "es": name if lang == "es" else "",
                             "en": name if lang == "en" else "", "note": ""})
print(f"{now()} 🦀 DRNA vol. 9: {len(entries)} species entries, {len(rows) - n0} names")

# Dennis (2000): an entry is a scientific name at the left margin, indented record lines, and last a line of names
# «English, Spanish, …» ending in a full stop. Entries whose last line is a record (digits, a collection) have no names.
src, _, _, kingdom = PDF_LISTS["dennis_2000_usgs_pr_plateau_fishes.pdf"]
HEADER = {"Dennis", "Marine Fishes of the Puerto Rico Plateau", "December 2000"}   # running head on every page
entries, cur = [], None
with pymupdf.open(DOC_DIR / "dennis_2000_usgs_pr_plateau_fishes.pdf") as doc:
    for page in doc:
        for b in page.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                t = tidy("".join(s["text"] for s in l["spans"]))
                x = l["bbox"][0]
                if not t or t in HEADER or t.isdigit():
                    continue
                if x <= 75:   # left margin (72 pt): a species, a family in capitals, or a footnote
                    if cur: entries.append(cur)
                    m = re.match(r"^([A-Z][a-z]+ [a-z][a-z-]+)\b", t)
                    cur = {"page": page.number + 1, "printed": m.group(1), "body": []} if m and not t.isupper() else None
                elif cur is not None:
                    if x <= 95: cur["body"].append(t)          # a record or the names line (90 pt)
                    elif cur["body"]: cur["body"][-1] += " " + t   # its wrapped continuation (108 pt)
    if cur: entries.append(cur)
n0, n_named, skipped = len(rows), 0, []
for i, e in enumerate(entries, 1):
    if not e["body"] or re.search(USGS_NOT_NAMES, e["body"][-1]):
        continue
    n_named += 1
    found = [tidy(re.sub(r"\(.*?\)", "", n)) for n in e["body"][-1].rstrip(". ").split(",")]   # «setí (larvae)» → «setí»
    found = list(dict.fromkeys(n for n in found if n))   # «sol» printed twice for Alectis ciliaris
    for j, name in enumerate(found):
        if (e["printed"], name) in USGS_SKIP:
            skipped.append((e["printed"], name))
            continue
        lang = "en" if j == 0 or name in USGS_LATER_ENGLISH.get(e["printed"], ()) else "es"
        rows.append({"file": "dennis_2000_usgs_pr_plateau_fishes.pdf", "source": src, "kingdom": kingdom, "page": e["page"],
                     "entry": i, "printed": e["printed"], "query": e["printed"], "es": name if lang == "es" else "",
                     "en": name if lang == "en" else "", "note": ""})
print(f"{now()} 🐟 Dennis 2000: {len(entries)} species entries, {n_named} with names, {len(rows) - n0} names; "
      f"left out: {skipped}")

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
    if r["query"] in REJECT_MATCHES:   # the cache keeps GBIF's own answer; the rejection is applied here, every run
        key = None
    r.update(key=key, gbif_name=m.get("canonicalName"), gbif_match=m.get("matchType"), gbif_confidence=m.get("confidence"))
    r["review"] = ("UNMATCHED (match rejected: REJECT_MATCHES)" if r["query"] in REJECT_MATCHES else
                   "UNMATCHED" if key is None else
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

# %% 2. eBird / Clements bird names → GBIF keys, by exact scientific name, then by GBIF's synonyms
# =============================================================================
# eBird's «Español (Puerto Rico)» set gives the names used on the island («Comeñame», «Jilguero»). For a species it
# hasn't translated, eBird returns the English name instead; those are recognised by being identical to the English
# file's name, and left out of Spanish. Only species our index files under birds are matched.
# eBird and GBIF name some birds differently (GBIF «Saurothera vieilloti», eBird «Coccyzus vieilloti»). For our birds
# eBird lacks by name, GBIF's list of synonyms is asked; a synonym eBird uses (only one may match) joins the two.
eb = {}
for lang, fname in EBIRD_FILES.items():
    with (DOC_DIR / fname).open(encoding="utf-8", newline="") as f:
        eb[lang] = {r["SCIENTIFIC_NAME"]: tidy(r["COMMON_NAME"]) for r in csv.DictReader(f) if r["CATEGORY"] == "species"}
pairs = [(sp["name"], k) for k, sp in SPX["species"].items() if sp.get("group") == "aves" and sp["name"] in eb["en"]]
n_bridged, ambiguous = 0, []
for k, sp in SPX["species"].items():
    if sp.get("group") != "aves" or sp["name"] in eb["en"]:
        continue
    if sp["name"] in EBIRD_NAME_FIXES:
        pairs.append((EBIRD_NAME_FIXES[sp["name"]], k)); n_bridged += 1
        continue
    q = ("synonyms", k)
    if q not in cache:
        time.sleep(MIN_INTERVAL_S)
        cache[q] = [s.get("canonicalName") for s in json.loads(fetch(f"{GBIF_API}/species/{k}/synonyms?limit=100"))["results"]]
    hits = sorted({s for s in cache[q] if s in eb["en"]})
    if len(hits) == 1:
        pairs.append((hits[0], k)); n_bridged += 1
    elif hits:
        ambiguous.append((sp["name"], hits))
n_eb, n_fallback = {"es": 0, "en": 0}, 0
for sci, key in pairs:
    en_name = eb["en"][sci]
    es_name = eb["es"].get(sci)
    if es_name and es_name != en_name:
        n_eb["es"] += add(key, "es", es_name, EBIRD_PR_SOURCE)
    elif es_name:
        n_fallback += 1
    n_eb["en"] += add(key, "en", en_name, EBIRD_SOURCE)
print(f"{now()} 🐦 eBird: {len(pairs)} of our birds joined ({n_bridged} through GBIF synonyms or EBIRD_NAME_FIXES; "
      f"several synonyms, left out: {ambiguous}); names added {n_eb}; {n_fallback} with no Puerto Rican Spanish name (eBird gives English)")

OUT_DIR.mkdir(parents=True, exist_ok=True)
tmp = MATCH_CACHE.with_suffix(".tmp")
tmp.write_text(json.dumps({"|".join(k): v for k, v in cache.items()}, ensure_ascii=False), encoding="utf-8")
os.replace(tmp, MATCH_CACHE)

# %% 3. iNaturalist names → GBIF keys, by exact scientific name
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

# %% 4. Write
# =============================================================================
names = {k: v for k, v in names.items() if v["es"] or v["en"]}
payload = {
    "built": now(), "species_index_from": spx_files[-1].name,
    "rule": "names beside GBIF's, each with its source; Puerto Rican documents first, then eBird, then iNaturalist tagged PR, "
            "then iNaturalist (DECISIONS 2026-12-17)",
    "sources": [{"source": src, "citation": cit, "url": url, "transcription": f"raw/common_names/{SOURCE_DATE}/{fname}",
                 "sha256_transcription": hashlib.sha256((DOC_DIR / fname).read_bytes()).hexdigest()}
                for fname, (src, cit, url, _) in DOCUMENTS.items()]
               + [{"source": src, "citation": cit, "url": url, "file": f"raw/common_names/{SOURCE_DATE}/{fname}",
                   "sha256": hashlib.sha256((DOC_DIR / fname).read_bytes()).hexdigest(), "read": "PDF text layer (step 10, section 1b)"}
                  for fname, (src, cit, url, _) in PDF_LISTS.items()]
               + [{"source": f"{EBIRD_PR_SOURCE} / {EBIRD_SOURCE}", "citation": f"eBird/Clements taxonomy, eBird API /v2/ref/taxonomy/ebird "
                   f"(locales es_PR and en), {SOURCE_DATE}", "url": "https://ebird.org",
                   "files": {lang: f"raw/common_names/{SOURCE_DATE}/{fn}" for lang, fn in EBIRD_FILES.items()},
                   "sha256": {lang: hashlib.sha256((DOC_DIR / fn).read_bytes()).hexdigest() for lang, fn in EBIRD_FILES.items()},
                   "rights": "eBird API Terms of Use (2021-10-19) and Data Access Terms (2020-11-09): non-commercial use only; "
                             "attribute eBird.org with a link; data derived from it are passed on under the same terms"}]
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
