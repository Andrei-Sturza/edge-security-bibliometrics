"""OpenAlex client used to enrich the Semantic Scholar corpus.

Semantic Scholar gives citations, author ids and abstracts, but almost no
affiliations, no countries, no author keywords and no reference lists that
bibliometrix can use. OpenAlex (CC0 data) supplies these, matched by DOI and,
for records without a DOI, by exact normalised title and year.
"""

from __future__ import annotations

import os
import random
import time

import requests

API = "https://api.openalex.org/works"
SELECT = ",".join([
    "id", "doi", "title", "publication_year", "type", "language", "cited_by_count",
    "authorships", "referenced_works", "keywords", "topics", "primary_location",
    "corresponding_author_ids", "corresponding_institution_ids",
])
REF_SELECT = "id,doi,title,publication_year,authorships,primary_location,type"


def _params(extra: dict) -> dict:
    p = dict(extra)
    if os.environ.get("OPENALEX_API_KEY"):
        p["api_key"] = os.environ["OPENALEX_API_KEY"]
    if os.environ.get("OPENALEX_MAILTO"):
        p["mailto"] = os.environ["OPENALEX_MAILTO"]
    return p


def get(params: dict, max_tries: int = 10) -> dict:
    wait = 2.0
    for _ in range(max_tries):
        r = requests.get(API, params=_params(params), timeout=90)
        if r.status_code == 200:
            return r.json()
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(wait + random.uniform(0, 1))
            wait = min(wait * 1.6, 30)
            continue
        r.raise_for_status()
    raise RuntimeError(f"OpenAlex did not answer: {params}")


def by_dois(dois: list[str], select: str = SELECT, chunk: int = 50):
    """Yield works for a list of bare DOIs (10.xxxx/...), 50 per request."""
    for i in range(0, len(dois), chunk):
        part = dois[i:i + chunk]
        res = get({"filter": "doi:" + "|".join(part), "select": select, "per-page": 100})
        yield from res.get("results", [])
        time.sleep(0.15)


def by_ids(ids: list[str], select: str = REF_SELECT, chunk: int = 50):
    """Yield works for a list of OpenAlex ids (W123...), 50 per request."""
    for i in range(0, len(ids), chunk):
        part = [x.rsplit("/", 1)[-1] for x in ids[i:i + chunk]]
        res = get({"filter": "openalex:" + "|".join(part), "select": select, "per-page": 100})
        yield from res.get("results", [])
        time.sleep(0.15)


def by_title(title: str, select: str = SELECT) -> list[dict]:
    clean = "".join(c if c.isalnum() or c.isspace() else " " for c in title)
    res = get({"filter": f"title.search:{clean[:250]}", "select": select, "per-page": 5})
    return res.get("results", [])


def bare_doi(doi: str | None) -> str | None:
    if not doi:
        return None
    d = doi.lower().strip()
    for p in ("https://doi.org/", "http://doi.org/", "doi:"):
        if d.startswith(p):
            d = d[len(p):]
    return d
