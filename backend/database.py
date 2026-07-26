from sqlalchemy import create_engine, Column, String, DateTime
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from datetime import datetime, timezone
from enum import Enum as PyEnum
import uuid
import os

# Default to SQLite locally so there's nothing to install or configure.
# Set DATABASE_URL in your environment to switch to PostgreSQL in production.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./feedback.db")

# SQLite needs this extra argument to work properly with FastAPI's threading model.
# PostgreSQL doesn't need it, so we only pass it when we're actually using SQLite.
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


# These are the only four categories the system knows about.
# Keeping them in an enum means we can reference them by name in code
# rather than scattering raw strings everywhere.
class CategoryEnum(str, PyEnum):
    BUG = "Bug"
    FEATURE_REQUEST = "Feature Request"
    COMPLAINT = "Complaint"
    PRAISE = "Praise"


class Feedback(Base):
    __tablename__ = "feedbacks"

    # UUID means IDs are globally unique and non-sequential —
    # nobody can guess other record IDs by incrementing a number.
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    customer_name = Column(String, nullable=False)
    source = Column(String, nullable=False)
    message = Column(String, nullable=False)
    category = Column(String, nullable=False)

    # Always store timestamps in UTC so there's no timezone confusion later.
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        # The "Z" suffix tells the frontend this is a UTC timestamp.
        return {
            "id": self.id,
            "customer_name": self.customer_name,
            "source": self.source,
            "message": self.message,
            "category": self.category,
            "created_at": self.created_at.isoformat() + "Z",
        }


# Create the table if it doesn't exist yet. Safe to call every startup —
# SQLAlchemy checks first and won't touch tables that are already there.
Base.metadata.create_all(bind=engine)


def get_db():
    # Opens a database session for a request and makes sure it gets
    # closed properly when the request finishes, even if something crashes.
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
