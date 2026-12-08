import logging
from typing import Any, Dict, List, Optional
import httpx

logger = logging.getLogger(__name__)


class SemanticScholarClient:
    BASE_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
    FIELDS = "paperId,externalIds,title,abstract,year,venue,publicationTypes,fieldsOfStudy,citationCount,isOpenAccess,openAccessPdf,url,authors"

    def __init__(self, api_key: str = ""):
        self.api_key = api_key.strip()

    async def search_works(
        self,
        query: str,
        limit: int = 10,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        open_access_only: bool = False,
    ) -> List[Dict[str, Any]]:
        if not query.strip():
            return []

        params: Dict[str, Any] = {
            "query": query.strip(),
            "limit": min(max(limit, 1), 20),
            "fields": self.FIELDS,
        }
        if year_from and year_to:
            params["year"] = f"{year_from}-{year_to}"
        elif year_from:
            params["year"] = f"{year_from}-"
        elif year_to:
            params["year"] = f"-{year_to}"
        if open_access_only:
            params["openAccessPdf"] = ""

        headers: Dict[str, str] = {"User-Agent": "ResearchConnectAI/1.0"}
        if self.api_key:
            headers["x-api-key"] = self.api_key

        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                resp = await client.get(self.BASE_URL, params=params, headers=headers)
            if resp.status_code == 429:
                logger.info("Semantic Scholar rate limited; skipping gracefully")
                return []
            if resp.status_code != 200:
                logger.warning("Semantic Scholar returned status %s", resp.status_code)
                return []
            items = resp.json().get("data") or []
        except httpx.HTTPError as exc:
            logger.warning("Semantic Scholar request failed: %s", type(exc).__name__)
            return []

        results: List[Dict[str, Any]] = []
        for item in items:
            parsed = self._normalize_item(item)
            if parsed:
                results.append(parsed)
        return results

    def _normalize_item(self, item: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        paper_id = (item.get("paperId") or "").strip()
        title = (item.get("title") or "").strip()
        if not paper_id or not title:
            return None

        ext_ids = item.get("externalIds") or {}
        doi = ext_ids.get("DOI")
        oa_pdf = item.get("openAccessPdf") or {}
        oa_url = oa_pdf.get("url") if isinstance(oa_pdf, dict) else None

        authors = []
        for idx, au in enumerate(item.get("authors") or []):
            name = (au.get("name") or "").strip()
            if not name:
                continue
            authors.append(
                {
                    "author_name": name,
                    "external_author_id": au.get("authorId"),
                    "orcid": None,
                    "institution": None,
                    "position": idx,
                }
            )

        pub_types = item.get("publicationTypes") or []
        pub_type = pub_types[0] if pub_types else None

        return {
            "external_id": paper_id,
            "source": "semantic_scholar",
            "doi": doi,
            "title": title,
            "abstract": item.get("abstract"),
            "publication_year": item.get("year"),
            "publication_date": str(item["year"]) if item.get("year") else None,
            "venue": item.get("venue") or None,
            "publication_type": pub_type,
            "fields_of_study": list(item.get("fieldsOfStudy") or [])[:6],
            "citation_count": int(item.get("citationCount") or 0),
            "is_open_access": bool(item.get("isOpenAccess")),
            "open_access_url": oa_url,
            "source_url": item.get("url"),
            "referenced_dois": [],
            "authors": authors,
            "raw_metadata": {"s2_paper_id": paper_id},
        }

