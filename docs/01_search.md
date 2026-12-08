# Step 1 – Search (`scripts/01_search.py`)

**Goal.** Run the documented query of Assignment 3 against Semantic Scholar and keep a timestamped log, so that the
search can be repeated and compared.

| | |
|---|---|
| Database | Semantic Scholar Academic Graph API, bulk search endpoint (`/graph/v1/paper/search/bulk`) |
| Fields searched | title and abstract |
| Years | 2015–2024 (10 complete years; 2025 and 2026 excluded) |
| Configuration | `config/search.yaml` (keyword matrix columns A–F, boundaries, reference values) |
| Query builder | `src/edgebib/queries.py` (OR inside a column, AND between columns) |
| Outputs | `data/raw/s2_core.jsonl` (full records, not committed), `data/raw/search_log.json` (committed) |

## How to run

```bash
python scripts/01_search.py              # counts for all queries + download of the core query
python scripts/01_search.py --skip-counts  # only the download
export S2_API_KEY=...                     # optional; without a key the shared rate limit applies
```

The client retries on HTTP 429 with exponential back-off, so a run without a key can take several minutes.

## The executed core query (I3)

Semantic Scholar syntax: `|` = OR, `+` = AND, `"…"` = phrase, `*` = prefix.

```text
("edge computing" | "fog computing" | "multi-access edge computing" | "mobile edge computing" | "edge-of-things" | "edge intelligence" | "edge device" | "edge node" | "edge server" | "edge network" | "edge cluster" | "edge environment" | "edge layer" | "fog node" | cloudlet) + ("intrusion detection" | "attack detection" | "malware detection" | "threat detection" | "intrusion prevention" | "security monitoring" | "DDoS detection" | "botnet detection" | ("anomaly detection" + (security | attack | intrusion | malicious | cyberattack | cybersecurity | threat | malware | DDoS)))
```

## Mapped queries (not executed; ready for e-nformation access)

Scopus advanced search:

```text
TITLE-ABS-KEY ( "edge computing" OR "fog computing" OR "multi-access edge computing" OR "mobile edge computing" OR "edge-of-things" OR "edge intelligence" OR "edge device*" OR "edge node*" OR "edge server*" OR "edge network*" OR "edge cluster*" OR "edge environment*" OR "edge layer*" OR "fog node*" OR cloudlet* )
AND ( TITLE-ABS-KEY ( "intrusion detection" OR "attack detection" OR "malware detection" OR "threat detection" OR "intrusion prevention" OR "security monitoring" OR "DDoS detection" OR "botnet detection" )
  OR ( TITLE-ABS-KEY ( "anomaly detection" ) AND TITLE-ABS-KEY ( security OR attack* OR intrusion* OR malicious OR cyberattack* OR cybersecurity OR threat* OR malware OR DDoS ) ) )
```

Web of Science Core Collection, advanced search:

```text
TS=("edge computing" OR "fog computing" OR "multi-access edge computing" OR "mobile edge computing" OR "edge-of-things" OR "edge intelligence" OR "edge device*" OR "edge node*" OR "edge server*" OR "edge network*" OR "edge cluster*" OR "edge environment*" OR "edge layer*" OR "fog node*" OR cloudlet*)
AND ( TS=("intrusion detection" OR "attack detection" OR "malware detection" OR "threat detection" OR "intrusion prevention" OR "security monitoring" OR "DDoS detection" OR "botnet detection")
  OR ( TS=("anomaly detection") AND TS=(security OR attack* OR intrusion* OR malicious OR cyberattack* OR cybersecurity OR threat* OR malware OR DDoS)))
```

Filters are not repeated inside the strings; they are the boundaries above (years, document types, English).

## Iterations and positioning queries

| Query | Meaning | 31 Oct 2026 (Assignment 3) | 8 Dec 2026 (this run) |
|---|---|---:|---:|
| I0 | A (all of edge computing) | 60,834 | 61,175 |
| I1 | A AND security | 9,184 | 9,278 |
| I2 | A AND (B OR bare "anomaly detection") | 1,740 | 1,760 |
| **I3** | **core query, adopted** | **1,322** | **1,338** |
| I3t | I3 with the database's type filter (rejected) | 1,161 | 1,174 |
| core + D | containers | 30 | 36 |
| core + E | response | 237 | 220 |
| core + F (lightweight) | | 364 | 300 |
| core + F (test bed) | | 99 | 101 |
| core + D + E | | 12 | 10 |
| core + D + F (test bed) | | 4 | 6 |
| core + D + E + F (test bed) | | 0 | 0 |
| D + B, any environment | | 440 | 470 |

Search run: 8 December 2026, 11:03–11:06 UTC. The positioning queries (D, E, F) were rebuilt from the keyword
matrix, so their term lists are close to but not identical with October's; compare them only roughly. The per-year
counts of all edge-computing papers (I0 by year), used to normalise growth, are in `search_log.json`.
