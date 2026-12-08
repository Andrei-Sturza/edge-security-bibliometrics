"""Step 6 - Figures that need a layout engine (networks, alluvial, three-field plot).

Charts with axes (annual production, Bradford, Lotka, countries, RPYS, trend
topics, thematic map, factorial map) are drawn with pgfplots directly from the
CSV tables (paper/figures/*.tex, compiled by `make figures`). This script draws
the rest with matplotlib and writes each figure as PDF (paper) and PNG (website)
to outputs/figures/.
"""

from __future__ import annotations


import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from matplotlib.patches import PathPatch  # noqa: E402
from matplotlib.path import Path as MPath  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from edgebib import OUTPUTS  # noqa: E402

T, F = OUTPUTS / "tables", OUTPUTS / "figures"
# Categorical palette, fixed order (validated light-mode palette of the dataviz method)
PAL = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
GREY = "#9a9a9a"
INK = "#191919"

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["STIXGeneral", "DejaVu Serif"],
    "mathtext.fontset": "stix", "font.size": 8, "axes.edgecolor": "#666666", "axes.linewidth": 0.6,
    "axes.labelcolor": INK, "xtick.color": "#444444", "ytick.color": "#444444",
    "pdf.fonttype": 42, "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
})


def save(fig, name: str) -> None:
    F.mkdir(parents=True, exist_ok=True)
    fig.savefig(F / f"{name}.pdf")
    fig.savefig(F / f"{name}.png", dpi=220)
    plt.close(fig)


def short(s: str, n: int = 28) -> str:
    return s if len(s) <= n else s[: n - 1] + "…"


def draw_network(nodes, edges, name, label_n=40, size=(3.4, 3.0), label_col="item", min_count=1,
                 legend_names=None, font=(5, 8.5)):
    from adjustText import adjust_text

    nodes = nodes.copy()
    pos = {r[label_col]: (r["x"], r["y"]) for r in nodes.to_dict("records")}
    if label_col != "item":
        edges = edges.copy()
    fig, ax = plt.subplots(figsize=size)
    e = edges[edges["count"] >= min_count]
    wmax = e["count"].max()
    for r in e.to_dict("records"):
        a, b = r["from"], r["to"]
        if a in pos and b in pos:
            ax.plot([pos[a][0], pos[b][0]], [pos[a][1], pos[b][1]], color=GREY,
                    lw=0.25 + 1.6 * r["count"] / wmax, alpha=0.18 + 0.4 * r["count"] / wmax, zorder=1)
    fmax = nodes.freq.max()
    cols = [PAL[c % len(PAL)] for c in nodes.cluster]
    ax.scatter(nodes.x, nodes.y, s=12 + 260 * (nodes.freq / fmax), c=cols, edgecolors="white",
               linewidths=0.6, zorder=2)
    texts = []
    for r in nodes.sort_values("freq", ascending=False).head(label_n).itertuples():
        fs = font[0] + (font[1] - font[0]) * np.sqrt(r.freq / fmax)
        texts.append(ax.text(r.x, r.y, short(getattr(r, label_col), 26), fontsize=fs, color=INK, zorder=3,
                             ha="center", va="center"))
    adjust_text(texts, ax=ax, expand=(1.05, 1.15), arrowprops=dict(arrowstyle="-", color="#bbbbbb", lw=0.3))
    if legend_names:
        for k, lab in legend_names.items():
            ax.scatter([], [], s=25, c=PAL[k % len(PAL)], label=lab)
        ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.02 - 0.045 * ((len(legend_names) + 1) // 2)),
                  ncol=2, frameon=False, fontsize=6.3, handletextpad=0.3, columnspacing=1.0)
    ax.set_axis_off()
    ax.margins(0.06)
    save(fig, name)


def cluster_names(nodes, label_col="item", k=2):
    out = {}
    for c, g in nodes.groupby("cluster"):
        out[c] = f"C{c + 1}: " + ", ".join(short(x, 22) for x in g.sort_values("freq", ascending=False)[label_col].head(k))
    return out


def historiograph():
    n = pd.read_csv(T / "historiograph_nodes.csv")
    e = pd.read_csv(T / "historiograph_edges.csv")
    n = n.sort_values(["PY", "LCS"], ascending=[True, False]).reset_index(drop=True)
    years = sorted(n.PY.unique())
    pos = {}
    for y in years:
        g = n[n.PY == y]
        k = len(g)
        for i, pid in enumerate(g.paperId):
            pos[pid] = (years.index(y), (i - (k - 1) / 2) * 1.0)
    fig, ax = plt.subplots(figsize=(7.1, 3.1))
    for r in e.itertuples():
        (x1, y1), (x2, y2) = pos[r.citing], pos[r.cited]
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>", color=GREY, lw=0.45, alpha=0.6, shrinkA=4, shrinkB=4,
                                    mutation_scale=5, connectionstyle="arc3,rad=0.12"))
    lmax = n.LCS.max()
    for r in n.itertuples():
        x, y = pos[r.paperId]
        ax.scatter(x, y, s=20 + 160 * r.LCS / lmax, color=PAL[0], edgecolors="white", lw=0.6, zorder=3)
        lab = r.SR.split(",")[0].title()
        ax.text(x + 0.12, y + 0.18, f"{lab} ({r.LCS})", fontsize=5.6, color=INK, zorder=4)
    ax.set_xticks(range(len(years)), [str(y) for y in years])
    ax.tick_params(axis="x", labelsize=7, length=0)
    ax.set_yticks([])
    for s in ("left", "right", "top"):
        ax.spines[s].set_visible(False)
    ax.set_xlim(-0.4, len(years) - 0.2)
    save(fig, "historiograph")


def ribbon(ax, x0, y0, w0, x1, y1, w1, color, alpha=0.28):
    xm = (x0 + x1) / 2
    verts = [(x0, y0), (xm, y0), (xm, y1), (x1, y1), (x1, y1 + w1), (xm, y1 + w1), (xm, y0 + w0), (x0, y0 + w0), (x0, y0)]
    codes = [MPath.MOVETO, MPath.CURVE4, MPath.CURVE4, MPath.CURVE4, MPath.LINETO, MPath.CURVE4, MPath.CURVE4,
             MPath.CURVE4, MPath.CLOSEPOLY]
    ax.add_patch(PathPatch(MPath(verts, codes), fc=color, alpha=alpha, lw=0))


def flow_diagram(ax, columns, links, colors, width=0.07, gap=2.5, label_side=None, maxlen=30):
    """columns: list of pd.Series (block -> size), one per x position.
    links: list of (col_index, a, b, weight); a in column i, b in column i+1.
    A link's thickness at each end is its share of the block's outgoing / incoming weight."""
    blocks = []
    for x, series in enumerate(columns):
        tot = series.sum()
        y, col = 0.0, {}
        for k, v in series.items():
            h = v / tot * 100
            col[k] = {"x": x, "y": y, "h": h, "out": 0.0, "in": 0.0}
            y += h + gap
        blocks.append(col)
    out_tot, in_tot = {}, {}
    for i, a, b, w in links:
        out_tot[(i, a)] = out_tot.get((i, a), 0) + w
        in_tot[(i + 1, b)] = in_tot.get((i + 1, b), 0) + w
    for i, a, b, w in sorted(links, key=lambda l: -l[3]):
        A, B = blocks[i].get(a), blocks[i + 1].get(b)
        if A is None or B is None:
            continue
        w0 = w / out_tot[(i, a)] * A["h"]
        w1 = w / in_tot[(i + 1, b)] * B["h"]
        ribbon(ax, A["x"] + width, A["y"] + A["out"], w0, B["x"], B["y"] + B["in"], w1, colors(i, a, b))
        A["out"] += w0
        B["in"] += w1
    last = len(columns) - 1
    for col in blocks:
        for k, B in col.items():
            ax.add_patch(plt.Rectangle((B["x"], B["y"]), width, B["h"], fc=colors(B["x"], k, None, block=True),
                                       ec="white", lw=0.4))
            side = (label_side or {}).get(B["x"], "right" if B["x"] < last else "left")
            if side == "right":
                ax.text(B["x"] + width + 0.02, B["y"] + B["h"] / 2, short(k, maxlen), fontsize=6, va="center",
                        ha="left", color=INK)
            else:
                ax.text(B["x"] - 0.02, B["y"] + B["h"] / 2, short(k, maxlen), fontsize=6, va="center",
                        ha="right", color=INK)
    top = max(B["y"] + B["h"] for col in blocks for B in col.values())
    return top


def alluvial():
    th = pd.read_csv(T / "thematic_evolution_themes.csv")
    L = pd.read_csv(T / "thematic_evolution_links.csv")
    L = L[L.retained]
    periods = list(dict.fromkeys(th.period))
    columns = [th[th.period == p].set_index("label").freq.sort_values(ascending=False) for p in periods]
    order = th.groupby("label").freq.sum().sort_values(ascending=False).index
    cmap = {lab: (PAL[j] if j < len(PAL) else "#b9b9b9") for j, lab in enumerate(order)}
    links = []
    for r in L.to_dict("records"):
        i = periods.index(r["from_period"])
        # weight: weighted inclusion scaled by the size of the source theme
        links.append((i, r["from"], r["to"], r["weighted_inclusion"] * columns[i][r["from"]]))
    fig, ax = plt.subplots(figsize=(7.1, 4.0))
    top = flow_diagram(ax, columns, links, lambda i, a, b, block=False: cmap.get(a, GREY), width=0.05, gap=2.2,
                       label_side={0: "right", 1: "right", 2: "left"}, maxlen=26)
    for i, p in enumerate(periods):
        ax.text(i + 0.025, -4, f"{p}  ({len(columns[i])} themes)", ha="center", va="bottom", fontsize=7.4,
                weight="bold", color=INK)
    ax.set_xlim(-0.05, len(periods) - 1 + 0.1)
    ax.set_ylim(-9, top + 2)
    ax.invert_yaxis()
    ax.set_axis_off()
    save(fig, "thematic_evolution")


def three_field():
    fl = pd.read_csv(T / "three_field_flows.csv")
    left = fl[fl.side == "L"].groupby("a").w.sum().sort_values(ascending=False)
    mid = pd.concat([fl[fl.side == "L"].groupby("b").w.sum(), fl[fl.side == "R"].groupby("a").w.sum()],
                    axis=1).max(axis=1).sort_values(ascending=False)
    right = fl[fl.side == "R"].groupby("b").w.sum().sort_values(ascending=False)
    cmap = {k: (PAL[i] if i < len(PAL) else "#b9b9b9") for i, k in enumerate(mid.index)}
    links = [(0, r.a, r.b, r.w) for r in fl[fl.side == "L"].itertuples()] + \
            [(1, r.a, r.b, r.w) for r in fl[fl.side == "R"].itertuples()]

    def colors(i, a, b, block=False):
        if block:
            return cmap[a] if i == 1 else "#8a8a8a"
        return cmap.get(b if i == 0 else a, GREY)

    fig, ax = plt.subplots(figsize=(7.1, 3.9))
    top = flow_diagram(ax, [left, mid, right], links, colors, width=0.045, gap=2.2,
                       label_side={0: "left", 1: "right", 2: "right"}, maxlen=40)
    for x, t in zip([0, 1, 2], ["Sources (top 10)", "Keywords, cleaned (top 12)", "Countries (top 10)"]):
        ax.text(x + 0.02, -4, t, ha="center", va="bottom", fontsize=7.4, weight="bold", color=INK)
    ax.set_xlim(-0.95, 2.45)
    ax.set_ylim(-9, top + 2)
    ax.invert_yaxis()
    ax.set_axis_off()
    save(fig, "three_field")


def coupling():
    c = pd.read_csv(T / "coupling_clusters.csv")
    fig, ax = plt.subplots(figsize=(3.4, 2.6))
    smax = c.docs.max()
    for i, r in enumerate(c.itertuples()):
        ax.scatter(r.centrality, r.impact, s=50 + 450 * r.docs / smax, color=PAL[r.cluster % len(PAL)], alpha=0.75,
                   edgecolors="white", lw=0.8, zorder=2)
        terms = [t.strip() for t in r.label.split(";")][:2]
        ax.annotate(f"C{r.cluster + 1} ({r.docs} docs)\n" + "\n".join(terms), (r.centrality, r.impact),
                    fontsize=5.6, ha="left", va="center", xytext=(7 + 13 * np.sqrt(r.docs / smax), 0),
                    textcoords="offset points", color=INK)
    ax.axvline(c.centrality.mean(), color="#cccccc", lw=0.6, ls="--", zorder=1)
    ax.axhline(c.impact.mean(), color="#cccccc", lw=0.6, ls="--", zorder=1)
    ax.set_xlabel("Centrality (mean PageRank × 100)")
    ax.set_ylabel("Impact (mean NGCS, docs with NGCS ≥ 1)")
    for s in ("right", "top"):
        ax.spines[s].set_visible(False)
    ax.margins(x=0.35, y=0.2)
    save(fig, "coupling_map")


def factorial_map():
    from adjustText import adjust_text

    fa = pd.read_csv(T / "factorial_terms.csv")
    info = __import__("json").loads((T / "summary.json").read_text())["factorial"]
    fig, ax = plt.subplots(figsize=(7.1, 3.9))
    ax.axhline(0, color="#d0d0d0", lw=0.6, zorder=0)
    ax.axvline(0, color="#d0d0d0", lw=0.6, zorder=0)
    fmax = fa.freq.max()
    for k, g in fa.groupby("cluster"):
        ax.scatter(g.Dim1, g.Dim2, s=10 + 120 * g.freq / fmax, color=PAL[k], alpha=0.85, edgecolors="white", lw=0.5,
                   zorder=2, label=f"Cluster {k + 1} ({len(g)} terms)")
    texts = [ax.text(r.Dim1, r.Dim2, r.term, fontsize=5.4 + 2.2 * np.sqrt(r.freq / fmax), color=INK, zorder=3)
             for r in fa.itertuples()]
    adjust_text(texts, ax=ax, expand=(1.03, 1.1), arrowprops=dict(arrowstyle="-", color="#c4c4c4", lw=0.3))
    ex = info["explained_%"]
    ax.set_xlabel(f"Dim 1 ({ex[0]:.2f}% of inertia)")
    ax.set_ylabel(f"Dim 2 ({ex[1]:.2f}%)")
    for s_ in ("right", "top"):
        ax.spines[s_].set_visible(False)
    ax.legend(frameon=False, fontsize=6.5, loc="lower left")
    save(fig, "factorial_map")


def tex_safe(s: str) -> str:
    s = str(s)
    for a, b in (("\\", ""), ("&", "\\&"), ("%", "\\%"), ("_", "\\_"), ("#", "\\#"), ("$", "\\$")):
        s = s.replace(a, b)
    return s


def write_dat(df: pd.DataFrame, name: str) -> None:
    """Tab-separated table for pgfplots (text columns made TeX-safe)."""
    D = OUTPUTS / "figdata"
    D.mkdir(parents=True, exist_ok=True)
    out = df.copy()
    for c in out.columns:
        if out[c].dtype == object:
            out[c] = out[c].map(tex_safe)
    out.to_csv(D / f"{name}.dat", sep="\t", index=False, float_format="%.4f")


def figdata() -> None:
    an = pd.read_csv(T / "annual_production.csv")
    lc = pd.read_csv(T / "life_cycle.csv")
    write_dat(an[["PY", "Articles", "MeanTCperYear"]], "annual")
    write_dat(lc.fillna(-1), "life_cycle")
    br = pd.read_csv(T / "bradford.csv")
    br["zone"] = br.Zone.str[-1].astype(int)
    write_dat(br[["Rank", "Freq", "cumFreq", "zone"]], "bradford")
    lo = pd.read_csv(T / "lotka.csv")
    write_dat(lo.rename(columns={"N.Articles": "n", "N.Authors": "authors"}), "lotka")
    co = pd.read_csv(T / "countries.csv").dropna(subset=["Articles"]).head(12).iloc[::-1]
    write_dat(co[["Country", "SCP", "MCP", "Articles", "TC_per_article"]].astype({"SCP": int, "MCP": int, "Articles": int}),
              "countries")
    write_dat(pd.read_csv(T / "rpys.csv"), "rpys")
    tt = pd.read_csv(T / "trend_topics.csv").reset_index(drop=True)
    tt["idx"] = range(len(tt))
    write_dat(tt, "trend_topics")
    th = pd.read_csv(T / "thematic_map_themes.csv")
    write_dat(th[["label", "rcentrality", "rdensity", "freq", "quadrant", "centrality", "density"]], "thematic_map")
    fa = pd.read_csv(T / "factorial_terms.csv")
    write_dat(fa, "factorial")
    so = pd.read_csv(T / "sources.csv").head(10).iloc[::-1]
    write_dat(so[["SO", "Articles", "h_index", "TC"]], "sources")
    tl = pd.read_csv(T / "authors_over_time.csv")
    order = pd.read_csv(T / "authors.csv").head(10)
    tl["row"] = tl.AU_ID.map({a: 10 - i for i, a in enumerate(order.AU_ID)})
    write_dat(tl[["AU", "PY", "freq", "TC", "TCpY", "row"]], "authors_over_time")
    write_dat(order[["AU", "Articles", "Fractionalized", "TC", "h_index"]].iloc[::-1], "authors_top")
    af = pd.read_csv(T / "affiliations.csv").head(10).iloc[::-1]
    write_dat(af, "affiliations")


def main() -> None:
    n, e = pd.read_csv(T / "cooccurrence_nodes.csv"), pd.read_csv(T / "cooccurrence_edges.csv")
    draw_network(n, e, "cooccurrence_network", label_n=50, size=(7.1, 4.6), min_count=3,
                 legend_names=cluster_names(n, k=3), font=(5.5, 9))
    n, e = pd.read_csv(T / "cocitation_nodes.csv"), pd.read_csv(T / "cocitation_edges.csv")
    lab = dict(zip(n["item"], n["label"]))
    e["from"], e["to"] = e["from"].map(lab), e["to"].map(lab)
    n["item"] = n["label"]
    draw_network(n, e, "cocitation_network", label_n=50, size=(7.1, 4.4), min_count=3,
                 legend_names=cluster_names(n, k=2), font=(5.2, 8))
    n, e = pd.read_csv(T / "collab_countries_nodes.csv"), pd.read_csv(T / "collab_countries_edges.csv")
    draw_network(n, e, "collaboration_countries", label_n=30, size=(3.5, 3.2), font=(5.5, 8.5),
                 legend_names=cluster_names(n, k=2))
    historiograph()
    alluvial()
    three_field()
    coupling()
    factorial_map()
    figdata()
    print("figures written to", F)


if __name__ == "__main__":
    main()
