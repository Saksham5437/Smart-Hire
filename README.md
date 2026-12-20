# SmartHire — AI Recruitment & Proctored Interview Platform

SmartHire is a full-stack recruitment and technical assessment platform featuring automated resume screening, identity consistency checks, MediaPipe BlazeFace face-presence proctoring, real-time speech-to-text & AI voice playback, and a 3-stage Atomic Rubric + ML answer evaluation engine.

---

## Prerequisites
- **Python** 3.10+
- **Node.js** 18+ and **npm**
- **MySQL** 8.0+ running locally (default port `3306`)
- **Chrome or Edge** (recommended for Web Speech API real-time dictation and WebAssembly BlazeFace proctoring)

---

## Fresh Clone Setup

### 1. Clone the repository
```bash
git clone https://github.com/Saksham5437/Smart-Hire.git
cd Smart-Hire
```

### 2. Configure environment variables
Copy `.env.example` to `.env` in the repository root and update your MySQL password (and optionally add a `GEMINI_API_KEY`):

```bash
cp .env.example .env
```

```env
DB_USER=root
DB_PASSWORD=your-mysql-password
DB_HOST=localhost
DB_PORT=3306
DB_NAME=smarthire
SMARTHIRE_SECRET_KEY=replace-with-a-long-random-secret
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
GEMINI_API_KEY=   # Optional: enables Stage 2 Gemini rubric grading; falls back to local ML evaluator if blank
```

### 3. Install backend dependencies & initialize MySQL
```bash
pip install -r backend/requirements.txt
python database/init_db.py
```

### 4. Install frontend dependencies
```bash
cd frontend
npm install
cd ..
```

---

## Running Locally

### Terminal 1 — Backend (FastAPI on `http://localhost:8000`)
```bash
cd backend
python run.py
```

### Terminal 2 — Frontend (Vite + React on `http://localhost:5173`)
```bash
cd frontend
npm run dev
```

Open `http://localhost:5173` in Chrome or Edge.

---

## Demo Accounts (Seeded by `database/init_db.py`)
- **HR Recruiter:** `hr@smarthire.com` / `admin123`
- **Candidate:** `rahul@example.com` / `candidate123`

---

## Running Tests
```bash
# Backend evaluation & rubric verification
python backend/tests/verify_rubric_evaluator.py
python -m unittest backend/tests/test_answer_evaluator.py -v

# backend + frontend tests
python backend/tests/verify_rubric_evaluator.py
python -m unittest backend/tests/test_answer_evaluator.py -v
node --test frontend/src/utils/speechToText.test.js frontend/src/utils/textToSpeech.test.js frontend/src/utils/faceDetection.test.js
```

---

## Deploying to Production (Free MySQL + Render + Vercel)

1. **Free Cloud MySQL (Aiven for MySQL Free or TiDB Cloud Serverless):**
   - Create a free MySQL database on **Aiven** (no credit card required, 1 GB free) or **TiDB Cloud** (5 GB free) and copy its connection URI (`mysql://user:pass@host:port/dbname?ssl-mode=REQUIRED`).
   - Run `python database/init_db.py` once locally with `DATABASE_URL` set to that URI to create tables and seed demo accounts (TLS/SSL is handled automatically).
2. **Render (FastAPI Backend via `render.yaml`):**
   - Create a Blueprint or Web Service from this repo (`rootDir: backend`, `buildCommand: pip install -r requirements.txt`, `startCommand: uvicorn app.main:app --host 0.0.0.0 --port $PORT`).
   - Set `DATABASE_URL` (your Aiven/TiDB connection URI), `GEMINI_API_KEY`, `FRONTEND_URL`, and `CORS_ORIGINS`.
3. **Vercel (React Frontend via `frontend/vercel.json`):**
   - Import this repo with **Root Directory** set to `frontend` and **Framework Preset** `Vite`.
   - Set `VITE_API_URL=https://<your-render-service>.onrender.com/api` and deploy.
   - Copy your Vercel `https://...vercel.app` URL back into Render's `FRONTEND_URL` and `CORS_ORIGINS` env vars.
