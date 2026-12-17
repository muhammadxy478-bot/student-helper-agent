# Student Helper Agent

An AI Teacher and Student Helper built with **LangChain**, **LangGraph (`InMemorySaver`)**, **Groq**, **FastAPI** (backend), and **Streamlit** (frontend).

## Project Structure
```text
student-helper-agent/
├── backend/
│   ├── __init__.py
│   ├── agent.py       # LangChain agent, tools, memory, StudyPlan schema, CLI
│   └── api.py         # FastAPI REST backend server
├── frontend/
│   └── app.py         # Streamlit chat UI
├── .env               # GROQ_API_KEY
├── pyproject.toml
└── README.md
```

## Setup
Make sure `.env` contains your Groq API key:
```env
GROQ_API_KEY=your_groq_api_key_here
```

## Run Full Stack (Backend + Frontend)

### 1. Start the FastAPI Backend (Terminal 1)
```powershell
uv run uvicorn backend.api:app --reload
```
- API Base URL: `http://127.0.0.1:8000`
- Interactive Swagger Docs: `http://127.0.0.1:8000/docs`

### 2. Start the Streamlit Frontend (Terminal 2)
```powershell
uv run streamlit run frontend/app.py
```
- Web App URL: `http://localhost:8501`

## API Endpoints
- `GET /health` — Check backend status & active model
- `GET /api/tools` — List available agent tools
- `POST /api/chat` — Send `{ "message": "...", "thread_id": "..." }` and get structured `StudyPlan` JSON
- `GET /api/sessions/{thread_id}/history` — Fetch conversation history for a session
- `DELETE /api/sessions/{thread_id}` — Clear memory for a session

## Run the CLI Version (Optional)
```powershell
uv run backend/agent.py
```
