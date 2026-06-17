from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Client, Document
from app.db.session import get_db
from app.schemas.document import DocumentResponse, DocumentSummary, UrlProcessRequest
from app.services.pdf_service import pdf_service
from app.services.scraper_service import scraper_service

router = APIRouter(prefix="/documents", tags=["Documents"])


def _get_client_or_404(db: Session, client_id: UUID) -> Client:
    client = db.get(Client, client_id)
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Client '{client_id}' not found.",
        )
    return client


# ── Upload PDF ────────────────────────────────────────────────────────────────

@router.post("/upload-pdf", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_pdf(
    client_id: UUID = Form(..., description="UUID of the client that owns this document"),
    file: UploadFile = File(..., description="PDF file to process"),
    db: Session = Depends(get_db),
):
    """
    Upload a PDF file, extract its title and text content,
    and associate the resulting document with an existing client.
    """
    _get_client_or_404(db, client_id)

    file_bytes = await file.read()
    try:
        extracted = pdf_service.extract(file.filename or "upload.pdf", file_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))

    document = Document(
        client_id=client_id,
        title=extracted.title,
        content=extracted.content,
        source_type="pdf",
        source_path=extracted.source_path,
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


# ── Process URL ───────────────────────────────────────────────────────────────

@router.post("/process-url", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def process_url(payload: UrlProcessRequest, db: Session = Depends(get_db)):
    """
    Receive a URL, scrape the page content,
    and associate the resulting document with an existing client.
    """
    _get_client_or_404(db, payload.client_id)

    try:
        scraped = await scraper_service.scrape(str(payload.url))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))

    document = Document(
        client_id=payload.client_id,
        title=scraped.title,
        content=scraped.content,
        source_type="url",
        source_path=scraped.source_path,
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


# ── Queries ───────────────────────────────────────────────────────────────────

@router.get("/client/{client_id}", response_model=List[DocumentSummary])
def list_documents_by_client(client_id: UUID, db: Session = Depends(get_db)):
    """List all documents belonging to a specific client."""
    _get_client_or_404(db, client_id)
    documents = db.scalars(
        select(Document)
        .where(Document.client_id == client_id)
        .order_by(Document.processed_at.desc())
    ).all()
    return documents


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(document_id: UUID, db: Session = Depends(get_db)):
    """Retrieve the full content of a single document."""
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    return document


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: UUID, db: Session = Depends(get_db)):
    """Delete a document by ID."""
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    db.delete(document)
    db.commit()
