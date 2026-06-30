from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class FeedbackCreate(BaseModel):
    """Schema for creating new feedback"""
    customer_name: str = Field(..., min_length=1, max_length=100)
    source: str = Field(..., min_length=1, max_length=50)
    message: str = Field(..., min_length=1, max_length=5000)
    category: Optional[str] = None  # Optional, will be auto-categorized if not provided

    class Config:
        example = {
            "customer_name": "John Doe",
            "source": "email",
            "message": "The app keeps crashing on startup",
            "category": None
        }


class FeedbackResponse(BaseModel):
    """Schema for feedback response"""
    id: str
    customer_name: str
    source: str
    message: str
    category: str
    created_at: str

    class Config:
        from_attributes = True


class CategoryStats(BaseModel):
    """Schema for category statistics"""
    category: str
    count: int
    percentage: float


class DashboardStats(BaseModel):
    """Schema for dashboard statistics"""
    total_feedbacks: int
    category_stats: list[CategoryStats]
    sources: dict[str, int]


class FeedbackFilter(BaseModel):
    """Schema for filtering feedbacks"""
    category: Optional[str] = None
    source: Optional[str] = None
    search_text: Optional[str] = None
