# MockMate Flask Service

This service powers the core interview orchestration layer for MockMate.

## Responsibilities
- Start and manage interview sessions
- Generate staged interviewer responses
- Persist session data and transcripts in SQLite
- Produce feedback summaries at the end of each session
- Emit session lifecycle events to the Node.js utility service

## Local development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python app.py
```

The service runs on `http://localhost:5000`.
