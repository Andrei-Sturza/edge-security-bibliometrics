"""Step 2 - Eligibility and screening.

Applies the automatic rules R1-R3 (src/edgebib/screening.py) and then the
manual title/abstract decisions stored in data/screening/screening_decisions.csv.

Outputs:
  data/processed/corpus_s2.jsonl          included records (Semantic Scholar JSON)
  data/processed/screening_all.csv        every identified record with its decision
  outputs/tables/prisma_counts.json       numbers for the PRISMA 2020 flow diagram
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from edgebib import DATA, OUTPUTS  # noqa: E402
from edgebib.screening import apply_rules, needs_abstract_check  # noqa: E402


def main() -> None:
    recs = [json.loads(line) for line in open(DATA / "raw" / "s2_core.jsonl", encoding="utf-8")]
    df, flow = apply_rules(recs)

    manual = pd.read_csv(DATA / "screening" / "screening_decisions.csv")
    unknown = set(manual.paperId) - set(df.paperId)
    if unknown:
        print(f"warning: {len(unknown)} manual decisions refer to records not in this download")
    m = manual.set_index("paperId")
    to_screen = df.decision == "include"
    df["checked_against_abstract"] = to_screen & df.title.map(needs_abstract_check)
    for i in df.index[to_screen]:
        pid = df.at[i, "paperId"]
        if pid in m.index:
            df.at[i, "decision"] = m.at[pid, "decision"]
            df.at[i, "reason"] = f"{m.at[pid, 'criterion']} {m.at[pid, 'note']}"

    inc_ids = set(df.loc[df.decision == "include", "paperId"])
    out_dir = DATA / "processed"
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "corpus_s2.jsonl", "w", encoding="utf-8") as fh:
        for r in recs:
            if r["paperId"] in inc_ids:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    df.to_csv(out_dir / "screening_all.csv", index=False)

    reason = df.reason.fillna("")
    flow.update({
        "excluded_R1_type_or_venue": int(reason.str.startswith("R1").sum()),
        "excluded_R2_arxiv_only": int(reason.str.startswith("R2").sum()),
        "excluded_R3_duplicates": int(reason.str.startswith("R3").sum()),
        "screened": flow["after_R3"],
        "checked_against_abstract": int(df.checked_against_abstract.sum()),
        "excluded_EC1_off_topic": int(reason.str.startswith("EC1").sum()),
        "excluded_EC2_not_research": int(reason.str.startswith("EC2").sum()),
        "excluded_EC3_non_english": int(reason.str.startswith("EC3").sum()),
        "included": len(inc_ids),
        "kept_by_venue_rule": int((reason == "kept by venue rule (untyped)").sum()),
    })
    (OUTPUTS / "tables").mkdir(parents=True, exist_ok=True)
    (OUTPUTS / "tables" / "prisma_counts.json").write_text(json.dumps(flow, indent=2))
    for k, v in flow.items():
        print(f"{k:28s} {v:>6,}")


if __name__ == "__main__":
    main()
