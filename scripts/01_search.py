"""Step 1 - Search.

Runs the documented queries against Semantic Scholar and stores:
  data/raw/s2_core.jsonl      every record returned by the core query (I3)
  data/raw/search_log.json    query strings, UTC timestamps and record counts
                              for the iterations, positioning and per-year queries

Usage:  python scripts/01_search.py [--skip-counts]
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from edgebib import DATA, s2  # noqa: E402
from edgebib.queries import load_config, s2_queries, scopus_query, wos_query  # noqa: E402


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-counts", action="store_true", help="only download the core corpus")
    args = ap.parse_args()

    cfg = load_config()
    years = cfg["boundaries"]["years"]
    types = ",".join(cfg["boundaries"]["document_types"])
    q = s2_queries(cfg)
    raw = DATA / "raw"
    raw.mkdir(parents=True, exist_ok=True)

    log = {"database": cfg["database"], "years": years, "started_utc": now(),
           "queries": q, "scopus_query": scopus_query(cfg), "wos_query": wos_query(cfg),
           "counts": {}, "edge_per_year": {}}

    out = raw / "s2_core.jsonl"
    n = 0
    with open(out, "w", encoding="utf-8") as fh:
        for rec in s2.search(q["I3"], years):
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            n += 1
    log["core_download"] = {"records": n, "file": str(out.relative_to(DATA.parent)), "utc": now()}
    if not args.skip_counts:
        for key in ["I0", "I1", "I2", "I3"]:
            log["counts"][key] = {"records": s2.count(q[key], years), "utc": now()}
            print(f"{key:22s} {log['counts'][key]['records']:>8,}")
            time.sleep(1.2)
        log["counts"]["I3t"] = {"records": s2.count(q["I3"], years, types), "utc": now()}
        print(f"{'I3t':22s} {log['counts']['I3t']['records']:>8,}")
        for key in [k for k in q if k.startswith(("core_", "D_B"))]:
            time.sleep(1.2)
            log["counts"][key] = {"records": s2.count(q[key], years), "utc": now()}
            print(f"{key:22s} {log['counts'][key]['records']:>8,}")
        y0, y1 = (int(y) for y in years.split("-"))
        for y in range(y0, y1 + 1):
            time.sleep(1.2)
            log["edge_per_year"][str(y)] = s2.count(q["I0"], str(y))
        print("edge computing per year:", log["edge_per_year"])

    log["finished_utc"] = now()
    print(f"core query downloaded: {n:,} records -> {out}")

    log_path = raw / "search_log.json"
    if args.skip_counts and log_path.exists():  # keep the earlier counts
        old = json.loads(log_path.read_text())
        old["core_download"] = log["core_download"]
        old["finished_utc"] = log["finished_utc"]
        log = old
    log_path.write_text(json.dumps(log, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
