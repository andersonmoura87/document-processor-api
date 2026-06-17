from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_client
from app.core.security import hash_password
from app.db.models import Client, Document
from app.db.session import get_db
from app.schemas.client import ClientCreate, ClientResponse, ClientUpdate, ClientWithDocumentCount

router = APIRouter(prefix="/clients", tags=["Clients"])


# ── Helpers ──────────────────────────────────────────────────────────────────

def _get_or_404(db: Session, client_id: UUID) -> Client:
    client = db.get(Client, client_id)
    if not client:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found.")
    return client


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/", response_model=ClientResponse, status_code=status.HTTP_201_CREATED)
def create_client(payload: ClientCreate, db: Session = Depends(get_db)):
    """Create a new client. Email must be unique."""
    existing = db.scalar(select(Client).where(Client.email == payload.email))
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Email '{payload.email}' is already registered.",
        )
    client = Client(
        name=payload.name,
        email=payload.email,
        hashed_password=hash_password(payload.password) if payload.password else None,
    )
    db.add(client)
    db.commit()
    db.refresh(client)
    return client


@router.get("/", response_model=List[ClientWithDocumentCount])
def list_clients(db: Session = Depends(get_db)):
    """List all clients with their document count."""
    rows = db.execute(
        select(Client, func.count(Document.id).label("document_count"))
        .outerjoin(Document, Document.client_id == Client.id)
        .group_by(Client.id)
        .order_by(Client.created_at.desc())
    ).all()

    result = []
    for client, count in rows:
        data = ClientWithDocumentCount(
            id=client.id,
            name=client.name,
            email=client.email,
            created_at=client.created_at,
            document_count=count,
        )
        result.append(data)
    return result


@router.get("/{client_id}", response_model=ClientWithDocumentCount)
def get_client(client_id: UUID, db: Session = Depends(get_db)):
    """Retrieve a single client by ID."""
    client = _get_or_404(db, client_id)
    count = db.scalar(
        select(func.count(Document.id)).where(Document.client_id == client_id)
    ) or 0
    return ClientWithDocumentCount(**ClientResponse.model_validate(client).model_dump(), document_count=count)


@router.patch("/{client_id}", response_model=ClientResponse)
def update_client(
    client_id: UUID,
    payload: ClientUpdate,
    db: Session = Depends(get_db),
    _current: Client = Depends(get_current_client),
):
    """Update client fields. Requires authentication."""
    client = _get_or_404(db, client_id)

    if payload.name is not None:
        client.name = payload.name
    if payload.email is not None:
        # ensure uniqueness
        conflict = db.scalar(
            select(Client).where(Client.email == payload.email, Client.id != client_id)
        )
        if conflict:
            raise HTTPException(status_code=409, detail="Email already taken.")
        client.email = payload.email
    if payload.password is not None:
        client.hashed_password = hash_password(payload.password)

    db.commit()
    db.refresh(client)
    return client


@router.delete("/{client_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_client(
    client_id: UUID,
    db: Session = Depends(get_db),
    _current: Client = Depends(get_current_client),
):
    """Delete a client and all their documents. Requires authentication."""
    client = _get_or_404(db, client_id)
    db.delete(client)
    db.commit()
