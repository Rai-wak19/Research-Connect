import logging
import re
from typing import Any, Dict, List, Optional
import httpx

logger = logging.getLogger(__name__)

_TAG_RE = re.compile(r"<[^>]+>")


def _strip_jats(text: Optional[str]) -> Optional[str]:
    if not text:
        return None
    cleaned = _TAG_RE.sub(" ", text)
    return " ".join(cleaned.split()).strip() or None


class CrossrefClient:
    BASE_URL = "https://api.crossref.org/works"

    def __init__(self, mailto: str = ""):
        self.mailto = mailto.strip()

    async def search_works(
        self,
        query: str,
        limit: int = 10,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        author: Optional[str] = None,
        publication_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        params: Dict[str, Any] = {
            "rows": min(max(limit, 1), 20),
        }
        if self.mailto:
            params["mailto"] = self.mailto

        q = query.strip()
        if q:
            params["query"] = q
        if author:
            params["query.author"] = author.strip()

        filters: List[str] = []
        if year_from:
            filters.append(f"from-pub-date:{year_from}-01-01")
        if year_to:
            filters.append(f"until-pub-date:{year_to}-12-31")
        if publication_type:
            filters.append(f"type:{publication_type.lower()}")
        if filters:
            params["filter"] = ",".join(filters)

        headers = {"User-Agent": f"ResearchConnectAI/1.0 (mailto:{self.mailto or 'support@researchconnect.local'})"}
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(self.BASE_URL, params=params, headers=headers)
            if resp.status_code != 200:
                logger.warning("Crossref returned status %s", resp.status_code)
                return []
            items = (resp.json().get("message") or {}).get("items") or []
        except httpx.HTTPError as exc:
            logger.warning("Crossref request failed: %s", type(exc).__name__)
            return []

        results: List[Dict[str, Any]] = []
        for item in items:
            parsed = self._normalize_item(item)
            if parsed:
                results.append(parsed)
        return results

    def _normalize_item(self, item: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        titles = item.get("title") or []
        title = titles[0].strip() if titles and isinstance(titles[0], str) else ""
        doi = (item.get("DOI") or "").strip()
        if not title or not doi:
            return None

        date_parts = (
            (item.get("published-print") or {}).get("date-parts")
            or (item.get("published-online") or {}).get("date-parts")
            or (item.get("issued") or {}).get("date-parts")
            or []
        )
        year = None
        pub_date = None
        if date_parts and isinstance(date_parts[0], list) and date_parts[0]:
            parts = date_parts[0]
            year = int(parts[0]) if isinstance(parts[0], int) else None
            pub_date = "-".join(str(p).zfill(2) for p in parts[:3])

        container = item.get("container-title") or []
        venue = container[0].strip() if container else None

        authors = []
        for idx, au in enumerate(item.get("author") or []):
            given = (au.get("given") or "").strip()
            family = (au.get("family") or "").strip()
            full_name = f"{given} {family}".strip() or (au.get("name") or "").strip()
            if not full_name:
                continue
            affs = au.get("affiliation") or []
            inst = affs[0].get("name") if affs and isinstance(affs[0], dict) else None
            authors.append(
                {
                    "author_name": full_name,
                    "external_author_id": None,
                    "orcid": au.get("ORCID"),
                    "institution": inst,
                    "position": idx,
                }
            )

        links = item.get("link") or []
        oa_url = None
        for link in links:
            if isinstance(link, dict) and link.get("URL"):
                oa_url = link["URL"]
                break

        licenses = item.get("license") or []
        is_oa = bool(licenses) and bool(oa_url)

        refs = []
        for ref in (item.get("reference") or [])[:25]:
            if isinstance(ref, dict) and ref.get("DOI"):
                refs.append(ref["DOI"])

        return {
            "external_id": doi,
            "source": "crossref",
            "doi": doi,
            "title": title,
            "abstract": _strip_jats(item.get("abstract")),
            "publication_year": year,
            "publication_date": pub_date,
            "venue": venue,
            "publication_type": item.get("type"),
            "fields_of_study": list(item.get("subject") or [])[:6],
            "citation_count": int(item.get("is-referenced-by-count") or 0),
            "is_open_access": is_oa,
            "open_access_url": oa_url if is_oa else None,
            "source_url": item.get("URL") or f"https://doi.org/{doi}",
            "referenced_dois": refs,
            "authors": authors,
            "raw_metadata": {"publisher": item.get("publisher"), "type": item.get("type")},
        }

