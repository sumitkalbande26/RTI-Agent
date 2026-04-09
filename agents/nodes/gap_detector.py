from agents.state import AgentState
from dotenv import load_dotenv

load_dotenv()

REQUIRED_FIELDS = {
    "municipal_services": ["ward_number", "time_period"],
    "police":             ["fir_number_or_date", "police_station_name"],
    "education":          ["school_name", "time_period"],
    "health":             ["hospital_name", "time_period"],
    "public_works":       ["work_location", "time_period"],
    "revenue":            ["plot_or_survey_number", "village_or_area"],
    "electricity":        ["consumer_number", "area"],
    "labour":             ["company_name", "time_period"],
    "general":            ["department_name", "time_period"],
}

SPECIFIC_COMPANY_WORDS = [
    "pvt", "ltd", "limited", "private", "industries",
    "enterprise", "corp", "corporation", "solutions",
    "services", "associates", "brothers", "traders",
    "motors", "textiles", "chemicals", "steel", "foods",
]

GENERIC_COMPANY_WORDS = [
    "company", "employer", "malik", "firm",
    "factory", "office", "agency",
]

TIME_WORDS = [
    "month", "mahine", "year", "saal",
    "2022", "2023", "2024", "2025",
    "since", "se", "last", "pichle",
    "jan", "feb", "mar", "apr", "may", "jun",
    "jul", "aug", "sep", "oct", "nov", "dec",
    "january", "february", "march", "april",
    "august", "september", "october", "november", "december",
]


def gap_detector_node(state: AgentState) -> AgentState:
    gaps     = []
    category = state.get("rti_category", "general")
    query    = state.get("user_query", "").lower()

    required = REQUIRED_FIELDS.get(category, REQUIRED_FIELDS["general"])

    for field in required:

        if field == "company_name":
            has_specific = any(w in query for w in SPECIFIC_COMPANY_WORDS)
            has_generic  = any(w in query for w in GENERIC_COMPANY_WORDS)
            if not has_specific:
                gaps.append(
                    "Company ka poora registered naam kya hai? "
                    "(e.g. Shree Industries Pvt Ltd, ABC Traders Limited)"
                )

        elif field == "time_period":
            has_time = any(w in query for w in TIME_WORDS)
            if not has_time:
                gaps.append(
                    "Kaunse time period ka record chahiye? "
                    "(e.g. August 2024 se October 2024)"
                )

        elif field == "ward_number":
            has_ward = any(w in query for w in [
                "ward", "sector", "zone", "area", "no", "number"
            ])
            if not has_ward:
                gaps.append("Ward number ya specific location kya hai?")

        elif field == "fir_number_or_date":
            has_fir = any(w in query for w in [
                "fir", "complaint", "date", "number", "no."
            ])
            if not has_fir:
                gaps.append("FIR number ya complaint date kya hai?")

        elif field == "police_station_name":
            has_ps = any(w in query for w in [
                "thana", "station", "police", "ps"
            ])
            if not has_ps:
                gaps.append("Kaunse police station mein complaint/FIR thi?")

        elif field == "school_name":
            has_school = any(w in query for w in [
                "school", "vidyalaya", "college", "institution"
            ])
            if not has_school:
                gaps.append("School ya college ka poora naam kya hai?")

        elif field == "hospital_name":
            has_hosp = any(w in query for w in [
                "hospital", "clinic", "centre", "center", "dispensary"
            ])
            if not has_hosp:
                gaps.append("Hospital ya clinic ka naam kya hai?")

        elif field == "consumer_number":
            has_cons = any(w in query for w in [
                "consumer", "meter", "account", "number", "no"
            ])
            if not has_cons:
                gaps.append("Electricity consumer number kya hai?")

        elif field == "plot_or_survey_number":
            has_plot = any(w in query for w in [
                "plot", "survey", "khasra", "gat", "number", "no"
            ])
            if not has_plot:
                gaps.append("Plot number ya survey number kya hai?")

        elif field == "work_location":
            has_loc = any(w in query for w in [
                "ward", "village", "road", "area", "location",
                "jagah", "near", "behind"
            ])
            if not has_loc:
                gaps.append("Kaam ki location kya hai?")

        elif field == "village_or_area":
            has_area = any(w in query for w in [
                "village", "gaon", "area", "taluka", "district",
                "tehsil", "mandal"
            ])
            if not has_area:
                gaps.append("Village ya area ka naam kya hai?")

        elif field == "department_name":
            has_dept = any(w in query for w in [
                "department", "office", "vibhag", "ministry",
                "mantralaya", "collector", "tehsildar"
            ])
            if not has_dept:
                gaps.append(
                    "Kaunse government department se information chahiye?"
                )

    return {
        **state,
        "missing_info": gaps,
        "draft_status": "needs_info" if gaps else "in_progress",
    }