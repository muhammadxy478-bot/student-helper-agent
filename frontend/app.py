import html
import os
import uuid

import httpx
import streamlit as st

BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")

st.set_page_config(
    page_title="Student Helper AI",
    page_icon="🎓",
    layout="centered",
    initial_sidebar_state="expanded",
)

# Subtle custom styling for StudyPlan cards and pills
st.markdown(
    """
    <style>
    .study-card {
        border: 1px solid rgba(128, 128, 128, 0.25);
        border-radius: 14px;
        padding: 1rem 1.2rem;
        background: rgba(99, 102, 241, 0.06);
        margin-top: 0.25rem;
    }
    .study-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 0.5rem;
        margin-bottom: 0.75rem;
        border-bottom: 1px solid rgba(128, 128, 128, 0.2);
        padding-bottom: 0.6rem;
    }
    .study-topic {
        font-size: 1.08rem;
        font-weight: 700;
        margin: 0;
    }
    .hours-badge {
        background: rgba(99, 102, 241, 0.18);
        border: 1px solid rgba(99, 102, 241, 0.45);
        border-radius: 999px;
        padding: 0.2rem 0.7rem;
        font-size: 0.82rem;
        font-weight: 600;
    }
    .section-label {
        font-size: 0.78rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        opacity: 0.75;
        font-weight: 700;
        margin: 0.65rem 0 0.35rem 0;
    }
    .concept-chips {
        display: flex;
        flex-wrap: wrap;
        gap: 0.4rem;
        margin-bottom: 0.5rem;
    }
    .concept-chip {
        background: rgba(128, 128, 128, 0.14);
        border: 1px solid rgba(128, 128, 128, 0.22);
        border-radius: 8px;
        padding: 0.3rem 0.6rem;
        font-size: 0.88rem;
        line-height: 1.35;
    }
    .action-list {
        margin: 0.2rem 0 0 0;
        padding-left: 1.2rem;
    }
    .action-list li {
        margin-bottom: 0.35rem;
        line-height: 1.45;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def check_backend_health(base_url: str) -> tuple[bool, str]:
    try:
        resp = httpx.get(f"{base_url}/health", timeout=1.5)
        if resp.status_code == 200:
            data = resp.json()
            return True, data.get("model", "connected")
        return False, f"HTTP {resp.status_code}"
    except Exception:
        return False, "unreachable"


def call_chat_api(base_url: str, message: str, thread_id: str) -> dict:
    resp = httpx.post(
        f"{base_url}/api/chat",
        json={"message": message, "thread_id": thread_id},
        timeout=60.0,
    )
    resp.raise_for_status()
    return resp.json()


def clear_backend_session(base_url: str, thread_id: str) -> None:
    try:
        httpx.delete(f"{base_url}/api/sessions/{thread_id}", timeout=3.0)
    except Exception:
        pass


def create_new_session() -> str:
    session_id = f"student_{uuid.uuid4().hex[:8]}"
    count = len(st.session_state.sessions) + 1
    st.session_state.sessions[session_id] = {
        "title": f"Chat {count}",
        "messages": [],
    }
    st.session_state.active_session = session_id
    return session_id


def render_study_plan(plan: dict) -> None:
    topic = html.escape(str(plan.get("topic", "Study Response")))
    hours = float(plan.get("estimated_hours", 0.0) or 0.0)
    concepts = plan.get("key_concepts") or []
    steps = plan.get("action_steps") or []

    hours_html = (
        f'<span class="hours-badge">⏱️ {hours:g} hrs</span>' if hours > 0 else ""
    )

    concepts_html = ""
    if concepts:
        chips = "".join(
            f'<div class="concept-chip">{html.escape(str(c))}</div>'
            for c in concepts
        )
        concepts_html = (
            '<div class="section-label">Key Points</div>'
            f'<div class="concept-chips">{chips}</div>'
        )

    steps_html = ""
    if steps:
        items = "".join(f"<li>{html.escape(str(s))}</li>" for s in steps)
        steps_html = (
            '<div class="section-label">Action Steps</div>'
            f'<ol class="action-list">{items}</ol>'
        )

    card_html = (
        '<div class="study-card">'
        '<div class="study-header">'
        f'<div class="study-topic">📘 {topic}</div>'
        f"{hours_html}"
        "</div>"
        f"{concepts_html}"
        f"{steps_html}"
        "</div>"
    )
    st.markdown(card_html, unsafe_allow_html=True)


# Initialize session state
if "sessions" not in st.session_state:
    st.session_state.sessions = {}
    create_new_session()

if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None

if "backend_url" not in st.session_state:
    st.session_state.backend_url = BACKEND_URL

active_id = st.session_state.active_session
current_session = st.session_state.sessions[active_id]
backend_ok, backend_info = check_backend_health(st.session_state.backend_url)

# Sidebar
with st.sidebar:
    st.title("🎓 Student Helper")
    st.caption("AI Teacher • English & Roman Urdu")

    if backend_ok:
        st.success(f"Backend Online ({backend_info})", icon="🟢")
    else:
        st.error("Backend Offline", icon="🔴")
        st.code("uv run uvicorn backend.api:app --reload", language="powershell")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("➕ New Chat", width="stretch", type="primary"):
            create_new_session()
            st.rerun()
    with col2:
        if st.button("🗑️ Clear Chat", width="stretch"):
            clear_backend_session(st.session_state.backend_url, active_id)
            current_session["messages"] = []
            st.rerun()

    st.divider()

    st.subheader("Quick Questions")
    quick_prompts = [
        "AI ki class timing kya hai?",
        "Programming Fundamentals ka schedule batao",
        "RAG kya hota hai?",
        "5 hard topics ke liye study hours batao",
    ]
    for prompt_text in quick_prompts:
        if st.button(prompt_text, width="stretch"):
            st.session_state.pending_prompt = prompt_text
            st.rerun()

    st.divider()

    st.subheader("Chat Sessions")
    for sid, sdata in list(st.session_state.sessions.items())[::-1]:
        is_active = sid == active_id
        label = f"💬 {sdata['title']}" + (" (Active)" if is_active else "")
        if st.button(label, key=f"sess_{sid}", width="stretch"):
            st.session_state.active_session = sid
            st.rerun()

    st.divider()
    with st.expander("⚙️ Backend Settings"):
        new_url = st.text_input("FastAPI URL", value=st.session_state.backend_url)
        if new_url.rstrip("/") != st.session_state.backend_url:
            st.session_state.backend_url = new_url.rstrip("/")
            st.rerun()
        st.caption(f"Swagger Docs: {st.session_state.backend_url}/docs")

    with st.expander("🛠️ Connected Tools"):
        st.markdown(
            "- **course_schedule** — Class timings (AI, ICT, Programming Fundamentals)\n"
            "- **define_term** — AI/CS terms (Agent, RAG, Checkpointer)\n"
            "- **study_hours** — Study hours calculator (easy / medium / hard)"
        )

# Main header
st.title("🎓 Student Helper AI")
st.caption("Class timings, AI terms, ya study plan — English ya Roman Urdu mein poochein.")

# Welcome message when chat is empty
if not current_session["messages"]:
    st.info(
        "Assalam-o-Alaikum! Main aap ka **AI Teacher & Student Helper** hoon. "
        "Neeche apna sawal likhein ya sidebar se koi quick question select karein."
    )

# Render chat history
for msg in current_session["messages"]:
    with st.chat_message(msg["role"], avatar="🧑‍🎓" if msg["role"] == "user" else "🎓"):
        if msg["role"] == "assistant" and msg.get("plan"):
            render_study_plan(msg["plan"])
        else:
            st.markdown(msg["content"])

# Read input from chat box or quick prompt button
user_prompt = st.chat_input("Apna sawal likhein... (e.g., AI ki class timing kya hai?)")
if st.session_state.pending_prompt:
    user_prompt = st.session_state.pending_prompt
    st.session_state.pending_prompt = None

if user_prompt:
    if not current_session["messages"]:
        short_title = user_prompt.strip()[:28]
        current_session["title"] = short_title + ("..." if len(user_prompt.strip()) > 28 else "")

    current_session["messages"].append({"role": "user", "content": user_prompt})
    with st.chat_message("user", avatar="🧑‍🎓"):
        st.markdown(user_prompt)

    with st.chat_message("assistant", avatar="🎓"):
        with st.spinner("Backend se jawab la raha hoon..."):
            try:
                data = call_chat_api(st.session_state.backend_url, user_prompt, active_id)
                structured = data.get("structured_response")
                if isinstance(structured, dict):
                    render_study_plan(structured)
                    current_session["messages"].append(
                        {
                            "role": "assistant",
                            "content": structured.get("topic", ""),
                            "plan": structured,
                        }
                    )
                else:
                    reply_text = data.get("reply") or "No response received."
                    st.markdown(reply_text)
                    current_session["messages"].append(
                        {"role": "assistant", "content": reply_text, "plan": None}
                    )
            except httpx.ConnectError:
                error_msg = (
                    "FastAPI backend chal nahi raha. Pehle alag terminal mein ye run karein:\n\n"
                    "`uv run uvicorn backend.api:app --reload`"
                )
                st.error(error_msg)
                current_session["messages"].append(
                    {"role": "assistant", "content": error_msg, "plan": None}
                )
            except httpx.HTTPStatusError as exc:
                detail = exc.response.text
                error_msg = f"Backend error ({exc.response.status_code}): {detail}"
                st.error(error_msg)
                current_session["messages"].append(
                    {"role": "assistant", "content": error_msg, "plan": None}
                )
            except Exception as exc:
                error_msg = f"Error aaya hai: {exc}"
                st.error(error_msg)
                current_session["messages"].append(
                    {"role": "assistant", "content": error_msg, "plan": None}
                )
