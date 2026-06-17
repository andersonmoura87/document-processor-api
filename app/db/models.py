import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Column, String, Text, DateTime, ForeignKey, Enum as SAEnum, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Client(Base):
    """Represents a registered client that owns documents."""

    __tablename__ = "clients"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False, unique=True, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    # Auth fields (optional JWT support)
    hashed_password = Column(String(255), nullable=True)

    # 1:N relationship - one client can have many documents
    documents = relationship("Document", back_populates="client", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Client id={self.id} email={self.email}>"


class Document(Base):
    """Represents a processed document (PDF or web page) owned by a client."""

    __tablename__ = "documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    client_id = Column(
        UUID(as_uuid=True), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title = Column(String(512), nullable=False)
    content = Column(Text, nullable=False)
    source_type = Column(SAEnum("pdf", "url", name="source_type_enum"), nullable=False)
    source_path = Column(String(1024), nullable=False)  # filename or URL
    processed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    # Relationship back to client
    client = relationship("Client", back_populates="documents")

    def __repr__(self) -> str:
        return f"<Document id={self.id} title={self.title[:30]!r}>"
