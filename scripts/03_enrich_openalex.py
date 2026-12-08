"""Step 3 - Enrichment with OpenAlex.

For every included paper, look up its OpenAlex record (by DOI, otherwise by
exact title and year) to obtain affiliations, countries, the corresponding
author, OpenAlex keywords and the list of cited works. Cited works that are
cited by at least two corpus papers are then resolved (author, year, source,
title), which is what co-citation analysis and reference spectroscopy need.

Outputs:
  data/raw/openalex_works.jsonl   OpenAlex record of each matched corpus paper (+ s2 paperId)
  data/raw/openalex_refs.jsonl    every resolved cited work, with its local citation count
  data/raw/enrich_log.json        match rates and timestamps
"""

from __future__ import annotations

import collections
import datetime as dt
import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from edgebib import DATA, openalex  # noqa: E402

MIN_CITED = 1  # resolve every cited work (needed for reference spectroscopy)


def norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "", t.lower())


def main() -> None:
    corpus = [json.loads(x) for x in open(DATA / "processed" / "corpus_s2.jsonl", encoding="utf-8")]
    by_doi = {}
    for r in corpus:
        d = openalex.bare_doi((r.get("externalIds") or {}).get("DOI"))
        if d:
            by_doi[d] = r["paperId"]

    matched: dict[str, dict] = {}
    for w in openalex.by_dois(sorted(by_doi)):
        d = openalex.bare_doi(w.get("doi"))
        if d in by_doi and by_doi[d] not in matched:
            w["s2_paperId"] = by_doi[d]
            w["match"] = "doi"
            matched[by_doi[d]] = w
    print(f"matched by DOI: {len(matched)} of {len(by_doi)} DOIs")

    for r in corpus:
        if r["paperId"] in matched or not r.get("title"):
            continue
        for w in openalex.by_title(r["title"]):
            if norm(w.get("title")) == norm(r["title"]) and \
                    abs((w.get("publication_year") or 0) - (r.get("year") or 0)) <= 1:
                w["s2_paperId"] = r["paperId"]
                w["match"] = "title"
                matched[r["paperId"]] = w
                break
    print(f"matched in total: {len(matched)} of {len(corpus)} papers")

    raw = DATA / "raw"
    with open(raw / "openalex_works.jsonl", "w", encoding="utf-8") as fh:
        for w in matched.values():
            fh.write(json.dumps(w, ensure_ascii=False) + "\n")

    cited = collections.Counter(ref for w in matched.values() for ref in (w.get("referenced_works") or []))
    to_resolve = sorted(ref for ref, n in cited.items() if n >= MIN_CITED)
    print(f"distinct cited works: {len(cited):,}; cited >= {MIN_CITED} times: {len(to_resolve):,}")
    n = 0
    with open(raw / "openalex_refs.jsonl", "w", encoding="utf-8") as fh:
        for w in openalex.by_ids(to_resolve):
            w["local_citations"] = cited[w["id"]]
            fh.write(json.dumps(w, ensure_ascii=False) + "\n")
            n += 1
    print(f"resolved cited works: {n:,}")

    log = {"utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "corpus": len(corpus), "with_doi": len(by_doi), "matched": len(matched),
           "matched_by_doi": sum(1 for w in matched.values() if w["match"] == "doi"),
           "matched_by_title": sum(1 for w in matched.values() if w["match"] == "title"),
           "distinct_cited_works": len(cited), "cited_ge_2": len(to_resolve), "resolved_refs": n}
    (raw / "enrich_log.json").write_text(json.dumps(log, indent=2))


if __name__ == "__main__":
    main()
