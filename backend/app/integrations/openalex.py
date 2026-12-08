import logging
from typing import Any, Dict, List, Optional
import httpx

logger = logging.getLogger(__name__)


def _reconstruct_inverted_abstract(inverted_index: Optional[Dict[str, List[int]]]) -> Optional[str]:
    if not inverted_index or not isinstance(inverted_index, dict):
        return None
    words_by_pos: Dict[int, str] = {}
    for word, positions in inverted_index.items():
        if not isinstance(positions, list):
            continue
        for pos in positions:
            if isinstance(pos, int):
                words_by_pos[pos] = word
    if not words_by_pos:
        return None
    max_pos = max(words_by_pos.keys())
    return " ".join(words_by_pos.get(i, "") for i in range(max_pos + 1)).strip()


def _clean_doi(raw_doi: Optional[str]) -> Optional[str]:
    if not raw_doi:
        return None
    doi = raw_doi.strip()
    for prefix in ("https://doi.org/", "http://doi.org/", "doi:"):
        if doi.lower().startswith(prefix):
            doi = doi[len(prefix):]
    return doi.strip() or None


class OpenAlexClient:
    BASE_URL = "https://api.openalex.org/works"

    def __init__(self, mailto: str = ""):
        self.mailto = mailto.strip()

    async def search_works(
        self,
        query: str,
        limit: int = 15,
        page: int = 1,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        author: Optional[str] = None,
        open_access_only: bool = False,
        publication_type: Optional[str] = None,
        sort: str = "relevance",
    ) -> List[Dict[str, Any]]:
        params: Dict[str, Any] = {
            "per-page": min(max(limit, 1), 25),
            "page": max(page, 1),
        }
        if self.mailto:
            params["mailto"] = self.mailto

        filters: List[str] = []
        q = query.strip()
        # Handle DOI lookup directly if query looks like a DOI
        if q.lower().startswith("10.") or "doi.org/" in q.lower():
            doi = _clean_doi(q)
            if doi:
                filters.append(f"doi:https://doi.org/{doi}")
        elif q:
            params["search"] = q

        if year_from and year_to:
            filters.append(f"publication_year:{year_from}-{year_to}")
        elif year_from:
            filters.append(f"publication_year:>{year_from - 1}")
        elif year_to:
            filters.append(f"publication_year:<{year_to + 1}")

        if open_access_only:
            filters.append("is_oa:true")
        if publication_type:
            filters.append(f"type:{publication_type.lower()}")
        if author:
            filters.append(f"raw_author_name.search:{author.strip()}")

        if filters:
            params["filter"] = ",".join(filters)

        if sort == "citations":
            params["sort"] = "cited_by_count:desc"
        elif sort == "newest":
            params["sort"] = "publication_date:desc"
        elif "search" in params:
            params["sort"] = "relevance_score:desc"

        headers = {"User-Agent": f"ResearchConnectAI/1.0 (mailto:{self.mailto or 'support@researchconnect.local'})"}
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(self.BASE_URL, params=params, headers=headers)
            if resp.status_code != 200:
                logger.warning("OpenAlex returned status %s", resp.status_code)
                return []
            data = resp.json()
        except httpx.HTTPError as exc:
            logger.warning("OpenAlex request failed: %s", type(exc).__name__)
            return []

        results: List[Dict[str, Any]] = []
        for work in data.get("results", []):
            parsed = self._normalize_work(work)
            if parsed:
                results.append(parsed)
        return results

    def _normalize_work(self, work: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        title = (work.get("title") or "").strip()
        if not title:
            return None

        ext_id = (work.get("id") or "").replace("https://openalex.org/", "")
        if not ext_id:
            return None

        doi = _clean_doi(work.get("doi"))
        abstract = _reconstruct_inverted_abstract(work.get("abstract_inverted_index"))
        primary_loc = work.get("primary_location") or {}
        source_obj = primary_loc.get("source") or {}
        venue = source_obj.get("display_name")

        oa = work.get("open_access") or {}
        is_oa = bool(oa.get("is_oa"))
        oa_url = oa.get("oa_url") or primary_loc.get("pdf_url") or primary_loc.get("landing_page_url")

        authors = []
        for idx, authorship in enumerate(work.get("authorships") or []):
            author_obj = authorship.get("author") or {}
            name = (author_obj.get("display_name") or "").strip()
            if not name:
                continue
            insts = authorship.get("institutions") or []
            inst_name = insts[0].get("display_name") if insts else None
            authors.append(
                {
                    "author_name": name,
                    "external_author_id": (author_obj.get("id") or "").replace("https://openalex.org/", "") or None,
                    "orcid": author_obj.get("orcid"),
                    "institution": inst_name,
                    "position": idx,
                }
            )

        fields = []
        for concept in (work.get("concepts") or [])[:6]:
            cname = concept.get("display_name")
            if cname and cname not in fields:
                fields.append(cname)
        if not fields:
            topic = (work.get("primary_topic") or {}).get("display_name")
            if topic:
                fields.append(topic)

        referenced = []
        for ref in (work.get("referenced_works") or [])[:25]:
            if isinstance(ref, str):
                referenced.append(ref.replace("https://openalex.org/", ""))

        return {
            "external_id": ext_id,
            "source": "openalex",
            "doi": doi,
            "title": title,
            "abstract": abstract,
            "publication_year": work.get("publication_year"),
            "publication_date": work.get("publication_date"),
            "venue": venue,
            "publication_type": work.get("type"),
            "fields_of_study": fields,
            "citation_count": int(work.get("cited_by_count") or 0),
            "is_open_access": is_oa,
            "open_access_url": oa_url,
            "source_url": work.get("id") or (f"https://doi.org/{doi}" if doi else None),
            "referenced_dois": referenced,
            "authors": authors,
            "raw_metadata": {"openalex_id": work.get("id"), "type": work.get("type")},
        }

