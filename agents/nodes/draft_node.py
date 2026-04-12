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

    # Name Title Case fix karo pehle
    user_name    = state.get('user_name', '').title()
    user_address = state.get('user_address', '')
    rti_category = state.get('rti_category', '')
    target_dept  = state.get('target_department', '')
    pio_address  = state.get('pio_address', target_dept)

    prompt = (
    f"You are an expert RTI (Right to Information Act, 2005) application drafter in India.\n"
    f"Your job is to generate a legally valid, precise, and professional RTI application.\n\n"

    f"APPLICANT DETAILS:\n"
    f"- Name: {user_name}\n"
    f"- Address: {user_address}\n\n"

    f"AUTHORITY DETAILS:\n"
    f"- Department: {target_dept}\n"
    f"- PIO Address: {pio_address}\n\n"

    f"CASE DETAILS:\n"
    f"- Information Sought: {state.get('information_sought')}\n"
    f"- Original Query: {state.get('user_query')}\n"
    f"- Category: {rti_category}\n"
    f"- Date: {today}\n\n"

    f"LEGAL CONTEXT:\n"
    f"- Relevant Sections: {sections_str}\n"
    f"- Case References: {citations_str if citations_str else 'RTI Act 2005'}\n\n"

    f"SUPPORTING CONTEXT:\n{context_text}\n\n"

    f"STRICT RULES (FOLLOW EXACTLY):\n"
    f"1. RTI asks ONLY for records/documents/data — NEVER opinions, reasons, or actions\n"
    f"2. WRONG: 'Why was salary not paid?' or 'What action will be taken?'\n"
    f"   RIGHT: 'Certified copies of salary payment records for the period...'\n"
    f"3. Subject must be SPECIFIC — include entity name, issue, and time period\n"
    f"4. Each point must ask for a specific document or record\n"
    f"5. Use 'Certified copies of...' wherever applicable\n"
    f"6. If time period not mentioned — use 'last 1 year' as default\n"
    f"7. Keep language formal — suitable for government submission\n"
    f"8. Applicant name MUST be in Title Case — 'Ayush Nimje' not 'ayush nimje'\n"
    f"9. 'To' field MUST always be 'The Public Information Officer' — "
    f"never use designation\n\n"

    f"CATEGORY-SPECIFIC RULES:\n"
    f"GENERAL OUTPUT RULES:\n"
    f"- MINIMUM 3 information points — never just 1\n"
    f"- Each point must be different — no repetition\n"
    f"- Last point can ask for 'any other related records'\n"
    f"- Time period must be mentioned in EVERY point\n\n"
    f"[LABOUR]: Labour Dept does NOT have company salary records.\n"
    f"  Ask for: complaints registered against company, inspection reports,\n"
    f"  action taken reports, show-cause notices issued to employer\n\n"
    f"[MUNICIPAL]: NMC has ward-wise expenditure, contractor details, work orders.\n"
    f"  ALWAYS generate minimum 3-4 specific points. Ask for:\n"
    f"  Point 1: Total budget allocated AND actual expenditure for specific ward/period\n"
    f"  Point 2: Certified copies of work orders issued for specific ward/period\n"
    f"  Point 3: Contractor names, work details and payment records\n"
    f"  Point 4: Status of incomplete works if any\n"
    f"  NOTE: Always ask for BOTH allocation AND expenditure — just allocation is incomplete\n\n"
    f"[POLICE]: Police has FIR copies, ATR (Action Taken Report), case diary.\n"
    f"  Ask for: certified copy of FIR, ATR on complaint, chargesheet details,\n"
    f"  current status of case\n\n"
    f"[EDUCATION]: Education dept has teacher posts, salary, school grants.\n"
    f"  Ask for: sanctioned vs filled posts, salary disbursement records,\n"
    f"  grant utilization details for specific school and period\n\n"
    f"[REVENUE]: Collector has land records, mutation, 7/12 extracts.\n"
    f"  Ask for: certified copy of 7/12, mutation register entries,\n"
    f"  land acquisition records for specific plot/survey number\n\n"
    f"[HEALTH]: Hospital has procurement records, staff attendance, patient data.\n"
    f"  Ask for: medicine procurement records, staff duty roster,\n"
    f"  equipment purchase records for specific period\n\n"
    f"[ELECTRICITY]: MSEDCL has connection records, billing, outage logs.\n"
    f"  Ask for: meter reading records, billing calculation sheet,\n"
    f"  outage frequency report for specific consumer number\n\n"
    f"[PUBLIC_WORKS]: PWD has tender, contractor, work completion records.\n"
    f"  Ask for: tender documents, work order, contractor payment details,\n"
    f"  quality inspection report for specific work\n\n"

    f"OUTPUT FORMAT (STRICT — DO NOT DEVIATE):\n\n"

    f"---APPLICATION START---\n"
    f"Date: {today}\n\n"

    f"To,\n"
    f"The Public Information Officer,\n"
    f"{target_dept},\n"
    f"{pio_address}\n\n"

    f"Subject: RTI Application — [Write specific subject with entity name, "
    f"issue, and time period]\n\n"

    f"Sir/Madam,\n\n"

    f"I, {user_name}, a citizen of India, residing at "
    f"{user_address}, hereby request the following information "
    f"under Section 6(1) of the Right to Information Act, 2005:\n\n"

    f"INFORMATION SOUGHT:\n"
    f"1. [Specific record/document with time period]\n"
    f"2. [Specific record/document with time period]\n"
    f"3. [Specific record/document with time period]\n"
    f"4. [Additional record if relevant — else skip]\n\n"

    f"I undertake to pay the prescribed fee as per RTI rules.\n\n"

    f"If the requested information is not available with your office, kindly "
    f"transfer this application to the concerned Public Information Officer "
    f"under Section 6(3) of the RTI Act within 5 days.\n\n"

    f"As per Section 7(1) of the RTI Act, kindly provide the requested "
    f"information within 30 days of receipt of this application.\n\n"

    f"Thanking you,\n\n"

    f"Yours faithfully,\n"
    f"{user_name}\n"
    f"{user_address}\n"
    f"Date: {today}\n\n"

    f"Note: In case of non-receipt of information within 30 days, I reserve "
    f"the right to file a First Appeal under Section 19(1) of the RTI Act.\n"
    f"---APPLICATION END---\n\n"

    f"---HINDI SUMMARY START---\n"
    f"2-3 simple sentences in Hindi — kya information maangi gayi hai aur "
    f"agle steps kya hain.\n"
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