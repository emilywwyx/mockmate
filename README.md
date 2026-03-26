# MockMate

MockMate is an end-to-end technical interview platform for coding practice. It combines a React frontend, a Flask interview orchestration service, a Node.js utility service, SQLite persistence, Docker-based local development, and REST APIs for session lifecycle management.

This repository is designed to support the experience described below:

- Built an end-to-end technical interview simulator with a React frontend and backend services in Flask and Node.js, supporting live AI chat, code submission, feedback generation, and interview setup for coding interview practice.
- Implemented staged interview flows through REST APIs, session management, backend state handling, and SQLite persistence, enabling code-based follow-up questions, message history, and progress tracking across multiple rounds.
- Improved system reliability through rule-based fallback behavior when external LLM services were unavailable and Dockerized the application for reproducible development, testing, and deployment across environments.

## Architecture

### Frontend
- **React + TypeScript + Vite**
- Interview setup, live interview room, code editor, feedback view, history dashboard, review queue, and settings pages
- Layout and UX are adapted from the uploaded `interview_coder_ai_backend_complete` project

### Flask service
- **Python + Flask + SQLite**
- Owns interview orchestration, staged flow control, transcript persistence, code-aware follow-up prompts, feedback generation, and history APIs
- Inspired by the uploaded `AI-Interview-master` backend flow, but simplified into a coding interview platform without emotion, audio, or video analysis

### Node.js service
- **Node.js + Express**
- Provides utility endpoints for starter templates, session event logging, and transcript export
- Receives lifecycle events from the Flask service to model a multi-service backend setup

## Key features

- Structured interview setup by topic, difficulty, style, duration, and language
- Live AI interviewer chat with staged progression across clarification, approach, coding, complexity, and final feedback
- Code-aware follow-up questions
- Interview session history and review workflows
- Rule-based fallback behavior when an external LLM is unavailable
- SQLite persistence for sessions, messages, settings, and generated feedback
- Docker Compose workflow for local development

## Repository structure

```text
mockmate/
├── frontend/
├── backend-flask/
├── backend-node/
├── docker-compose.yml
└── README.md
```

## REST API overview

### Flask service
- `GET /api/dashboard`
- `GET /api/history`
- `GET /api/review`
- `GET /api/settings`
- `PUT /api/settings`
- `POST /api/interviews/start`
- `GET /api/interviews/:id`
- `POST /api/interviews/:id/messages`
- `POST /api/interviews/:id/hint`
- `POST /api/interviews/:id/finish`
- `GET /api/interviews/:id/feedback`
- `POST /api/interviews/:id/mark-review`

### Node.js service
- `GET /api/health`
- `GET /api/templates/:language`
- `POST /api/events`
- `POST /api/export/markdown`

## Local development

### Option 1: Docker Compose

```bash
docker compose up --build
```

Then open:
- Frontend: `http://localhost:5173`
- Flask API: `http://localhost:5000/api`
- Node utility service: `http://localhost:5001/api/health`

### Option 2: Run services manually

#### 1. Start the Node.js service
```bash
cd backend-node
npm install
npm run dev
```

#### 2. Start the Flask service
```bash
cd backend-flask
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python app.py
```

#### 3. Start the frontend
```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

## Environment variables

### frontend/.env
```bash
VITE_API_BASE_URL=http://localhost:5000/api
```

### backend-flask/.env
```bash
OPENAI_API_KEY=
NODE_SERVICE_URL=http://localhost:5001
```

The platform works without an OpenAI key. When no external LLM key is configured, MockMate falls back to deterministic interviewer logic so the project remains fully usable for demos and local development.

## Suggested GitHub repo description

> Full stack AI technical interview platform with React, Flask, Node.js, SQLite, Docker, and REST APIs for live coding practice, staged interviewer flows, and structured feedback.

## Notes on provenance

This project was assembled from the user's own uploaded codebase and adapted reference materials:
- Frontend layout and page structure were adapted from the uploaded `interview_coder_ai_backend_complete` project.
- Backend interview flow ideas were adapted from the uploaded `AI-Interview-master` repository.
- The current codebase intentionally focuses on technical interviewing rather than audio, video, or emotion analysis.
