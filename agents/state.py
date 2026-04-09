from typing import TypedDict, List, Optional


class AgentState(TypedDict):

    # --- User input ---
    case_id: str
    user_query: str
    user_name: str
    user_address: str
    user_language: str

    # --- Intake analysis ---
    rti_category: str
    target_department: str
    information_sought: str

    # --- PIO details ---
    pio_name: str
    pio_address: str

    # --- Research ---
    retrieved_orders: List[dict]
    relevant_sections: List[str]
    similar_case_citations: List[str]

    # --- Exemption ---
    is_exempt: bool
    exemption_reason: str

    # --- Gap detection ---
    missing_info: List[str]
    iteration_count: int

    # --- Draft ---
    draft_application: str
    draft_hindi_summary: str
    draft_status: str

    # --- Feedback ---
    user_rating: Optional[int]
    user_feedback_text: Optional[str]