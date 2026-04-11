from agents.state import AgentState
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
from datetime import date
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize LLM
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.0)


def draft_node(state: AgentState) -> AgentState:
    """
    RTI application draft generate karta hai.
    Section 6 format, PIO details, citations sab include hote hain.
    """

    today = date.today().strftime("%d %B %Y")

    # Qdrant se context banao
    context_text = ""
    for order in state.get("retrieved_orders", [])[:2]:
        text = order.get("payload", {}).get("text", "")
        if text:
            context_text += f"- {text[:200]}\n"

    sections_str = ", ".join(
        state.get("relevant_sections", ["S.6", "S.7", "S.19"])[:6]
    )

    citations_str = ", ".join(
        state.get("similar_case_citations", [])
    )

    prompt = (
    f"You are an expert RTI (Right to Information Act, 2005) application drafter in India.\n"
    f"Your job is to generate a legally valid, precise, and professional RTI application.\n\n"

    f"APPLICANT DETAILS:\n"
    f"- Name: {state.get('user_name')}\n"
    f"- Address: {state.get('user_address')}\n\n"

    f"AUTHORITY DETAILS:\n"
    f"- Department: {state.get('target_department')}\n"
    f"- PIO Designation: {state.get('pio_name', 'The Public Information Officer')}\n"
    f"- PIO Address: {state.get('pio_address')}\n\n"

    f"CASE DETAILS:\n"
    f"- User Query: {state.get('information_sought')}\n"
    f"- Category: {state.get('rti_category')}\n"
    f"- Date: {today}\n\n"

    f"LEGAL CONTEXT:\n"
    f"- Relevant Sections: {sections_str}\n"
    f"- Case References: {citations_str}\n\n"

    f"SUPPORTING CONTEXT:\n{context_text}\n\n"

    f"STRICT RULES (VERY IMPORTANT):\n"
    f"1. RTI must ONLY ask for information (records/documents/data), NOT opinions or explanations.\n"
    f"2. ALWAYS use 'Certified copies of records/documents' wherever applicable.\n"
    f"3. Subject must be highly specific (include company/authority name, issue, and time period).\n"
    f"4. Each point must be clear, precise, and legally valid.\n"
    f"5. DO NOT ask 'why', 'reason', or 'action to be taken'.\n"
    f"6. If details are missing, intelligently infer a reasonable time period like 'last 6 months' or 'last 1 year'.\n"
    f"7. Keep language formal and suitable for government submission.\n"
    f'8. For LABOUR cases specifically:\n'
    f'   - Labour Department does NOT have private company salary records\n'
    f'   - Ask for: complaints registered, inspection reports, action taken\n'
    f'   - Example: "Copy of complaint registered against [company] for '
    f'non-payment of wages"\n'
    f'   - Example: "Inspection report conducted by Labour Inspector at '
    f'[company] in last 2 years"\n'
    f'9. Applicant name must be in Title Case (First Letter Capital)\n'
    f'   - Wrong: "ayush nimje" → Correct: "Ayush Nimje"\n'
    f'10. "To" field must always use "The Public Information Officer" — '
    f'never use PIO designation in To field\n'

    f"OUTPUT FORMAT (STRICT — FOLLOW EXACTLY):\n\n"

    f"---APPLICATION START---\n"
    f"Date: {today}\n\n"

    f"To,\n"
    f"{state.get('pio_name', 'The Public Information Officer')},\n"
    f"{state.get('target_department')},\n"
    f"{state.get('pio_address')}\n\n"

    f"Subject: RTI Application — [Generate a specific subject]\n\n"

    f"Sir/Madam,\n\n"

    f"I, {state.get('user_name')}, a citizen of India, residing at "
    f"{state.get('user_address')}, hereby request the following information "
    f"under Section 6(1) of the Right to Information Act, 2005:\n\n"

    f"INFORMATION SOUGHT:\n"
    f"1. Certified copies of [specific record/document]\n"
    f"2. Certified copies of [specific record/document]\n"
    f"3. Certified copies of [specific record/document]\n"
    f"4. [Optional additional record if needed]\n\n"

    f"I undertake to pay the prescribed fee as per RTI rules.\n\n"

    f"If the requested information is not available with your office, kindly transfer "
    f"this application to the concerned Public Information Officer under Section 6(3) "
    f"of the RTI Act within 5 days.\n\n"

    f"As per Section 7(1) of the RTI Act, kindly provide the requested information "
    f"within 30 days of receipt of this application.\n\n"

    f"Thanking you,\n\n"

    f"Yours faithfully,\n"
    f"{state.get('user_name')}\n"
    f"{state.get('user_address')}\n"
    f"Date: {today}\n\n"

    f"---APPLICATION END---\n\n"

    f"---HINDI SUMMARY START---\n"
    f"Write 2-3 simple sentences in Hindi explaining what information is being requested.\n"
    f"---HINDI SUMMARY END---"
)
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        full_text = response.content

        # Extract application
        app_text = ""
        if "---APPLICATION START---" in full_text:
            app_text = full_text.split("---APPLICATION START---")[1]
            app_text = app_text.split("---APPLICATION END---")[0].strip()

        # Extract Hindi summary
        hindi_summary = ""
        if "---HINDI SUMMARY START---" in full_text:
            hindi_summary = full_text.split("---HINDI SUMMARY START---")[1]
            hindi_summary = hindi_summary.split("---HINDI SUMMARY END---")[0].strip()

        if not app_text:
            app_text = full_text

    except Exception as e:
        print(f"Draft error: {e}")
        app_text = f"Error generating draft: {e}"
        hindi_summary = ""

    return {
        **state,
        "draft_application": app_text,
        "draft_hindi_summary": hindi_summary,
        "draft_status": "ready",
    }