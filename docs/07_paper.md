# Step 7 – LaTeX tables and PRISMA numbers (`scripts/07_paper_tables.py`)

`07_paper_tables.py` writes the result tables and the PRISMA numbers as LaTeX to `paper/generated/`,
so that no number in a table is typed by hand. The PRISMA flow diagram (`paper/figures/prisma.tex`, step 6) reads its
numbers from there, so this step runs before the figures:

```bash
make tables      # → paper/generated/*.tex
```
