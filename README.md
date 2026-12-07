# LegalLens — AI Legal Document Intelligence Platform

> **"Understand Every Clause. Identify Every Risk."**

LegalLens is a private, full-stack legal-tech SaaS application for analyzing PDF contracts, surfacing contractual risks, comparing agreements side-by-side, interrogating documents with grounded page citations, and exporting executive PDF/CSV reports.

---

## Architecture

- **Frontend:** React 18, TypeScript, Tailwind CSS, Recharts, PDF.js (`pdfjs-dist`), Lucide Icons.
- **Backend:** Python FastAPI, SQLAlchemy ORM, Pydantic Settings, JWT + bcrypt authentication, Fernet API key encryption.
- **Database:** SQLite (`legallens.db`) by default; PostgreSQL-ready via `DATABASE_URL`.
- **PDF & OCR:** PyMuPDF (`fitz`) for validation and text extraction + `pytesseract` OCR fallback for scanned PDFs + ReportLab for styled PDF reports.
- **AI Providers:** Google Gemini API (default) and OpenAI API, configurable via `.env` or per-user Settings.

---

## Prerequisites (Windows)

- **Python 3.10+**
- **Node.js 18+** and **npm**
- *(Optional, for scanned PDF OCR)* **Tesseract OCR for Windows**: install and add to `PATH` or set `TESSERACT_CMD` in `.env`.

---

## 1. Environment Configuration

Copy `.env.example` to `.env` in the project root (or `backend/.env`):

```cmd
copy .env.example .env
```

Edit `.env` to set your `SECRET_KEY` and `GEMINI_API_KEY` (or `OPENAI_API_KEY`). You can also configure your AI API key directly inside the app under **Settings -> AI Provider Configuration**.

---

## 2. Backend Setup & Database Initialization (Windows CMD)

Open a **Command Prompt (`cmd.exe`)** in the project root:

```cmd
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python init_db.py
```

Start the FastAPI backend on `http://127.0.0.1:8010`:

```cmd
uvicorn app.main:app --host 127.0.0.1 --port 8010 --reload
```

---

## 3. Frontend Setup (Windows CMD)

Open a **second Command Prompt (`cmd.exe`)** in the project root:

```cmd
cd frontend
npm install
npm run dev
```

Open your browser to: **http://localhost:5175**

---

## 4. Running Automated Tests

From `backend/` with the virtual environment activated:

```cmd
python -m pytest -v tests\test_api.py
```

---

## Legal & Privacy Notice

- All uploaded PDFs are stored in private per-user directories (`backend/private_uploads/<user_id>/`) with authenticated access only—no public document URLs exist.
- User-supplied AI API keys are encrypted at rest using Fernet symmetric encryption.
- **Disclaimer:** LegalLens provides AI-assisted document understanding and risk indicators. AI-generated risk scores and findings are **not** certified legal assessments, legal advice, or a substitute for review by a qualified lawyer.
