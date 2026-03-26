# Interview Coder AI

Full-stack mock interview practice app.

## Frontend
```bash
npm install
npm run dev
```

The frontend runs on `http://localhost:5173` and expects the backend at `http://127.0.0.1:5000`.

## Backend
```bash
cd backend
python3 -m venv .venv --without-pip
source .venv/bin/activate
python -m ensurepip --upgrade
python -m pip install -r requirements.txt
python app.py
```

Backend runs on `http://127.0.0.1:5000`.

## Optional real LLM
Create `backend/.env`:

```env
OPENAI_API_KEY=your_key_here
OPENAI_MODEL=gpt-4o-mini
OPENAI_BASE_URL=https://api.openai.com/v1
```

If no API key is provided, the app uses a stronger keyword-aware mock interviewer.
