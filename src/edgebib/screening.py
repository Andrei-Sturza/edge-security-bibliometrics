"""Eligibility and screening rules (Assignment 3, Section II-E).

Automatic rules, applied in order:
  R1 document type   keep journal articles, conference papers and reviews; an
                     untyped record is kept when it names a journal or venue
  R2 peer review     drop records whose only venue is arXiv
  R3 duplicates      merge same or near-identical titles, keep the most cited

Manual title screening (decisions stored in data/screening/screening_decisions.csv):
  EC1 off-topic      not about the cyber-security of computing/network systems
  EC2 not research   editorials, front matter, corrections, retractions
  EC3 non-English
"""

from __future__ import annotations

import re
import unicodedata

import pandas as pd

KEEP_TYPES = {"JournalArticle", "Conference", "Review"}

SECURITY_WORDS = re.compile(
    r"attack|intrusion|intruder|malware|malicious|ddos|\bdos\b|botnet|secur|threat|cyber|\bids\b|"
    r"\bidps\b|adversar|spoof|poison|ransomware|jamming|sybil|eavesdrop|exploit|vulnerab|"
    r"honeypot|zero-day|phishing|trojan|backdoor|tamper|hijack|defen[cs]e|mitigat", re.IGNORECASE)

# Topics that share the detection vocabulary but are outside cyber-security (EC1 candidates)
OFFTOPIC_HINTS = re.compile(
    r"video|surveillance|camera|pedestrian|crowd|\bfall\b|fault|failure|perimeter|vibration|"
    r"bearing|wind turbine|physical intrusion|fence|wildlife|animal|elephant|leak|fire|smoke|"
    r"road|parking|weather|seismic|structural|pipeline|patient|ecg|eeg|glucose|vital", re.IGNORECASE)

EC2_PATTERN = re.compile(
    r"^(guest )?editorial\b|front matter|table of contents|^retract|retraction|erratum|"
    r"^correction to|^corrections? to|^corrigendum|^special issue|^preface|^message from|"
    r"^proceedings of|^welcome|committee", re.IGNORECASE)


def norm_title(t: str) -> str:
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "", t.lower())


def venue_name(r: dict) -> str:
    pv = r.get("publicationVenue") or {}
    j = r.get("journal") or {}
    return (pv.get("name") or r.get("venue") or j.get("name") or "").strip()


def is_arxiv_only(r: dict) -> bool:
    v = venue_name(r).lower()
    j = ((r.get("journal") or {}).get("name") or "").lower()
    return v in ("arxiv", "arxiv.org") or (not v and "arxiv" in j) or (v == "" and j == "" and
                                                                     "ArXiv" in (r.get("externalIds") or {}))


def doc_type(r: dict) -> str:
    """Scopus-like document type used by the bibliometric tools."""
    t = set(r.get("publicationTypes") or [])
    if "Review" in t:
        return "Review"
    if "Conference" in t:
        return "Conference Paper"
    if "JournalArticle" in t:
        return "Article"
    pv = (r.get("publicationVenue") or {}).get("type", "")
    return "Conference Paper" if pv == "conference" else "Article"


def apply_rules(recs: list[dict]) -> tuple[pd.DataFrame, dict]:
    """Apply R1-R3; return a decision table (one row per record) and the flow counts."""
    rows, flow = [], {"identified": len(recs)}
    for r in recs:
        types = set(r.get("publicationTypes") or [])
        venue = venue_name(r)
        row = {"paperId": r["paperId"], "title": r.get("title") or "", "year": r.get("year"),
               "venue": venue, "citations": r.get("citationCount") or 0,
               "types": ";".join(sorted(types)), "decision": "include", "reason": ""}
        if not (types & KEEP_TYPES):
            if venue and not types - {"Book", "BookSection", "Study", "Editorial", "News",
                                      "LettersAndComments", "CaseReport", "ClinicalTrial",
                                      "Dataset", "MetaAnalysis"} and not types:
                row["reason"] = "kept by venue rule (untyped)"
            elif not types and venue:
                row["reason"] = "kept by venue rule (untyped)"
            else:
                row["decision"], row["reason"] = "exclude", "R1 other type / no venue"
        if row["decision"] == "include" and is_arxiv_only(r):
            row["decision"], row["reason"] = "exclude", "R2 arXiv-only"
        rows.append(row)
    df = pd.DataFrame(rows)
    flow["after_R1"] = int((~df.reason.str.startswith("R1")).sum())
    flow["after_R2"] = int((df.decision == "include").sum())

    # R3 duplicates among the records still included
    inc = df[df.decision == "include"].copy()
    inc["key"] = inc.title.map(norm_title)
    inc = inc.sort_values("citations", ascending=False)
    dup = inc.duplicated("key", keep="first")
    df.loc[inc.index[dup], ["decision", "reason"]] = ["exclude", "R3 duplicate"]
    flow["after_R3"] = int((df.decision == "include").sum())
    return df, flow


def needs_abstract_check(title: str) -> bool:
    """A title is checked against its abstract when it has no security vocabulary,
    or when it names a topic that often uses detection words outside security."""
    t = title or ""
    return not SECURITY_WORDS.search(t) or bool(OFFTOPIC_HINTS.search(t))


def suggest_ec2(title: str) -> bool:
    return bool(EC2_PATTERN.search(title or ""))


def suggest_ec3(title: str) -> bool:
    t = title or ""
    letters = [c for c in t if c.isalpha()]
    return bool(letters) and sum(1 for c in letters if ord(c) > 0x024F) / len(letters) > 0.3
