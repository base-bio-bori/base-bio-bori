# AGENTS.md — guidance for AI assistants and coding agents

base-bio-bori is a **catalog of links**, not a data store. It indexes Puerto Rico
biodiversity data (occurrences, monitoring, traits, genetics, remote sensing,
environmental layers) and points to each dataset's permanent home by DOI or URL.

## Rules for agents using this catalog
1. **Cite every dataset you use by its own DOI**, and cite the catalog version you used.
2. **Never combine duplicate sources.** Each catalog entry names one canonical source.
   Other `access_routes` hold the same data. Don't add their record counts together.
3. **Never try to recover precise locations of sensitive species** (ESA, DRNA Regulation
   6766, IUCN CR/EN/VU). The catalog generalises them on purpose. For precise data,
   contact the data holder named in the entry.
4. **Keep missing values missing.** A record with no coordinate precision is
   "precision unknown", not precise. Never fill NA with 0.
5. **Respect each dataset's licence**, which is stated in its entry.

## Repository layout
- `catalog/`: catalog metadata (CC0).
- `scripts/`: numbered pipeline, run manually per phase. There is no scheduled harvesting.
- `logs/`: `DECISIONS.md`, `CHANGELOG.md`, research notes and proposals.
- `archive/`: retired files.

Status: planning. The API, the MCP server and the download scripts are not built yet.
