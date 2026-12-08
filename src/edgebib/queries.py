"""Build the Semantic Scholar, Scopus and Web of Science query strings
from the keyword matrix in config/search.yaml.

Rule of the keyword matrix: OR inside a column, AND between columns.
"""

from __future__ import annotations

import yaml

from . import CONFIG


def load_config(path=None) -> dict:
    with open(path or CONFIG / "search.yaml", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _or(terms: list[str]) -> str:
    return "(" + " | ".join(terms) + ")"


def s2_queries(cfg: dict) -> dict[str, str]:
    """Return every Semantic Scholar query used in the investigation, by id."""
    c = cfg["columns"]
    A, B, C = _or(c["A_edge"]), _or(c["B_detection"]), _or(c["C_security"])
    D, E = _or(c["D_containers"]), _or(c["E_response"])
    FL, FT = _or(c["F_lightweight"]), _or(c["F_testbed"])
    anomaly = '"anomaly detection"'
    # B | ("anomaly detection" + C): anomaly detection counts only next to a security term
    detection = f"({B[1:-1]} | ({anomaly} + {C}))"
    core = f"{A} + {detection}"
    return {
        "I0": A,
        "I1": f"{A} + security",
        "I2": f"{A} + ({B[1:-1]} | {anomaly})",
        "I3": core,
        "core_D": f"{core} + {D}",
        "core_E": f"{core} + {E}",
        "core_F_lightweight": f"{core} + {FL}",
        "core_F_testbed": f"{core} + {FT}",
        "core_D_E": f"{core} + {D} + {E}",
        "core_D_F_testbed": f"{core} + {D} + {FT}",
        "core_D_E_F_testbed": f"{core} + {D} + {E} + {FT}",
        "D_B_any_environment": f"{D} + {detection}",
    }


def _strip_s2(term: str) -> str:
    return term.strip()


def scopus_query(cfg: dict) -> str:
    """Map the core query to Scopus advanced search (TITLE-ABS-KEY).
    Singular phrases of the form "edge xyz" get a wildcard, as in Assignment 3."""
    c = cfg["columns"]

    def wild(t: str) -> str:
        t = _strip_s2(t)
        if t.startswith('"edge ') and t not in ('"edge computing"', '"edge intelligence"') \
                or t.startswith('"fog node'):
            return t[:-1] + '*"'
        if t == "cloudlet":
            return "cloudlet*"
        return t

    A = " OR ".join(wild(t) for t in c["A_edge"])
    B = " OR ".join(c["B_detection"])
    C = " OR ".join(t if t in ("security", "malicious", "cybersecurity", "malware", "DDoS")
                    else t + "*" for t in c["C_security"])
    return (f"TITLE-ABS-KEY ( {A} )\nAND ( TITLE-ABS-KEY ( {B} )\n"
            f"  OR ( TITLE-ABS-KEY ( \"anomaly detection\" ) AND TITLE-ABS-KEY ( {C} ) ) )")


def wos_query(cfg: dict) -> str:
    """Map the core query to Web of Science advanced search (TS=)."""
    s = scopus_query(cfg)
    return s.replace("TITLE-ABS-KEY ( ", "TS=(").replace(" )", ")")


if __name__ == "__main__":  # pragma: no cover
    cfg = load_config()
    for k, v in s2_queries(cfg).items():
        print(f"[{k}]\n{v}\n")
    print(scopus_query(cfg), "\n")
    print(wos_query(cfg))
