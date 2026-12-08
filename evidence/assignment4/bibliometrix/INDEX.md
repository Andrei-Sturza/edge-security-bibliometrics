# Assignment 4: bibliometrix outputs

Everything in this folder except this file is written by `r/bibliometrix_analysis.R`. Run `make bibliometrix` from the
repository root. It needs `data/processed/corpus_bibliometrix_scopus.csv`, which is git-ignored and written by `make data`.
Versions: R 4.6.2, bibliometrix 5.6.0; the other packages are in `versions.txt`.

Every figure is saved as a 300-dpi PNG and as a PDF, 3.5 in wide (one column) or 7.16 in wide (two columns).

## Figures used in the paper

| Files (.png, .pdf) | Paper figure | Function | Settings | Width (in) |
|---|---|---|---|---|
| `annual_production` | fig:annual | `plot(biblioAnalysis())`, with the curve of `lifeCycle()` | forecast of 6 years, drawn to 2030 | 3.5 |
| `three_field` | fig:threefield | `threeFieldsPlot()` | fields SO, DE (cleaned), AU_CO; n = 10, 12, 10 | 7.16 |
| `bradford` | fig:bradford | `bradford()$graph` | defaults | 3.5 |
| `lotka` | fig:lotka | `lotka()$g` | authors separated by OpenAlex identifier | 3.5 |
| `authors_over_time` | fig:authorstime | `authorProdOverTime()$graph` | k = 10, authors separated by OpenAlex identifier | 3.5 |
| `countries_scp_mcp` | fig:countries | `plot(biblioAnalysis())$MostProdCountries` | k = 15, country of the first affiliation | 3.5 |
| `country_collaboration` | fig:countrynet | `biblioNetwork()`, `networkPlot()` | collaboration, countries; n = 30, association, Louvain, automatic layout | 3.5 |
| `rpys` | fig:rpys | `rpys()$spectroscopy` | 1990-2024 | 3.5 |
| `trend_topics` | fig:trends | `fieldByYear()$graph` | DE (cleaned), min.freq = 5, n.items = 3 | 3.5 |
| `cooccurrence_network` | fig:cooc | `biblioNetwork()`, `networkPlot()` | co-occurrences, DE (cleaned); n = 50, association, Louvain, Fruchterman-Reingold, edges.min = 3 | 7.16 |
| `thematic_map` | fig:tm | `thematicMap()$map` | DE (cleaned), n = 250, minfreq = 5, Louvain, n.labels = 3 | 3.5 |
| `thematic_evolution` | fig:evolution | `thematicEvolution()`, `plotThematicEvolution()` | DE (cleaned), cuts after 2019 and 2022, n = 250, minFreq = 2, Louvain | 7.16 |
| `factorial_map` | fig:mca | `conceptualStructure()$graph_terms` | ID (controlled tags), MCA, minDegree = 20, clust = "auto", k.max = 5, no stemming | 7.16 |
| `cocitation_network` | fig:cocit | `biblioNetwork()`, `networkPlot()` | co-citation, references; n = 50, association, Louvain, Fruchterman-Reingold, edges.min = 2 | 7.16 |
| `historiograph` | fig:hist | `histNetwork()`, `histPlot()` | min.citations = 1, n = 30, seed 1234 | 7.16 |
| `coupling_map` | fig:coupling | `couplingMap()$map` | documents, CR; n = 300, impact = global, minfreq = 5, Louvain, labels DE (cleaned), n.labels = 3 | 3.5 |

The workflow figure (fig:workflow, TikZ) and the PRISMA diagram are not bibliometrix figures and were kept.

## Extra outputs (not in the paper)

| File | Function | Content |
|---|---|---|
| `author_collaboration` (.png, .pdf) | `biblioNetwork()`, `networkPlot()` | co-authorship of the 50 authors with the most papers; association, Louvain |
| `three_field.html`, `thematic_evolution.html` | as the figures | interactive versions, open in a browser |
| `main_information.csv` | `summary(biblioAnalysis())` | main information; the h-index and total citations are added by the script |
| `most_relevant_sources.csv`, `most_productive_countries.csv` | `summary(biblioAnalysis(), k = 20)` | top 20 |
| `countries_scp_mcp.csv` | `biblioAnalysis()$CountryCollaboration` | SCP and MCP of every country |
| `annual_production.csv`, `life_cycle.csv` | count by year, `lifeCycle()` | papers per year; parameters and fit of the logistic model |
| `bradford.csv`, `bradford_zones.csv` | `bradford()` | zone of every source; size of the zones |
| `lotka.csv`, `lotka_fit.csv` | `lotka()` | authors by number of papers; exponent and fit |
| `authors_over_time.csv` | `authorProdOverTime()` | papers and citations by author and year |
| `local_cited_documents.csv` | `localCitations()` | local (LCS) and global (GCS) citations of the papers |
| `rpys.csv` | `rpys()` | citations by reference year and deviation from the median |
| `trend_topics.csv` | `fieldByYear()` | quartiles of the publication year by keyword |
| `thematic_map_clusters.csv`, `thematic_map_words.csv` | `thematicMap()` | centrality and density of the themes; theme of every keyword |
| `thematic_evolution_themes.csv`, `thematic_evolution_links.csv` | `thematicEvolution()` | themes of the three periods; links between them |
| `factorial_map_terms.csv` | `conceptualStructure()` | coordinates and cluster of every tag |
| `historiograph_documents.csv` | `histPlot()` | papers of the historiograph |
| `coupling_map_clusters.csv`, `coupling_map_documents.csv` | `couplingMap()` | clusters; cluster of every paper |
| `cooccurrence_network_clusters.csv`, `cocitation_network_clusters.csv`, `country_collaboration_clusters.csv`, `author_collaboration_clusters.csv` | `networkPlot()$cluster_res` | cluster and centrality of every node |
| `versions.txt` | | versions of R and of the packages |

## Data preparation in the script

- **Corpus.** Only the 1,107 papers in `data/processed/corpus_ids.csv` are used, with the citation counts stored there. A
  later download can contain more papers or other counts.
- **Database.** `DB` is set to `SCOPUS`. The `Source` column of the export would otherwise switch off the Scopus rules.
- **Labels.** The export has no abbreviated source titles, so the full title is used.
- **References.** Only the year stays in parentheses, because bibliometrix cuts a reference at the first `)`.
- **Countries.** The export has no correspondence address, so the first affiliation is used instead. Taiwan, which
  bibliometrix recodes as China, is counted separately.
- **Authors.** Different people with the same short name are separated by OpenAlex identifier; the second one gets a number.
- **Keywords.** Synonyms and removed terms come from `config/keyword_cleaning.yaml`.

## Changes to the look of the figures

The data drawn are those returned by bibliometrix. These things were changed so that the figures fit the columns:

- titles, captions and logos removed; text, marker and legend sizes, margins and label boxes adapted;
- `annual_production`: the curve of `lifeCycle()` is drawn over the annual production graph;
- `bradford`: the names of the zones are moved off the curve;
- `three_field`, `thematic_evolution`: spacing, font size and ribbon opacity;
- `historiograph`: each name is drawn once, in dark grey, and overlapping names are moved apart.
