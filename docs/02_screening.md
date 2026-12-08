# Step 2 – Eligibility and screening (`scripts/02_screen.py`)

**Goal.** Turn the 1,338 identified records into the analysed corpus, with every decision written down.

## Automatic rules (`src/edgebib/screening.py`)

| Rule | Decision | Removed (8 Dec 2026) |
|---|---|---:|
| R1 document type | keep journal articles, conference papers, reviews; an *untyped* record is kept if it names a journal or venue (116 kept this way) | 40 |
| R2 peer review | drop records whose only venue is arXiv | 25 |
| R3 duplicates | same normalised title → keep the most cited version | 2 |

## Manual title/abstract screening

A title is checked against its abstract when it has **no security vocabulary** or contains a word that often
signals another field (video, surveillance, camera, fault, patient, fence, …): 350 records. A second pass over all
included titles looked for physical-security wording (obstacle, X-ray, image) and found five more off-topic papers.

| Criterion | Meaning | Excluded |
|---|---|---:|
| EC1 off-topic | not about the cyber-security of computing or network systems (video surveillance, physical intrusion, equipment faults, health monitoring, general edge systems) | 144 |
| EC2 not research | editorials, front matter, retractions, corrections, proceedings programmes | 17 |
| EC3 non-English | | 3 |

Doubtful titles were **kept** (recall first), as in Assignment 3.

The decisions are stored in `data/screening/screening_decisions.csv`:

| column | content |
|---|---|
| `paperId` | Semantic Scholar id |
| `title` | title at screening time |
| `decision` | `exclude` |
| `criterion` | EC1 / EC2 / EC3 |
| `note` | reason (e.g. `video/visual surveillance`) |

Records that are not in the file are included. To change a decision, edit the CSV and re-run steps 2–7.

## Outputs

* `data/processed/corpus_s2.jsonl` – the 1,107 included records (not committed)
* `data/processed/screening_all.csv` – every identified record with its decision and reason
* `outputs/tables/prisma_counts.json` – the numbers of the PRISMA 2020 flow diagram
