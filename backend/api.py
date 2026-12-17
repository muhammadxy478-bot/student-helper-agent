import asyncio
import sys
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# Ensure project root is importable even when running `uv run backend/api.py` directly
_PROJECT_ROOT = str(Path(__file__).resolve().parent.parent)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from backend.agent import StudyPlan, get_agent, memory

app = FastAPI(
    title="Student Helper AI Backend",
    description="FastAPI REST backend for the LangChain + Groq Student Helper Agent.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="The student's question or message")
    thread_id: str = Field(
        default="student_session_1",
        min_length=1,
        description="Conversation thread ID used for LangGraph memory",
    )


class ChatResponse(BaseModel):
    thread_id: str
    structured_response: StudyPlan | None = None
    reply: str = ""


class HistoryMessage(BaseModel):
    role: str
    content: str


class SessionHistoryResponse(BaseModel):
    thread_id: str
    messages: list[HistoryMessage]


@app.get("/")
async def root() -> dict[str, str]:
    """Root endpoint confirming the API is deployed and reachable."""
    return {
        "status": "ok",
        "service": "Student Helper AI Backend",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
async def health_check() -> dict[str, str]:
    """Verify the backend service is running."""
    return {"status": "ok", "model": "groq:openai/gpt-oss-120b"}


@app.get("/api/tools")
async def list_tools() -> dict[str, Any]:
    """Return metadata about the tools available to the agent."""
    return {
        "tools": [
            {
                "name": "course_schedule",
                "description": "Returns class timings and days for AI, ICT, and Programming Fundamentals.",
            },
            {
                "name": "define_term",
                "description": "Explains AI and computer science terms such as Agent, RAG, and Checkpointer.",
            },
            {
                "name": "study_hours",
                "description": "Estimates required study hours from topic count and difficulty (easy, medium, hard).",
            },
        ]
    }


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    """Send a student message to the agent and receive a structured StudyPlan response."""
    config = {"configurable": {"thread_id": request.thread_id}}
    try:
        agent = get_agent()
        result = await asyncio.to_thread(
            agent.invoke,
            {"messages": [{"role": "user", "content": request.message}]},
            config=config,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Agent invocation failed: {exc}") from exc

    structured = result.get("structured_response")
    parsed_plan: StudyPlan | None = None
    if isinstance(structured, StudyPlan):
        parsed_plan = structured
    elif isinstance(structured, dict):
        parsed_plan = StudyPlan.model_validate(structured)

    reply_text = ""
    messages = result.get("messages") or []
    if messages:
        last_content = getattr(messages[-1], "content", "")
        reply_text = last_content if isinstance(last_content, str) else str(last_content)

    return ChatResponse(
        thread_id=request.thread_id,
        structured_response=parsed_plan,
        reply=reply_text,
    )


@app.get("/api/sessions/{thread_id}/history", response_model=SessionHistoryResponse)
async def get_session_history(thread_id: str) -> SessionHistoryResponse:
    """Retrieve stored human and assistant messages for a given thread_id."""
    config = {"configurable": {"thread_id": thread_id}}
    try:
        agent = get_agent()
        state = await asyncio.to_thread(agent.get_state, config)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to load session history: {exc}") from exc
    raw_messages = state.values.get("messages", []) if state and state.values else []

    history: list[HistoryMessage] = []
    for msg in raw_messages:
        msg_type = getattr(msg, "type", "")
        content = getattr(msg, "content", "")
        if msg_type in {"human", "ai"} and isinstance(content, str) and content.strip():
            role = "user" if msg_type == "human" else "assistant"
            history.append(HistoryMessage(role=role, content=content))

    return SessionHistoryResponse(thread_id=thread_id, messages=history)


@app.delete("/api/sessions/{thread_id}")
async def clear_session(thread_id: str) -> dict[str, str]:
    """Delete conversation memory for a specific thread_id."""
    if hasattr(memory, "delete_thread"):
        await asyncio.to_thread(memory.delete_thread, thread_id)
    return {"status": "cleared", "thread_id": thread_id}


def run() -> None:
    uvicorn.run("backend.api:app", host="127.0.0.1", port=8000, reload=True)


if __name__ == "__main__":
    run()
