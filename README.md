# Edge Security Bibliometrics

Reproducible bibliometric investigation of **attack detection in edge and fog computing (2015–2024)**, the
literature study behind my Raspberry Pi / Kubernetes edge-security test bed.

*Andrei Sturza — Methodology of Research, AIDC, West University of Timișoara, 2026*

| | |
|---|---|
| Website (Quarto) | `https://Andrei-Sturza.github.io/edge-security-bibliometrics/` (after the first publication, see below) |
| Assignment 3 | search methodology and quantitative findings (31 Oct 2026) |
| Assignment 4 | science-mapping study: `paper/main.pdf` |
| Assignment 5 | this repository + the website |

## What is in here

```text
config/            search.yaml            protocol: keyword matrix (ACM CCS + IEEE Thesaurus), boundaries, reference values
                   keyword_cleaning.yaml  keyword synonyms and terms to remove (as in biblioshiny)
src/edgebib/       queries · s2 (Semantic Scholar client) · openalex · screening · dictionary (71 tags)
                   corpus · descriptive (performance analysis) · science_mapping · selection
scripts/           01_search → 02_screen → 03_enrich_openalex → 04_build_corpus → 05_analyse
                   → 06_figures → 07_paper_tables → 08_site_assets
data/screening/    screening_decisions.csv   manual title/abstract decisions (EC1–EC3)
data/raw/          search_log.json, enrich_log.json   (full records are re-downloaded, not committed)
data/processed/    corpus_ids.csv, screening_all.csv   (+ biblioshiny/VOSviewer export after `make data`)
outputs/tables/    every table behind every figure (CSV), summary.json, prisma_counts.json
outputs/figures/   networks, flows, coupling and factorial maps (PDF + PNG)
paper/             Assignment 4 paper (IEEEtran) with pgfplots/TikZ figures and generated tables
r/                 bibliometrix_analysis.R — the same analyses in bibliometrix, for cross-checking
site/              Quarto website (methodology, PRISMA, findings, reading list, reproducibility)
docs/              one Markdown file per step (01_search.md … 08_site.md)
tests/             pytest suite (16 tests)
```

## Quick start

```bash
python3.12 -m venv .venv && source .venv/bin/activate      # tested with Python 3.12 and 3.13
pip install -r requirements.txt                             # or: conda env create -f environment.yml
python -m pytest -q                                         # 16 passed

make data        # 1–4: search Semantic Scholar, screen, enrich with OpenAlex, build corpus (needs internet)
make analysis    # 5:   performance analysis + science mapping  -> outputs/tables
make tables      # 7:   LaTeX tables for the paper
make figures     # 6:   figures (matplotlib + pgfplots; needs pdflatex)
make paper       #      paper/main.pdf
make site        # 8:   website (pip install -r requirements-site.txt first)
```

`make all` runs everything except the website. Optional environment variables: `S2_API_KEY` (Semantic Scholar),
`OPENALEX_MAILTO` / `OPENALEX_API_KEY` (OpenAlex).

The steps are documented one by one in [`docs/`](docs/):
[search](docs/01_search.md) · [screening](docs/02_screening.md) · [enrichment](docs/03_enrichment.md) ·
[corpus](docs/04_corpus.md) · [analysis](docs/05_analysis.md) · [figures](docs/06_figures.md) ·
[paper](docs/07_paper.md) · [website](docs/08_site.md).

## The query

Semantic Scholar bulk search, title + abstract, 2015–2024, run on **8 December 2026, 11:03–11:06 UTC**:

```text
("edge computing" | "fog computing" | "multi-access edge computing" | "mobile edge computing" | "edge-of-things"
 | "edge intelligence" | "edge device" | "edge node" | "edge server" | "edge network" | "edge cluster"
 | "edge environment" | "edge layer" | "fog node" | cloudlet)
+ ("intrusion detection" | "attack detection" | "malware detection" | "threat detection" | "intrusion prevention"
   | "security monitoring" | "DDoS detection" | "botnet detection"
   | ("anomaly detection" + (security | attack | intrusion | malicious | cyberattack | cybersecurity | threat
                             | malware | DDoS)))
```

The Scopus (`TITLE-ABS-KEY`) and Web of Science (`TS=`) mappings are in [`docs/01_search.md`](docs/01_search.md).

## Reference values

The databases change over time, so a later run will not give exactly these numbers. Compare with them:

| Value | 31 Oct 2026 (A3) | 11 Nov 2026 (rebuild) | 8 Dec 2026 (this version) |
|---|---:|---:|---:|
| Records identified (core query) | 1,322 | 1,324 | 1,338 |
| Excluded R1 / R2 / R3 | 40 / 24 / 6 | – | 40 / 25 / 2 |
| Excluded EC1 / EC2 / EC3 | 167 / 20 / 3 | – | 144 / 17 / 3 |
| **Papers included** | 1,062 | 1,107 | **1,107** |
| Matched in OpenAlex | – | – | 1,096 (99.0%) |
| Total citations (Semantic Scholar) | 30,060 | 30,646 | 31,724 |
| h-index / g-index | 86 / 136 | – | 88 / 140 |
| Annual growth 2017–2024 | 59.5% | – | 60.8% |

On the same downloaded data, steps 2–8 are deterministic (fixed seed 1234). Fresh environments on Python 3.12
and 3.13 produce byte-identical tables.

## Data availability

Semantic Scholar and OpenAlex records contain abstracts whose copyright belongs to the publishers, so full
records are **not** committed. The repository contains the query, the screening decisions, the identifiers of the
included papers (`data/processed/corpus_ids.csv`) and every aggregate result. `make data` downloads the records
again.

## Publishing the website

```bash
pip install -r requirements-site.txt
make site                          # renders site/ to site/_site and stores cell results in site/_freeze
cd site && quarto publish gh-pages # first publication (creates the gh-pages branch)
```

After that, every push to `main` republishes the site through `.github/workflows/publish.yml`.
Replace `USERNAME` in `site/_quarto.yml` and in this README with your GitHub user name.

## Tools and references

bibliometrix / biblioshiny (Aria & Cuccurullo, 2017; Aria et al., 2026), VOSviewer (van Eck & Waltman, 2010),
Semantic Scholar API (Kinney et al., 2023), OpenAlex (Priem et al., 2022), PRISMA 2020 (Page et al., 2021) and
PRISMA-S (Rethlefsen et al., 2021). Full references in [`paper/references.bib`](paper/references.bib).

License: MIT (code). Data notice in [`LICENSE`](LICENSE).
