from agents.state import AgentState
from memory.mongo_client import save_case


def feedback_node(state: AgentState) -> AgentState:
    """Har draft ke baad automatically case save karo."""
    try:
        save_case({
            "case_id":            state.get("case_id", ""),
            "user_name":          state.get("user_name", ""),
            "user_query":         state.get("user_query", ""),
            "rti_category":       state.get("rti_category", ""),
            "target_department":  state.get("target_department", ""),
            "information_sought": state.get("information_sought", ""),
            "draft_status":       state.get("draft_status", ""),
            "relevant_sections":  state.get("relevant_sections", []),
            "pio_address":        state.get("pio_address", ""),
            "iteration_count":    state.get("iteration_count", 0),
        })
        print(f"Case saved: {state.get('case_id')}")
    except Exception as e:
        print(f"Save error: {e}")

    return state