from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import Feedback, get_db, CategoryEnum
from schemas import (
    FeedbackCreate, FeedbackResponse, DashboardStats, 
    CategoryStats, FeedbackFilter
)
from nlp_categorizer import FeedbackCategorizer
from typing import List, Optional

app = FastAPI(
    title="Customer Feedback Intelligence Dashboard",
    description="API for managing and analyzing customer feedback with NLP categorization",
    version="1.0.0"
)

# CORS middleware for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    """Health check endpoint"""
    return {
        "message": "Customer Feedback Intelligence Dashboard API",
        "status": "operational"
    }


@app.post("/feedbacks", response_model=FeedbackResponse)
def create_feedback(
    feedback: FeedbackCreate,
    db: Session = Depends(get_db)
):
    """
    Submit new feedback with automatic NLP categorization.
    
    If no category is provided, the system automatically analyzes
    the message and assigns the most appropriate category.
    """
    # Auto-categorize if not provided
    category = feedback.category or FeedbackCategorizer.categorize(feedback.message)
    
    # Validate category
    valid_categories = [e.value for e in CategoryEnum]
    if category not in valid_categories:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid category. Must be one of {valid_categories}"
        )
    
    # Create new feedback record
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
    category: Optional[str] = Query(None),
    source: Optional[str] = Query(None),
    search_text: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """
    List feedbacks with filtering and pagination.
    
    Query Parameters:
    - category: Filter by feedback category
    - source: Filter by feedback source (email, chat, etc.)
    - search_text: Search in feedback message text
    - skip: Pagination offset
    - limit: Number of records to return
    """
    query = db.query(Feedback)
    
    # Apply filters
    if category:
        query = query.filter(Feedback.category == category)
    if source:
        query = query.filter(Feedback.source == source)
    if search_text:
        query = query.filter(Feedback.message.ilike(f"%{search_text}%"))
    
    # Pagination and sorting
    feedbacks = query.order_by(Feedback.created_at.desc()).offset(skip).limit(limit).all()
    
    return [FeedbackResponse(**fb.to_dict()) for fb in feedbacks]


@app.get("/feedbacks/{feedback_id}", response_model=FeedbackResponse)
def get_feedback(feedback_id: str, db: Session = Depends(get_db)):
    """Get a specific feedback by ID"""
    feedback = db.query(Feedback).filter(Feedback.id == feedback_id).first()
    
    if not feedback:
        raise HTTPException(status_code=404, detail="Feedback not found")
    
    return FeedbackResponse(**feedback.to_dict())


@app.get("/stats", response_model=DashboardStats)
def get_statistics(db: Session = Depends(get_db)):
    """
    Get aggregated statistics for the dashboard.
    
    Returns:
    - Total feedback count
    - Count and percentage by category
    - Count by source
    """
    total = db.query(func.count(Feedback.id)).scalar() or 0
    
    # Category statistics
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
    
    # Source statistics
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


@app.delete("/feedbacks/{feedback_id}")
def delete_feedback(feedback_id: str, db: Session = Depends(get_db)):
    """Delete a feedback record"""
    feedback = db.query(Feedback).filter(Feedback.id == feedback_id).first()
    
    if not feedback:
        raise HTTPException(status_code=404, detail="Feedback not found")
    
    db.delete(feedback)
    db.commit()
    
    return {"message": "Feedback deleted successfully"}


@app.post("/feedbacks/{feedback_id}/categorize")
def recategorize_feedback(feedback_id: str, db: Session = Depends(get_db)):
    """Re-categorize a feedback using NLP"""
    feedback = db.query(Feedback).filter(Feedback.id == feedback_id).first()
    
    if not feedback:
        raise HTTPException(status_code=404, detail="Feedback not found")
    
    new_category = FeedbackCategorizer.categorize(feedback.message)
    feedback.category = new_category
    db.commit()
    
    return {
        "id": feedback_id,
        "new_category": new_category,
        "message": "Feedback recategorized successfully"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
