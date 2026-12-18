# %% 📋 Check catalog/datasets.jsonl and catalog/layers.yaml against their data dictionaries
# =============================================================================
# Purpose : stop a broken catalog from being merged. GitHub Actions runs this on every
#           pull request that touches catalog/ (.github/workflows/check-catalog.yml).
#           It checks every line against the data dictionary in catalog/README.md:
#           the fields, their types, their allowed values, and where null is allowed.
#           Section 1b checks the hand-kept layers file the same way (fields in its header and catalog/README.md).
# Inputs  : catalog/datasets.jsonl, catalog/layers.yaml
# Outputs : none. Prints every problem found and exits 1 if there is any, 0 if none.
#           Warnings (source metadata kept as published) are printed but don't fail.
# Run     : python .github/scripts/check_catalog.py   (Python 3.10+ and PyYAML, for layers.yaml)
#           On the laptop: uv run --no-project --with pyyaml==6.0.4 python .github/scripts/check_catalog.py
#
# Why here and not in scripts/: scripts/ is the numbered pipeline that makes the data.
# This only checks it, the same way a test does.

import json
import re
import sys
from datetime import date
from pathlib import Path

import yaml

# %% ⚙️ Settings
# =============================================================================
# Allowed values, copied from catalog/README.md. When the README's dictionary changes,
# change these in the same pull request (the check failing is how you'll know).
SCOPES = {"puerto_rico", "regional", "global", "unknown"}
EXTENT_STATUSES = {"bbox", "bbox_swapped", "unknown"}   # bbox_swapped: s and n swapped back by step 03
TAXON_GROUPS = {"aves", "plantas", "corales", "peces", "anfibios y reptiles", "mamíferos",
                "invertebrados", "hongos", "microorganismos"}
DATA_TYPES = {"registros", "listas de especies", "muestreos y monitoreo", "rasgos", "genética", "movimiento"}
FLAGS = {"invasoras", "amenazadas", "endémicas"}
LICENCE_STATUSES = {"stated", "no indicada"}
LINK_STATUSES = {"activo", "movido", "sin acceso", "no comprobable", "sin verificar"}
PERMANENCE_TIERS = {1, 2, 3}
NEON_SITES = {"GUAN", "LAJA", "GUIL", "CUPE"}
HOME_REPOSITORY = re.compile(r"(dryad|zenodo|figshare|mendeley|usfs_rda|neotoma|pangaea|dataverse|gbif|obis|dataone \([A-Z_]+\)|datacite \(.+\))")
ENTRY_ID = re.compile(r"bbb-[0-9a-f]{10}")
SERIES_ID = re.compile(r"ser-[0-9a-f]{10}")
# Layers (catalog/layers.yaml, decision 2026-12-18)
LAYER_THEMES = {"clima", "relieve", "mar", "suelos", "geologia", "agua", "areas_protegidas", "cobertura", "bosques", "imagenes"}
LAYER_ISLANDS = ["puerto_rico", "vieques", "culebra", "mona", "desecheo", "cayos"]
LAYER_COVERAGE = {"si", "no", "?"}
LAYER_REQUIRED = ["id", "theme", "title", "about_es", "about_en", "publisher", "url", "licence_where", "years",
                  "resolution", "crs", "scope", "islands", "access", "checked"]
LAYER_OPTIONAL = ["doi", "licence", "code", "note_es", "note_en"]
MAX_PROBLEMS_SHOWN = 200   # a broken file can have thousands; the first few say what is wrong

sys.stdout.reconfigure(encoding="utf-8")   # emoji and «» on a Windows console too
ROOT = Path(__file__).resolve().parents[2]   # .github/scripts/ → project root
CATALOG = ROOT / "catalog" / "datasets.jsonl"

# Every field, in the README's order. A field missing or extra is an error: the site reads
# fields by name, and a renamed field would silently show as missing.
FIELDS = ["entry_id", "title", "doi", "url", "home_repository", "home_id", "access_routes", "scope",
          "extent", "extent_status", "neon_sites", "place_reason", "topic_reason", "pr_records_in_gbif",
          "pr_georeferenced_records_in_gbif", "taxon_groups", "data_types", "flags", "menor", "in_gbif",
          "in_obis", "licence", "licence_status", "licence_source", "authors", "published", "temporal",
          "keywords", "permanence_tier", "link_status", "link_detail", "last_checked", "wayback_url",
          "possible_duplicate_title", "override", "rules_version", "source_snapshot", "series_title",
          "series_id", "series_size"]

# %% 1. Read and check each line
# =============================================================================
problems = []
warnings = []   # kept as published by the home repository; reported, not fatal (see logs/revisit.md)


def bad(line_no: int, entry_id: str, msg: str) -> None:
    problems.append(f"line {line_no} ({entry_id}): {msg}")


def is_text(v) -> bool:
    return isinstance(v, str) and v.strip() != ""


def is_count(v) -> bool:
    # Counts are written as JSON numbers; pandas can write 12 as 12.0, which is still a whole count.
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0 and float(v).is_integer()


if not CATALOG.exists():
    print(f"❌ {CATALOG} not found")
    sys.exit(1)

seen_ids = {}
n = 0
for line_no, line in enumerate(CATALOG.read_text(encoding="utf-8").splitlines(), start=1):
    if not line.strip():
        bad(line_no, "-", "blank line")
        continue
    try:
        e = json.loads(line)
    except json.JSONDecodeError as err:
        bad(line_no, "-", f"not valid JSON: {err}")
        continue
    if not isinstance(e, dict):
        bad(line_no, "-", "not a JSON object")
        continue
    n += 1
    eid = e.get("entry_id", "?")

    missing, extra = [f for f in FIELDS if f not in e], [f for f in e if f not in FIELDS]
    if missing:
        bad(line_no, eid, f"missing fields {missing}")
    if extra:
        bad(line_no, eid, f"fields not in the data dictionary {extra} (add them to catalog/README.md and this check)")
    g = e.get

    # Identity and links
    if not (isinstance(g("entry_id"), str) and ENTRY_ID.fullmatch(g("entry_id"))):
        bad(line_no, eid, "entry_id must be bbb- + 10 hex characters")
    elif eid in seen_ids:
        bad(line_no, eid, f"entry_id repeated (first on line {seen_ids[eid]})")
    else:
        seen_ids[eid] = line_no
    for f in ("title", "url", "home_id", "place_reason", "topic_reason", "rules_version", "source_snapshot"):
        if not is_text(g(f)):
            bad(line_no, eid, f"{f} must be non-empty text")
    doi = g("doi")
    if doi is not None and not (isinstance(doi, str) and doi.startswith("10.") and doi == doi.lower()):
        bad(line_no, eid, "doi must be null or a lowercase DOI starting 10. (no https://doi.org/)")
    if isinstance(g("url"), str):
        if not g("url").startswith("https://"):
            bad(line_no, eid, "url must start with https://")
        if isinstance(doi, str) and g("url") != f"https://doi.org/{doi}":
            bad(line_no, eid, "url must be https://doi.org/<doi> when there is a DOI")
    if not (isinstance(g("home_repository"), str) and HOME_REPOSITORY.fullmatch(g("home_repository"))):
        bad(line_no, eid, f"home_repository not allowed: {g('home_repository')!r}")
    routes = g("access_routes")
    if not (isinstance(routes, list) and routes and all(isinstance(r, dict) and is_text(r.get("repository"))
                                                         and is_text(r.get("url")) for r in routes)):
        bad(line_no, eid, "access_routes must be a non-empty list of {repository, id, url}")

    # Place
    if g("scope") not in SCOPES:
        bad(line_no, eid, f"scope not allowed: {g('scope')!r}")
    if g("extent_status") not in EXTENT_STATUSES:
        bad(line_no, eid, f"extent_status not allowed: {g('extent_status')!r}")
    ext = g("extent")
    if ext is None:
        if g("extent_status") in ("bbox", "bbox_swapped"):
            bad(line_no, eid, "extent_status says bbox but extent is null")
    elif not (isinstance(ext, dict) and set(ext) == {"w", "s", "e", "n"}
              and all(isinstance(ext[k], (int, float)) for k in ext)
              and -180 <= ext["w"] <= 180 and -180 <= ext["e"] <= 180
              and -90 <= ext["s"] <= 90 and -90 <= ext["n"] <= 90):
        bad(line_no, eid, f"extent must be {{w, s, e, n}} in degrees: {ext}")
    elif g("extent_status") not in ("bbox", "bbox_swapped"):
        bad(line_no, eid, "extent is given but extent_status is not bbox")
    elif ext["s"] > ext["n"]:
        # Step 03 swaps a published s > n back and marks it bbox_swapped (DECISIONS 2026-12-17 22:40),
        # so one here means the step was skipped or the file was edited by hand.
        bad(line_no, eid, f"extent has s > n: {ext}")
    neon = g("neon_sites")
    if neon is not None and not (isinstance(neon, list) and neon and set(neon) <= NEON_SITES):
        bad(line_no, eid, f"neon_sites must be null or a list from {sorted(NEON_SITES)}: {neon}")

    # Counts: null means "not in GBIF" (never 0 for unknown, AGENTS.md rule 4)
    for f in ("pr_records_in_gbif", "pr_georeferenced_records_in_gbif"):
        if g(f) is not None and not is_count(g(f)):
            bad(line_no, eid, f"{f} must be null or a whole number ≥ 0: {g(f)!r}")
    if g("menor") is not None and not isinstance(g("menor"), bool):
        bad(line_no, eid, "menor must be null, true or false")
    for f in ("in_gbif", "in_obis", "possible_duplicate_title"):
        if not isinstance(g(f), bool):
            bad(line_no, eid, f"{f} must be true or false")

    # Tags: lists of allowed words; [] means "not found", which is allowed
    for f, allowed in (("taxon_groups", TAXON_GROUPS), ("data_types", DATA_TYPES), ("flags", FLAGS)):
        v = g(f)
        if not isinstance(v, list):
            bad(line_no, eid, f"{f} must be a list ([] when none found)")
        elif set(v) - allowed:
            bad(line_no, eid, f"{f} has values not in the data dictionary: {sorted(set(v) - allowed)}")
        elif len(v) != len(set(v)):
            bad(line_no, eid, f"{f} repeats a value")

    # Licence
    lic, lst = g("licence"), g("licence_status")
    if lst not in LICENCE_STATUSES:
        bad(line_no, eid, f"licence_status not allowed: {lst!r}")
    if lic is not None and not (is_text(lic) or (isinstance(lic, list) and lic and all(is_text(x) for x in lic))):
        bad(line_no, eid, "licence must be null, text, or a list of text")
    if (lic is None) != (lst == "no indicada"):
        bad(line_no, eid, "licence is null exactly when licence_status is «no indicada»")

    # Permanence and link checks
    if isinstance(g("permanence_tier"), bool) or g("permanence_tier") not in PERMANENCE_TIERS:
        bad(line_no, eid, f"permanence_tier must be 1, 2 or 3: {g('permanence_tier')!r}")
    if g("link_status") not in LINK_STATUSES:
        bad(line_no, eid, f"link_status not allowed: {g('link_status')!r}")
    if g("last_checked") is None and g("link_status") != "sin verificar":
        bad(line_no, eid, "last_checked is null but link_status says it was checked")

    # Free text that may be null
    for f in ("licence_source", "authors", "published", "keywords", "link_detail", "wayback_url", "override"):
        if g(f) is not None and not isinstance(g(f), str):
            bad(line_no, eid, f"{f} must be null or text")
    t = g("temporal")
    if t is not None and not (isinstance(t, dict) and set(t) <= {"begin", "end"}):
        bad(line_no, eid, f"temporal must be null or {{begin, end}}: {t}")

    # Series: all three set, or all three null
    sid, stitle, ssize = g("series_id"), g("series_title"), g("series_size")
    if sid is None:
        if stitle is not None or ssize is not None:
            bad(line_no, eid, "series_title / series_size set without series_id")
    elif not (isinstance(sid, str) and SERIES_ID.fullmatch(sid) and is_text(stitle) and is_count(ssize) and ssize >= 2):
        bad(line_no, eid, "series_id must be ser- + 10 hex, with series_title and series_size ≥ 2")

# %% 1b. Check the layers file
# =============================================================================
LAYERS = ROOT / "catalog" / "layers.yaml"
n_layers = 0
if not LAYERS.exists():
    problems.append(f"{LAYERS.name} not found")
else:
    seen_layer_ids = set()
    for i, L in enumerate(yaml.safe_load(LAYERS.read_text(encoding="utf-8"))["layers"], start=1):
        n_layers += 1
        lid = L.get("id", f"layer {i}") if isinstance(L, dict) else f"layer {i}"
        lbad = lambda msg: problems.append(f"layers.yaml ({lid}): {msg}")
        if not isinstance(L, dict):
            lbad("not a mapping"); continue
        missing, extra = [f for f in LAYER_REQUIRED if f not in L], [f for f in L if f not in LAYER_REQUIRED + LAYER_OPTIONAL]
        if missing: lbad(f"missing fields {missing}")
        if extra: lbad(f"fields not in the data dictionary {extra}")
        if lid in seen_layer_ids: lbad("id repeated")
        seen_layer_ids.add(lid)
        for f in ("title", "about_es", "about_en", "publisher", "licence_where", "years", "resolution", "crs"):
            if f in L and not is_text(str(L[f])): lbad(f"{f} must be non-empty text")
        # A missing licence is left out, never written as empty text or a placeholder (AGENTS.md rule 4)
        if "licence" in L and not is_text(L["licence"]): lbad("licence must be text, or left out when none is stated")
        if "doi" in L and not (isinstance(L["doi"], str) and re.fullmatch(r"10\.\S+", L["doi"]) and L["doi"] == L["doi"].lower()):
            lbad("doi must be a lowercase DOI starting 10. (no https://doi.org/)")
        if not str(L.get("url", "")).startswith("https://"): lbad("url must start https://")
        if L.get("theme") not in LAYER_THEMES: lbad(f"theme not allowed: {L.get('theme')!r}")
        if L.get("scope") not in {"puerto_rico", "global"}: lbad(f"scope not allowed: {L.get('scope')!r}")
        isl = L.get("islands")
        if not (isinstance(isl, dict) and list(isl) == LAYER_ISLANDS and all(v in LAYER_COVERAGE for v in isl.values())):
            lbad(f"islands must list {LAYER_ISLANDS} in order, each si | no | ?")
        acc = L.get("access")
        if not (isinstance(acc, list) and acc and all(isinstance(a, dict) and set(a) == {"label", "url"} and is_text(a["label"])
                                                     and str(a["url"]).startswith("https://") for a in acc)):
            lbad("access must be a non-empty list of {label, url} with https:// urls")
        if not isinstance(L.get("checked"), date): lbad("checked must be a date (YYYY-MM-DD)")
        code = L.get("code")
        if code is not None:
            ok = (isinstance(code, dict) and set(code) - {"note_es", "note_en"} == {"urls", "mask", "res_deg", "dtype_bytes"}
                  and isinstance(code["urls"], list) and code["urls"] and all(str(u).startswith("https://") for u in code["urls"])
                  and isinstance(code["mask"], bool) and isinstance(code["res_deg"], (int, float)) and code["res_deg"] > 0
                  and code["dtype_bytes"] in (1, 2, 4, 8))
            if not ok: lbad("code must be {urls: [https://…], mask: true|false, res_deg > 0, dtype_bytes 1|2|4|8, note_es?, note_en?}")

# %% 2. Report
# =============================================================================
for w in warnings:
    print("⚠️", w)
if problems:
    print(f"❌ {len(problems):,} problems in {CATALOG.relative_to(ROOT).as_posix()} ({n:,} entries read):")
    for p in problems[:MAX_PROBLEMS_SHOWN]:
        print("  •", p)
    if len(problems) > MAX_PROBLEMS_SHOWN:
        print(f"  … and {len(problems) - MAX_PROBLEMS_SHOWN:,} more")
    sys.exit(1)
print(f"✅ {CATALOG.relative_to(ROOT).as_posix()}: {n:,} entries, and catalog/layers.yaml: {n_layers} layers, all fields as in catalog/README.md"
      + (f" ({len(warnings)} warnings)" if warnings else ""))
