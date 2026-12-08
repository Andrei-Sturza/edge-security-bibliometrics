"""Step 7 - LaTeX tables for the paper, generated from outputs/tables.

Writes table bodies to paper/generated/*.tex so that no number in the paper's
tables is typed by hand.
"""

from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from edgebib import OUTPUTS, ROOT  # noqa: E402
from edgebib.corpus import load  # noqa: E402

T = OUTPUTS / "tables"
G = ROOT / "paper" / "generated"


def esc(s) -> str:
    s = str(s)
    for a, b in (("\\", ""), ("&", r"\&"), ("%", r"\%"), ("_", r"\_"), ("#", r"\#"), ("$", r"\$"), ("\u2010", "-"), ("\u2013", "--")):
        s = s.replace(a, b)
    return s


def fmt(n) -> str:
    return f"{int(n):,}"


def write(name: str, lines: list[str]) -> None:
    G.mkdir(parents=True, exist_ok=True)
    (G / f"{name}.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")


def title_case_sr(sr: str) -> str:
    au, yr = sr.split(",")[0].strip().title(), sr.split(",")[1].strip()
    return f"{au} ({yr})"


def main() -> None:
    s = json.loads((T / "summary.json").read_text())
    mi = s["main_information"]
    rows = [
        ("Timespan / documents", f"{mi['Timespan']} / {fmt(mi['Documents'])}"),
        ("Sources (journals, conferences)", fmt(mi["Sources"])),
        ("Articles / conference papers / reviews", f"{mi['Article']} / {mi['Conference Paper']} / {mi['Review']}"),
        ("Annual growth 2017--2024", f"{mi['Annual growth rate % 2017-2024']:.1f}\\%"),
        ("Average document age (years)", f"{mi['Document average age']:.2f}"),
        ("Citations: total / mean / median", f"{fmt(mi['Total citations'])} / {mi['Average citations per doc']:.1f} / {mi['Median citations per doc']:.0f}"),
        ("h-index / g-index / i10-index", f"{mi['h-index']} / {mi['g-index']} / {mi['i10-index']}"),
        ("Distinct cited works (references)", fmt(mi["References (distinct cited works)"])),
        ("Authors / single-authored papers", f"{fmt(mi['Authors'])} / {mi['Single-authored docs']}"),
        ("Co-authors per paper", f"{mi['Co-authors per doc']:.2f}"),
        ("International co-authorship", f"{mi['International co-authorships %']:.1f}\\%"),
        ("OpenAlex keywords (distinct) / dictionary tags", f"{fmt(mi['Keywords (OpenAlex, distinct)'])} / {mi['Controlled tags used']}"),
        ("Papers with affiliation data", f"{fmt(mi['With affiliation'])} ({mi['With affiliation'] / mi['Documents'] * 100:.1f}\\%)"),
    ]
    write("main_info", [f"{a} & {b} \\\\" for a, b in rows])

    so = pd.read_csv(T / "sources_to_watch.csv")
    write("sources", [f"{esc(r.SO)} & {r.Articles} & {fmt(r.TC)} & {r.h_index} & {r.TC_per_article:.1f} \\\\"
                      for r in so.itertuples()])

    # research groups from the author collaboration network
    df = load()
    au = pd.read_csv(T / "authors.csv")
    nodes = pd.read_csv(T / "collab_authors_nodes.csv")
    rows = []
    for c, g in nodes.groupby("cluster"):
        ids = set(g["id"])
        papers = df[df.AU_ID.map(lambda a: bool(ids & set(a)))]
        inst = collections.Counter(i for us in papers.AU_UN for i in us).most_common(1)
        cty = collections.Counter(c_ for cs in papers.AU_CO for c_ in set(cs)).most_common(2)
        lead = au[au.AU_ID.isin(ids)].sort_values("Articles", ascending=False)
        rows.append({"lead": ", ".join(f"{a} ({n})" for a, n in zip(lead.AU.head(3), lead.Articles.head(3))),
                     "members": len(ids), "papers": len(papers), "tc": int(papers.TC.sum()),
                     "years": f"{papers.PY.min()}--{papers.PY.max()}",
                     "inst": inst[0][0] if inst else "", "cty": ", ".join(k for k, _ in cty)})
    gr = pd.DataFrame(rows).sort_values("papers", ascending=False).head(8)
    write("groups", [f"{esc(r.lead)} & {esc(r.inst)} & {esc(r.cty)} & {r.papers} & {fmt(r.tc)} & {r.years} \\\\"
                     for r in gr.itertuples()])

    lcs = pd.read_csv(T / "local_cited_documents.csv").head(10)
    write("local_cited", [f"{title_case_sr(r.SR)} & {esc(r.TI[:62] + ('...' if len(r.TI) > 62 else ''))} & {r.LCS} & {r.TC} \\\\"
                          for r in lcs.itertuples()])

    cc = pd.read_csv(T / "cocitation_nodes.csv")
    rows = []
    for c, g in cc.groupby("cluster"):
        top = g.sort_values("freq", ascending=False)
        rows.append(f"C{c + 1} & {len(g)} & {esc(', '.join(top.label.head(4)))} & {int(top.year.median())} \\\\")
    write("cocitation", rows)

    cp = pd.read_csv(T / "coupling_clusters.csv")
    write("coupling", [f"C{r.cluster + 1} & {r.docs} & {esc(r.label)} & {r.centrality:.2f} & {r.impact:.2f} \\\\"
                       for r in cp.itertuples()])

    th = pd.read_csv(T / "thematic_map_themes.csv")
    write("themes", [f"{esc(r.label)} & {r.quadrant} & {r.n_words} & {r.freq} & {esc('; '.join(r.words.split('; ')[1:6]))} \\\\"
                     for r in th.itertuples()])

    rl = pd.read_csv(T / "reading_list.csv")
    out = []
    for rule, g in rl.groupby("rule", sort=False):
        out.append(f"\\multicolumn{{4}}{{l}}{{\\textit{{{esc(rule)}}}}} \\\\")
        for r in g.itertuples():
            ref = r.ref if not r.in_corpus else title_case_sr(r.ref)
            title = r.title if len(r.title) <= 70 else r.title[:67] + "..."
            out.append(f"{r.n} & {esc(ref)} & {esc(title)} & {esc(r.evidence)} \\\\")
    write("reading_list", out)

    pr = json.loads((T / "prisma_counts.json").read_text())
    (G / "prisma.tex").write_text("".join(f"\\newcommand{{\\prisma{k.replace('_', '').replace('0', 'zero').replace('1', 'one').replace('2', 'two').replace('3', 'three')}}}{{{fmt(v)}}}\n"
                                          for k, v in pr.items()))
    enrich = json.loads((ROOT / "data" / "raw" / "enrich_log.json").read_text())
    with open(G / "prisma.tex", "a") as fh:
        fh.write(f"\\newcommand{{\\oamatched}}{{{fmt(enrich['matched'])}}}\n")
        fh.write(f"\\newcommand{{\\oacited}}{{{fmt(enrich['distinct_cited_works'])}}}\n")
        fh.write(f"\\newcommand{{\\oaresolved}}{{{fmt(enrich['resolved_refs'])}}}\n")
    print("LaTeX tables written to", G)


if __name__ == "__main__":
    main()
