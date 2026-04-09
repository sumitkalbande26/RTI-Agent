from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import sys
import os
import traceback
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.graph import rti_agent
from memory.mongo_client import save_case, save_feedback

app = FastAPI(
    title="RTI Deep Agent API",
    description="Autonomous RTI application generator for Indian citizens",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    user_query:   str
    user_name:    str
    user_address: str
    case_id:      Optional[str] = ""


class FeedbackRequest(BaseModel):
    case_id:       str
    rating:        int
    feedback_text: Optional[str] = ""


class ChatResponse(BaseModel):
    case_id:             str
    draft_application:   str
    draft_hindi_summary: str
    draft_status:        str
    rti_category:        str
    target_department:   str
    pio_name:            str
    pio_address:         str
    relevant_sections:   list
    missing_info:        list
    message:             str


@app.get("/")
def root():
    return {
        "message": "RTI Deep Agent API running!",
        "version": "1.0.0",
        "endpoints": ["/chat", "/feedback", "/case/{id}", "/stats", "/health"]
    }


@app.get("/health")
def health():
    return {"status": "healthy", "agent": "ready"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    if not request.user_query.strip():
        raise HTTPException(status_code=400, detail="user_query cannot be empty")
    if not request.user_name.strip():
        raise HTTPException(status_code=400, detail="user_name cannot be empty")
    if not request.user_address.strip():
        raise HTTPException(status_code=400, detail="user_address cannot be empty")

    try:
        result = rti_agent.invoke({
            "user_query":             request.user_query,
            "user_name":              request.user_name,
            "user_address":           request.user_address,
            "user_language":          "",
            "case_id":                request.case_id or "",
            "rti_category":           "",
            "target_department":      "",
            "information_sought":     "",
            "pio_name":               "",
            "pio_address":            "",
            "retrieved_orders":       [],
            "relevant_sections":      [],
            "similar_case_citations": [],
            "is_exempt":              False,
            "exemption_reason":       "",
            "missing_info":           [],
            "iteration_count":        0,
            "draft_application":      "",
            "draft_hindi_summary":    "",
            "draft_status":           "",
            "user_rating":            None,
            "user_feedback_text":     None,
        })

        missing = result.get("missing_info", [])

        if missing:
            return ChatResponse(
                case_id             = result.get("case_id", ""),
                draft_application   = "",
                draft_hindi_summary = "",
                draft_status        = "needs_info",
                rti_category        = result.get("rti_category", ""),
                target_department   = result.get("target_department", ""),
                pio_name            = "",
                pio_address         = "",
                relevant_sections   = [],
                missing_info        = missing,
                message             = "Kuch aur info chahiye: " + ", ".join(missing),
            )

        save_case({
            "case_id":           result.get("case_id", ""),
            "user_query":        request.user_query,
            "user_name":         request.user_name,
            "rti_category":      result.get("rti_category", ""),
            "target_department": result.get("target_department", ""),
            "draft_status":      result.get("draft_status", ""),
        })

        return ChatResponse(
            case_id             = result.get("case_id", ""),
            draft_application   = result.get("draft_application", ""),
            draft_hindi_summary = result.get("draft_hindi_summary", ""),
            draft_status        = result.get("draft_status", "ready"),
            rti_category        = result.get("rti_category", ""),
            target_department   = result.get("target_department", ""),
            pio_name            = result.get("pio_name", ""),
            pio_address         = result.get("pio_address", ""),
            relevant_sections   = result.get("relevant_sections", []),
            missing_info        = [],
            message             = "RTI application ready!",
        )

    except Exception as e:
     traceback.print_exc()  # ← yeh add karo
     raise HTTPException(status_code=500, detail=f"Agent error: {str(e)}")


@app.post("/feedback")
def feedback(request: FeedbackRequest):
    if not 1 <= request.rating <= 5:
        raise HTTPException(status_code=400, detail="Rating must be 1-5")
    save_feedback({
        "case_id":       request.case_id,
        "rating":        request.rating,
        "feedback_text": request.feedback_text,
    })
    return {"message": "Feedback saved!", "case_id": request.case_id}


@app.get("/case/{case_id}")
def get_case_by_id(case_id: str):
    from memory.mongo_client import get_case
    case = get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    return case


@app.get("/stats")
def get_stats():
    from memory.mongo_client import get_feedback_stats, get_weak_categories, get_all_cases
    return {
        "total_cases":     len(get_all_cases()),
        "category_stats":  get_feedback_stats(),
        "weak_categories": get_weak_categories(),
    }