import json
import uuid
from agents.state import AgentState
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
from dotenv import load_dotenv

load_dotenv()

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

CATEGORY_KEYWORDS = {
    "municipal_services": ["road", "sadak", "nali", "drainage", "light",
                           "garbage", "kachra", "water", "paani", "municipal",
                           "nmc", "ward", "footpath", "gutter", "sweeping"],
    "police":             ["fir", "police", "thana", "complaint", "arrest",
                           "crime", "theft", "chor", "assault", "case", "chori"],
    "education":          ["school", "teacher", "scholarship", "fees",
                           "vidyalaya", "admission", "result", "marks", "student"],
    "health":             ["hospital", "doctor", "medicine", "health",
                           "ambulance", "nurse", "treatment", "swasthya", "dawai"],
    "public_works":       ["bridge", "pul", "building", "construction",
                           "nirman", "tender", "contractor", "pwd"],
    "revenue":            ["land", "zameen", "plot", "7/12", "mutation",
                           "ferfar", "record", "collector", "tehsildar"],
    "electricity":        ["bijli", "electricity", "meter", "msedcl",
                           "mseb", "power", "transformer", "current", "voltage"],
    "labour":             ["salary", "salari", "wages", "labour", "labor",
                           "employer", "employee", "paisa", "payment", "company",
                           "firm", "factory", "kaam", "majdoor", "naukri",
                           "job", "pf", "provident", "gratuity", "bonus",
                           "overtime", "dismissal", "termination", "fired"],
}

DEPARTMENT_MAP = {
    "municipal_services": "Nagpur Municipal Corporation",
    "police":             "Nagpur City Police Commissionerate",
    "education":          "Zila Parishad Nagpur — Education Department",
    "health":             "Government Medical College and Hospital Nagpur",
    "public_works":       "Public Works Department — Nagpur Division",
    "revenue":            "District Collector Office Nagpur",
    "electricity":        "Maharashtra State Electricity Distribution Company Limited — Nagpur",
    "labour":             "Labour Commissioner Office, Nagpur",
    "general":            "Concerned Government Department, Nagpur",
}    

def detect_category(query: str) -> str:
    query_lower = query.lower()
    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(kw in query_lower for kw in keywords):
            return category
    return "general"


def intake_node(state: AgentState) -> AgentState:
    query    = state["user_query"]
    category = detect_category(query)

    prompt = (
        f'You are an RTI (Right to Information Act 2005) expert in India.\n\n'
        f'User query (Hindi/English/Hinglish): "{query}"\n\n'
        f'IMPORTANT RULES:\n'
        f'- Respond ONLY in valid JSON\n'
        f'- ALL values must be in ENGLISH only\n'
        f'- No markdown, no explanation, no backticks\n'
        f'- user_name and user_address are already provided\n'
        f'- Do NOT add them to missing_for_application\n'
        f'- Only add domain-specific missing info like ward_number, time_period, fir_number\n\n'
        f'{{\n'
        f'  "language": "hindi" or "english" or "hinglish",\n'
        f'  "rti_category": "{category}",\n'
        f'  "information_sought": "Exactly what specific information to request — clear English, 1-2 sentences",\n'
        f'  "target_department": "Exact English name of the government department in Nagpur",\n'
        f'  "missing_for_application": []\n'
        f'}}'
    )

    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        raw = response.content.strip()

        if "```" in raw:
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        analysis = json.loads(raw.strip())

    except Exception as e:
        print(f"LLM parse error: {e}")
        analysis = {
            "language":                "hinglish",
            "rti_category":            category,
            "information_sought":      query,
            "target_department":       DEPARTMENT_MAP.get(category, "Concerned Department"),
            "missing_for_application": [],
        }

    return {
        **state,
        "case_id":                state.get("case_id") or str(uuid.uuid4())[:8],
        "rti_category":           analysis.get("rti_category", category),
        "target_department":      analysis.get("target_department", DEPARTMENT_MAP.get(category)),
        "information_sought":     analysis.get("information_sought", query),
        "user_language":          analysis.get("language", "hinglish"),
        "missing_info":           analysis.get("missing_for_application", []),
        "iteration_count":        state.get("iteration_count", 0) + 1,
        "is_exempt":              False,
        "draft_status":           "in_progress",
        "retrieved_orders":       state.get("retrieved_orders", []),
        "relevant_sections":      state.get("relevant_sections", []),
        "similar_case_citations": state.get("similar_case_citations", []),
        "draft_application":      state.get("draft_application", ""),
        "draft_hindi_summary":    state.get("draft_hindi_summary", ""),
        "pio_name":               state.get("pio_name", ""),
        "pio_address":            state.get("pio_address", ""),
        "exemption_reason":       state.get("exemption_reason", ""),
        "user_rating":            state.get("user_rating"),
        "user_feedback_text":     state.get("user_feedback_text"),
    }