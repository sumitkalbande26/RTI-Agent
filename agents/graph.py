from langgraph.graph import StateGraph, END
from agents.state import AgentState
from agents.nodes.intake_node import intake_node
from agents.nodes.research_node import research_node
from agents.nodes.draft_node import draft_node
from agents.nodes.feedback_node import feedback_node
from agents.nodes.gap_detector import gap_detector_node
from dotenv import load_dotenv
import time

load_dotenv()


def should_draft(state: AgentState) -> str:
    name    = state.get("user_name", "").strip()
    address = state.get("user_address", "").strip()
    if name and address:
        return "draft"
    if state.get("iteration_count", 0) >= 2:
        return "draft"
    return "needs_info"


def research_with_retry(state: AgentState) -> AgentState:
    max_retries = 3
    for attempt in range(max_retries):
        try:
            result = research_node(state)
            if result.get("relevant_sections"):
                return result
            print(f"Attempt {attempt+1}: retrying...")
        except Exception as e:
            print(f"Attempt {attempt+1} failed: {e}")
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)
            else:
                return {
                    **state,
                    "relevant_sections":      ["S.6", "S.7", "S.19", "S.20"],
                    "retrieved_orders":       [],
                    "similar_case_citations": [],
                    "pio_name":               "The Public Information Officer",
                    "pio_address":            state.get("target_department", ""),
                }
    return state


def draft_with_retry(state: AgentState) -> AgentState:
    max_retries = 2
    for attempt in range(max_retries):
        try:
            result = draft_node(state)
            if result.get("draft_application"):
                return result
        except Exception as e:
            print(f"Draft attempt {attempt+1} failed: {e}")
            if attempt == max_retries - 1:
                return {
                    **state,
                    "draft_application":   "Draft generation failed. Please try again.",
                    "draft_hindi_summary": "",
                    "draft_status":        "error",
                }
    return state


def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("intake",       intake_node)
    graph.add_node("gap_detector", gap_detector_node)
    graph.add_node("research",     research_with_retry)
    graph.add_node("draft",        draft_with_retry)
    graph.add_node("feedback",     feedback_node)

    graph.set_entry_point("intake")
    graph.add_edge("intake", "gap_detector")

    graph.add_conditional_edges(
        "gap_detector",
        lambda s: "needs_info" if s.get("missing_info") else "research",
        {
            "needs_info": END,
            "research":   "research",
        }
    )

    graph.add_conditional_edges(
        "research",
        should_draft,
        {
            "draft":      "draft",
            "needs_info": END,
        }
    )

    graph.add_edge("draft",    "feedback")
    graph.add_edge("feedback", END)

    return graph.compile()


rti_agent = build_graph()