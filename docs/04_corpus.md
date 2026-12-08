# Step 4 – Analysis corpus and exports (`scripts/04_build_corpus.py`)

Joins the screened Semantic Scholar records with OpenAlex and produces one row per paper with
bibliometrix field tags:

| Tag | Content | Source |
|---|---|---|
| PY, TI, AB, DI | year, title, abstract, DOI | Semantic Scholar |
| SO | source, cleaned (conference editions merged into one series, abbreviations expanded) | S2 + rules in `corpus.py` |
| DT | Article / Conference Paper / Review | S2 publication types |
| TC | times cited (as in Assignment 3) | Semantic Scholar |
| AU, AF, AU_ID | authors (short, full) and **OpenAlex author ids** | OpenAlex |
| C1, AU_UN, AU_CO, AU1_CO | affiliations, institutions, countries, corresponding (or first) author's country | OpenAlex |
| DE | OpenAlex keywords (in the *Author Keywords* column of the export) | OpenAlex |
| ID | the 71-term controlled dictionary of Assignment 3 (`src/edgebib/dictionary.py`) | title + abstract |
| CR, CR_IDS | cited works (Scopus-like strings) and their OpenAlex ids | OpenAlex |

## Exports

* `data/processed/corpus_bibliometrix_scopus.csv` – **Scopus CSV layout**: load it in biblioshiny
  (*Data → Import or Load → Import raw file(s) → Scopus → CSV*) or VOSviewer (*Scopus* file type).
* `data/processed/corpus.bib` – BibTeX of the included papers.
* `data/processed/corpus_ids.csv` – identifiers, year, source, type, citations and title (committed).

The full exports are not committed because they contain abstracts; `make data` regenerates them.
