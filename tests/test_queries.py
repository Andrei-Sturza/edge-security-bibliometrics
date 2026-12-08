"""The query strings must follow the keyword-matrix rules: OR inside a column, AND between columns."""
from edgebib.queries import load_config, s2_queries, scopus_query, wos_query


def test_core_query_structure():
    cfg = load_config()
    q = s2_queries(cfg)
    core = q["I3"]
    assert core.count(" + ") == 2          # A + (B | (anomaly + C))
    assert '"anomaly detection" + (security' in core
    assert core.startswith('("edge computing" | "fog computing"')
    for t in cfg["columns"]["A_edge"] + cfg["columns"]["B_detection"]:
        assert t in core


def test_positioning_queries_extend_core():
    q = s2_queries(load_config())
    for key in ("core_D", "core_E", "core_D_E", "core_D_E_F_testbed"):
        assert q[key].startswith(q["I3"])
    assert q["core_D_E_F_testbed"].count(" + ") == q["I3"].count(" + ") + 3


def test_scopus_and_wos_mapping():
    cfg = load_config()
    s, w = scopus_query(cfg), wos_query(cfg)
    assert s.startswith("TITLE-ABS-KEY (") and '"edge node*"' in s and '"edge computing"' in s
    assert '"edge computing*"' not in s          # no wildcard on the two fixed phrases
    assert w.startswith("TS=(") and "TITLE-ABS-KEY" not in w
