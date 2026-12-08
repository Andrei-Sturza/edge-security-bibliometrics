"""Performance analysis: the 'Overview', 'Sources', 'Authors' and 'Documents'
menus of biblioshiny, re-implemented on the corpus data frame.

Definitions follow bibliometrix (biblioAnalysis, bradford, lotka, Hindex,
localCitations, fieldByYear, lifeCycle).
"""

from __future__ import annotations

import collections
import math

import numpy as np
import pandas as pd
from scipy import optimize

CURRENT_YEAR = 2026


# --- indicators -------------------------------------------------------------

def h_index(cites) -> int:
    c = sorted((int(x) for x in cites), reverse=True)
    return sum(1 for i, x in enumerate(c, 1) if x >= i)


def g_index(cites) -> int:
    c = sorted((int(x) for x in cites), reverse=True)
    total, g = 0, 0
    for i, x in enumerate(c, 1):
        total += x
        if total >= i * i:
            g = i
    return g


def cagr(first: float, last: float, years: int) -> float:
    return ((last / first) ** (1 / years) - 1) * 100


def explode(df: pd.DataFrame, col: str, unique: bool = True) -> pd.DataFrame:
    e = df[["paperId", "PY", "TC", col]].copy()
    if unique:
        e[col] = e[col].map(lambda xs: list(dict.fromkeys(xs)))
    e = e.explode(col).dropna(subset=[col])
    return e[e[col] != ""]


# --- overview -----------------------------------------------------------------

def main_information(df: pd.DataFrame) -> dict:
    py = df.PY.value_counts().sort_index()
    n_auth = df.AU_ID.map(len)
    authors = {a for ids in df.AU_ID for a in ids if a}
    single = {ids[0] for ids in df.AU_ID if len(ids) == 1}
    return {
        "Timespan": f"{df.PY.min()}-{df.PY.max()}",
        "Sources": int(df.SO.nunique()),
        "Documents": len(df),
        "Annual growth rate % (bibliometrix, first-last year)": round(cagr(py.iloc[0], py.iloc[-1], len(py) - 1), 2),
        "Annual growth rate % 2017-2024": round(cagr(py[2017], py[2024], 7), 2),
        "Document average age": round(float((CURRENT_YEAR - df.PY).mean()), 2),
        "Average citations per doc": round(float(df.TC.mean()), 2),
        "Median citations per doc": float(df.TC.median()),
        "Total citations": int(df.TC.sum()),
        "h-index": h_index(df.TC),
        "g-index": g_index(df.TC),
        "i10-index": int((df.TC >= 10).sum()),
        "References (distinct cited works)": len({r for rs in df.CR_IDS for r in rs}),
        "Keywords (OpenAlex, distinct)": len({k for ks in df.DE for k in ks}),
        "Controlled tags used": len({k for ks in df.ID for k in ks}),
        "Authors": len(authors),
        "Authors of single-authored docs": len(single),
        "Single-authored docs": int((n_auth == 1).sum()),
        "Co-authors per doc": round(float(n_auth.mean()), 2),
        "International co-authorships %": round(float(df.MCP.mean() * 100), 2),
        "Article": int((df.DT == "Article").sum()),
        "Conference Paper": int((df.DT == "Conference Paper").sum()),
        "Review": int((df.DT == "Review").sum()),
        "Matched in OpenAlex": int(df.matched_openalex.sum()),
        "With affiliation": int((df.C1.map(len) > 0).sum()),
    }


def annual(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("PY").agg(Articles=("paperId", "size"), MeanTC=("TC", "mean")).reset_index()
    g["CitableYears"] = CURRENT_YEAR - g.PY + 1
    g["MeanTCperYear"] = g.MeanTC / g.CitableYears
    return g


def life_cycle(annual_df: pd.DataFrame, forecast: int = 6) -> tuple[dict, pd.DataFrame]:
    """Logistic growth model fitted to annual production (bibliometrix lifeCycle)."""
    d = annual_df.sort_values("PY")
    base = int(d.PY.min())
    t = (d.PY - base + 1).to_numpy(float)
    n = d.Articles.to_numpy(float)
    cum = np.cumsum(n)

    def deriv(t, K, tm, dt):
        e = np.clip(-(math.log(81) / dt) * (t - tm), -300, 300)
        return K * (math.log(81) / dt) * np.exp(e) / (1 + np.exp(e)) ** 2

    def logistic(t, K, tm, dt):
        e = np.clip(-(math.log(81) / dt) * (t - tm), -300, 300)
        return K / (1 + np.exp(e))

    peak = t[np.argmax(n)]
    above = t[n > n.max() * 0.1]
    x0 = [cum.max() * 2.5, peak, max(1.0, (above.max() - above.min()) / 2)]
    obj = lambda p: float(np.sum((n - deriv(t, *p)) ** 2))  # noqa: E731
    bounds = [(cum.max() * 1.01, cum.max() * 10), (t.min() * 0.5, t.max() * 3), (0.1, len(t) * 5)]
    res = optimize.minimize(obj, x0, method="L-BFGS-B", bounds=bounds, options={"maxiter": 2000})
    K, tm, dt = res.x
    fitted = deriv(t, K, tm, dt)
    r2 = 1 - np.sum((n - fitted) ** 2) / np.sum((n - n.mean()) ** 2)
    future = np.arange(t.max() + 1, t.max() + 1 + forecast)
    out = pd.DataFrame({
        "PY": np.concatenate([d.PY.to_numpy(), base + future - 1]).astype(int),
        "observed": np.concatenate([n, [np.nan] * forecast]),
        "fitted": np.concatenate([fitted, deriv(future, K, tm, dt)]),
        "cum_observed": np.concatenate([cum, [np.nan] * forecast]),
        "cum_fitted": logistic(np.concatenate([t, future]), K, tm, dt),
    })
    params = {"K (saturation, papers)": round(K, 1), "peak year": round(base + tm - 1, 1),
              "delta_t (10%->90%, years)": round(dt, 2),
              "year 10%": round(base + tm - dt / 2 - 1, 1), "year 90%": round(base + tm + dt / 2 - 1, 1),
              "share of K reached by 2024 %": round(cum[-1] / K * 100, 1), "R2 (annual)": round(r2, 3)}
    return params, out


# --- sources --------------------------------------------------------------------

NO_SOURCE = "(no source name)"


def sources(df: pd.DataFrame) -> pd.DataFrame:
    df = df[df.SO != NO_SOURCE]
    g = df.groupby("SO").agg(Articles=("paperId", "size"), TC=("TC", "sum"),
                             PY_start=("PY", "min")).reset_index()
    g["h_index"] = g.SO.map(lambda s: h_index(df.loc[df.SO == s, "TC"]))
    g["g_index"] = g.SO.map(lambda s: g_index(df.loc[df.SO == s, "TC"]))
    return g.sort_values(["Articles", "TC"], ascending=False).reset_index(drop=True)


def bradford(df: pd.DataFrame) -> pd.DataFrame:
    """Bradford zones: sources sorted by output, cut into three zones of ~equal articles."""
    df = df[df.SO != NO_SOURCE]
    s = df.SO.value_counts().rename_axis("SO").reset_index(name="Freq")
    s["Rank"] = np.arange(1, len(s) + 1)
    s["cumFreq"] = s.Freq.cumsum()
    third = len(df) / 3
    s["Zone"] = np.where(s.cumFreq <= third, "Zone 1",
                         np.where(s.cumFreq <= 2 * third, "Zone 2", "Zone 3"))
    # bibliometrix rounds the first cut so that the zone is not empty
    if (s.Zone == "Zone 1").sum() == 0:
        s.loc[0, "Zone"] = "Zone 1"
    return s


def production_over_time(df: pd.DataFrame, col: str, top: int = 6, cumulative: bool = True) -> pd.DataFrame:
    e = explode(df, col) if isinstance(df[col].iloc[0], list) else df[["PY", col]]
    best = e[col].value_counts().head(top).index
    t = (e[e[col].isin(best)].groupby(["PY", col]).size().unstack(fill_value=0)
         .reindex(range(df.PY.min(), df.PY.max() + 1), fill_value=0))
    return (t.cumsum() if cumulative else t)[list(best)]


# --- authors ----------------------------------------------------------------------

def authors(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, r in df.iterrows():
        n = len(r.AU_ID)
        for aid, name in zip(r.AU_ID, r.AU):
            if aid:
                rows.append((aid, name, r.paperId, r.PY, r.TC, 1 / n))
    e = pd.DataFrame(rows, columns=["AU_ID", "AU", "paperId", "PY", "TC", "frac"])
    names = e.groupby("AU_ID").AU.agg(lambda s: s.value_counts().index[0])
    g = e.groupby("AU_ID").agg(Articles=("paperId", "nunique"), Fractionalized=("frac", "sum"),
                               TC=("TC", "sum"), PY_start=("PY", "min"), PY_end=("PY", "max"))
    g["h_index"] = [h_index(e.loc[e.AU_ID == a, "TC"]) for a in g.index]
    g.insert(0, "AU", names)
    return g.sort_values(["Articles", "TC"], ascending=False).reset_index(), e


def lotka(author_table: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Lotka's law: share of authors with n papers vs the inverse-square law;
    beta fitted by least squares on log-log, as in bibliometrix::lotka."""
    f = author_table.Articles.value_counts().sort_index()
    d = pd.DataFrame({"N.Articles": f.index, "N.Authors": f.values})
    d["Freq"] = d["N.Authors"] / d["N.Authors"].sum()
    beta, logc = np.polyfit(np.log10(d["N.Articles"]), np.log10(d["Freq"]), 1)
    d["Theoretical"] = (1 / d["N.Articles"] ** 2) / sum(1 / k ** 2 for k in range(1, 1000))
    d["Fitted"] = 10 ** logc * d["N.Articles"] ** beta
    return d, {"beta": round(-beta, 3), "C": round(10 ** logc, 3)}


def author_timeline(events: pd.DataFrame, top_ids: list[str]) -> pd.DataFrame:
    e = events[events.AU_ID.isin(top_ids)]
    g = e.groupby(["AU_ID", "PY"]).agg(freq=("paperId", "nunique"), TC=("TC", "sum")).reset_index()
    g["TCpY"] = g.TC / (CURRENT_YEAR - g.PY + 1)
    return g


def affiliations(df: pd.DataFrame) -> pd.DataFrame:
    e = explode(df, "AU_UN")
    return e.groupby("AU_UN").agg(Articles=("paperId", "nunique"), TC=("TC", "sum")) \
        .sort_values("Articles", ascending=False).reset_index()


def countries(df: pd.DataFrame) -> pd.DataFrame:
    """Country production (author appearances, as biblioshiny) and corresponding-author
    countries split in single- (SCP) and multiple-country publications (MCP)."""
    appear = collections.Counter(c for cs in df.AU_CO for c in cs)
    d = df[df.AU1_CO.notna()]
    g = d.groupby("AU1_CO").agg(Articles=("paperId", "size"), SCP=("MCP", lambda s: int((~s).sum())),
                                MCP=("MCP", "sum"), TC=("TC", "sum")).reset_index()
    g["MCP_ratio"] = g.MCP / g.Articles
    g["TC_per_article"] = g.TC / g.Articles
    g["Appearances"] = g.AU1_CO.map(appear).fillna(0).astype(int)
    extra = [c for c in appear if c not in set(g.AU1_CO)]
    if extra:
        g = pd.concat([g, pd.DataFrame({"AU1_CO": extra, "Appearances": [appear[c] for c in extra]})])
    return g.rename(columns={"AU1_CO": "Country"}).sort_values("Articles", ascending=False).reset_index(drop=True)


# --- documents --------------------------------------------------------------------

def local_citations(df: pd.DataFrame) -> pd.DataFrame:
    """Local citation score (LCS): citations received from other corpus papers."""
    oa = dict(zip(df.openalex_id, df.paperId))
    lcs = collections.Counter()
    edges = []
    for _, r in df.iterrows():
        for c in r.CR_IDS:
            if c in oa and oa[c] != r.paperId:
                lcs[oa[c]] += 1
                edges.append((r.paperId, oa[c]))
    out = df[["paperId", "SR", "TI", "PY", "SO", "TC", "DI"]].copy()
    out["LCS"] = out.paperId.map(lcs).fillna(0).astype(int)
    out["LCS_TC_ratio"] = np.where(out.TC > 0, out.LCS / out.TC * 100, 0)
    return out.sort_values(["LCS", "TC"], ascending=False).reset_index(drop=True), edges


def cited_references(refs: pd.DataFrame, top: int = 20) -> pd.DataFrame:
    return refs.sort_values("local_citations", ascending=False).head(top)


def rpys(refs: pd.DataFrame, start: int = 1990, end: int = 2024) -> pd.DataFrame:
    """Reference publication year spectroscopy: cited references per publication year
    (each cited work counted once per citing paper) and the deviation from the
    5-year median, as in biblioshiny."""
    y = refs.dropna(subset=["year"])
    y = y[(y.year >= start) & (y.year <= end)]
    s = y.groupby("year").local_citations.sum().reindex(range(start, end + 1), fill_value=0)
    med = s.rolling(5, center=True, min_periods=1).median()
    return pd.DataFrame({"year": s.index, "citations": s.values, "diff_median5": (s - med).values})


def trend_topics(df: pd.DataFrame, col: str, min_freq: int = 5, per_year: int = 3) -> pd.DataFrame:
    e = explode(df, col)
    rows = []
    for term, g in e.groupby(col):
        if len(g) >= min_freq:
            q1, med, q3 = np.quantile(g.PY, [0.25, 0.5, 0.75], method="inverted_cdf")
            rows.append((term, len(g), int(q1), int(med), int(q3)))
    t = pd.DataFrame(rows, columns=["item", "freq", "year_q1", "year_med", "year_q3"])
    return (t.sort_values(["year_med", "freq"], ascending=[False, False])
            .groupby("year_med").head(per_year).sort_values(["year_med", "freq"]))
