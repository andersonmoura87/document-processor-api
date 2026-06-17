from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, HttpUrl


class DocumentResponse(BaseModel):
    id: UUID
    client_id: UUID
    title: str
    content: str
    source_type: Literal["pdf", "url"]
    source_path: str
    processed_at: datetime

    model_config = {"from_attributes": True}


class DocumentSummary(BaseModel):
    """Lightweight response used in list endpoints."""

    id: UUID
    client_id: UUID
    title: str
    source_type: Literal["pdf", "url"]
    source_path: str
    processed_at: datetime

    model_config = {"from_attributes": True}


class UrlProcessRequest(BaseModel):
    url: HttpUrl
    client_id: UUID
