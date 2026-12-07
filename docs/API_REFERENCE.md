# LegalLens — REST API & Deployment Reference

Base URL (local development): `http://127.0.0.1:8010`

All protected endpoints require an `Authorization: Bearer <access_token>` header obtained from `/api/auth/register` or `/api/auth/login`.

---

## 1. Health & Diagnostics

- `GET /api/health` — Returns service status, application name, and version.

---

## 2. Authentication (`/api/auth`)

| Method | Endpoint | Auth | Description |
| --- | --- | --- | --- |
| `POST` | `/api/auth/register` | Public | Register user account with email, full name, and strong password |
| `POST` | `/api/auth/login` | Public | Authenticate and receive JWT bearer token |
| `GET` | `/api/auth/me` | Bearer | Retrieve current authenticated user profile |
| `POST` | `/api/auth/forgot-password` | Public | Generate a time-limited password reset token |
| `POST` | `/api/auth/reset-password` | Public | Reset password using valid token |

---

## 3. Documents (`/api/documents`)

| Method | Endpoint | Auth | Description |
| --- | --- | --- | --- |
| `POST` | `/api/documents/upload` | Bearer | Upload one or more `.pdf` contracts (`multipart/form-data`, key `files`) |
| `POST` | `/api/documents/demo` | Bearer | Create & analyze the built-in Demo MSA contract |
| `GET` | `/api/documents` | Bearer | List user's documents (supports search and category filters) |
| `GET` | `/api/documents/{doc_id}` | Bearer | Get document metadata, extracted pages, and linked analysis |
| `GET` | `/api/documents/{doc_id}/file` | Bearer | Stream private PDF file for authorized owner |
| `DELETE` | `/api/documents/{doc_id}` | Bearer | Permanently delete document, file on disk, and analysis |

---

## 4. Analysis, Chat & Comparison

| Method | Endpoint | Auth | Description |
| --- | --- | --- | --- |
| `POST` | `/api/analysis/{doc_id}` | Bearer | Run 14-point AI contract analysis (Gemini/OpenAI or fallback) |
| `GET` | `/api/analysis/{doc_id}` | Bearer | Retrieve stored contract intelligence and risk score |
| `POST` | `/api/chat/{doc_id}` | Bearer | Ask grounded legal Q&A with page-level citations |
| `GET` | `/api/chat/{doc_id}` | Bearer | Retrieve chat conversation history for document |
| `POST` | `/api/compare` | Bearer | Compare two distinct documents (`doc_a_id`, `doc_b_id`) across 8 dimensions |

---

## 5. Reports & Settings

| Method | Endpoint | Auth | Description |
| --- | --- | --- | --- |
| `GET` | `/api/reports/{doc_id}/pdf` | Bearer | Download styled ReportLab executive PDF report |
| `GET` | `/api/reports/{doc_id}/csv` | Bearer | Download UTF-8-SIG CSV clause & risk export |
| `GET` | `/api/settings` | Bearer | Retrieve user theme, AI provider, and retention settings |
| `PUT` | `/api/settings` | Bearer | Update theme, AI provider, encrypted API key, or retention days |

---

## 6. Production Deployment Checklist

1. Set a cryptographically strong `SECRET_KEY` and `DATABASE_URL` (PostgreSQL recommended) in `.env`.
2. Configure `CORS_ORIGINS` to match your production frontend origin only.
3. Ensure `private_uploads/` is stored on persistent, private volume storage outside public static roots.
4. Build the frontend (`npm run build`) and serve `frontend/dist/` behind Nginx or a CDN with HTTPS.
