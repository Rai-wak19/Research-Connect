from typing import List, Optional
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database.models.document import DocumentChunk, DocumentQuestion, PaperAnalysis, UploadedDocument
from app.database.models.paper import Paper
from app.integrations.llm_provider import LLMProvider, LLMRequestError, LLMUnavailableError, get_llm_provider
from app.services.notifications.service import log_activity
from app.services.rag.pdf_service import retrieve_relevant_chunks

ANALYZER_SYSTEM_PROMPT = """You are an objective academic research assistant.
Analyze the provided paper text or metadata strictly based on the text given.
CRITICAL RULES:
- Never invent datasets, experiments, metrics, authors, or findings not present in the source text.
- If dataset information or limitations are not explicitly stated, say "Not explicitly stated in the provided text."
- Clearly separate facts explicitly stated in the paper ("paper_stated_facts") from your analytical synthesis ("ai_interpretations").
Return a JSON object with exact keys:
{
  "short_summary": string,
  "detailed_summary": string,
  "research_problem": string,
  "research_objectives": [string],
  "methodology": string,
  "dataset_info": string,
  "main_findings": [string],
  "contributions": [string],
  "limitations": [string],
  "future_directions": [string],
  "keywords": [string],
  "paper_stated_facts": [string],
  "ai_interpretations": [string]
}"""

QA_SYSTEM_PROMPT = """You are a grounded academic paper Q&A assistant.
Answer the user's question ONLY using the provided retrieved excerpts from the paper.
CRITICAL RULES:
- Cite supporting excerpts inline using [Page X, Section: Y] format.
- If the provided excerpts do not contain enough evidence to answer, explicitly state what is missing and do NOT guess or fabricate citations.
Return a JSON object:
{
  "answer": string
}"""


async def analyze_paper_or_document(
    db: Session,
    user_id: UUID,
    document_id: Optional[UUID] = None,
    paper_id: Optional[UUID] = None,
    llm: Optional[LLMProvider] = None,
) -> PaperAnalysis:
    provider = llm or get_llm_provider()
    if not provider.is_available():
        raise LLMUnavailableError(
            "AI Paper Analysis requires a configured LLM provider (set LLM_PROVIDER and LLM_API_KEY). "
            "PDF extraction, search, and document storage remain available."
        )

    source_text = ""
    if document_id is not None:
        doc = db.get(UploadedDocument, document_id)
        if doc is None or (doc.is_private and doc.user_id != user_id):
            raise PermissionError("Document not found or access denied.")
        if doc.extraction_status != "extracted" or not doc.extracted_text:
            raise ValueError(
                doc.extraction_message or "Document text could not be extracted for analysis."
            )
        chunks = list(
            db.scalars(
                select(DocumentChunk)
                .where(DocumentChunk.document_id == doc.id)
                .order_by(DocumentChunk.chunk_index)
            ).all()
        )
        # Send structured representative excerpt within reasonable token budget
        excerpt_parts = []
        total_len = 0
        for ch in chunks:
            block = f"[Page {ch.page_number} | {ch.section_title or 'Section'}]\n{ch.content}"
            if total_len + len(block) > 18000:
                break
            excerpt_parts.append(block)
            total_len += len(block)
        source_text = f"Document Title: {doc.title}\n\n" + "\n\n".join(excerpt_parts)
        paper_id = paper_id or doc.paper_id

    elif paper_id is not None:
        paper = db.scalar(
            select(Paper).options(selectinload(Paper.authors)).where(Paper.id == paper_id)
        )
        if paper is None:
            raise LookupError("Paper not found.")
        if not paper.abstract:
            raise ValueError(
                "This paper record does not include an abstract. Upload the PDF you have permission to use for full analysis."
            )
        authors_str = ", ".join(a.author_name for a in paper.authors) or "Unknown"
        source_text = (
            f"Title: {paper.title}\n"
            f"Authors: {authors_str}\n"
            f"Year: {paper.publication_year or 'Unknown'}\n"
            f"Venue: {paper.venue or 'Unknown'}\n"
            f"Fields: {', '.join(paper.fields_of_study or [])}\n\n"
            f"Abstract:\n{paper.abstract}\n\n"
            "Note: Only metadata and abstract are available; indicate clearly where full-text details are not present."
        )
    else:
        raise ValueError("Provide either document_id or paper_id.")

    data, provider_used, model_used = await provider.generate_json(
        system_prompt=ANALYZER_SYSTEM_PROMPT,
        user_prompt=source_text,
        temperature=0.1,
        max_tokens=2200,
    )

    def _as_list(val) -> List[str]:
        if isinstance(val, list):
            return [str(x).strip() for x in val if str(x).strip()]
        if isinstance(val, str) and val.strip():
            return [val.strip()]
        return []

    analysis = PaperAnalysis(
        user_id=user_id,
        document_id=document_id,
        paper_id=paper_id,
        provider_used=provider_used,
        model_used=model_used,
        short_summary=str(data.get("short_summary") or ""),
        detailed_summary=str(data.get("detailed_summary") or ""),
        research_problem=str(data.get("research_problem") or ""),
        research_objectives=_as_list(data.get("research_objectives")),
        methodology=str(data.get("methodology") or ""),
        dataset_info=str(data.get("dataset_info") or ""),
        main_findings=_as_list(data.get("main_findings")),
        contributions=_as_list(data.get("contributions")),
        limitations=_as_list(data.get("limitations")),
        future_directions=_as_list(data.get("future_directions")),
        keywords=_as_list(data.get("keywords")),
        paper_stated_facts=_as_list(data.get("paper_stated_facts")),
        ai_interpretations=_as_list(data.get("ai_interpretations")),
    )
    db.add(analysis)
    log_activity(
        db,
        user_id=user_id,
        action="analyzed_paper",
        entity_type="document" if document_id else "paper",
        entity_id=str(document_id or paper_id),
        summary="Generated structured AI paper analysis",
    )
    db.commit()
    db.refresh(analysis)
    return analysis


async def answer_document_question(
    db: Session,
    user_id: UUID,
    document_id: UUID,
    question: str,
    llm: Optional[LLMProvider] = None,
) -> DocumentQuestion:
    doc = db.get(UploadedDocument, document_id)
    if doc is None or (doc.is_private and doc.user_id != user_id):
        raise PermissionError("Document not found or access denied.")
    if doc.extraction_status != "extracted":
        raise ValueError(doc.extraction_message or "Document text is not available for Q&A.")

    retrieved = await retrieve_relevant_chunks(db, document_id, question, top_k=5)
    if not retrieved:
        # Critical requirement: never pretend an answer came from a document when no supporting text was retrieved
        qa = DocumentQuestion(
            user_id=user_id,
            document_id=document_id,
            question=question,
            answer=(
                "No supporting passages in this document matched your question. "
                "Try rephrasing with terms that appear in the paper."
            ),
            citations=[],
            provider_used="retrieval_guard",
            model_used="none",
        )
        db.add(qa)
        db.commit()
        db.refresh(qa)
        return qa

    provider = llm or get_llm_provider()
    if not provider.is_available():
        raise LLMUnavailableError(
            "Document Q&A requires a configured LLM provider (LLM_PROVIDER and LLM_API_KEY). "
            "Matching passages were retrieved, but synthesis is unavailable."
        )

    context_blocks = []
    citations = []
    for item in retrieved:
        ch = item.chunk
        sec = ch.section_title or "Section"
        context_blocks.append(f"[Page {ch.page_number}, Section: {sec}]\n{ch.content}")
        citations.append(
            {
                "chunk_id": str(ch.id),
                "page_number": ch.page_number,
                "section_title": ch.section_title,
                "excerpt": ch.content[:320] + ("..." if len(ch.content) > 320 else ""),
                "relevance_score": item.score,
            }
        )

    user_prompt = (
        f"Question: {question}\n\n"
        f"Retrieved Excerpts from '{doc.title}':\n\n" + "\n\n---\n\n".join(context_blocks)
    )
    data, provider_used, model_used = await provider.generate_json(
        system_prompt=QA_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        temperature=0.1,
        max_tokens=1000,
    )
    answer_text = str(data.get("answer") or "").strip()
    if not answer_text:
        raise LLMRequestError("AI provider returned an empty answer.")

    qa = DocumentQuestion(
        user_id=user_id,
        document_id=document_id,
        question=question,
        answer=answer_text,
        citations=citations,
        provider_used=provider_used,
        model_used=model_used,
    )
    db.add(qa)
    db.commit()
    db.refresh(qa)
    return qa

