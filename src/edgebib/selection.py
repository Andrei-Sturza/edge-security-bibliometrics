"""Selection of the most relevant sources for the next step (full-text reading).

Each rule takes its candidates from one science-mapping result, so the reading
list is traceable to a figure of the study:

  S1 knowledge base   the most co-cited works of each co-citation cluster
  S2 local backbone   the most locally cited corpus papers (historiograph)
  S3 research fronts  the most impactful documents of each coupling cluster
  S4 project niche    corpus papers combining at least two of: containers /
                      orchestration, a physical test bed, a response mechanism
                      (Assignment 3, RO5); most facets first, then container
                      work, then citations; conceptual papers are skipped
"""

from __future__ import annotations

import pandas as pd

from .dictionary import tag  # noqa: F401  (kept for users extending the rules)


def reading_list(df, cc_nodes, lcs, cpl_docs, per_cluster=3, backbone=8, fronts=2, niche=8) -> pd.DataFrame:
    rows = []
    for k, g in cc_nodes.groupby("cluster"):
        for _, r in g.sort_values("freq", ascending=False).head(per_cluster).iterrows():
            rows.append({"rule": "S1 knowledge base", "group": f"co-citation cluster {k + 1}",
                         "ref": r.label, "title": r.title, "year": r.year, "venue": r.source,
                         "evidence": f"co-cited by {int(r.freq)} corpus papers", "in_corpus": False})
    for _, r in lcs.head(backbone).iterrows():
        rows.append({"rule": "S2 local backbone", "group": "historiograph", "ref": r.SR, "title": r.TI,
                     "year": r.PY, "venue": r.SO, "evidence": f"LCS {r.LCS}, TC {r.TC}", "in_corpus": True})
    for k, g in cpl_docs.groupby("cluster"):
        if len(g) < 5:
            continue
        for _, r in g.sort_values("NGCS", ascending=False).head(fronts).iterrows():
            rows.append({"rule": "S3 research front", "group": f"coupling cluster {k + 1}", "ref": r.SR,
                         "title": r.TI, "year": r.PY, "venue": "", "evidence": f"NGCS {r.NGCS:.1f}, TC {r.TC}",
                         "in_corpus": True})
    cont = df.ID.map(lambda t: "containers/kubernetes" in t)
    bed = df.ID.map(lambda t: "testbed/prototype" in t or "raspberry pi/jetson" in t)
    resp = df.ID.map(lambda t: "mitigation/response" in t)
    # empirical work only: conceptual / position papers are not candidates for replication
    empirical = ~(df.TI + " " + df.AB).str.contains(r"\bconceptual", case=False, regex=True)
    mask = ((cont & (resp | bed)) | (bed & resp)) & empirical
    cand = df[mask].copy()
    cand["facets"] = cont[mask].astype(int) + bed[mask].astype(int) + resp[mask].astype(int)
    cand["has_containers"] = cont[mask].astype(int)
    # most facets first, then container-level work (the project's orchestration layer), then citations
    cand = cand.sort_values(["facets", "has_containers", "TC"], ascending=False)
    for _, r in cand.head(niche).iterrows():
        what = " + ".join(x for x, m in [("containers", "containers/kubernetes" in r.ID),
                                         ("test bed", "testbed/prototype" in r.ID or "raspberry pi/jetson" in r.ID),
                                         ("response", "mitigation/response" in r.ID)] if m)
        rows.append({"rule": "S4 project niche", "group": what, "ref": r.SR, "title": r.TI, "year": r.PY,
                     "venue": r.SO, "evidence": f"TC {r.TC}", "in_corpus": True})
    out = pd.DataFrame(rows)
    out["key"] = out.title.str.lower().str.replace(r"[^a-z0-9]", "", regex=True)
    out = out.drop_duplicates("key").drop(columns="key").reset_index(drop=True)
    out.insert(0, "n", range(1, len(out) + 1))
    return out


def sources_to_watch(sources: pd.DataFrame, bradford: pd.DataFrame, top: int = 10) -> pd.DataFrame:
    core = set(bradford[bradford.Zone == "Zone 1"].SO)
    s = sources[sources.SO.isin(core)].copy()
    s["TC_per_article"] = s.TC / s.Articles
    return s.sort_values(["h_index", "Articles"], ascending=False).head(top)
