from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, selectinload

from app.core.dependencies import get_current_user
from app.core.rate_limit import limiter
from app.database.models.document import DocumentQuestion, PaperAnalysis, UploadedDocument
from app.database.models.user import Profile
from app.database.session import get_db
from app.integrations.llm_provider import LLMRequestError, LLMUnavailableError
from app.integrations.supabase_storage import StorageService
from app.schemas.common import MessageResponse
from app.schemas.document import (
    AnalyzePaperRequest,
    AskDocumentRequest,
    DocumentQuestionOut,
    PaperAnalysisOut,
    UploadedDocumentOut,
)
from app.services.analysis.paper_analyzer import analyze_paper_or_document, answer_document_question
from app.services.rag.pdf_service import process_pdf_upload

router = APIRouter(prefix="/documents", tags=["documents"])


def _doc_to_out(doc: UploadedDocument) -> UploadedDocumentOut:
    return UploadedDocumentOut(
        id=doc.id,
        paper_id=doc.paper_id,
        title=doc.title,
        filename=doc.filename,
        file_size_bytes=doc.file_size_bytes,
        page_count=doc.page_count,
        extraction_status=doc.extraction_status,
        extraction_message=doc.extraction_message,
        is_private=doc.is_private,
        embeddings_generated=doc.embeddings_generated,
        chunk_count=len(doc.chunks) if doc.chunks is not None else 0,
        created_at=doc.created_at,
        updated_at=doc.updated_at,
    )


def _analysis_to_out(a: PaperAnalysis) -> PaperAnalysisOut:
    return PaperAnalysisOut(
        id=a.id,
        document_id=a.document_id,
        paper_id=a.paper_id,
        provider_used=a.provider_used,
        model_used=a.model_used,
        short_summary=a.short_summary,
        detailed_summary=a.detailed_summary,
        research_problem=a.research_problem,
        research_objectives=a.research_objectives or [],
        methodology=a.methodology,
        dataset_info=a.dataset_info,
        main_findings=a.main_findings or [],
        contributions=a.contributions or [],
        limitations=a.limitations or [],
        future_directions=a.future_directions or [],
        keywords=a.keywords or [],
        paper_stated_facts=a.paper_stated_facts or [],
        ai_interpretations=a.ai_interpretations or [],
        created_at=a.created_at,
    )


@router.get("", response_model=List[UploadedDocumentOut])
def list_my_documents(
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    docs = db.scalars(
        select(UploadedDocument)
        .options(selectinload(UploadedDocument.chunks))
        .where(UploadedDocument.user_id == current_user.id)
        .order_by(desc(UploadedDocument.created_at))
    ).all()
    return [_doc_to_out(d) for d in docs]


@router.post("/upload", response_model=UploadedDocumentOut, status_code=status.HTTP_201_CREATED)
@limiter.limit("15/minute")
async def upload_pdf_document(
    request: Request,
    file: UploadFile = File(...),
    title: Optional[str] = Form(default=None),
    paper_id: Optional[UUID] = Form(default=None),
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    content = await file.read()
    try:
        doc = await process_pdf_upload(
            db=db,
            user_id=current_user.id,
            filename=file.filename or "paper.pdf",
            content=content,
            content_type=file.content_type,
            title=title,
            paper_id=paper_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    loaded = db.scalar(
        select(UploadedDocument)
        .options(selectinload(UploadedDocument.chunks))
        .where(UploadedDocument.id == doc.id)
    )
    return _doc_to_out(loaded)


@router.get("/{document_id}", response_model=UploadedDocumentOut)
def get_document(
    document_id: UUID,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.scalar(
        select(UploadedDocument)
        .options(selectinload(UploadedDocument.chunks))
        .where(UploadedDocument.id == document_id)
    )
    if doc is None or (doc.is_private and doc.user_id != current_user.id):
        raise HTTPException(status_code=404, detail="Document not found")
    return _doc_to_out(doc)


@router.delete("/{document_id}", response_model=MessageResponse)
def delete_document(
    document_id: UUID,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.get(UploadedDocument, document_id)
    if doc is None or doc.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Document not found")
    StorageService().delete_private_document(doc.storage_path)
    db.delete(doc)
    db.commit()
    return MessageResponse(message="Document deleted")


@router.post("/analyze", response_model=PaperAnalysisOut)
@limiter.limit("20/minute")
async def analyze_paper(
    request: Request,
    payload: AnalyzePaperRequest,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        analysis = await analyze_paper_or_document(
            db=db,
            user_id=current_user.id,
            document_id=payload.document_id,
            paper_id=payload.paper_id,
        )
        return _analysis_to_out(analysis)
    except LLMUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except LLMRequestError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/{document_id}/analyses", response_model=List[PaperAnalysisOut])
def get_document_analyses(
    document_id: UUID,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.get(UploadedDocument, document_id)
    if doc is None or (doc.is_private and doc.user_id != current_user.id):
        raise HTTPException(status_code=404, detail="Document not found")
    rows = db.scalars(
        select(PaperAnalysis)
        .where(PaperAnalysis.document_id == document_id, PaperAnalysis.user_id == current_user.id)
        .order_by(desc(PaperAnalysis.created_at))
    ).all()
    return [_analysis_to_out(a) for a in rows]


@router.post("/{document_id}/ask", response_model=DocumentQuestionOut)
@limiter.limit("25/minute")
async def ask_document(
    request: Request,
    document_id: UUID,
    payload: AskDocumentRequest,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        qa = await answer_document_question(
            db=db,
            user_id=current_user.id,
            document_id=document_id,
            question=payload.question,
        )
        return DocumentQuestionOut(
            id=qa.id,
            document_id=qa.document_id,
            question=qa.question,
            answer=qa.answer,
            citations=qa.citations or [],
            provider_used=qa.provider_used,
            model_used=qa.model_used,
            created_at=qa.created_at,
        )
    except LLMUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except LLMRequestError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/{document_id}/questions", response_model=List[DocumentQuestionOut])
def list_document_questions(
    document_id: UUID,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.get(UploadedDocument, document_id)
    if doc is None or (doc.is_private and doc.user_id != current_user.id):
        raise HTTPException(status_code=404, detail="Document not found")
    rows = db.scalars(
        select(DocumentQuestion)
        .where(DocumentQuestion.document_id == document_id, DocumentQuestion.user_id == current_user.id)
        .order_by(desc(DocumentQuestion.created_at))
    ).all()
    return [
        DocumentQuestionOut(
            id=qa.id,
            document_id=qa.document_id,
            question=qa.question,
            answer=qa.answer,
            citations=qa.citations or [],
            provider_used=qa.provider_used,
            model_used=qa.model_used,
            created_at=qa.created_at,
        )
        for qa in rows
    ]

