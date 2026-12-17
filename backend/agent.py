from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_core.tools import tool
from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from langgraph.checkpoint.memory import InMemorySaver

# Load GROQ_API_KEY from project root .env (works regardless of working directory)
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_PROJECT_ROOT / ".env")
load_dotenv()

# ==========================================
# STEP 1: Tools (@tool functions)
# ==========================================
@tool
def course_schedule(course_name: str) -> str:
    """Returns the class timings and days for a given course."""
    schedules = {
        "programming fundamentals": "Monday & Wednesday, 9:00 AM - 10:30 AM (Lab: Friday 11:00 AM)",
        "ict": "Tuesday & Thursday, 11:00 AM - 12:30 PM",
        "ai": "Monday & Thursday, 2:00 PM - 3:30 PM",
    }
    return schedules.get(
        course_name.lower(),
        f"No exact schedule found for '{course_name}'. Standard classes run Mon-Fri 9 AM to 4 PM.",
    )


@tool
def define_term(term: str) -> str:
    """Explains an AI or computer science term in simple words."""
    terms = {
        "agent": "An AI system that uses an LLM to reason and call tools in a loop to solve tasks.",
        "rag": "Retrieval-Augmented Generation: connecting an LLM to external documents/notes for accurate answers.",
        "checkpointer": "A memory mechanism in LangGraph/LangChain that saves conversation state per thread_id.",
    }
    return terms.get(
        term.lower(),
        f"'{term}' is a core technical concept. Ask me to elaborate on how it works in practice!",
    )


@tool
def study_hours(topics_count: int, difficulty: str = "medium") -> str:
    """Estimates required study hours based on number of topics and difficulty (easy, medium, hard)."""
    multipliers = {"easy": 1.0, "medium": 1.5, "hard": 2.5}
    factor = multipliers.get(difficulty.lower(), 1.5)
    total_hours = round(topics_count * factor, 1)
    return f"Estimated study time for {topics_count} {difficulty} topics: {total_hours} hours."


# ==========================================
# STEP 3: Level Up (Structured Output Schema)
# ==========================================
class StudyPlan(BaseModel):
    """Final structured response returned to the student for every answer."""
    topic: str = Field(description="The main subject, course, or topic the student asked about")
    estimated_hours: float = Field(description="Total recommended study hours (use 0.0 if not applicable)")
    key_concepts: list[str] = Field(description="Key facts, schedules, definitions, or 3 to 5 high-yield concepts")
    action_steps: list[str] = Field(description="Step-by-step study advice or direct answer details from the teacher")


# ==========================================
# STEP 2: Agent + Memory (create_agent)
# ==========================================
memory = InMemorySaver()
_agent = None


def get_agent():
    """Lazily create and return the LangChain agent so module import doesn't require GROQ_API_KEY."""
    global _agent
    if _agent is None:
        _agent = create_agent(
            model="groq:openai/gpt-oss-120b",
            tools=[course_schedule, define_term, study_hours],
            system_prompt=(
                "You are a supportive, knowledgeable AI Teacher and Student Helper. "
                "Use your tools to check class timings, define AI terms, and estimate study hours. "
                "Remember the student's name and previous questions in the conversation. "
                "LANGUAGE RULE: Always reply ONLY in English or Roman Urdu (using Latin/English alphabet). "
                "If the student asks in Roman Urdu, write ALL StudyPlan fields (topic, key_concepts, action_steps) in Roman Urdu. "
                "If they ask in English, write them in English. "
                "NEVER use Hindi (Devanagari script) or Urdu Arabic script. "
                "IMPORTANT: Always provide your final answer by calling the StudyPlan tool. Never reply with plain text."
            ),
            checkpointer=memory,
            response_format=ToolStrategy(StudyPlan),  # Uses tool calling so it works with Groq tools
        )
    return _agent


# ==========================================
# Run the Agent (CLI Mode)
# ==========================================
if __name__ == "__main__":
    agent = get_agent()
    config = {"configurable": {"thread_id": "student_session_1"}}

    print("🎓 Student Helper Agent Ready! (Type 'exit' to quit)\n")
    while True:
        user_input = input("You: ")
        if user_input.lower() in ["exit", "quit"]:
            break

        result = agent.invoke(
            {"messages": [{"role": "user", "content": user_input}]},
            config=config,
        )

        if "structured_response" in result and result["structured_response"]:
            plan: StudyPlan = result["structured_response"]
            print("\n📘 Structured StudyPlan Output:")
            print(f"  Topic: {plan.topic}")
            print(f"  Estimated Hours: {plan.estimated_hours}")
            print(f"  Key Concepts: {', '.join(plan.key_concepts)}")
            print("  Action Steps:")
            for step in plan.action_steps:
                print(f"   - {step}")
            print()
        else:
            print(f"\nTeacher:\n{result['messages'][-1].content}\n")
