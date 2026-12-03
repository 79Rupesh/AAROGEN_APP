# MedConnect India — Local Development & Contribution Guide

## Prerequisites

- **Python**: 3.12+ (tested on Python 3.14.6)
- **Node.js**: 18+ (tested on Node.js 20+)
- **PostgreSQL**: 15+ (tested on PostgreSQL 18)
- **Git**: 2.30+

---

## Local Setup Instructions

### 1. Database Setup
Start local PostgreSQL daemon on port 5433 and ensure `medconnect_db` exists:
```bash
# Verify connection
psql -h 127.0.0.1 -p 5433 -U postgres -d medconnect_db
```

### 2. Backend Setup
```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt

# Apply Alembic database migrations (0001 through 0006)
alembic upgrade head

# Start FastAPI development server
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
Backend API will be accessible at `http://127.0.0.1:8000` with interactive Swagger docs at `http://127.0.0.1:8000/docs`.

### 3. Frontend Setup
```bash
cd frontend
npm install

# Start Next.js development server
npm run dev
```
Frontend web application will be accessible at `http://localhost:3000`.

---

## Coding Standards & Conventions

1. **Python / FastAPI**:
   - Follow PEP 8 style guidelines.
   - All async database interactions must use SQLAlchemy 2.0 `select()` and `session.execute()`.
   - All endpoints must declare explicit Pydantic request and response schemas.
   - Sensitive identifiers (mobile numbers, Aadhaar, passwords) must be redacted in logs using `app.core.logging.logger`.
2. **TypeScript / Next.js**:
   - Strict TypeScript checking (`"strict": true` in `tsconfig.json`).
   - Use Next.js 15 Server Components where possible, and `"use client"` for interactive stateful pages.
   - Mobile-first responsive design using Tailwind CSS utility classes.
