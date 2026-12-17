
# Contrats de donnees Pydantic utilises aux frontieres de l'application.
# Ces modeles valident les entrees API, representent les analyses et servent
# egalement de format de sortie au modele Claude.
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class CallAnalysis(BaseModel):
    """
    Representation structuree de l'analyse d'un appel commercial.

    Les champs Literal limitent certaines valeurs a une liste connue.
    Les champs optionnels utilisent None lorsqu'une information n'est pas presente.
    """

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
    """
    Score deterministe de qualification d'un prospect.

    score est compris entre 0 et 100, et category doit rester coherente
    avec les seuils utilises par le calculateur de score.
    """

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


class TranscriptRequest(BaseModel):
    """
    Corps de requete attendu pour soumettre un transcript a l'analyse.

    min_length filtre les textes totalement absents. Le validateur complementaire
    traite egalement les chaines composees uniquement d'espaces.
    """

    transcript: str = Field(
        min_length=1,
        description="The phone call transcript to analyze."
    )

    @field_validator("transcript")
    @classmethod
    def validate_transcript(cls, value: str) -> str:
        # Nettoyage avant validation : les espaces en debut ou fin ne sont pas du contenu.
        value = value.strip()

        if not value:
            raise ValueError("Transcript cannot be empty.")

        return value


class AnalyzeCallResponse(BaseModel):
    """
    Representation complete du resultat interne d'une analyse.

    Elle assemble l'information extraite du transcript et le score calcule
    en deux objets Pydantic distincts.
    """

    analysis: CallAnalysis
    lead_score: LeadScore


class CallHistoryItem(BaseModel):
    """
    Representation compacte d'un appel dans la liste d'historique.

    Ce modele selectionne les champs utiles a un tableau sans transmettre
    le transcript complet ni le detail des raisons de score.
    """

    id: int
    created_at: str
    summary: str
    intent: str
    location: str | None
    score: int
    category: Literal["low", "medium", "high"]


class CallDetailResponse(BaseModel):
    """
    Representation complete d'un appel conserve en base.

    Ce modele sert aux reponses API apres lecture de l'identifiant,
    du transcript, de l'analyse complete et du score.
    """

    id: int
    created_at: str
    transcript: str
    analysis: CallAnalysis
    lead_score: LeadScore


from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class CallbackTaskCreate(BaseModel):
    call_id: int | None = None
    phone_number: str | None = None
    description: str = Field(min_length=1)
    due_at: datetime | None = None


class CallbackTaskResponse(BaseModel):
    id: int
    call_id: int | None
    phone_number: str | None
    description: str
    due_at: str | None
    status: Literal["pending", "completed", "cancelled"]
    created_at: str
    updated_at: str
