import enum
from datetime import date
from typing import Optional, List
from sqlmodel import SQLModel, Field, Relationship

# ---------------- Enums for consistent data categories ----------------

class DocType(enum.Enum):
    """Enumeration for the type of document."""
    resume = "resume"
    cover_letter = "cover_letter"
    portfolio = "portfolio"

class AppStatus(enum.Enum):
    """Enumeration for the status of a job application."""
    submitted = "Submitted"
    interviewing = "Interviewing"
    offer = "Offer Received"
    rejected = "Rejected"

# ---------------- Database Table Models ----------------

class Application(SQLModel, table=True):
    """Represents a single job application."""
    id: Optional[int] = Field(default=None, primary_key=True)
    notes: str
    job_description: Optional[str] = Field(default=None)
    ats_score: Optional[int] = Field(default=None)
    status: AppStatus = Field(default=AppStatus.submitted)

    # --- Relationships ---
    documents: List["Document"] = Relationship(back_populates="application")
    interviews: List["Interview"] = Relationship(back_populates="application")

class Document(SQLModel, table=True):
    """Represents a single uploaded document related to an application."""
    id: Optional[int] = Field(default=None, primary_key=True)
    application_id: Optional[int] = Field(default=None, foreign_key="application.id")
    type: DocType
    file_path: str
    skills_extracted: Optional[str] = Field(default=None)
    style: Optional[str] = Field(default=None, description="e.g., Chronological, Functional")

    # --- Relationships ---
    application: Optional[Application] = Relationship(back_populates="documents")

class Interview(SQLModel, table=True):
    """Represents an interview event for a job application."""
    id: Optional[int] = Field(default=None, primary_key=True)
    application_id: Optional[int] = Field(default=None, foreign_key="application.id")
    stage: str = Field(description="e.g., Phone Screen, Technical Round 1")
    feedback: Optional[str] = Field(default=None)
    interview_date: date

    # --- Relationships ---
    application: Optional[Application] = Relationship(back_populates="interviews")
