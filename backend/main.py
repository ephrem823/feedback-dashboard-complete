from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import Feedback, get_db, CategoryEnum
from schemas import FeedbackCreate, FeedbackResponse, DashboardStats, CategoryStats
from nlp_categorizer import FeedbackCategorizer
from typing import List, Optional

app = FastAPI(
    title="Customer Feedback Intelligence Dashboard",
    description="Collects feedback from multiple sources and automatically figures out what kind it is.",
    version="1.0.0"
)

# Allow the React frontend to talk to this API during development.
# In production you'd swap these out for your actual domain.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    # Just a quick sanity check so you know the server is alive.
    return {
        "message": "Customer Feedback Intelligence Dashboard API",
        "status": "operational"
    }


@app.post("/feedbacks", response_model=FeedbackResponse, status_code=201)
def create_feedback(feedback: FeedbackCreate, db: Session = Depends(get_db)):
    """
    Save a new piece of feedback.

    If the person submitting didn't pick a category, we run the message
    through the NLP engine and let it decide. If they did pick one, we
    trust their judgment and skip the analysis entirely.
    """
    category = feedback.category or FeedbackCategorizer.categorize(feedback.message)

    db_feedback = Feedback(
        customer_name=feedback.customer_name,
        source=feedback.source,
        message=feedback.message,
        category=category
    )

    db.add(db_feedback)
    db.commit()
    db.refresh(db_feedback)

    return FeedbackResponse(**db_feedback.to_dict())


@app.get("/feedbacks", response_model=List[FeedbackResponse])
def list_feedbacks(
    category: Optional[str] = Query(None, description="Filter to a specific category"),
    source: Optional[str] = Query(None, description="Filter to a specific source channel"),
    search_text: Optional[str] = Query(None, description="Search inside the message text"),
    skip: int = Query(0, ge=0, description="How many records to skip — useful for pagination"),
    limit: int = Query(50, ge=1, le=100, description="How many records to return at once"),
    db: Session = Depends(get_db)
):
    """
    Pull back a list of feedbacks. All the filter parameters are optional —
    if you don't pass any, you just get the most recent 50 entries.
    """
    query = db.query(Feedback)

    if category:
        query = query.filter(Feedback.category == category)
    if source:
        query = query.filter(Feedback.source == source)
    if search_text:
        # Case-insensitive search so "Crash" and "crash" both match
        query = query.filter(Feedback.message.ilike(f"%{search_text}%"))

    feedbacks = query.order_by(Feedback.created_at.desc()).offset(skip).limit(limit).all()

    return [FeedbackResponse(**fb.to_dict()) for fb in feedbacks]


@app.get("/feedbacks/{feedback_id}", response_model=FeedbackResponse)
def get_feedback(feedback_id: str, db: Session = Depends(get_db)):
    """Fetch one specific feedback by its ID."""
    feedback = db.query(Feedback).filter(Feedback.id == feedback_id).first()

    if not feedback:
        raise HTTPException(status_code=404, detail="Couldn't find a feedback with that ID.")

    return FeedbackResponse(**feedback.to_dict())


@app.get("/stats", response_model=DashboardStats)
def get_statistics(db: Session = Depends(get_db)):
    """
    Returns the numbers the dashboard needs to draw its charts —
    how many feedbacks exist, broken down by category and by source.
    """
    total = db.query(func.count(Feedback.id)).scalar() or 0

    category_counts = (
        db.query(Feedback.category, func.count(Feedback.id))
        .group_by(Feedback.category)
        .all()
    )

    category_stats = [
        CategoryStats(
            category=cat,
            count=count,
            percentage=round((count / total * 100) if total > 0 else 0, 2)
        )
        for cat, count in category_counts
    ]

    source_counts = (
        db.query(Feedback.source, func.count(Feedback.id))
        .group_by(Feedback.source)
        .all()
    )

    sources = {source: count for source, count in source_counts}

    return DashboardStats(
        total_feedbacks=total,
        category_stats=category_stats,
        sources=sources
    )


@app.delete("/feedbacks/{feedback_id}", status_code=204)
def delete_feedback(feedback_id: str, db: Session = Depends(get_db)):
    """Remove a feedback entry permanently. Returns 204 with no body on success."""
    feedback = db.query(Feedback).filter(Feedback.id == feedback_id).first()

    if not feedback:
        raise HTTPException(status_code=404, detail="Couldn't find a feedback with that ID.")

    db.delete(feedback)
    db.commit()


@app.post("/feedbacks/{feedback_id}/categorize")
def recategorize_feedback(feedback_id: str, db: Session = Depends(get_db)):
    """
    Re-run the NLP engine on an existing feedback entry.
    Handy if you've updated the keyword lists and want to re-label old data,
    or if you just want to double-check what the system thinks about a message.
    """
    feedback = db.query(Feedback).filter(Feedback.id == feedback_id).first()

    if not feedback:
        raise HTTPException(status_code=404, detail="Couldn't find a feedback with that ID.")

    new_category = FeedbackCategorizer.categorize(feedback.message)
    feedback.category = new_category
    db.commit()

    return {
        "id": feedback_id,
        "new_category": new_category,
        "message": f"Re-analyzed and updated to '{new_category}'."
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
