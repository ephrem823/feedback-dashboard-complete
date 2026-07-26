from pydantic import BaseModel, Field
from typing import Optional, Literal

# These two type aliases make the allowed values explicit in one place.
# If you ever need to add a new source or category, you change it here
# and Pydantic enforces it everywhere automatically.
SourceType = Literal["email", "chat", "survey", "phone", "social"]
CategoryType = Literal["Bug", "Feature Request", "Complaint", "Praise"]


class FeedbackCreate(BaseModel):
    """What we expect to receive when someone submits a new feedback entry."""

    customer_name: str = Field(..., min_length=1, max_length=100)
    source: SourceType
    message: str = Field(..., min_length=1, max_length=5000)

    # Category is optional on purpose — if it's left out, the NLP engine
    # will read the message and pick the most appropriate one automatically.
    category: Optional[CategoryType] = None

    class Config:
        json_schema_extra = {
            "example": {
                "customer_name": "Sara Tesfaye",
                "source": "email",
                "message": "The app keeps crashing every time I try to open my profile.",
                "category": None
            }
        }


class FeedbackResponse(BaseModel):
    """The shape of a feedback record when we send it back to the client."""

    id: str
    customer_name: str
    source: str
    message: str
    category: str
    created_at: str

    class Config:
        from_attributes = True


class CategoryStats(BaseModel):
    """A single row in the category breakdown — used by the dashboard charts."""

    category: str
    count: int
    percentage: float


class DashboardStats(BaseModel):
    """Everything the dashboard needs to render its stats cards and charts."""

    total_feedbacks: int
    category_stats: list[CategoryStats]
    sources: dict[str, int]
