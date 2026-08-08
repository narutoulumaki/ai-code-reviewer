"""Pydantic models for code review requests and responses."""
from __future__ import annotations

from enum import Enum
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class Severity(str, Enum):
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class Category(str, Enum):
    BUG = "Bug"
    SECURITY = "Security"
    PERFORMANCE = "Performance"
    CODE_QUALITY = "Code Quality"
    STYLE = "Style"


class ReviewDepth(str, Enum):
    QUICK = "Quick Scan"
    STANDARD = "Standard Review"
    DEEP = "Deep Audit"


SUPPORTED_LANGUAGES = ["Python", "JavaScript", "Java", "C++", "Ruby"]


# ---------------------------------------------------------------------------
# Review response schema
# ---------------------------------------------------------------------------


class ReviewIssue(BaseModel):
    """A single issue found during code review."""

    severity: Severity
    category: Category
    title: str = Field(description="Short title describing the issue")
    description: str = Field(description="Detailed explanation of the issue")
    line_number: int | None = Field(
        default=None, description="Line number where the issue occurs, if applicable"
    )
    suggested_fix: str = Field(
        description="Suggested code or explanation to fix the issue"
    )


class IssueCounts(BaseModel):
    """Issue counts broken down by severity."""

    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0


class ReviewResponse(BaseModel):
    """Complete structured code review response from Gemini."""

    summary: str = Field(description="Overall review summary")
    issues: list[ReviewIssue] = Field(default_factory=list)
    issue_counts: IssueCounts = Field(default_factory=IssueCounts)
    total_issues: int = 0
    is_error: bool = False


class ReviewRequest(BaseModel):
    """A code review request from the user."""

    code: str
    language: str
    review_depth: str
