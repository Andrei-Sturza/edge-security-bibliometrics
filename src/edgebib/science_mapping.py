"""Science mapping: the SYNTHESIS menu of biblioshiny (conceptual, intellectual
and social structure) plus coupling and the three-field plot.

Normalisation, clustering and theme measures follow bibliometrix
(normalizeSimilarity 'association', Louvain clustering, thematicMap,
thematicEvolution, conceptualStructure, couplingMap, histNetwork).
"""

from __future__ import annotations

import collections
import itertools
import math
import re

import networkx as nx
import numpy as np
import pandas as pd
import yaml

from . import CONFIG

SEED = 1234


# --- keyword cleaning (biblioshiny: synonyms + terms to remove) -------------------

def load_cleaning(path=None) -> tuple[set[str], dict[str, str]]:
    with open(path or CONFIG / "keyword_cleaning.yaml", encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    remove = {t.lower() for t in cfg.get("remove", [])}
    syn = {}
    for canon, variants in (cfg.get("synonyms") or {}).items():
        for v in variants:
            syn[v.lower()] = canon
    return remove, syn


def clean_terms(terms: list[str], remove: set[str], syn: dict[str, str]) -> list[str]:
    out = []
    for t in terms:
        t = syn.get(t.lower(), t.lower())
        if t not in remove and t not in out:
            out.append(t)
    return out


# --- co-occurrence ----------------------------------------------------------------

def cooccurrence(docs: list[list[str]], n: int | None = None, min_freq: int = 1):
    """Return (terms, freq vector, co-occurrence matrix) for the n most frequent terms."""
    freq = collections.Counter(t for d in docs for t in set(d))
    terms = [t for t, f in freq.most_common(n) if f >= min_freq]
    idx = {t: i for i, t in enumerate(terms)}
    C = np.zeros((len(terms), len(terms)))
    for d in docs:
        ii = sorted({idx[t] for t in d if t in idx})
        for a, b in itertools.combinations(ii, 2):
            C[a, b] += 1
            C[b, a] += 1
    f = np.array([freq[t] for t in terms], float)
    return terms, f, C


def association(C: np.ndarray, f: np.ndarray) -> np.ndarray:
    """Association strength s_ij = c_ij / (c_i c_j) (van Eck & Waltman, 2009)."""
    S = C / np.outer(f, f)
    np.fill_diagonal(S, 0)
    return S


def to_graph(terms, S, f=None) -> nx.Graph:
    G = nx.Graph()
    for i, t in enumerate(terms):
        G.add_node(t, freq=float(f[i]) if f is not None else 1.0)
    rows, cols = np.nonzero(np.triu(S, 1))
    for a, b in zip(rows, cols):
        G.add_edge(terms[a], terms[b], weight=float(S[a, b]))
    G.remove_nodes_from([v for v in list(G) if G.degree(v) == 0])
    return G


def louvain(G: nx.Graph, resolution: float = 1.0) -> dict[str, int]:
    comms = nx.community.louvain_communities(G, weight="weight", seed=SEED, resolution=resolution)
    comms = sorted(comms, key=lambda c: -sum(G.nodes[v].get("freq", 1) for v in c))
    return {v: k for k, c in enumerate(comms) for v in c}


def network(docs, n=50, min_freq=2, counts_for_layout=True, spread=1.6):
    """Co-occurrence network as in biblioshiny: n most frequent items, association
    strength, Louvain clusters, spring layout (seeded)."""
    terms, f, C = cooccurrence(docs, n=n, min_freq=min_freq)
    S = association(C, f)
    G = to_graph(terms, S, f)
    memb = louvain(G)
    nx.set_node_attributes(G, memb, "cluster")
    for u, v in G.edges:
        G[u][v]["count"] = C[terms.index(u), terms.index(v)]
    H = nx.Graph()
    H.add_nodes_from(G.nodes(data=True))
    H.add_weighted_edges_from((u, v, d["count"]) for u, v, d in G.edges(data=True))
    pos = nx.spring_layout(H if counts_for_layout else G, weight="weight", seed=SEED, k=spread / math.sqrt(len(G)),
                           iterations=200)
    btw = nx.betweenness_centrality(G, weight=None)
    pr = nx.pagerank(G, weight="weight")
    nodes = pd.DataFrame({"item": list(G), "freq": [G.nodes[v]["freq"] for v in G],
                          "cluster": [memb[v] for v in G], "betweenness": [btw[v] for v in G],
                          "pagerank": [pr[v] for v in G],
                          "x": [pos[v][0] for v in G], "y": [pos[v][1] for v in G]})
    edges = pd.DataFrame([(u, v, d["weight"], d["count"]) for u, v, d in G.edges(data=True)],
                         columns=["from", "to", "assoc", "count"])
    return nodes.sort_values(["cluster", "freq"], ascending=[True, False]), edges


# --- thematic map (Cobo et al., 2011; bibliometrix::thematicMap) -------------------

def thematic_map(docs, n=250, minfreq=5, alpha=0.5) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (themes, words). minfreq is per 1,000 documents, as in bibliometrix."""
    mf = max(2, math.floor(minfreq * len(docs) / 1000))
    terms, f, C = cooccurrence(docs, n=n)
    keep = f >= mf
    terms = [t for t, k in zip(terms, keep) if k]
    f, C = f[keep], C[np.ix_(keep, keep)]
    S = association(C, f)
    G = to_graph(terms, S, f)
    memb = louvain(G)
    pr = nx.pagerank(G, weight="weight")
    words = pd.DataFrame({"word": list(G), "freq": [G.nodes[v]["freq"] for v in G],
                          "cluster": [memb[v] for v in G], "pagerank": [pr[v] for v in G]})
    words["rel_freq"] = words.freq / words.groupby("cluster").freq.transform("sum")
    words["score"] = (alpha * words.rel_freq + (1 - alpha) * words.pagerank) * 100
    idx = {t: i for i, t in enumerate(terms)}
    rows = []
    for k, g in words.groupby("cluster"):
        inside = [idx[w] for w in g.word]
        outside = [idx[w] for w in words.word if w not in set(g.word)]
        internal = S[np.ix_(inside, inside)].sum() / 2
        external = S[np.ix_(inside, outside)].sum()
        top = g.sort_values("score", ascending=False)
        rows.append({"cluster": k, "label": top.word.iloc[0], "n_words": len(g), "freq": int(g.freq.sum()),
                     "centrality": external, "density": internal / len(g) * 100,
                     "words": "; ".join(top.word.head(10))})
    themes = pd.DataFrame(rows)
    themes["rcentrality"] = themes.centrality.rank()
    themes["rdensity"] = themes.density.rank()
    mc, md = themes.rcentrality.mean(), themes.rdensity.mean()
    themes["quadrant"] = np.select(
        [(themes.rcentrality >= mc) & (themes.rdensity >= md), (themes.rcentrality < mc) & (themes.rdensity >= md),
         (themes.rcentrality < mc) & (themes.rdensity < md)],
        ["Motor", "Niche", "Emerging or declining"], "Basic")
    themes.attrs["minfreq_used"] = mf
    return themes.sort_values("freq", ascending=False).reset_index(drop=True), words


def thematic_evolution(df: pd.DataFrame, col: str, cuts: list[int], n=250, minfreq=2,
                       min_inclusion=0.1, top_k=2):
    """Thematic map per period and links between themes of consecutive periods.
    Weighted inclusion (Cobo et al., 2011): sum over shared words of the smaller
    occurrence, divided by the smaller of the two theme totals."""
    bounds = [df.PY.min()] + [c + 1 for c in cuts] + [df.PY.max() + 1]
    periods, maps = [], []
    for a, b in zip(bounds[:-1], bounds[1:]):
        sub = df[(df.PY >= a) & (df.PY < b)]
        label = f"{sub.PY.min()}-{sub.PY.max()}"  # observed years, as bibliometrix::thematicEvolution
        th, wd = thematic_map(list(sub[col]), n=n, minfreq=minfreq)
        th["period"], wd["period"] = label, label
        periods.append(label)
        maps.append((th, wd))
    links = []
    for k in range(len(maps) - 1):
        (t1, w1), (t2, w2) = maps[k], maps[k + 1]
        for c1, g1 in w1.groupby("cluster"):
            for c2, g2 in w2.groupby("cluster"):
                shared = set(g1.word) & set(g2.word)
                if not shared:
                    continue
                o1 = g1.set_index("word").freq
                o2 = g2.set_index("word").freq
                inc = len(shared) / min(len(g1), len(g2))
                wi = sum(min(o1[w], o2[w]) for w in shared) / min(o1.sum(), o2.sum())
                stab = len(shared) / (len(g1) + len(g2) - len(shared))
                links.append({"from_period": periods[k], "to_period": periods[k + 1],
                              "from": t1.set_index("cluster").label[c1], "to": t2.set_index("cluster").label[c2],
                              "inclusion": inc, "weighted_inclusion": wi, "stability": stab,
                              "shared_words": "; ".join(sorted(shared, key=lambda w: -o1[w])[:8])})
    L = pd.DataFrame(links)
    if len(L):
        L["rank"] = L.groupby(["from_period", "from"]).weighted_inclusion.rank(ascending=False, method="first")
        L["retained"] = (L.weighted_inclusion >= min_inclusion) | (L["rank"] <= top_k)
    themes = pd.concat([m[0] for m in maps], ignore_index=True)
    return periods, themes, L


# --- factorial analysis (bibliometrix::conceptualStructure, method = "MCA") --------

def factorial(docs: list[list[str]], min_degree: int = 20, k_max: int = 6):
    import prince
    from sklearn.cluster import AgglomerativeClustering
    from sklearn.metrics import silhouette_score

    freq = collections.Counter(t for d in docs for t in set(d))
    terms = sorted(t for t, f in freq.items() if f >= min_degree)
    X = pd.DataFrame([[("yes" if t in set(d) else "no") for t in terms] for d in docs], columns=terms)
    X = X[[t for t in terms if X[t].nunique() == 2]]
    mca = prince.MCA(n_components=2, random_state=SEED).fit(X)
    cc = mca.column_coordinates(X)
    yes = cc[[i.endswith("yes") for i in cc.index]].copy()
    yes.index = [re.sub(r"_+yes$", "", i) for i in yes.index]
    yes.columns = ["Dim1", "Dim2"]
    coords = yes[["Dim1", "Dim2"]].to_numpy()
    best, best_s = 2, -1
    for k in range(2, k_max + 1):
        lab = AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(coords)
        s = silhouette_score(coords, lab)
        if s > best_s:
            best, best_s = k, s
    yes["cluster"] = AgglomerativeClustering(n_clusters=best, linkage="ward").fit_predict(coords)
    yes["freq"] = [freq[t] for t in yes.index]
    inertia = list(np.round(np.asarray(mca.percentage_of_variance_)[:2], 2))
    return yes.reset_index(names="term"), {"k": best, "silhouette": round(best_s, 3),
                                             "explained_%": inertia, "terms": len(yes)}


# --- intellectual structure ----------------------------------------------------------

def cocitation(df: pd.DataFrame, refs: pd.DataFrame, n: int = 50):
    docs = [[r for r in rs] for rs in df.CR_IDS]
    nodes, edges = network(docs, n=n, min_freq=2)
    info = refs.set_index("id")
    nodes["label"] = nodes["item"].map(lambda i: info.label.get(i, i))
    nodes["title"] = nodes["item"].map(lambda i: info.title.get(i, ""))
    nodes["year"] = nodes["item"].map(lambda i: info.year.get(i, np.nan))
    nodes["source"] = nodes["item"].map(lambda i: info.source.get(i, ""))
    return nodes, edges


def historiograph(df: pd.DataFrame, lcs: pd.DataFrame, edges, n: int = 30):
    top = lcs.head(n)
    keep = set(top.paperId)
    E = [(a, b) for a, b in edges if a in keep and b in keep]
    return top, pd.DataFrame(E, columns=["citing", "cited"]).drop_duplicates()


def coupling_map(df: pd.DataFrame, n: int = 300, min_shared: int = 2, label_col: str = "DEc"):
    """Bibliographic coupling of the n most cited documents (bibliometrix::couplingMap,
    impact.measure = 'global'): clusters placed by centrality (mean PageRank x 100)
    and impact (mean normalised global citation score of docs with NCS >= 1)."""
    d = df.sort_values("TC", ascending=False).head(n).reset_index(drop=True)
    year_mean = df.groupby("PY").TC.mean()
    d["NGCS"] = d.TC / d.PY.map(year_mean)
    refs = [set(x) for x in d.CR_IDS]
    G = nx.Graph()
    G.add_nodes_from(d.paperId)
    for i, j in itertools.combinations(range(len(d)), 2):
        s = len(refs[i] & refs[j])
        if s >= min_shared:
            G.add_edge(d.paperId[i], d.paperId[j], weight=s / math.sqrt(len(refs[i]) * len(refs[j])))
    G.remove_nodes_from([v for v in list(G) if G.degree(v) == 0])
    memb = louvain(G)
    pr = nx.pagerank(G, weight="weight")
    d = d[d.paperId.isin(memb)].copy()
    d["cluster"] = d.paperId.map(memb)
    d["pagerank"] = d.paperId.map(pr)
    corpus_terms = collections.Counter(t for ts in df[label_col] for t in set(ts))
    n_all = len(df)
    rows = []
    for k, g in d.groupby("cluster"):
        if len(g) < 5:
            continue
        terms = collections.Counter(t for ts in g[label_col] for t in set(ts))
        # distinctive terms: frequent in the cluster and over-represented against the corpus
        lift = {t: c * math.log((c / len(g)) / (corpus_terms[t] / n_all)) for t, c in terms.items() if c >= 3}
        label = "; ".join(t for t, v in sorted(lift.items(), key=lambda x: -x[1])[:3] if v > 0)
        best = g.sort_values("NGCS", ascending=False)
        ncs = g.NGCS[g.NGCS >= 1]
        rows.append({"cluster": k, "docs": len(g), "label": label,
                     "centrality": g.pagerank.mean() * 100, "impact": ncs.mean() if len(ncs) else 0,
                     "top_docs": " | ".join(best.SR.head(3)), "TC": int(g.TC.sum())})
    cl = pd.DataFrame(rows).sort_values("docs", ascending=False).reset_index(drop=True)
    return cl, d


# --- social structure ---------------------------------------------------------------

def collaboration(df: pd.DataFrame, col: str, n: int = 50, min_freq: int = 2, labels: dict | None = None,
                  spread: float = 1.6):
    """Co-authorship network. For authors pass col='AU_ID' and a labels dict, so that
    different people sharing a short name (e.g. 'Wang Y.') are not merged."""
    docs = [[x for x in dict.fromkeys(xs) if x] for xs in df[col]]
    nodes, edges = network(docs, n=n, min_freq=min_freq, spread=spread)
    if labels:
        nodes["id"] = nodes["item"]
        nodes["item"] = nodes["id"].map(lambda i: labels.get(i, i))
        edges["from"] = edges["from"].map(lambda i: labels.get(i, i))
        edges["to"] = edges["to"].map(lambda i: labels.get(i, i))
    return nodes, edges


def country_pairs(df: pd.DataFrame, top: int = 15) -> pd.DataFrame:
    c = collections.Counter()
    for cs in df.AU_CO:
        for a, b in itertools.combinations(sorted(set(cs)), 2):
            c[(a, b)] += 1
    return pd.DataFrame([(a, b, n) for (a, b), n in c.most_common(top)], columns=["From", "To", "Papers"])


def three_fields(df: pd.DataFrame, left: str, mid: str, right: str, n=(10, 12, 10)) -> pd.DataFrame:
    def items(x):
        return x if isinstance(x, list) else [x]
    L = collections.Counter(t for v in df[left] for t in set(items(v)) if t)
    M = collections.Counter(t for v in df[mid] for t in set(items(v)) if t)
    R = collections.Counter(t for v in df[right] for t in set(items(v)) if t)
    Ls, Ms, Rs = (set(x for x, _ in c.most_common(k)) for c, k in ((L, n[0]), (M, n[1]), (R, n[2])))
    flows = collections.Counter()
    for _, r in df.iterrows():
        l = [t for t in set(items(r[left])) if t in Ls]
        m = [t for t in set(items(r[mid])) if t in Ms]
        rr = [t for t in set(items(r[right])) if t in Rs]
        for a in l:
            for b in m:
                flows[("L", a, b)] += 1
        for b in m:
            for c in rr:
                flows[("R", b, c)] += 1
    return pd.DataFrame([(s, a, b, w) for (s, a, b), w in flows.items()], columns=["side", "a", "b", "w"])
