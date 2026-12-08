# Step 7 – Paper tables and build (`scripts/07_paper_tables.py`, `paper/`)

`07_paper_tables.py` writes the bodies of the paper's tables and the PRISMA numbers as LaTeX to `paper/generated/`,
so that no number in a table is typed by hand. Then:

```bash
make figures tables paper      # → paper/main.pdf (IEEEtran, conference)
```

On Overleaf: upload the `paper/` folder together with `outputs/figures/` (keep the relative path `../outputs/figures`)
or change `\fig` in `main.tex` to the new location.
