# Reproduce the whole investigation:  make all
# Individual steps can be run on their own (they read the previous step's output).
PY ?= python
LATEXMK ?= latexmk -pdf -interaction=nonstopmode -halt-on-error

.PHONY: all data search screen enrich corpus analysis figures tables paper site test clean

all: data analysis tables figures paper

data: search screen enrich corpus

search:            ## 1  query Semantic Scholar (needs internet; S2_API_KEY optional)
	$(PY) scripts/01_search.py
screen:            ## 2  rules R1-R3 + manual decisions (data/screening/screening_decisions.csv)
	$(PY) scripts/02_screen.py
enrich:            ## 3  OpenAlex affiliations, countries, references, keywords
	$(PY) scripts/03_enrich_openalex.py
corpus:            ## 4  analysis corpus + Scopus-layout CSV for biblioshiny / VOSviewer
	$(PY) scripts/04_build_corpus.py
analysis:          ## 5  performance analysis + science mapping -> outputs/tables
	$(PY) scripts/05_analyse.py
figures: tables     ## 6  networks / flows (matplotlib) + pgfplots figures (LaTeX)
	$(PY) scripts/06_figures.py
	cd paper/figures && for f in annual mean_tc bradford lotka countries rpys trend_topics thematic_map authors_time prisma; do \
	  pdflatex -interaction=nonstopmode -halt-on-error $$f.tex > /dev/null || exit 1; done; rm -f *.aux *.log
tables:            ## 7  LaTeX tables for the paper
	$(PY) scripts/07_paper_tables.py
paper:             ## Assignment 4 paper (IEEEtran)
	cd paper && $(LATEXMK) main.tex
site:              ## Assignment 5 website (Quarto)
	$(PY) scripts/08_site_assets.py
	cd site && quarto render
test:
	$(PY) -m pytest -q
clean:
	cd paper && latexmk -C main.tex; rm -rf site/_site site/.quarto
