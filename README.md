# MockMate

MockMate is an AI mock interviewer for coding interviews. It takes you through a six-stage interview, from the problem statement to feedback, and keeps working when the LLM provider is slow or down.

![MockMate screenshot](docs/screenshot.png)
<!-- TODO: add a screenshot of the live interview page at docs/screenshot.png -->

## Features

- **Six-stage interview workflow.** The stages are problem introduction, clarifying questions, approach, coding, complexity analysis and final feedback. A state machine moves the interview between them. The stages and the moves allowed between them live in [`backend-flask/config/stages.json`](backend-flask/config/stages.json), which is read and checked at startup. If the model proposes a stage the config does not allow, the interview stays in its current stage.
- **17 Flask REST endpoints** for interviews, hints, feedback, history, review, settings, stats, export and the stage config ([full list](#api)).
- **Structured output.** Interviewer turns and feedback are requested with `response_format: json_schema` (strict). If a reply still isn't clean JSON, a lenient parser tries to pull the JSON object out of it.
- **Timeout fallback.** LLM calls time out after 10 seconds. On a timeout, an HTTP error or a reply that can't be parsed, the app switches to a rule-based interviewer, so the interview continues.
- **Works with OpenAI or Gemini.** The app uses any OpenAI-compatible Chat Completions API. Environment variables choose the provider. Without a key, the rule-based interviewer runs everything.
- **Signed event webhooks.** Flask sends session events to a Node.js/Express service. Each event is signed with HMAC-SHA256 and a timestamp. Node returns `202` for valid events and `401` for anything unsigned, tampered or stale.
- **Export.** Any interview can be exported as a Markdown transcript with the latest code draft.

## Architecture

```mermaid
flowchart LR
    UI["React frontend<br/>(Vite, TypeScript)"] -->|REST /api| Flask["Flask API<br/>state machine + SQLite"]
    Flask -->|"Chat Completions<br/>JSON schema, 10s timeout"| LLM["OpenAI or Gemini"]
    Flask -.->|"on timeout or error"| Mock["Rule-based interviewer"]
    Flask -->|"signed webhook<br/>POST /api/events"| Node["Node.js / Express<br/>event + export service"]
    Flask -->|"POST /api/export/markdown"| Node
    Node --> Events[("events.jsonl")]
```

| Service | Port (local / Docker) | Role |
|---|---|---|
| `frontend/` | 5173 / 5173 | Interview setup, live interview room with code editor, feedback, history, review, settings |
| `backend-flask/` | 5000 / 5050 | Interview orchestration, stage machine, LLM calls, SQLite persistence |
| `backend-node/` | 5001 / 5001 | Verifies and stores session events; renders Markdown exports |

## Tech stack

- **Frontend:** React, TypeScript, Vite, Tailwind CSS, Radix UI
- **API:** Python 3.11, Flask, SQLite
- **Event service:** Node.js 20, Express
- **LLM:** OpenAI Chat Completions API, or Gemini through its OpenAI-compatible endpoint
- **Tooling:** Docker Compose, pytest, `node:test`

## Configure the LLM

The Flask service reads these variables from `backend-flask/.env` when it runs locally. Under Docker it reads them from `.env` in the repo root.

| Variable | Default | Notes |
|---|---|---|
| `LLM_API_KEY` | (empty) | Empty means the rule-based interviewer is used. `OPENAI_API_KEY` also works. |
| `LLM_BASE_URL` | `https://api.openai.com/v1` | Any OpenAI-compatible base URL. `OPENAI_BASE_URL` also works. |
| `LLM_MODEL` | `gpt-4o-mini` | `OPENAI_MODEL` also works. |
| `LLM_TIMEOUT_SECONDS` | `10` | |
| `LLM_REASONING_EFFORT` | (not sent) | Optional, for thinking models (`low`, `none`, ...). With Gemini 3.x flash, `low` keeps a turn at about 4 s instead of 15 s. |

**OpenAI**

```bash
LLM_API_KEY=sk-...
```

**Gemini** (create the key in Google AI Studio):

```bash
LLM_API_KEY=your-gemini-key
LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
LLM_MODEL=gemini-3.8-flash
LLM_REASONING_EFFORT=low
```

`GET /api/health` shows whether a live model or the rule-based interviewer is in use.

## Run it

### Docker Compose

```bash
cp .env.example .env
# set WEBHOOK_SECRET (e.g. `openssl rand -hex 32`) and, optionally, the LLM variables above
docker compose up --build
```

- Frontend: http://localhost:5173
- Flask API: http://localhost:5050/api/health
- Node service: http://localhost:5001/api/health

If `WEBHOOK_SECRET` is not set, Flask skips sending events and the interview still works.

### Locally, without Docker

```bash
# 1. Node event service
cd backend-node
npm install
WEBHOOK_SECRET=change-me npm run dev

# 2. Flask API (in a second terminal)
cd backend-flask
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # set WEBHOOK_SECRET=change-me and, optionally, the LLM variables
python app.py               # http://localhost:5000

# 3. Frontend (in a third terminal)
cd frontend
npm install
cp .env.example .env        # VITE_API_BASE_URL=http://localhost:5000/api
npm run dev
```

## Tests

```bash
# Flask: stage machine, LLM fallback, structured output, provider config, webhook signing
cd backend-flask
pip install -r requirements.txt -r requirements-dev.txt
pytest

# Node: webhook verification (202 / 401 / 400) and export
cd backend-node
npm test
```

The Flask tests never call a real LLM. They run the rule-based interviewer, or they replace the HTTP call with a fake one that times out, returns an error or returns broken JSON.

## API

Flask (`/api`):

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Service status and LLM mode |
| GET | `/stages` | Stage config served from `stages.json` |
| POST | `/interviews` | Start an interview (`/interviews/start` is kept as an alias for the frontend) |
| POST | `/interviews/start` | Alias of the above |
| GET | `/interviews/:id` | Session, transcript, current stage |
| POST | `/interviews/:id/messages` | Candidate turn; returns the interviewer reply and the new stage |
| POST | `/interviews/:id/hint` | Ask for a hint |
| POST | `/interviews/:id/finish` | End the interview and generate feedback |
| GET | `/interviews/:id/feedback` | Feedback for a session |
| POST | `/interviews/:id/mark-review` | Flag a session for review |
| GET | `/interviews/:id/export` | Markdown export (via Node, with a local fallback) |
| GET | `/dashboard` | Totals, recent sessions, topic progress |
| GET | `/history` | All sessions with scores |
| GET | `/review` | Flagged questions and mistake categories |
| GET | `/settings` | User settings |
| PUT | `/settings` | Update user settings |
| GET | `/stats/overview` | Session counts and average score |

Node (`:5001/api`): `GET /health`, `GET /templates/:language`, `POST /events` (signed), `POST /export/markdown`.

### Event webhook format

```
POST /api/events
X-MockMate-Timestamp: <unix seconds>
X-MockMate-Signature: sha256=<hex HMAC-SHA256(WEBHOOK_SECRET, "<timestamp>.<raw body>")>

{"type": "message_sent", "payload": {"sessionId": 6, "stage": "coding_discussion", ...}}
```

Node rejects requests whose timestamp is more than 5 minutes off from its clock.

## How I built this with AI tools

I prototyped MockMate with Claude Code and Cursor. They drafted the code and the tests. I reviewed every change before keeping it, decided what to keep or rewrite, and ran the test suites and the full Docker flow myself. The AI-assisted parts include the JSON stage machine, structured output with the timeout fallback, the signed webhook and the pytest and `node:test` suites.

## Provenance

The frontend layout and page structure were adapted from the `interview_coder_ai_backend_complete` project. Ideas for the backend interview flow were adapted from the `AI-Interview-master` repository. MockMate covers technical interviews only; it does no audio, video or emotion analysis. UI components come from [shadcn/ui](https://ui.shadcn.com/) (MIT); see [`frontend/ATTRIBUTIONS.md`](frontend/ATTRIBUTIONS.md).
