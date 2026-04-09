from tinydb import TinyDB, Query
from datetime import datetime
import os

# data/ folder mein JSON files banengi
os.makedirs("data", exist_ok=True)

# Teen tables — cases, feedback, users
_db = TinyDB("data/rti_cases.json")
cases_table    = _db.table("cases")
feedback_table = _db.table("feedback")
users_table    = _db.table("users")

Case     = Query()
Feedback = Query()
User     = Query()


def save_case(case_doc: dict):
    """User ka case save karo."""
    case_doc["created_at"] = datetime.now().isoformat()
    cases_table.upsert(case_doc, Case.case_id == case_doc.get("case_id"))
    print(f"Case saved: {case_doc.get('case_id')}")


def get_case(case_id: str) -> dict:
    """Past case resume karne ke liye."""
    results = cases_table.search(Case.case_id == case_id)
    return results[0] if results else None


def save_feedback(feedback_doc: dict):
    """User rating + feedback save karo."""
    feedback_doc["created_at"] = datetime.now().isoformat()
    feedback_table.insert(feedback_doc)
    print(f"Feedback saved: rating={feedback_doc.get('rating')}")


def get_user_history(user_id: str) -> list:
    """User ke past cases — personalization ke liye."""
    results = cases_table.search(Case.user_id == user_id)
    return sorted(results, key=lambda x: x.get("created_at", ""), reverse=True)[:5]


def get_all_cases() -> list:
    """Saare cases — debugging ke liye."""
    return cases_table.all()

def get_feedback_stats() -> dict:
    """
    Feedback stats nikalo — agent self-improvement ke liye.
    Kaunsi category mein rating kam hai?
    """
    all_feedback = feedback_table.all()
    if not all_feedback:
        return {}

    from collections import defaultdict
    category_ratings = defaultdict(list)

    for f in all_feedback:
        case = get_case(f.get("case_id", ""))
        if case:
            cat = case.get("rti_category", "general")
            category_ratings[cat].append(f.get("rating", 3))

    # Average rating per category
    stats = {}
    for cat, ratings in category_ratings.items():
        stats[cat] = {
            "avg_rating":   round(sum(ratings) / len(ratings), 2),
            "total_cases":  len(ratings),
            "needs_improvement": sum(ratings) / len(ratings) < 3.5
        }

    return stats


def get_weak_categories() -> list:
    """Rating 3.5 se kam wali categories — improve karni hain."""
    stats = get_feedback_stats()
    return [cat for cat, data in stats.items() if data.get("needs_improvement")]