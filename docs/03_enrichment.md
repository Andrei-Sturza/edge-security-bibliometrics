# Step 3 – Enrichment with OpenAlex (`scripts/03_enrich_openalex.py`)

**Why.** Semantic Scholar holds affiliations for under 2 % of the authors in this field and gives no author keywords
and no reference lists usable by bibliometrix. Without them, institution and country analyses, co-citation,
coupling, the historiograph and RPYS are impossible (this was the main limitation of Assignment 3).
OpenAlex (CC0) fills these gaps.

**How.**
1. Every included paper with a DOI is looked up with `filter=doi:…|…` (50 DOIs per request).
2. Papers without a DOI are looked up by title and accepted only on an **exact normalised title** match with the
   publication year within ±1.
3. All works cited by the matched papers are resolved (`filter=openalex:…`) to get author, year, title and source.

| | 8 Dec 2026 |
|---|---:|
| papers matched | 1,096 / 1,107 (99.0 %) – 1,072 by DOI, 24 by title |
| papers with affiliations | 995 |
| distinct cited works | 21,443 |
| cited works resolved | 21,254 |

Set `OPENALEX_MAILTO` (polite pool) or `OPENALEX_API_KEY` if you have one.

**Outputs:** `data/raw/openalex_works.jsonl`, `data/raw/openalex_refs.jsonl` (not committed), `data/raw/enrich_log.json`.
