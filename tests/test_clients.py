import pytest


BASE = "/api/v1/clients"


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def created_client(client):
    payload = {"name": "João Silva", "email": "joao@example.com", "password": "secret123"}
    response = client.post(BASE + "/", json=payload)
    assert response.status_code == 201
    return response.json()


# ── Create ────────────────────────────────────────────────────────────────────

def test_create_client_success(client):
    payload = {"name": "Maria Souza", "email": "maria@example.com"}
    response = client.post(BASE + "/", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Maria Souza"
    assert data["email"] == "maria@example.com"
    assert "id" in data
    assert "created_at" in data


def test_create_client_duplicate_email(client, created_client):
    payload = {"name": "Outro", "email": created_client["email"]}
    response = client.post(BASE + "/", json=payload)
    assert response.status_code == 409


def test_create_client_invalid_email(client):
    response = client.post(BASE + "/", json={"name": "Test", "email": "not-an-email"})
    assert response.status_code == 422


def test_create_client_blank_name(client):
    response = client.post(BASE + "/", json={"name": "   ", "email": "blank@example.com"})
    assert response.status_code == 422


# ── Read ──────────────────────────────────────────────────────────────────────

def test_list_clients(client, created_client):
    response = client.get(BASE + "/")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    ids = [c["id"] for c in data]
    assert created_client["id"] in ids


def test_list_clients_has_document_count(client, created_client):
    response = client.get(BASE + "/")
    assert response.status_code == 200
    entry = next(c for c in response.json() if c["id"] == created_client["id"])
    assert "document_count" in entry
    assert entry["document_count"] == 0


def test_get_client_by_id(client, created_client):
    response = client.get(f"{BASE}/{created_client['id']}")
    assert response.status_code == 200
    assert response.json()["id"] == created_client["id"]


def test_get_client_not_found(client):
    response = client.get(f"{BASE}/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404


# ── Auth-required endpoints ───────────────────────────────────────────────────

def test_delete_client_requires_auth(client, created_client):
    response = client.delete(f"{BASE}/{created_client['id']}")
    assert response.status_code == 401


def test_update_client_requires_auth(client, created_client):
    response = client.patch(f"{BASE}/{created_client['id']}", json={"name": "Hacked"})
    assert response.status_code == 401
