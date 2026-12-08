# Step 6 – Figures (`scripts/06_figures.py`, `paper/figures/*.tex`)

* **Charts with axes** are drawn with **pgfplots** directly from tab-separated tables in `outputs/figdata/`
  (written by `06_figures.py`): annual production + life cycle, Bradford, Lotka, authors over time, countries
  (SCP/MCP), RPYS, trend topics, thematic map, and the PRISMA flow diagram (TikZ).
  `make figures` compiles each `paper/figures/*.tex` (standalone class) to PDF.
* **Networks and flows** need a layout engine and are drawn with matplotlib/networkx to `outputs/figures/`
  (PDF for the paper, PNG for the website): co-occurrence network, co-citation network, country collaboration,
  historiograph, thematic evolution (alluvial), three-field plot, coupling map, factorial map.

Colours follow one fixed categorical order (blue, orange, aqua, yellow, …), so a cluster keeps its colour within a
figure and labels are always printed next to the marks (identity is never colour alone).
