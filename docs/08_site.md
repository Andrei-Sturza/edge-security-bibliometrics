# Step 8 – Website (`site/`, Quarto)

```bash
pip install -r requirements-site.txt   # Jupyter kernel + quarto-cli (or install Quarto / use Positron)
python scripts/08_site_assets.py       # copies figures into site/figures (PNG)
cd site && quarto render               # → site/_site/
quarto publish gh-pages                # first publication to the gh-pages branch
```

The pages read the CSV tables in `outputs/tables/` at render time. `execute: freeze: auto` stores the results in
`site/_freeze/`, which is committed, so the GitHub Action (`.github/workflows/publish.yml`) only has to render the
pages and push them to `gh-pages`; it does not re-run the Python cells. After a new analysis run, render locally,
commit `_freeze/`, and push.
