# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "tzdata==2026.6",      # Windows has no system time-zone database; needed for America/Puerto_Rico timestamps
#   "truststore==0.10.5",  # operating-system certificate store (same reason as step 05)
#   "pypdf==5.4.0",        # reads the text of DRNA's Wildlife Action Plan draft and the alien-plant table
# ]
# ///
# =============================================================================
# 08_build_species_lists.py   (until 2026-12-18: 08_build_sensitive_list.py)
# Purpose : Build two kinds of species list, kept apart:
#           A. SENSITIVE: species whose map locations the site generalises (AGENTS.md rule 3),
#           beyond IUCN CR/EN/VU (already flagged in step 07). Project rule (DECISIONS 2026-12-17):
#           protect biodiversity first, so a species counts as sensitive when ANY of these lists names it,
#           whatever its category, official or not:
#   ESA        U.S. Endangered Species Act: Endangered, Threatened, Proposed Endangered, Proposed Threatened.
#              a) FWS ECOS: species whose current range includes Puerto Rico (live API).
#              b) NOAA Fisheries' Puerto Rico list: marine species (corals, sea turtles, fish, sperm whale);
#                 FWS's range data leaves most of them out.
#   FWS-SOC    FWS «Species of Concern» in Puerto Rico (ECOS). No legal protection.
#   DRNA-6766  Puerto Rico DRNA Regulation 6766 (2004), Appendix 1, every category (CR, EN, VU, DD, LR).
#              Still in force; its 5-yearly list review has not been published. The scan's text is too
#              garbled to parse, so the appendix was transcribed by hand from the page images (input below).
#   PRSWAP-2025 DRNA's draft Puerto Rico State Wildlife Action Plan (Feb 2026; comments closed 20 Mar 2026):
#              its 351 Species of Greatest Conservation Need, every category. A draft and not law.
# Matching: each listed name is matched to the GBIF backbone (species/match), the same taxonomy as the
#           species index (step 07). A subspecies, variety or population (DPS) marks its whole species:
#           the map can't tell populations apart, so the cautious choice protects all of them. A genus
#           («Hippocampus spp.») marks every species of that genus in the index. Names GBIF can't match
#           are listed, never dropped silently.
#           B. INVASIVE in Puerto Rico (DECISIONS 2026-12-18): offered on Explorar as a ready-made list. No official
#           list covers Puerto Rico (GRIIS has no PR checklist; US-RIIS leaves PR out), so it is assembled from two
#           citable sources; a species is on it when either names it invasive in Puerto Rico, and keeps each source:
#   DRNA-6765  DRNA Regulation 6765 (2004), Appendix 2A «animales invasores (dañinos)», plus Administrative Orders
#              2024-05 (five snakes added) and 2024-06 (green iguana declared invasive). Hand transcription.
#   RS-2015    Rojas-Sandoval & Acevedo-Rodríguez (2015) Biol. Invasions 17:149–163, doi:10.1007/s10530-014-0712-3,
#              Table S2 «alien plant species considered invasive»: rows whose island occurrence is PR or PRVI
#              (USVI-only rows left out). Parsed from the supplement PDF.
#           Left out on purpose: Appendix 2B (an import ban: many of its plants are not in Puerto Rico), the federal
#           injurious-wildlife and noxious-weed lists (not about Puerto Rico), and reviews without a per-species
#           invasive status. An invasive species is NEVER sensitive for this reason: list B is written to its own
#           file and does not touch list A. Family entries (Regulation 6765's «cocodrilos y caimanes») mark every
#           species of that family in the index.
# Inputs  : FWS ECOS API, NOAA Fisheries web page (fetched; copies kept in the raw folder)
#           D:\basebiobori_data\raw\sensitive_lists\<SOURCE_DATE>\reglamento_6766.pdf            (State Department registry copy)
#           D:\basebiobori_data\raw\sensitive_lists\<SOURCE_DATE>\reg6766_appendix1_transcribed.csv (hand transcription of Appendix 1)
#           D:\basebiobori_data\raw\sensitive_lists\<SOURCE_DATE>\prswap_2025_draft.pdf           (DRNA)
#           D:\basebiobori_data\raw\invasive_lists\<INV_SOURCE_DATE>\drna_invasive_animals_transcribed.csv (Appendix 2A + orders)
#           D:\basebiobori_data\raw\invasive_lists\<INV_SOURCE_DATE>\rojas_sandoval_2015_esm1.pdf     (the paper's supplement)
#           D:\basebiobori_data\derived\gbif_species\species_<date>.json   (step 07; the newest is used, to expand genera
#                                                                           and to count listed species with PR records)
# Outputs : D:\basebiobori_data\derived\sensitive_lists\sensitive_<RUN_LABEL>.json   {GBIF species key: lists} (step 11 reads it)
#           D:\basebiobori_data\derived\sensitive_lists\sensitive_<RUN_LABEL>_names.csv   every listed name and its GBIF match, to review
#           D:\basebiobori_data\derived\invasive_lists\invasive_<RUN_LABEL>.json       {GBIF species key: sources} (step 11 reads it)
#           D:\basebiobori_data\derived\invasive_lists\invasive_<RUN_LABEL>_names.csv  every listed name and its GBIF match
# Run     : uv run scripts/08_build_species_lists.py   (a few minutes; after step 07, before step 11)
# =============================================================================

# %% ⚙️ Settings
# =============================================================================
from datetime import datetime
from zoneinfo import ZoneInfo

RUN_LABEL = datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%Y-%m-%d")
SOURCE_DATE = "2026-12-17"     # folder of the downloaded PDFs and the transcription (sources change rarely; new copies → new folder)
INV_SOURCE_DATE = "2026-12-18" # same, for the invasive-list sources
RS_EXPECTED_ROWS = 176         # rows of Table S2 (Puerto Rico and Virgin Islands together); the parse must find all of them
RS_ISLANDS = {"PR", "PRVI"}    # island occurrence codes kept: in Puerto Rico only, or in both archipelagos
ESA_STATUSES = {"Endangered", "Threatened", "Proposed Endangered", "Proposed Threatened"}
SOC_STATUSES = {"Species of Concern"}
# ECOS statuses left out on purpose: «Recovery» (delisted because recovered), «Resolved Taxon» (not listed after
# review), «Original Data in Error», «Status Undefined». They protect nothing today.
MIN_CONFIDENCE = 90            # GBIF match confidence below this, or a FUZZY match, is reported for review (still used if ≥ this)
SWAP_TABLE_PAGES = range(49, 64)   # PDF pages (1-based) of the SGCN table in the draft plan
SWAP_EXPECTED = 351            # Table 11's total: the parse must find exactly this many species
REG6766_EXPECTED = 132         # the draft plan's Table 10: species in Regulation 6766
# NOAA Fisheries' page gives common names only. Each is mapped to its scientific name here; the run checks
# that the page lists exactly these names (a new or renamed species stops the run) and that ECOS lists each
# scientific name under the ESA.
NOAA_NAMES = {
    "Green sea turtle": "Chelonia mydas", "Leatherback sea turtle": "Dermochelys coriacea",
    "Loggerhead sea turtle": "Caretta caretta", "Hawksbill sea turtle": "Eretmochelys imbricata",
    "Nassau grouper": "Epinephelus striatus", "Oceanic whitetip shark": "Carcharhinus longimanus",
    "Scalloped hammerhead shark": "Sphyrna lewini", "Giant manta ray": "Manta birostris",
    "Queen conch": "Aliger gigas", "Elkhorn coral": "Acropora palmata", "Staghorn coral": "Acropora cervicornis",
    "Boulder star coral": "Orbicella franksi", "Mountainous star coral": "Orbicella faveolata",
    "Lobed star coral": "Orbicella annularis", "Rough cactus coral": "Mycetophyllia ferox",
    "Pillar coral": "Dendrogyra cylindrus", "Sperm whale": "Physeter catodon (=macrocephalus)",
}
# Names GBIF's backbone can't match as listed, each checked by hand (2026-12-17). The listed name stays in the output.
NAME_FIXES = {
    "Anarhynchus nivosus": "Charadrius nivosus",       # PRSWAP uses the new plover genus; GBIF's backbone still has Charadrius
    "Anarhynchus wilsonia": "Charadrius wilsonia",     # same
    "Aurodendron pauciflorum": "Auerodendron pauciflorum",   # misspelt in Regulation 6766 as printed
}
# Left unmatched on purpose: PRSWAP «Bispirina brunnea» (Magnificent Feather Duster): no such name in GBIF, and the
# common name points to Sabellastarte magnifica while the scientific name looks like Bispira brunnea. Not guessed.
USER_AGENT = "base-bio-bori-sensitive-list/0.1 (+https://github.com/base-bio-bori/base-bio-bori)"   # no personal contact details
GBIF_API = "https://api.gbif.org/v1"
ECOS_EXPORT = "https://ecos.fws.gov/ecp/pullreports/catalog/species/report/species/export"
NOAA_PAGE = "https://www.fisheries.noaa.gov/southeast/consultations/threatened-and-endangered-species-list-puerto-rico"
MIN_INTERVAL_S = 0.1           # pause between GBIF requests (≈ 10/s at most, as in step 07)

# %% 📁 Paths
# =============================================================================
from pathlib import Path

SRC_DIR = Path(r"D:\basebiobori_data\raw\sensitive_lists") / SOURCE_DATE
RAW_DIR = Path(r"D:\basebiobori_data\raw\sensitive_lists") / RUN_LABEL   # today's API and page answers
REG_CSV = SRC_DIR / "reg6766_appendix1_transcribed.csv"
SWAP_PDF = SRC_DIR / "prswap_2025_draft.pdf"
SPECIES_DIR = Path(r"D:\basebiobori_data\derived\gbif_species")
OUT_DIR = Path(r"D:\basebiobori_data\derived\sensitive_lists")
OUT = OUT_DIR / f"sensitive_{RUN_LABEL}.json"
OUT_CSV = OUT_DIR / f"sensitive_{RUN_LABEL}_names.csv"
INV_SRC_DIR = Path(r"D:\basebiobori_data\raw\invasive_lists") / INV_SOURCE_DATE
INV_ANIMALS_CSV = INV_SRC_DIR / "drna_invasive_animals_transcribed.csv"
RS_PDF = INV_SRC_DIR / "rojas_sandoval_2015_esm1.pdf"
INV_OUT_DIR = Path(r"D:\basebiobori_data\derived\invasive_lists")
INV_OUT = INV_OUT_DIR / f"invasive_{RUN_LABEL}.json"
INV_OUT_CSV = INV_OUT_DIR / f"invasive_{RUN_LABEL}_names.csv"

# %% 1. Helpers
# =============================================================================
import csv
import hashlib
import html
import json
import os
import re
import time
import urllib.parse
import urllib.request

import truststore

truststore.inject_into_ssl()


def now() -> str:
    return datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%Y-%m-%d %H:%M:%S %Z")


def fetch(url: str, accept: str = "application/json") -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


RAW_DIR.mkdir(parents=True, exist_ok=True)
listed = []   # one row per name on a list: {"list", "status", "name", "source_note"}

# %% 2. ESA and Species of Concern from FWS ECOS (current range includes Puerto Rico)
# =============================================================================
# The filter is ECOS's own «Current Range State = PR». ECOS warns a species shows up only if it has a mapped
# current range, which is why NOAA's list (section 3) is added.
params = {"format": "json", "distinct": "true", "limit": 2000,
          "columns": "/species@cn,sn,status,desc,listing_date",
          "filter": "/species/range_state@abbrev = 'PR'"}
ecos_raw = fetch(ECOS_EXPORT + "?" + urllib.parse.urlencode(params))
(RAW_DIR / "ecos_pr_range.json").write_bytes(ecos_raw)
ecos = json.loads(ecos_raw)
assert ecos["meta"]["totalCount"] == len(ecos["data"]), "ECOS answer was cut short: raise limit"
for cn, sn, status, desc, _date in ecos["data"]:
    code = "ESA" if status in ESA_STATUSES else "FWS-SOC" if status in SOC_STATUSES else None
    if code:
        listed.append({"list": code, "status": status, "name": sn["value"], "source_note": f"{cn}; {desc}".strip("; ")})
print(f"{now()} 🦅 ECOS (range includes PR): {len(ecos['data'])} rows; kept ESA "
      f"{sum(r['list'] == 'ESA' for r in listed)}, Species of Concern {sum(r['list'] == 'FWS-SOC' for r in listed)}")

# %% 3. ESA marine species from NOAA Fisheries' Puerto Rico list
# =============================================================================
page = fetch(NOAA_PAGE, accept="text/html").decode("utf-8", "replace")
(RAW_DIR / "noaa_pr_list.html").write_text(page, encoding="utf-8")
table = page[page.find("Listing Status"):]
table = table[:table.find("</table>")]
cells = [html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c))).strip()
         for c in re.findall(r"(?s)<t[dh][^>]*>(.*?)</t[dh]>", table)]
names_on_page = [c for c in cells if c in NOAA_NAMES]
statuses_on_page = [cells[cells.index(n) + 1] for n in names_on_page]
assert set(names_on_page) == set(NOAA_NAMES), (f"NOAA list changed: new {set(c for c in cells[::4] if c and c not in NOAA_NAMES)}, "
                                               f"gone {set(NOAA_NAMES) - set(names_on_page)}: update NOAA_NAMES")
for n, st in zip(names_on_page, statuses_on_page):
    sn = NOAA_NAMES[n]
    q = {"format": "json", "columns": "/species@sn,status,desc", "filter": f"/species@sn = '{sn}'"}
    rows_ = json.loads(fetch(ECOS_EXPORT + "?" + urllib.parse.urlencode(q)))["data"]
    assert any(r[1] in ESA_STATUSES for r in rows_), f"{sn} ({n}) is not ESA-listed in ECOS: check NOAA_NAMES"
    status = "Endangered" if st.startswith("Endangered") else "Threatened"
    listed.append({"list": "ESA", "status": status, "name": sn, "source_note": f"NOAA Fisheries: {n}; {st[:120]}"})
print(f"{now()} 🐢 NOAA Fisheries (Puerto Rico): {len(names_on_page)} species, all ESA-listed in ECOS")

# %% 4. DRNA Regulation 6766, Appendix 1 (hand transcription)
# =============================================================================
with REG_CSV.open(encoding="utf-8-sig", newline="") as f:
    reg = list(csv.DictReader(f))
assert len(reg) == REG6766_EXPECTED, f"transcription has {len(reg)} rows, the regulation {REG6766_EXPECTED}"
for r in reg:
    name = (r["scientific_name_clean"] or "").strip()
    assert name, f"page {r['pdf_page']}: no readable name ({r['note']}); fix the transcription"
    listed.append({"list": "DRNA-6766", "status": r["category_code"], "name": name,
                   "source_note": f"p. {r['pdf_page']}; {r['common_name']}; as printed «{r['scientific_name_as_printed']}»"})
print(f"{now()} 📜 Regulation 6766: {len(reg)} species (transcription sha256 {sha256(REG_CSV)[:12]})")

# %% 5. DRNA draft Wildlife Action Plan 2025: Species of Greatest Conservation Need
# =============================================================================
# Table rows read «Common name  Scientific name  2005 2015 2025», the last three being categories («-» = not listed then).
# The scientific name is the capitalised word before the run of lowercase words that ends the row. Rows that
# wrap onto a second line are joined first.
import pypdf

CATS = {"CR", "EN", "VU", "DD", "LR", "NT", "-", "+"}
lines = []
swap_reader = pypdf.PdfReader(SWAP_PDF)
for pn in SWAP_TABLE_PAGES:
    for raw in (swap_reader.pages[pn - 1].extract_text() or "").splitlines():
        l = raw.strip()
        if l and not l.isdigit() and not l.startswith(("Puerto Rico State Wildlife", "Common Name", "Category", "2005",
                                                         "Status and Protection", "Analysis of")):
            lines.append((pn, l))
swap, group, pending = [], None, None
for pn, l in lines:
    t = l.split()
    if pending:   # the previous line was the first half of a wrapped row
        t, pending = pending + t, None
    n_tail = 0
    while n_tail < len(t) and t[-1 - n_tail] in CATS:   # the trailing categories; one row («CR CR + EN CR», the crested
        n_tail += 1                                      # toad) has a two-part 2015 status, so count them, don't assume 3
    if n_tail >= 3 and t[-1] != "+" and n_tail < len(t):
        body = t[:-n_tail]
        j = len(body)
        while j > 0 and (body[j - 1][0].islower() or body[j - 1] in ("var.", "spp.", "sp.", "subsp.")):
            j -= 1
        assert j >= 1 and body[j - 1][0].isupper(), f"p. {pn}: can't find the scientific name in «{l}»"
        sci = " ".join(body[j - 1:])
        sci = re.sub(r",.*$", "", sci)   # «Sterna antillarum, now Sternula antillarum» keeps the first name; GBIF resolves synonyms
        swap.append({"page": pn, "group": group, "common": " ".join(body[:j - 1]), "name": sci, "cat2025": t[-1]})
    elif len(t) <= 3 and not set(t) & CATS and t[0][0].isupper() and not any(w[0].islower() for w in t[1:] if w.isalpha()):
        group = l   # a section heading («Birds», «Saltwater Fishes»)
    else:
        pending = t
swap_cats = {c: sum(s["cat2025"] == c for s in swap) for c in ("CR", "EN", "VU", "DD", "LR")}
print(f"{now()} 🌿 PRSWAP 2025 draft: {len(swap)} species; 2025 categories {swap_cats}")
assert len(swap) == SWAP_EXPECTED, f"parsed {len(swap)} SGCN rows, the plan's Table 11 says {SWAP_EXPECTED}: check the parse"
for s in swap:
    listed.append({"list": "PRSWAP-2025", "status": s["cat2025"], "name": s["name"], "source_note": f"p. {s['page']}; {s['group']}; {s['common']}"})

# %% 5b. Invasive in Puerto Rico (list B; never feeds the sensitive list)
# =============================================================================
inv_listed = []
with INV_ANIMALS_CSV.open(encoding="utf-8-sig", newline="") as f:
    for r in csv.DictReader(f):
        status = {"DRNA-6765-2A": "Reglamento 6765, Apéndice 2A", "DRNA-OA-2024-05": "Orden Administrativa 2024-05",
                  "DRNA-OA-2024-06": "Orden Administrativa 2024-06"}[r["source"]]
        inv_listed.append({"list": "DRNA-6765", "status": status + (f" ({r['condition']})" if r["condition"] else ""),
                           "name": r["scientific_name_clean"], "source_note": f"{r['common_name']}; as printed «{r['as_printed']}»; {r['note']}".strip("; ")})
print(f"{now()} 📜 Regulation 6765 Appendix 2A + orders 2024-05/06: {len(inv_listed)} names (transcription sha256 {sha256(INV_ANIMALS_CSV)[:12]})")

# Table S2 rows read «Species Authority  Family  Year  Type [✓ weed]  Island  Life-form  Life-span». The family is the
# first «-aceae» word after two spaces; the island code is PR, USVI or PRVI. One row prints «VI» alone
# (Erythrina variegata): it is not read as Puerto Rico.
RS_ROW = re.compile(r"^(?P<sp>[A-Z][a-z-]+ (?:× ?)?[a-z-]+.*?)\s{2,}(?P<fam>[A-Z][a-z]+aceae)\s+(?P<year>\d{4}|unknown)\s+"
                    r"(?P<type>escaped|intentional|unintentional)\s+(?P<rest>.*)$", re.IGNORECASE)
rs_reader, rs_rows, in_s2 = pypdf.PdfReader(RS_PDF), [], False
for pn, page_ in enumerate(rs_reader.pages, start=1):
    text = page_.extract_text(extraction_mode="layout") or ""
    in_s2 = in_s2 or "Table S2" in text
    for l in text.splitlines() if in_s2 else []:
        m = RS_ROW.match(l.strip())
        if m:
            isl = re.search(r"\b(PRVI|USVI|PR|VI)\b", m["rest"])
            rs_rows.append({"page": pn, "name": m["sp"].replace("*", "").strip(), "family": m["fam"],
                            "island": isl[1] if isl else "", "weed": "\uf0fc" in m["rest"], "forest": "*" in m["sp"]})
assert len(rs_rows) == RS_EXPECTED_ROWS, f"parsed {len(rs_rows)} Table S2 rows, expected {RS_EXPECTED_ROWS}: check the parse"
rs_kept = [r for r in rs_rows if r["island"] in RS_ISLANDS]
print(f"{now()} 🌿 Rojas-Sandoval & Acevedo-Rodríguez 2015, Table S2: {len(rs_rows)} invasive plants; {len(rs_kept)} in Puerto Rico "
      f"(left out: {[(r['name'], r['island']) for r in rs_rows if r['island'] not in RS_ISLANDS]})")
for r in rs_kept:
    inv_listed.append({"list": "RS-2015", "status": "invasive" + (", invading mature forest" if r["forest"] else ""),
                       "name": r["name"], "source_note": f"p. {r['page']}; {r['family']}; island {r['island']}" + ("; weed" if r["weed"] else "")})

# %% 6. Match every name to the GBIF backbone
# =============================================================================
spx_files = sorted(SPECIES_DIR.glob("species_*.json"))
SPX = json.loads(spx_files[-1].read_text(encoding="utf-8"))
index_keys = set(SPX["species"])
by_genus = {}
by_family = {}
for k, sp in SPX["species"].items():
    by_genus.setdefault((sp["name"] or "").split(" ")[0], []).append(k)
    by_family.setdefault(sp.get("family") or "", []).append(k)

cache = {}
for r in listed + inv_listed:
    raw_name = r["name"]
    q = re.sub(r"\s*\(=[^)]*\)", "", NAME_FIXES.get(raw_name, raw_name))                 # ECOS «Physeter catodon (=macrocephalus)» → the first name
    q = re.sub(r"\s+(spp?\.?|sp\.)$", "", q).strip()           # «Hippocampus spp.» → the genus
    if q not in cache:
        time.sleep(MIN_INTERVAL_S)
        cache[q] = json.loads(fetch(f"{GBIF_API}/species/match?" + urllib.parse.urlencode({"name": q})))
    m = cache[q]
    r.update({"gbif_match": m.get("matchType"), "gbif_confidence": m.get("confidence"), "gbif_name": m.get("canonicalName"),
              "gbif_rank": m.get("rank"), "gbif_status": m.get("status")})
    if m.get("matchType") in (None, "NONE") or (m.get("matchType") == "HIGHERRANK" and m.get("rank") != "SPECIES"):
        r["keys"] = []   # unmatched: reported below, never guessed
    elif m.get("matchType") == "HIGHERRANK" and m.get("rank") == "SPECIES":
        r["keys"] = [str(m["speciesKey"])]   # a subspecies GBIF lacks: its species is marked (protects all populations)
    elif m.get("rank") == "GENUS":
        r["keys"] = sorted(by_genus.get(m["canonicalName"], []))
    elif m.get("rank") == "FAMILY":   # Regulation 6765's «cocodrilos y caimanes» (list B only)
        r["keys"] = sorted(by_family.get(m["canonicalName"], []))
    else:
        r["keys"] = [str(m["speciesKey"])] if m.get("speciesKey") else []
    r["review"] = ("UNMATCHED" if not r["keys"] and m.get("rank") not in ("GENUS", "FAMILY") else
                   "SPECIES ONLY" if m.get("matchType") == "HIGHERRANK" else
                   "NAME FIXED" if raw_name in NAME_FIXES else
                   "FUZZY" if m.get("matchType") == "FUZZY" or (m.get("confidence") or 0) < MIN_CONFIDENCE else
                   "NOT ACCEPTED" if m.get("status") not in ("ACCEPTED", None) else "")

# %% 7. Assemble and write
# =============================================================================
species = {}
for r in listed:
    for k in r["keys"]:
        e = species.setdefault(k, {"name": SPX["species"].get(k, {}).get("name") or r["gbif_name"], "in_index": k in index_keys, "lists": []})
        tag = {"list": r["list"], "status": r["status"], "as": r["name"]}
        if tag not in e["lists"]:
            e["lists"].append(tag)
payload = {
    "built": now(), "rule": "sensitive if on any list below, any category (DECISIONS 2026-12-17)",
    "species_index_from": spx_files[-1].name,
    "sources": [
        {"list": "ESA", "what": "FWS ECOS species export, current range state PR; statuses " + ", ".join(sorted(ESA_STATUSES)),
         "url": ECOS_EXPORT, "retrieved": RUN_LABEL},
        {"list": "ESA", "what": "NOAA Fisheries, Threatened and Endangered Species List: Puerto Rico", "url": NOAA_PAGE, "retrieved": RUN_LABEL},
        {"list": "FWS-SOC", "what": "FWS ECOS, Species of Concern with current range in PR", "url": ECOS_EXPORT, "retrieved": RUN_LABEL},
        {"list": "DRNA-6766", "what": "Reglamento 6766 (2004), Apéndice 1, hand transcription", "url":
         "http://app.estado.gobierno.pr/ReglamentosOnLine/Reglamentos/6766.pdf", "sha256_pdf": sha256(SRC_DIR / "reglamento_6766.pdf")},
        {"list": "PRSWAP-2025", "what": "DRNA, Draft Puerto Rico State Wildlife Action Plan 2025, SGCN table (draft)", "url":
         "https://www.drna.pr.gov/wp-content/uploads/2026/02/02162025-Draft-Puerto-Rico-State-Wildlife-Action-Plan-2025.pdf",
         "sha256_pdf": sha256(SWAP_PDF)},
    ],
    "unmatched": [{"list": r["list"], "name": r["name"]} for r in listed if r["review"] == "UNMATCHED"],
    "species": species,
}
OUT_DIR.mkdir(parents=True, exist_ok=True)
tmp = OUT.with_suffix(".tmp")
tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
os.replace(tmp, OUT)
cols = ["list", "status", "name", "review", "gbif_match", "gbif_confidence", "gbif_name", "gbif_rank", "gbif_status", "keys", "in_index", "source_note"]
tmp = OUT_CSV.with_suffix(".tmp")
with tmp.open("w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    for r in listed:
        w.writerow(r | {"keys": " ".join(r["keys"]), "in_index": sum(k in index_keys for k in r["keys"])})
os.replace(tmp, OUT_CSV)

per_list = {}
for e in species.values():
    for l in {t["list"] for t in e["lists"]}:
        per_list[l] = per_list.get(l, 0) + 1
print(f"{now()} 📊 {len(species):,} GBIF species on at least one list; {sum(e['in_index'] for e in species.values()):,} of them "
      f"have Puerto Rico records in the index; per list {per_list}")
print(f"{now()} 🔎 to review: {sum(r['review'] == 'FUZZY' for r in listed)} fuzzy or low-confidence, "
      f"{sum(r['review'] == 'NOT ACCEPTED' for r in listed)} matched a synonym, {len(payload['unmatched'])} unmatched")
for u in payload["unmatched"]:
    print(f"{now()} ❓ unmatched: {u['list']} «{u['name']}»")
print(f"{now()} 💾 {OUT}\n{now()} 💾 {OUT_CSV}")

# %% 8. Write the invasive list (B), apart from the sensitive one
# =============================================================================
inv_species = {}
for r in inv_listed:
    for k in r["keys"]:
        e = inv_species.setdefault(k, {"name": SPX["species"].get(k, {}).get("name") or r["gbif_name"], "in_index": k in index_keys, "lists": []})
        tag = {"list": r["list"], "status": r["status"], "as": r["name"]}
        if tag not in e["lists"]:
            e["lists"].append(tag)
inv_payload = {
    "built": now(), "rule": "invasive in Puerto Rico if either source below names it so (DECISIONS 2026-12-18); not a sensitivity list",
    "species_index_from": spx_files[-1].name,
    "sources": [
        {"list": "DRNA-6765", "what": "Reglamento 6765 (2004), Apéndice 2A, hand transcription; Órdenes Administrativas 2024-05 and 2024-06",
         "url": "http://app.estado.gobierno.pr/ReglamentosOnLine/Reglamentos/6765.pdf",
         "orders": ["https://www.drna.pr.gov/wp-content/uploads/2024/06/ORDEN-ADMINISTRATIVA-NUM-2024-05-CONTROL-CULEBRAS-EXOTICAS.pdf",
                    "https://www.drna.pr.gov/wp-content/uploads/2024/06/ORDEN-ADMINISTRATIVA-2024-06-CONTROL-DE-LA-GALLINA-DE-PALO-O-IGUANA-VERDE.pdf"],
         "sha256_transcription": sha256(INV_ANIMALS_CSV)},
        {"list": "RS-2015", "what": "Rojas-Sandoval J, Acevedo-Rodríguez P (2015) Naturalization and invasion of alien plants in Puerto Rico "
         "and the Virgin Islands. Biological Invasions 17:149–163. Table S2, rows coded PR or PRVI",
         "doi": "10.1007/s10530-014-0712-3", "sha256_pdf": sha256(RS_PDF)},
    ],
    "unmatched": [{"list": r["list"], "name": r["name"]} for r in inv_listed if r["review"] == "UNMATCHED"],
    # matched, but no species of it in the index (a family with no Puerto Rico records): kept by name, never dropped
    "listed_without_species": sorted({r["name"] for r in inv_listed if not r["keys"] and r["review"] != "UNMATCHED"}),
    "species": inv_species,
}
INV_OUT_DIR.mkdir(parents=True, exist_ok=True)
tmp = INV_OUT.with_suffix(".tmp")
tmp.write_text(json.dumps(inv_payload, ensure_ascii=False, indent=1), encoding="utf-8")
os.replace(tmp, INV_OUT)
tmp = INV_OUT_CSV.with_suffix(".tmp")
with tmp.open("w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    for r in inv_listed:
        w.writerow(r | {"keys": " ".join(r["keys"]), "in_index": sum(k in index_keys for k in r["keys"])})
os.replace(tmp, INV_OUT_CSV)
print(f"{now()} 🌵 invasive list: {len(inv_species):,} GBIF species, {sum(e['in_index'] for e in inv_species.values()):,} with Puerto Rico "
      f"records in the index; {sum(r['review'] == 'FUZZY' for r in inv_listed)} fuzzy, {len(inv_payload['unmatched'])} unmatched")
for u in inv_payload["unmatched"]:
    print(f"{now()} ❓ unmatched (invasive): {u['list']} «{u['name']}»")
print(f"{now()} 💾 {INV_OUT}\n{now()} 💾 {INV_OUT_CSV}")
print(f"{now()} ✅ done")
