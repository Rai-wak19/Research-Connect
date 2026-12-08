from collections import Counter
from typing import Any, Dict, List, Optional, Set
from uuid import UUID
import networkx as nx
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, selectinload

from app.database.models.paper import Paper, SavedPaper
from app.database.models.project import ProjectPaper
from app.schemas.research import GraphEdgeOut, GraphNodeOut, KnowledgeGraphOut


def build_research_knowledge_graph(
    db: Session,
    user_id: UUID,
    topic_filter: Optional[str] = None,
    project_id: Optional[UUID] = None,
    limit: int = 25,
) -> KnowledgeGraphOut:
    """
    Constructs a grounded research relationship graph using NetworkX from actual stored paper metadata.
    - Direct metadata edges (is_inferred=False): authored_by, covers_topic, affiliated_with, cites (via DOI/OpenAlex ID match)
    - Explicit inferred edges (is_inferred=True): shared_topic_pair only when two papers share >= 2 fields of study.
    """
    papers: List[Paper] = []
    if project_id is not None:
        papers = list(
            db.scalars(
                select(Paper)
                .join(ProjectPaper, ProjectPaper.paper_id == Paper.id)
                .options(selectinload(Paper.authors))
                .where(ProjectPaper.project_id == project_id)
                .limit(limit)
            ).all()
        )
    else:
        saved = list(
            db.scalars(
                select(Paper)
                .join(SavedPaper, SavedPaper.paper_id == Paper.id)
                .options(selectinload(Paper.authors))
                .where(SavedPaper.user_id == user_id)
                .order_by(desc(SavedPaper.saved_at))
                .limit(limit)
            ).all()
        )
        papers.extend(saved)
        if len(papers) < limit:
            seen_ids = {p.id for p in papers}
            extra = list(
                db.scalars(
                    select(Paper)
                    .options(selectinload(Paper.authors))
                    .order_by(desc(Paper.citation_count))
                    .limit(limit * 2)
                ).all()
            )
            for p in extra:
                if p.id not in seen_ids and len(papers) < limit:
                    papers.append(p)
                    seen_ids.add(p.id)

    if topic_filter:
        tf = topic_filter.strip().lower()
        papers = [
            p
            for p in papers
            if tf in p.title.lower()
            or tf in (p.abstract or "").lower()
            or any(tf in f.lower() for f in (p.fields_of_study or []))
        ]

    G = nx.Graph()
    paper_ref_lookup: Dict[str, str] = {}

    for p in papers:
        pid = f"paper:{p.id}"
        G.add_node(
            pid,
            label=p.title[:80] + ("..." if len(p.title) > 80 else ""),
            node_type="paper",
            metadata={
                "paper_id": str(p.id),
                "title": p.title,
                "year": p.publication_year,
                "citation_count": p.citation_count,
                "doi": p.doi,
                "source": p.source,
                "venue": p.venue,
                "source_url": p.source_url,
            },
        )
        if p.doi:
            paper_ref_lookup[p.doi.lower()] = pid
        if p.external_id:
            paper_ref_lookup[p.external_id.lower()] = pid

        for au in p.authors[:5]:
            aid = f"author:{au.author_name.lower()}"
            if not G.has_node(aid):
                G.add_node(
                    aid,
                    label=au.author_name,
                    node_type="author",
                    metadata={"orcid": au.orcid, "institution": au.institution},
                )
            G.add_edge(pid, aid, relationship="authored_by", is_inferred=False)

            if au.institution:
                iid = f"inst:{au.institution.lower()}"
                if not G.has_node(iid):
                    G.add_node(
                        iid,
                        label=au.institution,
                        node_type="institution",
                        metadata={},
                    )
                G.add_edge(aid, iid, relationship="affiliated_with", is_inferred=False)

        for field in (p.fields_of_study or [])[:4]:
            tid = f"topic:{field.lower()}"
            if not G.has_node(tid):
                G.add_node(tid, label=field, node_type="topic", metadata={})
            G.add_edge(pid, tid, relationship="covers_topic", is_inferred=False)

    # Real citation edges strictly from referenced_dois / OpenAlex IDs present in metadata
    for p in papers:
        src_pid = f"paper:{p.id}"
        for ref in p.referenced_dois or []:
            target_pid = paper_ref_lookup.get(str(ref).lower())
            if target_pid and target_pid != src_pid:
                G.add_edge(src_pid, target_pid, relationship="cites", is_inferred=False)

    # Explicit inferred topic-overlap edges between papers sharing >= 2 topics
    for i in range(len(papers)):
        fields_i: Set[str] = {f.lower() for f in (papers[i].fields_of_study or [])}
        if len(fields_i) < 2:
            continue
        for j in range(i + 1, len(papers)):
            fields_j: Set[str] = {f.lower() for f in (papers[j].fields_of_study or [])}
            u = f"paper:{papers[i].id}"
            v = f"paper:{papers[j].id}"
            if len(fields_i & fields_j) >= 2 and not G.has_edge(u, v):
                G.add_edge(
                    u,
                    v,
                    relationship="similar_topic",
                    is_inferred=True,
                )

    nodes = [
        GraphNodeOut(
            id=node_id,
            label=attrs["label"],
            node_type=attrs["node_type"],
            metadata=attrs.get("metadata", {}),
        )
        for node_id, attrs in G.nodes(data=True)
    ]
    edges = [
        GraphEdgeOut(
            source=u,
            target=v,
            relationship=attrs["relationship"],
            is_inferred=bool(attrs.get("is_inferred", False)),
        )
        for u, v, attrs in G.edges(data=True)
    ]
    type_counts = Counter(n.node_type for n in nodes)

    return KnowledgeGraphOut(
        nodes=nodes,
        edges=edges,
        stats={
            "total_nodes": len(nodes),
            "total_edges": len(edges),
            "papers_count": type_counts.get("paper", 0),
            "authors_count": type_counts.get("author", 0),
            "topics_count": type_counts.get("topic", 0),
            "institutions_count": type_counts.get("institution", 0),
        },
    )