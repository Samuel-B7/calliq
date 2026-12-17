
from typing import Literal

from pydantic import BaseModel, Field


class CallAnalysis(BaseModel):
    """Structured analysis of a commercial phone call."""

    language: str = Field(
        description="Language spoken during the call."
    )

    summary: str = Field(
        description="Short summary of the conversation."
    )

    intent: Literal[
        "property_search",
        "pricing_question",
        "appointment_request",
        "complaint",
        "other",
    ]

    location: str | None = Field(
        default=None,
        description="Desired location, if mentioned."
    )

    property_type: str | None = Field(
        default=None,
        description="Type of property requested."
    )

    budget: float | None = Field(
        default=None,
        description="Budget as a numerical amount."
    )

    currency: str | None = Field(
        default=None,
        description="Currency code, e.g. ILS or EUR."
    )

    timeline: str | None = Field(
        default=None,
        description="Expected purchase or rental timeline."
    )

    callback_requested: bool = Field(
        description=(
            "True if the prospect explicitly asks "
            "to be called back. False otherwise."
        )
    )

    interest_level: Literal[
        "low",
        "medium",
        "high",
        "unknown",
    ]

    lead_status: Literal[
        "qualified",
        "unqualified",
        "needs_review",
    ]

    objections: list[str] = Field(
        default_factory=list,
        description="Objections expressed by the prospect."
    )

    next_action: str = Field(
        description="Recommended next commercial action."
    )

class LeadScore(BaseModel):
    """Deterministic commercial lead qualification score."""

    score: int = Field(ge=0, le=100)

    category: Literal[
        "low",
        "medium",
        "high",
    ]

    breakdown: dict[str, int]

    reasons: list[str] = Field(
        default_factory=list,
        description="Reasons supporting the score."
    )