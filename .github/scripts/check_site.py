# =============================================================================
# check_site.py — guards for basebiobori.org that run on every pull request (decision 2026-12-18;
# logs/2026-12-18_api_and_ai_plan.md). Standard library only. Exit code 1 with a list of problems if any check fails.
#
#  1. Cost: wrangler.jsonc stays assets-only (no «main» script, no «run_worker_first»), so every request is a static
#     asset, which Cloudflare serves free and unlimited. A Worker script would make requests count and could bill.
#  2. Headers: site/_headers keeps the Content-Security-Policy and the CORS rule of the open API.
#  3. Cloudflare limits: ≤ 20,000 files in site/ (Free plan) and each ≤ 25 MiB.
#  4. Integrity: every file of site/api/v1/ matches its SHA-256 in manifest.json (and index.json for the bulk files).
#  5. Sensitive species: species files carry no coordinates or cells, and sensitive species no place at all (others:
#     municipios only); place and gap files carry no species.
#  6. Prompt injection: no third-party text in the API reads like an instruction to an AI model (the patterns are
#     read from scripts/15_build_api.py, so there is one list).
# Run: python .github/scripts/check_site.py
# =============================================================================
import ast
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site"
API = SITE / "api" / "v1"
MAX_FILES, MAX_BYTES = 20_000, 25 * 1024 * 1024
problems = []

# 1. wrangler.jsonc: assets-only. Strip // comments (none of its strings contain «//» outside URLs we'd break on)
raw = (ROOT / "wrangler.jsonc").read_text(encoding="utf-8")
cfg = json.loads(re.sub(r"(?m)^\s*//.*$|\s//[^\"\n]*$", "", raw))
if "main" in cfg:
    problems.append("wrangler.jsonc has «main»: a Worker script would run on requests (they would count and could bill)")
if (cfg.get("assets") or {}).get("run_worker_first"):
    problems.append("wrangler.jsonc has assets.run_worker_first: requests would run Worker code")
if (cfg.get("assets") or {}).get("directory") != "site":
    problems.append("wrangler.jsonc: assets.directory is not «site»")

# 2. _headers
hdr = (SITE / "_headers").read_text(encoding="utf-8")
if "Content-Security-Policy: default-src 'self'" not in hdr:
    problems.append("site/_headers lost the Content-Security-Policy")
if not re.search(r"(?m)^/api/\*\n\s+Access-Control-Allow-Origin: \*", hdr):
    problems.append("site/_headers lost the /api/* CORS rule")

# 3. Cloudflare static-asset limits
files = [p for p in SITE.rglob("*") if p.is_file() and p.name != "_headers"]
if len(files) > MAX_FILES:
    problems.append(f"site/ has {len(files):,} files; Cloudflare's Free plan allows {MAX_FILES:,}")
problems += [f"{p.relative_to(ROOT)} is {p.stat().st_size / 2**20:.1f} MiB (limit 25 MiB)" for p in files if p.stat().st_size > MAX_BYTES]

# 4. Integrity
manifest = json.loads((API / "manifest.json").read_text(encoding="utf-8"))["files"]
for path, sha in manifest.items():
    f = SITE / path.lstrip("/")
    if not f.exists():
        problems.append(f"manifest names {path}, which is missing")
    elif hashlib.sha256(f.read_bytes()).hexdigest() != sha:
        problems.append(f"{path} does not match its SHA-256 in manifest.json (edited by hand? rerun step 15)")
listed = {f"/api/v1/{p.relative_to(API).as_posix()}" for p in API.rglob("*.json") if p.name not in ("index.json", "manifest.json")}
listed |= {f"/api/v1/{p.relative_to(API).as_posix()}" for p in API.glob("*.csv")}
if listed - set(manifest):
    problems.append(f"files not in manifest.json: {sorted(listed - set(manifest))[:5]}")
index = json.loads((API / "index.json").read_text(encoding="utf-8"))
for f in index["files"]:
    if manifest.get(f["path"]) != f["sha256"]:
        problems.append(f"index.json and manifest.json disagree on {f['path']}")
openapi = (API / "openapi.yaml").read_text(encoding="utf-8")
for f in index["files"]:
    if f["path"] not in openapi:
        problems.append(f"openapi.yaml does not describe {f['path']}")

# 5. Sensitive species: no place in species files, no species in place or gap files
def keys(obj, out):
    if isinstance(obj, dict):
        for k, v in obj.items():
            out.add(k); keys(v, out)
    elif isinstance(obj, list):
        for v in obj:
            keys(v, out)
    return out
PLACE_KEYS = {"lat", "lon", "lng", "latitude", "longitude", "coordinates", "geometry", "cells", "c", "b", "blocks", "bbox",
              "extent", "shape", "w", "s", "places", "municipio"}
SPECIES_KEYS = {"scientific_name", "gbif_key", "names_es", "names_en", "taxon_key"}
for f in [API / "species_lists.json", *(API / "species").glob("*.json")]:
    bad = keys(json.loads(f.read_text(encoding="utf-8")), set()) & PLACE_KEYS
    if bad:
        problems.append(f"{f.relative_to(ROOT)} carries place fields {sorted(bad)}: species files must not")
for f in (API / "species").glob("*.json"):   # sensitive species: no place of any kind
    for sp in json.loads(f.read_text(encoding="utf-8"))["species"]:
        if sp["sensitive"] and "municipios" in sp:
            problems.append(f"{f.relative_to(ROOT)}: sensitive species {sp['scientific_name']} is given municipios")
for f in [API / "gaps.json", *(API / "places").rglob("*.json")]:
    bad = keys(json.loads(f.read_text(encoding="utf-8")), set()) & SPECIES_KEYS
    if bad:
        problems.append(f"{f.relative_to(ROOT)} names species {sorted(bad)}: place files must not")

# 6. Prompt injection, with step 15's own patterns
tree = ast.parse((ROOT / "scripts" / "15_build_api.py").read_text(encoding="utf-8"))
patterns = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                and any(getattr(t, "id", "") == "INJECTION_PATTERNS" for t in n.targets))
inj = re.compile("|".join(patterns), re.I)
for d in json.loads((API / "datasets.json").read_text(encoding="utf-8"))["datasets"]:
    for k in ("title", "keywords", "authors", "series"):
        if d.get(k) and inj.search(d[k]):
            problems.append(f"{d['id']} {k} reads like an instruction to an AI: {inj.search(d[k]).group(0)!r}")

print(f"checked {len(files):,} site files, {len(manifest):,} API files")
if problems:
    print("❌ " + "\n❌ ".join(problems))
    sys.exit(1)
print("✅ assets-only, headers, limits, checksums, no species in places, no places in species, no instruction-like text")
