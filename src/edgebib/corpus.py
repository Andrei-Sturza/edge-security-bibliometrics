"""Build the analysis corpus (one row per paper, bibliometrix-like field tags).

Field tags follow bibliometrix: PY year, TI title, SO source, DT document type,
TC times cited (Semantic Scholar, as in Assignment 3), AU authors, AU_ID author
ids, C1 affiliations, AU_CO author countries, AU1_CO corresponding/first-author
country, DE keywords (OpenAlex), ID controlled-dictionary tags, CR cited works,
AB abstract, DI DOI.
"""

from __future__ import annotations

import json
import re
import unicodedata

import pandas as pd
import pycountry

from . import DATA
from .dictionary import tag
from .screening import doc_type, venue_name

COUNTRY_OVERRIDES = {
    "US": "USA", "GB": "United Kingdom", "KR": "South Korea", "KP": "North Korea",
    "RU": "Russia", "IR": "Iran", "TW": "Taiwan", "VN": "Vietnam", "SY": "Syria",
    "VE": "Venezuela", "BO": "Bolivia", "TZ": "Tanzania", "MD": "Moldova", "LA": "Laos",
    "CZ": "Czech Republic", "PS": "Palestine", "HK": "Hong Kong", "MO": "Macao",
    "TR": "Turkey", "BN": "Brunei", "CD": "DR Congo",
}

# Source-name cleaning, as done in OpenRefine for Assignment 3: editions of a
# conference are merged into one series, abbreviations are expanded and the
# capitalisation is unified.
VENUE_FIXES = {
    "italian national conference on sensors": "Sensors",
    "sensors (basel, switzerland)": "Sensors",
    "secur. commun. networks": "Security and Communication Networks",
    "j. parallel distributed comput.": "Journal of Parallel and Distributed Computing",
    "expert syst. j. knowl. eng.": "Expert Systems",
    "comput. networks": "Computer Networks",
    "digit. commun. networks": "Digital Communications and Networks",
    "comput. mater. continua": "Computers, Materials & Continua",
    "computers materials & continua": "Computers, Materials & Continua",
    "int. j. distributed sens. networks": "International Journal of Distributed Sensor Networks",
    "j. sens. actuator networks": "Journal of Sensor and Actuator Networks",
    "acm trans. sens. networks": "ACM Transactions on Sensor Networks",
    "acm trans. internet things": "ACM Transactions on Internet of Things",
    "int. j. secur. networks": "International Journal of Security and Networks",
    "j. high speed networks": "Journal of High Speed Networks",
    "concurrency and computation": "Concurrency and Computation: Practice and Experience",
    "journal on spesial topics in mobile networks and applications": "Mobile Networks and Applications",
    "interantional journal of scientific research in engineering and management":
        "International Journal of Scientific Research in Engineering and Management",
}
SERIES = [
    (r"global communications conference|globecom", "IEEE GLOBECOM (incl. workshops)"),
    (r"^icc\b|ieee international conference on communications", "IEEE ICC (incl. workshops)"),
    (r"conference on computer communications workshops|infocom", "IEEE INFOCOM (incl. workshops)"),
]
SMALL = {"and", "of", "on", "for", "the", "in", "&", "a", "an", "to", "with", "at", "by"}


def _title(v: str) -> str:
    words = v.split()
    if v.isupper() or any(w[:1].islower() and w.lower() not in SMALL for w in words[1:]):
        return " ".join(w if (w.isupper() and len(w) <= 6 and not v.isupper()) or w.lower() in SMALL and i
                        else w[:1].upper() + w[1:].lower() if v.isupper() else w[:1].upper() + w[1:]
                        for i, w in enumerate(words))
    return v


def country_name(code: str | None) -> str | None:
    if not code:
        return None
    code = code.upper()
    if code in COUNTRY_OVERRIDES:
        return COUNTRY_OVERRIDES[code]
    c = pycountry.countries.get(alpha_2=code)
    return c.name if c else code


def clean_venue(v: str) -> str:
    v = (v or "").replace("&amp;", "&").strip()
    v = re.sub(r"\s*\((Print|Online)\)\s*$", "", v)
    low = v.lower()
    if low in VENUE_FIXES:
        return VENUE_FIXES[low]
    for pat, name in SERIES:
        if re.search(pat, low):
            return name
    v = re.sub(r"^(19|20)\d{2}\s+", "", v)                 # leading edition year
    v = re.sub(r"\b\d{1,2}(st|nd|rd|th)\s+", "", v)         # edition number
    v = re.sub(r"\s*\([A-Za-z0-9 &\-*.]+\)\s*$", "", v)     # trailing acronym
    v = re.sub(r"\s*\[[^\]]*\]\s*$", "", v)               # [Services Society]
    return VENUE_FIXES.get(v.lower(), _title(v))


NAME_FIXES = {"Zarpel\ufffd\ufffdo": "Zarpelão", "Zarpel\ufffdo": "Zarpelão"}


def short_name(display: str) -> str:
    """'Nour Moustafa' -> 'Moustafa N.' (Scopus style)."""
    display = unicodedata.normalize("NFKC", display or "").strip()
    for bad, good in NAME_FIXES.items():
        display = display.replace(bad, good)
    display = display.replace("\ufffd", "")
    parts = display.replace(",", " ").split()
    if not parts:
        return ""
    if len(parts) == 1:
        return parts[0]
    initials = "".join(p[0] + "." for p in parts[:-1] if p[0].isalpha())
    return f"{parts[-1]} {initials}"


def cited_ref_string(w: dict) -> str:
    """Scopus-like reference string for a resolved cited work."""
    au = w.get("authorships") or []
    first = short_name((au[0].get("author") or {}).get("display_name", "")) if au else "Anonymous"
    src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or ""
    title = (w.get("title") or "").replace(";", ",")
    return f"{first}, {title}, {src}, ({w.get('publication_year') or ''})".replace(";", ",")


def build() -> pd.DataFrame:
    s2 = [json.loads(x) for x in open(DATA / "processed" / "corpus_s2.jsonl", encoding="utf-8")]
    oa = {}
    path = DATA / "raw" / "openalex_works.jsonl"
    if path.exists():
        for x in open(path, encoding="utf-8"):
            w = json.loads(x)
            oa[w["s2_paperId"]] = w
    refs = {}
    rpath = DATA / "raw" / "openalex_refs.jsonl"
    if rpath.exists():
        for x in open(rpath, encoding="utf-8"):
            w = json.loads(x)
            refs[w["id"]] = w

    rows = []
    for r in s2:
        w = oa.get(r["paperId"], {})
        auths = w.get("authorships") or []
        if auths:
            au = [short_name((a.get("author") or {}).get("display_name") or a.get("raw_author_name") or "") for a in auths]
            au_full = [(a.get("author") or {}).get("display_name") or a.get("raw_author_name") or "" for a in auths]
            au_id = [((a.get("author") or {}).get("id") or "").rsplit("/", 1)[-1] for a in auths]
        else:
            au = [short_name(a.get("name", "")) for a in r.get("authors") or []]
            au_full = [a.get("name", "") for a in r.get("authors") or []]
            au_id = ["S2:" + str(a.get("authorId")) for a in r.get("authors") or []]
        insts, countries, c1 = [], [], []
        for a in auths:
            names = [i.get("display_name") for i in a.get("institutions") or [] if i.get("display_name")]
            ccs = [country_name(c) for c in a.get("countries") or []]
            insts.extend(names)
            countries.extend(ccs)
            for i in a.get("institutions") or []:
                if i.get("display_name"):
                    c1.append(f"{i['display_name']}, {country_name(i.get('country_code')) or ''}".strip(", "))
        corr = [a for a in auths if a.get("is_corresponding")]
        lead = corr[0] if corr else (auths[0] if auths else None)
        au1_co = country_name((lead.get("countries") or [None])[0]) if lead else None
        text = f"{r.get('title') or ''}. {r.get('abstract') or ''}"
        cr_ids = w.get("referenced_works") or []
        rows.append({
            "paperId": r["paperId"],
            "openalex_id": (w.get("id") or "").rsplit("/", 1)[-1] or None,
            "DI": ((r.get("externalIds") or {}).get("DOI") or "").lower() or None,
            "TI": r.get("title") or "",
            "AB": r.get("abstract") or "",
            "PY": int(r.get("year")),
            "SO": clean_venue(venue_name(r)) or "(no source name)",
            "DT": doc_type(r),
            "TC": int(r.get("citationCount") or 0),
            "TC_OA": int(w.get("cited_by_count") or 0) if w else None,
            "AU": au, "AF": au_full, "AU_ID": au_id,
            "C1": c1, "AU_UN": sorted(set(insts)), "AU_CO": countries, "AU1_CO": au1_co,
            "MCP": len(set(countries)) > 1,
            "DE": [k.get("display_name", "").lower() for k in (w.get("keywords") or [])],
            "TOPIC": ((w.get("topics") or [{}])[0] or {}).get("display_name"),
            "ID": tag(text),
            "CR_IDS": [c.rsplit("/", 1)[-1] for c in cr_ids],
            "CR": [cited_ref_string(refs[c]) for c in cr_ids if c in refs],
            "NR": len(cr_ids),
            "has_abstract": bool(r.get("abstract")),
            "matched_openalex": bool(w),
        })
    df = pd.DataFrame(rows)
    first = df.AU.map(lambda a: a[0].split()[0].upper() if a else "ANONYMOUS")
    df["SR"] = first + ", " + df.PY.astype(str) + ", " + df.SO.str.upper().str.slice(0, 40)
    return df


def load() -> pd.DataFrame:
    return pd.read_json(DATA / "processed" / "corpus_enriched.jsonl", lines=True)


def scopus_csv(df: pd.DataFrame) -> pd.DataFrame:
    """Export in the Scopus CSV column layout read by bibliometrix and VOSviewer."""
    j = lambda xs: "; ".join(x for x in xs if x)  # noqa: E731
    out = pd.DataFrame({
        "Authors": df.AU.map(j),
        "Author full names": df.AF.map(j),
        "Author(s) ID": df.AU_ID.map(j),
        "Title": df.TI,
        "Year": df.PY,
        "Source title": df.SO,
        "Cited by": df.TC,
        "DOI": df.DI.fillna(""),
        "Link": df.paperId.map(lambda p: f"https://www.semanticscholar.org/paper/{p}"),
        "Affiliations": df.C1.map(j),
        "Authors with affiliations": df.C1.map(j),
        "Abstract": df.AB,
        "Author Keywords": df.DE.map(j),
        "Index Keywords": df.ID.map(j),
        "References": df.CR.map(j),
        "Language of Original Document": "English",
        "Document Type": df.DT,
        "Publication Stage": "Final",
        "Source": "Semantic Scholar + OpenAlex",
        "EID": df.paperId,
    })
    # remaining Scopus columns, left empty, so that importers that expect them do not fail
    for col in ("Volume", "Issue", "Art. No.", "Page start", "Page end", "Correspondence Address",
                "Publisher", "ISSN", "Abbreviated Source Title", "Open Access"):
        out[col] = ""
    return out


def clean_text(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def load_refs() -> pd.DataFrame:
    """Resolved cited works with a short label ('Moustafa N., 2021')."""
    rows = []
    for x in open(DATA / "raw" / "openalex_refs.jsonl", encoding="utf-8"):
        w = json.loads(x)
        au = w.get("authorships") or []
        first = short_name(((au[0].get("author") or {}).get("display_name") or "")) if au else "Anonymous"
        src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or ""
        rows.append({"id": w["id"].rsplit("/", 1)[-1], "year": w.get("publication_year"),
                     "title": w.get("title") or "", "source": src, "doi": w.get("doi"),
                     "first_author": first, "label": f"{first}, {w.get('publication_year')}",
                     "local_citations": w.get("local_citations", 0)})
    return pd.DataFrame(rows)
