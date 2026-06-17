import io
from unittest.mock import MagicMock, patch

import pytest

BASE_DOCS = "/api/v1/documents"
BASE_CLIENTS = "/api/v1/clients"


@pytest.fixture
def existing_client(client):
    r = client.post(BASE_CLIENTS + "/", json={"name": "Doc Owner", "email": "owner@example.com"})
    assert r.status_code == 201
    return r.json()


# ── URL Processing ────────────────────────────────────────────────────────────

def test_process_url_success(client, existing_client):
    from app.services.scraper_service import ScrapedDocument

    mock_result = ScrapedDocument(
        title="FastAPI Documentation",
        content="FastAPI is a modern, fast web framework for building APIs with Python.",
        source_path="https://fastapi.tiangolo.com",
    )

    with patch("app.api.routes.documents.scraper_service.scrape") as mock_scrape:
        mock_scrape.return_value = mock_result

        response = client.post(
            BASE_DOCS + "/process-url",
            json={"url": "https://fastapi.tiangolo.com", "client_id": existing_client["id"]},
        )

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "FastAPI Documentation"
    assert data["source_type"] == "url"
    assert data["client_id"] == existing_client["id"]


def test_process_url_invalid_client(client):
    with patch("app.api.routes.documents.scraper_service.scrape"):
        response = client.post(
            BASE_DOCS + "/process-url",
            json={
                "url": "https://example.com",
                "client_id": "00000000-0000-0000-0000-000000000000",
            },
        )
    assert response.status_code == 404


def test_process_url_scraper_error(client, existing_client):
    with patch("app.api.routes.documents.scraper_service.scrape") as mock_scrape:
        mock_scrape.side_effect = ValueError("Could not reach URL")
        response = client.post(
            BASE_DOCS + "/process-url",
            json={"url": "https://unreachable.invalid", "client_id": existing_client["id"]},
        )
    assert response.status_code == 422


# ── PDF Upload ────────────────────────────────────────────────────────────────

def test_upload_pdf_success(client, existing_client):
    from app.services.pdf_service import ExtractedDocument

    mock_result = ExtractedDocument(
        title="Sample Report",
        content="This is the extracted text from the sample PDF file.",
        source_path="/tmp/uploads/abc123_sample.pdf",
    )

    with patch("app.api.routes.documents.pdf_service.extract") as mock_extract:
        mock_extract.return_value = mock_result

        fake_pdf = io.BytesIO(b"%PDF-1.4 fake content")
        response = client.post(
            BASE_DOCS + "/upload-pdf",
            data={"client_id": existing_client["id"]},
            files={"file": ("sample.pdf", fake_pdf, "application/pdf")},
        )

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Sample Report"
    assert data["source_type"] == "pdf"
    assert data["client_id"] == existing_client["id"]


def test_upload_pdf_invalid_client(client):
    with patch("app.api.routes.documents.pdf_service.extract"):
        fake_pdf = io.BytesIO(b"%PDF fake")
        response = client.post(
            BASE_DOCS + "/upload-pdf",
            data={"client_id": "00000000-0000-0000-0000-000000000000"},
            files={"file": ("test.pdf", fake_pdf, "application/pdf")},
        )
    assert response.status_code == 404


# ── Queries ───────────────────────────────────────────────────────────────────

def test_list_documents_by_client(client, existing_client):
    response = client.get(f"{BASE_DOCS}/client/{existing_client['id']}")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_list_documents_client_not_found(client):
    response = client.get(f"{BASE_DOCS}/client/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404


def test_get_document_not_found(client):
    response = client.get(f"{BASE_DOCS}/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404


# ── Unit: PDF Service ─────────────────────────────────────────────────────────

def test_pdf_service_rejects_non_pdf():
    from app.services.pdf_service import pdf_service

    with pytest.raises(ValueError, match="Only PDF files"):
        pdf_service.validate("file.txt", b"some content")


def test_pdf_service_rejects_oversized():
    from app.services.pdf_service import pdf_service

    big_bytes = b"x" * (pdf_service.MAX_BYTES + 1)
    with pytest.raises(ValueError, match="maximum allowed size"):
        pdf_service.validate("big.pdf", big_bytes)


# ── Unit: Scraper Service ─────────────────────────────────────────────────────

def test_scraper_extracts_og_title():
    from bs4 import BeautifulSoup
    from app.services.scraper_service import scraper_service

    html = '<html><head><meta property="og:title" content="OG Title"/></head><body></body></html>'
    soup = BeautifulSoup(html, "html.parser")
    assert scraper_service._extract_title(soup, "https://x.com") == "OG Title"


def test_scraper_falls_back_to_title_tag():
    from bs4 import BeautifulSoup
    from app.services.scraper_service import scraper_service

    html = "<html><head><title>Page Title</title></head><body></body></html>"
    soup = BeautifulSoup(html, "html.parser")
    assert scraper_service._extract_title(soup, "https://x.com") == "Page Title"
