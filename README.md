# LegalLens — AI Legal Document Intelligence Platform

> **"Understand Every Clause. Identify Every Risk."**

LegalLens is a full-stack legal-tech SaaS platform for analyzing PDF contracts, extracting key clauses and obligations, assessing contractual risk, comparing agreements side-by-side, interrogating documents with page-level citations, and exporting executive PDF/CSV reports.

---

## Key Features

- **Authentication & Workspace Security:** Email/password registration and login, password strength validation, password reset flow, JWT-protected routes, and private per-user document storage.
- **PDF Ingestion & OCR:** Multi-PDF drag-and-drop upload with live progress tracking, validation for empty/corrupted/password-protected/non-PDF files, PyMuPDF page-by-page extraction, and Tesseract OCR fallback for scanned PDFs.
- **14-Point AI Document Intelligence:** Configurable **Google Gemini** (default) and **OpenAI** providers extracting summaries, important clauses, risks, legal obligations, payment terms, termination, confidentiality, liability, penalties, missing clauses, unusual conditions, dates/deadlines, parties, and dispute resolution—with plain-English explanations and lawyer questions.
- **Risk Assessment Engine:** Overall 0–100 risk score, severity tiers (`Critical`, `High`, `Medium`, `Low`, `Informational`), risk distribution charts, and explicit non-certified legal disclaimers. Includes an explicitly labeled **Demo Mode** sample contract.
- **Interactive AI Chat & Side-by-Side Comparison:** Grounded Q&A with page references and follow-up prompts, plus 8-dimension contract comparison.
- **Reports, History & Settings:** Downloadable PDF and CSV reports, searchable/filterable history, Dark/Light themes (Charcoal Black, Warm Ivory, Muted Gold, Burgundy, Bronze), encrypted API key storage, and data retention purge controls.

---

## Technology Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Recharts, PDF.js (`pdfjs-dist`), Lucide Icons.
- **Backend:** Python 3.12, FastAPI, SQLAlchemy ORM, Pydantic Settings, `bcrypt`, `python-jose` (JWT), `cryptography` (Fernet), `httpx`.
- **Database:** SQLite (`legallens.db`) by default; PostgreSQL-ready via `DATABASE_URL`.
- **PDF & OCR:** PyMuPDF (`fitz`), `pytesseract`, Pillow, ReportLab.

---

## Project Structure

```text
.
├── .env.example
├── .gitignore
├── README.md
├── backend/
│   ├── app/
│   │   ├── api/routes/          # auth, documents, analysis, chat, compare, reports, settings
│   │   ├── core/                # config.py, security.py (JWT, bcrypt, Fernet)
│   │   ├── db/                  # database.py, models.py
│   │   ├── services/            # ai_service.py, pdf_service.py, report_service.py, demo_service.py
│   │   └── main.py              # FastAPI entry point
│   ├── tests/test_api.py        # End-to-end API integration tests
│   ├── init_db.py               # Database initialization script
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── api/client.ts        # Authenticated fetch & XHR upload client
    │   ├── components/          # PdfPreviewer, RiskBadge, DisclaimerBanner
    │   ├── pages/               # Auth, Dashboard, UploadAnalyze, Chat, Compare, History, Reports, Settings
    │   ├── types/index.ts
    │   └── App.tsx
    ├── package.json
    ├── tailwind.config.js
    └── vite.config.ts
```

---

## Installation & Setup (Windows CMD)

### Prerequisites
- **Python 3.10+**
- **Node.js 18+** and **npm**
- *(Optional, for scanned PDF OCR)* **Tesseract OCR for Windows**

### 1. Environment Configuration

```cmd
copy .env.example .env
```

Set `SECRET_KEY` and `GEMINI_API_KEY` (or `OPENAI_API_KEY`) in `.env`, or configure your API key inside the app under **Settings -> AI Provider Configuration**.

### 2. Backend Setup & Database Initialization

```cmd
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python init_db.py
```

### 3. Frontend Setup

```cmd
cd frontend
npm install
```

---

## How to Run

**Terminal 1 (Backend on `127.0.0.1:8010`):**
```cmd
cd backend
.venv\Scripts\activate
uvicorn app.main:app --host 127.0.0.1 --port 8010 --reload
```

**Terminal 2 (Frontend on `localhost:5175`):**
```cmd
cd frontend
npm run dev
```

Open **http://localhost:5175** in your browser.

---

## Running Tests

```cmd
cd backend
.venv\Scripts\activate
python -m pytest -v tests\test_api.py
```

---

## Future Improvements

- Multi-user role-based access control (RBAC) for legal teams and shared workspaces.
- Clause-level redlining and Word (`.docx`) export with tracked changes.
- Automated PostgreSQL Alembic migrations and Docker Compose deployment profile.

---

## Legal & Privacy Notice

- All uploaded PDFs are stored in private per-user directories (`backend/private_uploads/<user_id>/`) with authenticated access only—no public document URLs exist.
- User-supplied AI API keys are encrypted at rest using Fernet symmetric encryption.
- **Disclaimer:** LegalLens provides AI-assisted document understanding and risk indicators. AI-generated risk scores and findings are **not** certified legal assessments, legal advice, or a substitute for review by a qualified lawyer.
