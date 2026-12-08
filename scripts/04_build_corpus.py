"""Step 4 - Build the analysis corpus and the exports.

Joins the screened Semantic Scholar records with their OpenAlex enrichment,
tags titles and abstracts with the 71-term controlled dictionary, and writes:

  data/processed/corpus_enriched.jsonl        analysis corpus (one paper per line)
  data/processed/corpus_bibliometrix_scopus.csv   Scopus layout, for biblioshiny / VOSviewer
  data/processed/corpus.bib                   BibTeX of the included papers
  data/processed/corpus_ids.csv               identifiers of the included papers (committed)
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from edgebib import DATA  # noqa: E402
from edgebib.corpus import build, scopus_csv  # noqa: E402


def bibtex(df) -> str:
    out, seen = [], set()
    for _, r in df.sort_values(["PY", "TI"]).iterrows():
        last = re.sub(r"[^A-Za-z]", "", r.AU[0].split()[0]) if r.AU else "Anon"
        key = f"{last}{r.PY}"
        k, n = key, 0
        while k in seen:
            n += 1
            k = key + "abcdefghijklmnopqrstuvwxyz"[n - 1]
        seen.add(k)
        kind = "inproceedings" if r.DT == "Conference Paper" else "article"
        venue = "booktitle" if kind == "inproceedings" else "journal"
        esc = lambda s: str(s).replace("{", "").replace("}", "").replace("&", r"\&")  # noqa: E731
        fields = [f"  title = {{{{{esc(r.TI)}}}}}", f"  author = {{{' and '.join(esc(a) for a in r.AF)}}}",
                  f"  {venue} = {{{esc(r.SO)}}}", f"  year = {{{r.PY}}}"]
        if r.DI:
            fields.append(f"  doi = {{{r.DI}}}")
        fields.append(f"  note = {{Semantic Scholar citations: {r.TC}}}")
        out.append(f"@{kind}{{{k},\n" + ",\n".join(fields) + "\n}")
    return "\n\n".join(out) + "\n"


def main() -> None:
    df = build()
    out = DATA / "processed"
    df.to_json(out / "corpus_enriched.jsonl", orient="records", lines=True, force_ascii=False)
    scopus_csv(df).to_csv(out / "corpus_bibliometrix_scopus.csv", index=False)
    (out / "corpus.bib").write_text(bibtex(df), encoding="utf-8")
    df[["paperId", "openalex_id", "DI", "PY", "SO", "DT", "TC", "TI"]].rename(
        columns={"DI": "doi", "PY": "year", "SO": "source", "DT": "type", "TC": "citations_s2", "TI": "title"}
    ).to_csv(out / "corpus_ids.csv", index=False)
    print(f"papers: {len(df):,}; matched in OpenAlex: {int(df.matched_openalex.sum()):,}; "
          f"with affiliation: {int((df.C1.map(len) > 0).sum()):,}; with country: "
          f"{int(df.AU1_CO.notna().sum()):,}; with resolved references: {int((df.CR.map(len) > 0).sum()):,}")


if __name__ == "__main__":
    main()
