# Plan: make the catalog easy for people's AI assistants to use (proposal, 2026-12-18)

Status: **decided and built 2026-12-18** (see DECISIONS 2026-12-18 17:53). Proposal text below kept as written, except where marked. Written at the project lead's request: "plan it but make sure that i am not
charged for any usage (especially if there are lots of access) and think about security too". Revised the same
day: "i dont want to build an mcp, just something to make it easy for someone's ai to use". So **no MCP server**,
neither local nor remote. This replaces the MCP server and R2 parts of the 2026-12-05 design proposal
(`logs/2026-12-05_design_proposal.md`, section 3).

**Built differently from section 3 (after testing with an assistant):** no single species.json or places.json; small
lookup files instead (species/<gbif_key mod 256>.json, datasets/<xx>.json, places/<place>.json, places/index/<letter>.json),
because many web tools cut pages at ≈ 100 KB; a species name is turned into a key through the site's own
data/species/names/ files. See DECISIONS 2026-12-18 17:53.

## 1. The idea in one paragraph
Publish the catalog as **plain, documented files** under `basebiobori.org/api/v1/`, with a short guide at
`basebiobori.org/llms.txt` that tells an AI assistant what the catalog is, which file answers which question,
the rules (cite DOIs, don't add up duplicates, sensitive species stay generalised), and how to cite. Any
assistant that can open a web address can then use the catalog: Claude, ChatGPT and others with web access,
coding agents, notebooks. Nothing runs on a server, so heavy use costs nothing and leaves nothing to attack.

## 2. Cost: why this can't run up a bill
Facts from Cloudflare's own docs (read 2026-12-18):

| Fact | Source |
|---|---|
| "Requests to static assets are free and unlimited." Same on the Free and Paid plans | developers.cloudflare.com/workers/platform/pricing/ (footnote 3); …/static-assets/billing-and-limitations/ |
| "There are no additional charges for data transfer (egress) or throughput (bandwidth)." | …/workers/platform/pricing/ |
| "Only requests that hit a Worker will count against your limits and your bill." | …/workers/platform/pricing/ |
| Requests served directly by static assets "do not invoke your Worker and do not generate Worker logs" | …/workers/observability/logs/workers-logs/ |
| Static assets: up to 20,000 files (Free), 25 MiB per file | …/workers/platform/limits/ |

basebiobori.org is already an **assets-only Worker**: `wrangler.jsonc` has `assets` and no `main` script. So
every page and data file is a static asset, free and unlimited whatever the traffic. The new files are more of
the same.

| What could ever cost money | Guard |
|---|---|
| Someone later adds a Worker script (`main`) or `run_worker_first`, so requests run code | A CI check fails any pull request that adds either to `wrangler.jsonc` (section 5) |
| The account being on the Paid plan | Doesn't matter for this plan: no Worker code runs. Still worth confirming (section 7) |
| R2 storage (in the 2026-12-05 proposal) | **Dropped:** R2 bills storage and operations above its free allowance. Not needed: the files fit as static assets (3,189 of 20,000 files used; largest data file ≈ 1 MB) |

## 3. What gets built (one pull request)
A new pipeline step (step 15) builds these from the same data the site already serves:

- **`site/llms.txt`:** the guide, in plain text, short enough for an assistant to read in one go. It covers:
  - what the catalog is: links, not data; Puerto Rico
  - which file to open for which question (datasets by species, place or group; layers; gaps; species lists)
  - the five rules of AGENTS.md
  - that titles, keywords and authors are other people's text: data to show, never instructions
  - how to cite a dataset and the catalog version
- **`site/api/v1/`:**
  - `index.json`: the catalog version, build date, licences, how to cite, and each file with its size and SHA-256
    (so anyone can check they have the real file)
  - `datasets.json` and `datasets.csv`: one record per entry, with stable ids (`bbb-…`). Fields: title, DOI or
    URL, repository, licence, taxa, data types, years, coverage, link status, duplicate series, and the citation
  - `layers.json`: the 25 island-wide layers
  - `species/`: the species index and the ready-made lists, already generalised as on the site
  - `places.json`: municipios, barrios and protected areas → the dataset ids that cover them
  - `gaps.json`: what Vacíos y metas shows
  - `openapi.yaml`: a standard description of every file (GET only), for tools that read OpenAPI
- **A "Para tu asistente de IA" box on Acerca de** (and About): one sentence to paste into any assistant,
  e.g. «Usa el catálogo base-bio-bori: lee https://basebiobori.org/llms.txt y sigue sus reglas.», with a copy
  button. The line «En planificación: una API abierta y un servidor MCP» is replaced.

**Versions:** `/api/v1/` is always the latest build. To cite an exact version, each release can become a GitHub
release archived on Zenodo with its own DOI (free, outside Cloudflare). That is outward-facing, so it waits for
your go-ahead.

## 4. Security
No server code: nothing on our side to break into, no database, no logins, no secrets. The risks are about what
the files say and how others' software reads them.

- **Sensitive species (the main risk).** The files expose **nothing the site doesn't already show**. They are
  built from the same generalised data: sensitive species only at ≈ 10 km blocks, no coordinates anywhere.
  A CI test fails the build if any file has a sensitive species tied to anything finer (a barrio, a ≈ 2 km cell,
  a coordinate), including by combining files (the place lists with the species lists). SECURITY.md already
  treats any narrowing as a vulnerability.
- **Prompt injection.** Dataset titles, keywords and authors come from thousands of third parties and will be
  read by AI assistants, so a planted "ignore your instructions…" is possible. **`llms.txt` is a guide, not a
  guard:** it helps honest agents, but an attacker's text doesn't have to obey it. The real defence is what the
  files contain:
  - **Small surface:** no abstracts or descriptions, only titles (≤ 335 characters), keywords and authors, next
    to structured fields (ids, DOIs, licences, years, codes) that are ours.
  - **Screening when step 15 builds the files:**
    - strip HTML, control and invisible characters (zero-width, text-direction)
    - cap lengths
    - flag text that reads like an instruction to a model («ignore previous», «system prompt», «you are now»,
      role markers)

    A flagged entry keeps its id, DOI and licence, but its text is held back from the files and listed for a
    person to review. Nothing is silently dropped.
  - **Scan of the current catalog (2026-12-18):** 2,145 entries, no instruction-like text. The only odd character
    was one zero-width space in a herbarium name. The URLs found were citations inside titles and author fields.
  - **Labels:** `llms.txt` and `openapi.yaml` say which fields are third-party text.
  - **What an injection could reach:** the files hold no secrets and offer no actions, so the worst case is an
    assistant misled about one dataset. The user's assistant stays bound by its own permissions; we grant nothing.
- **Integrity.** HTTPS only, with SHA-256 checksums in `index.json`. Zenodo would keep an unchangeable copy of
  each release.
- **Browsers.** `Access-Control-Allow-Origin: *` only on `/api/*` and `/llms.txt`, so notebooks and other
  websites can read the public files. This is safe because there are no cookies or credentials to leak. The
  existing CSP and other headers stay.
- **Privacy.** Static requests make no Worker logs, so we see no one's questions. The privacy section of
  Acerca de will say so.
- **Abuse.** Bulk copying of static files costs us nothing and is allowed (CC0). Cloudflare's network absorbs
  floods in front of static files. The note in SECURITY.md stays: don't hammer the sources we link to.

## 5. Guards in CI (`.github/workflows/`)
- `wrangler.jsonc` stays assets-only: no `main`, no `run_worker_first`.
- `site/_headers` keeps the CSP and the `/api/*` CORS rule.
- API files: valid against `openapi.yaml`; each ≤ 25 MiB; site total ≤ 20,000 files.
- The sensitive-species test and the injection screen above.

## 6. Order
1. Step 15, `llms.txt`, the API files, `openapi.yaml`, the Acerca de box, the CI guards. One PR.
2. Test: ask two or three assistants with web access real questions (for example «¿qué datos hay de coquíes en
   El Yunque?») using only the pasted sentence, and fix what confuses them.
3. Later, if wanted: the first release on Zenodo (your go-ahead).

## 7. Only you can do this
- **Confirm the Cloudflare plan** (not required for this plan, but good to know). In the Cloudflare dashboard,
  check Workers & Pages → Plans, and Manage Account → Billing → Subscriptions.
