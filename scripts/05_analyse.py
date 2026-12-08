"""Step 5 - Bibliometric analysis (performance analysis + science mapping).

Reads data/processed/corpus_enriched.jsonl and writes every table behind the
figures to outputs/tables/ (CSV) plus a summary in outputs/tables/summary.json.

Parameters mirror the biblioshiny settings reported in docs/05_analysis.md.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from edgebib import OUTPUTS  # noqa: E402
from edgebib import descriptive as ds  # noqa: E402
from edgebib import science_mapping as sm  # noqa: E402
from edgebib.corpus import load, load_refs  # noqa: E402
from edgebib.selection import reading_list, sources_to_watch  # noqa: E402

T = OUTPUTS / "tables"
PERIOD_CUTS = [2019, 2022]          # 2015-2019 | 2020-2022 | 2023-2024, as in Assignment 3


def save(df: pd.DataFrame, name: str) -> None:
    df.to_csv(T / f"{name}.csv", index=False)


def main() -> None:
    T.mkdir(parents=True, exist_ok=True)
    df = load()
    refs = load_refs()
    remove, syn = sm.load_cleaning()
    df["DEc"] = df.DE.map(lambda ks: sm.clean_terms(ks, remove, syn))
    summary = {}

    # Overview
    info = ds.main_information(df)
    summary["main_information"] = info
    an = ds.annual(df)
    save(an, "annual_production")
    lc_params, lc = ds.life_cycle(an)
    summary["life_cycle"] = lc_params
    save(lc, "life_cycle")
    tf = sm.three_fields(df, "SO", "DEc", "AU_CO")
    save(tf, "three_field_flows")

    # Sources
    so = ds.sources(df)
    save(so, "sources")
    br = ds.bradford(df)
    save(br, "bradford")
    summary["bradford"] = {z: int((br.Zone == z).sum()) for z in ["Zone 1", "Zone 2", "Zone 3"]}
    summary["bradford_core"] = br[br.Zone == "Zone 1"].SO.tolist()
    save(ds.production_over_time(df, "SO", top=5).reset_index(), "sources_over_time")

    # Authors, affiliations, countries
    au, events = ds.authors(df)
    save(au, "authors")
    lot, lot_par = ds.lotka(au)
    save(lot, "lotka")
    summary["lotka"] = lot_par
    tl = ds.author_timeline(events, au.AU_ID.head(10).tolist())
    tl["AU"] = tl.AU_ID.map(dict(zip(au.AU_ID, au.AU)))
    save(tl, "authors_over_time")
    save(ds.affiliations(df), "affiliations")
    save(ds.production_over_time(df, "AU_UN", top=5).reset_index(), "affiliations_over_time")
    co = ds.countries(df)
    save(co, "countries")

    # Documents and words
    lcs, cit_edges = ds.local_citations(df)
    save(lcs, "local_cited_documents")
    summary["local_citation_links"] = len(cit_edges)
    save(df.sort_values("TC", ascending=False)[["SR", "TI", "PY", "SO", "TC", "DI"]].head(20), "global_cited_documents")
    save(ds.cited_references(refs, 25), "local_cited_references")
    save(ds.rpys(refs), "rpys")
    kw = pd.Series([k for ks in df.DEc for k in ks]).value_counts().rename_axis("term").reset_index(name="freq")
    save(kw, "keywords_cleaned")
    save(pd.Series([k for ks in df.ID for k in ks]).value_counts().rename_axis("term").reset_index(name="freq"),
         "controlled_tags")
    save(ds.trend_topics(df, "DEc", min_freq=5, per_year=3), "trend_topics")
    save(ds.production_over_time(df, "DEc", top=8).reset_index(), "words_over_time")

    # SYNTHESIS - conceptual structure
    nodes, edges = sm.network(list(df.DEc), n=50, min_freq=2)
    save(nodes, "cooccurrence_nodes")
    save(edges, "cooccurrence_edges")
    themes, words = sm.thematic_map(list(df.DEc), n=250, minfreq=5)
    summary["thematic_map"] = {"minfreq_used": themes.attrs["minfreq_used"], "themes": len(themes),
                               "words": len(words)}
    save(themes, "thematic_map_themes")
    save(words, "thematic_map_words")
    periods, ev_themes, ev_links = sm.thematic_evolution(df, "DEc", PERIOD_CUTS, n=250, minfreq=2)
    summary["thematic_evolution"] = {"periods": periods,
                                     "docs_per_period": [int(((df.PY >= int(p[:4])) & (df.PY <= int(p[-4:]))).sum())
                                                         for p in periods]}
    save(ev_themes, "thematic_evolution_themes")
    save(ev_links, "thematic_evolution_links")
    fa, fa_info = sm.factorial(list(df.ID), min_degree=20)
    summary["factorial"] = fa_info
    save(fa, "factorial_terms")

    # SYNTHESIS - intellectual structure
    cc_nodes, cc_edges = sm.cocitation(df, refs, n=50)
    save(cc_nodes, "cocitation_nodes")
    save(cc_edges, "cocitation_edges")
    hist_nodes, hist_edges = sm.historiograph(df, lcs, cit_edges, n=30)
    save(hist_nodes, "historiograph_nodes")
    save(hist_edges, "historiograph_edges")
    cpl, cpl_docs = sm.coupling_map(df, n=300, min_shared=2)
    save(cpl, "coupling_clusters")
    save(cpl_docs[["paperId", "SR", "TI", "PY", "TC", "NGCS", "cluster", "pagerank"]], "coupling_documents")

    # SYNTHESIS - social structure
    names = dict(zip(au.AU_ID, au.AU))
    a_nodes, a_edges = sm.collaboration(df, "AU_ID", n=50, min_freq=2, labels=names, spread=5.0)
    save(a_nodes, "collab_authors_nodes")
    save(a_edges, "collab_authors_edges")
    i_nodes, i_edges = sm.collaboration(df, "AU_UN", n=40, min_freq=3)
    save(i_nodes, "collab_institutions_nodes")
    save(i_edges, "collab_institutions_edges")
    c_nodes, c_edges = sm.collaboration(df, "AU_CO", n=30, min_freq=3)
    save(c_nodes, "collab_countries_nodes")
    save(c_edges, "collab_countries_edges")
    save(sm.country_pairs(df, 15), "country_pairs")

    # From the maps to the next step: what to read in full, and where to keep looking
    rl = reading_list(df, cc_nodes, lcs, cpl_docs, niche=7)
    save(rl, "reading_list")
    save(sources_to_watch(so, br), "sources_to_watch")
    summary["reading_list"] = rl.rule.value_counts().to_dict()

    (T / "summary.json").write_text(json.dumps(summary, indent=2, default=lambda o: o.item()
                                               if isinstance(o, np.generic) else str(o)))
    print(json.dumps(summary, indent=1, default=str)[:3000])


if __name__ == "__main__":
    main()
