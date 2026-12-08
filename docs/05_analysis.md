# Step 5 – Bibliometric analysis (`scripts/05_analyse.py`)

The analyses follow the menus of biblioshiny (bibliometrix 5.x, SAAS workflow) and re-implement the definitions of
the corresponding bibliometrix functions in Python (`src/edgebib/descriptive.py`, `src/edgebib/science_mapping.py`).
`r/bibliometrix_analysis.R` runs the original functions with the same settings for a cross-check.

| biblioshiny menu | Analysis | bibliometrix function | Settings used | Output table(s) |
|---|---|---|---|---|
| Overview | Main information | `biblioAnalysis`, `summary` | – | `summary.json` |
| | Annual production, life cycle | `lifeCycle` | logistic model on annual counts, 6-year projection | `annual_production.csv`, `life_cycle.csv` |
| | Three-field plot | `threeFieldsPlot` | SO (10) – DE cleaned (12) – AU_CO (10) | `three_field_flows.csv` |
| Sources | Most relevant, local impact | `Hindex` | h/g index inside the corpus | `sources.csv` |
| | Bradford's law | `bradford` | three zones of ≈ equal output | `bradford.csv` |
| Authors | Most relevant, Lotka | `lotka` | author ids; least-squares on log-log | `authors.csv`, `lotka.csv` |
| | Production over time | `authorProdOverTime` | top 10 authors | `authors_over_time.csv` |
| | Affiliations, countries | `metaTagExtraction` | corresponding-author country, SCP/MCP | `affiliations.csv`, `countries.csv` |
| Documents | Global / local cited documents | `localCitations` | LCS from OpenAlex reference lists | `global_cited_documents.csv`, `local_cited_documents.csv` |
| | Local cited references, RPYS | `rpys` | 1990–2024, centred 5-year median | `local_cited_references.csv`, `rpys.csv` |
| | Trend topics | `fieldByYear` | DE cleaned, ≥ 5 papers, 3 terms/year | `trend_topics.csv` |
| **Synthesis** – conceptual | Co-occurrence network | `biblioNetwork` + `networkPlot` | DE cleaned, 50 terms, association strength, Louvain | `cooccurrence_*.csv` |
| | Thematic map | `thematicMap` | DE cleaned, n = 250, minfreq 5 per 1,000 docs, Louvain | `thematic_map_*.csv` |
| | Thematic evolution | `thematicEvolution` | cuts after 2019 and 2022, minFreq 2, weighted inclusion | `thematic_evolution_*.csv` |
| | Factorial analysis | `conceptualStructure` | MCA on ID tags in ≥ 20 papers, Ward clusters, k by silhouette | `factorial_terms.csv` |
| **Synthesis** – intellectual | Co-citation network | `biblioNetwork(analysis = "co-citation")` | 50 most co-cited works | `cocitation_*.csv` |
| | Historiograph | `histNetwork` | 30 papers with most local citations | `historiograph_*.csv` |
| **Synthesis** – social | Collaboration network | `biblioNetwork(analysis = "collaboration")` | author **ids** (50), institutions (40), countries (30) | `collab_*.csv` |
| | Countries' collaboration | – | country pairs on the same paper | `country_pairs.csv` |
| Clustering | Coupling map | `couplingMap` | documents, 300 most cited, ≥ 2 shared refs, impact = NGCS | `coupling_*.csv` |
| (selection) | Reading list, sources to watch | – | rules S1–S4 (`src/edgebib/selection.py`) | `reading_list.csv`, `sources_to_watch.csv` |

## Keyword cleaning

`config/keyword_cleaning.yaml` is the equivalent of the *Synonyms* and *Terms to remove* boxes of biblioshiny:
171 variants are merged into 52 canonical terms and 46 terms that repeat the search vocabulary are removed.

## Determinism

Louvain clustering, the spring layouts and the MCA use the fixed seed 1234, so a re-run on the same data gives
the same tables. Cluster borders can differ slightly from bibliometrix, whose implementation differs in details.
