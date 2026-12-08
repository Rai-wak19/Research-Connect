import re
from typing import List, Tuple
from app.database.models.paper import Paper


def _format_authors_apa(names: List[str]) -> str:
    if not names:
        return "Unknown Author"
    formatted = []
    for name in names[:20]:
        parts = name.strip().split()
        if len(parts) >= 2:
            last = parts[-1]
            initials = " ".join(f"{p[0].upper()}." for p in parts[:-1] if p)
            formatted.append(f"{last}, {initials}")
        else:
            formatted.append(name)
    if len(formatted) == 1:
        return formatted[0]
    if len(formatted) == 2:
        return f"{formatted[0]}, & {formatted[1]}"
    return ", ".join(formatted[:-1]) + f", & {formatted[-1]}"


def _format_authors_ieee(names: List[str]) -> str:
    if not names:
        return "Unknown Author"
    formatted = []
    for name in names[:6]:
        parts = name.strip().split()
        if len(parts) >= 2:
            initials = " ".join(f"{p[0].upper()}." for p in parts[:-1] if p)
            formatted.append(f"{initials} {parts[-1]}")
        else:
            formatted.append(name)
    if len(names) > 6:
        return f"{formatted[0]} et al."
    if len(formatted) == 1:
        return formatted[0]
    if len(formatted) == 2:
        return f"{formatted[0]} and {formatted[1]}"
    return ", ".join(formatted[:-1]) + f", and {formatted[-1]}"


def format_citation(paper: Paper, fmt: str) -> Tuple[str, List[str]]:
    missing: List[str] = []
    author_names = [a.author_name for a in paper.authors]
    if not author_names:
        missing.append("authors")
    year = str(paper.publication_year) if paper.publication_year else "n.d."
    if not paper.publication_year:
        missing.append("publication_year")
    venue = paper.venue or ""
    if not venue:
        missing.append("venue")
    doi = paper.doi or ""
    if not doi:
        missing.append("doi")

    fmt_lower = fmt.lower()
    if fmt_lower == "apa":
        authors_str = _format_authors_apa(author_names)
        venue_part = f" *{venue}*." if venue else ""
        doi_part = f" https://doi.org/{doi}" if doi else (f" {paper.source_url}" if paper.source_url else "")
        citation = f"{authors_str} ({year}). {paper.title}.{venue_part}{doi_part}".strip()
        return citation, missing

    if fmt_lower == "ieee":
        authors_str = _format_authors_ieee(author_names)
        venue_part = f" *{venue}*," if venue else ""
        year_part = f" {year}." if paper.publication_year else " [Date unknown]."
        doi_part = f" doi: {doi}." if doi else ""
        citation = f'{authors_str}, "{paper.title},"{venue_part}{year_part}{doi_part}'.strip()
        return citation, missing

    # BibTeX
    first_author_last = "unknown"
    if author_names:
        first_author_last = re.sub(r"[^a-zA-Z0-9]", "", author_names[0].split()[-1].lower()) or "author"
    key = f"{first_author_last}{year if year != 'n.d.' else 'nd'}"
    entry_type = "article" if (paper.publication_type or "").lower() in {"article", "journal-article"} else "misc"
    bib_authors = " and ".join(author_names) if author_names else "Unknown"
    lines = [
        f"@{entry_type}{{{key},",
        f"  title = {{{paper.title}}},",
        f"  author = {{{bib_authors}}},",
    ]
    if paper.publication_year:
        lines.append(f"  year = {{{paper.publication_year}}},")
    if venue:
        field_name = "journal" if entry_type == "article" else "booktitle"
        lines.append(f"  {field_name} = {{{venue}}},")
    if doi:
        lines.append(f"  doi = {{{doi}}},")
    if paper.source_url:
        lines.append(f"  url = {{{paper.source_url}}},")
    lines.append("}")
    return "\n".join(lines), missing

