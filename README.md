# Document Processor API

API RESTful para processamento de documentos (PDF e páginas web), com cadastro de clientes, extração de conteúdo e autenticação JWT.

## Stack

> **Versão de Python recomendada: 3.12.** As dependências fixadas (PyMuPDF, pydantic) ainda não publicam wheels para 3.13 em todos os sistemas, o que força uma compilação do zero. Use 3.12 para uma instalação sem fricção (é também a versão usada no CI e no Docker).

- **Python 3.12** + **FastAPI** — framework async de alta performance
- **PostgreSQL 16** — banco relacional
- **SQLAlchemy 2** + **Alembic** — ORM e migrations
- **PyMuPDF** — extração de texto de PDFs
- **httpx** + **BeautifulSoup4** — scraping assíncrono de páginas web
- **JWT** (python-jose) — autenticação
- **Docker** + **Docker Compose** — containerização

---

## Executando com Docker (recomendado)

```bash
# 1. Clone o repositório
git clone https://github.com/seu-usuario/document-processor-api.git
cd document-processor-api

# 2. Suba os serviços
docker compose up --build

# As variáveis de ambiente são injetadas via docker-compose.yml.
# Para alterar, edite o docker-compose.yml ou crie um arquivo .env e o referencie no compose.

# A API estará disponível em http://localhost:8000
# Documentação interativa: http://localhost:8000/docs
```

---

## Executando localmente (sem Docker)

```bash
# Pré-requisitos: Python 3.12 (recomendado), PostgreSQL rodando localmente (ou ajuste DATABASE_URL para SQLite)

# 1. Crie e ative o ambiente virtual
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 2. Instale as dependências
pip install -r requirements.txt

# 3. Configure variáveis de ambiente
# Crie um arquivo .env na raiz do projeto com as seguintes variáveis:
# APP_NAME="Document Processor API"
# APP_VERSION="1.0.0"
# DEBUG=True
# DATABASE_URL="postgresql://user:password@host:port/database" # Ex: postgresql://postgres:postgres@localhost:5432/document_processor
# SECRET_KEY="your-super-secret-key-change-it-in-production"
# ALGORITHM="HS256"
# ACCESS_TOKEN_EXPIRE_MINUTES=60
# MAX_PDF_SIZE_MB=10
# UPLOAD_DIR="./uploads"

# Para desenvolvimento local sem PostgreSQL, você pode usar SQLite:
# DATABASE_URL="sqlite:///./sql_app.db"

# 4. Inicie a aplicação
uvicorn app.main:app --reload
```

---

## Rodando os testes

```bash
pip install -r requirements.txt
pytest tests/ -v
```

Os testes usam SQLite para isolamento e não requerem um servidor PostgreSQL rodando.

---

## Endpoints

### Health

```
GET /health
```

---

### Auth

**Obter token JWT**
```bash
curl -X POST http://localhost:8000/api/v1/auth/token \
  -H "Content-Type: application/json" \
  -d '{"email": "joao@example.com", "password": "secret123"}'
```

---

### Clientes

**Criar cliente**
```bash
curl -X POST http://localhost:8000/api/v1/clients/ \
  -H "Content-Type: application/json" \
  -d '{"name": "João Silva", "email": "joao@example.com", "password": "secret123"}'
```

**Listar todos os clientes (com contagem de documentos)**
```bash
curl http://localhost:8000/api/v1/clients/
```

**Buscar cliente por ID**
```bash
curl http://localhost:8000/api/v1/clients/{client_id}
```

**Atualizar cliente** *(requer JWT)*
```bash
curl -X PATCH http://localhost:8000/api/v1/clients/{client_id} \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{"name": "João da Silva"}'
```

**Deletar cliente** *(requer JWT)*
```bash
curl -X DELETE http://localhost:8000/api/v1/clients/{client_id} \
  -H "Authorization: Bearer {token}"
```

---

### Documentos

**Processar página web**
```bash
curl -X POST http://localhost:8000/api/v1/documents/process-url \
  -H "Content-Type: application/json" \
  -d '{"url": "https://fastapi.tiangolo.com", "client_id": "{client_id}"}'
```

**Upload de PDF**
```bash
curl -X POST http://localhost:8000/api/v1/documents/upload-pdf \
  -F "client_id={client_id}" \
  -F "file=@/caminho/para/arquivo.pdf"
```

**Listar documentos de um cliente**
```bash
curl http://localhost:8000/api/v1/documents/client/{client_id}
```

**Buscar documento por ID (conteúdo completo)**
```bash
curl http://localhost:8000/api/v1/documents/{document_id}
```

**Deletar documento**
```bash
curl -X DELETE http://localhost:8000/api/v1/documents/{document_id}
```

---

## Estrutura do Projeto

```
./
├── app/
│   ├── api/
│   │   ├── deps.py              # Dependências (auth JWT)
│   │   └── routes/
│   │       ├── auth.py          # Token JWT
│   │       ├── clients.py       # CRUD de clientes
│   │       └── documents.py     # Upload PDF + URL
│   ├── core/
│   │   ├── config.py            # Configurações (pydantic-settings)
│   │   └── security.py          # JWT utilities
│   ├── db/
│   │   ├── models.py            # SQLAlchemy models
│   │   └── session.py           # Engine e SessionLocal
│   ├── schemas/
│   │   ├── client.py            # Pydantic schemas de clientes
│   │   └── document.py          # Pydantic schemas de documentos
│   ├── services/
│   │   ├── pdf_service.py       # Extração de PDF (PyMuPDF)
│   │   └── scraper_service.py   # Web scraping (httpx + BS4)
│   └── main.py                  # App FastAPI + lifespan
├── tests/
│   ├── conftest.py              # Fixtures e setup do banco de teste
│   ├── test_clients.py          # Testes de clientes
│   └── test_documents.py        # Testes de documentos e serviços
├── .github/workflows/ci.yml     # Pipeline CI (testes + lint + build)
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── README.md
├── .env.example
└── .gitignore
```

---

## Modelo de Dados

```
Client (1) ──────────── (N) Document
  id (UUID)                   id (UUID)
  name                        client_id (FK)
  email (unique)              title
  hashed_password             content
  created_at                  source_type (pdf | url)
  updated_at                  source_path
                              processed_at
```

---

## Observações Técnicas

- **UUIDs** nos IDs em vez de inteiros sequenciais — melhor para sistemas distribuídos e segurança
- **Async no scraping** — o endpoint `/process-url` não bloqueia o event loop durante requisições HTTP externas
- **Transações por request** — cada requisição tem sua própria sessão SQLAlchemy, com rollback automático em caso de erro
- **Testes isolados** — cada teste roda contra um banco SQLite in-memory cujo schema é recriado a cada teste (`StaticPool`), garantindo isolamento total mesmo quando os endpoints fazem `commit`
- **JWT opcional** — clientes podem ser criados sem senha; a autenticação só é exigida em endpoints de escrita (PATCH/DELETE)
- **CI/CD** — pipeline GitHub Actions roda testes, lint (ruff) e build Docker em cada push

---

## Assumptions

- **"Buscar documentos por usuário"** foi interpretado como busca por `client_id` via `GET /documents/client/{client_id}`, retornando todos os campos do documento.
- **JWT** foi implementado como bônus (opcional no enunciado). Clientes podem ser criados sem senha; autenticação só é exigida nos endpoints de escrita (PATCH/DELETE).
- **CORS aberto** (`allow_origins=["*"]`) foi mantido intencionalmente para o ambiente de avaliação. Em produção, deve ser restringido às origens permitidas.
