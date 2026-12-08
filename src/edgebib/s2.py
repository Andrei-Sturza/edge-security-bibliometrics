"""Minimal Semantic Scholar Academic Graph client (bulk search) with retry.

An API key is optional; set S2_API_KEY to use one. Without a key the shared
rate limit applies, so the client waits and retries on HTTP 429.
"""

from __future__ import annotations

import os
import random
import time

import requests

BULK = "https://api.semanticscholar.org/graph/v1/paper/search/bulk"
FIELDS = ",".join([
    "paperId", "externalIds", "title", "abstract", "year", "publicationDate",
    "venue", "publicationVenue", "journal", "publicationTypes", "authors",
    "citationCount", "referenceCount", "s2FieldsOfStudy",
])


def _get(url: str, params: dict, max_tries: int = 80) -> dict:
    headers = {"User-Agent": "edgebib/1.0 (student bibliometric study)"}
    if os.environ.get("S2_API_KEY"):
        headers["x-api-key"] = os.environ["S2_API_KEY"]
    wait = 3.0
    for attempt in range(max_tries):
        r = requests.get(url, params=params, headers=headers, timeout=60)
        if r.status_code == 200:
            return r.json()
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(wait + random.uniform(0, 2))
            wait = min(wait * 1.5, 30)
            continue
        r.raise_for_status()
    raise RuntimeError(f"Semantic Scholar did not answer after {max_tries} tries: {params}")


def count(query: str, years: str, publication_types: str | None = None) -> int:
    """Number of records the bulk endpoint reports for a query."""
    params = {"query": query, "year": years, "fields": "paperId"}
    if publication_types:
        params["publicationTypes"] = publication_types
    return int(_get(BULK, params).get("total", 0))


def search(query: str, years: str, fields: str = FIELDS, pause: float = 1.2):
    """Yield every record of a bulk search (1,000 per page, token paging)."""
    params = {"query": query, "year": years, "fields": fields}
    while True:
        page = _get(BULK, params)
        yield from page.get("data", [])
        token = page.get("token")
        if not token:
            break
        params["token"] = token
        time.sleep(pause)
