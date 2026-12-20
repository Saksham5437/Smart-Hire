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

# Frontend speech, TTS, and face-detection utilities
node --test frontend/src/utils/speechToText.test.js frontend/src/utils/textToSpeech.test.js frontend/src/utils/faceDetection.test.js
```
