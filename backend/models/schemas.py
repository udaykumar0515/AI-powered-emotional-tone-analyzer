"""
schemas.py – Pydantic request/response schemas.

Passwords and hashes are never included in response models.
"""

from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, field_validator


# ── Auth ─────────────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120, examples=["Alice"])
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Name must not be blank.")
        return v.strip()


class AdminRegisterRequest(RegisterRequest):
    admin_setup_key: str = Field(..., min_length=1)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ── User / Profile ────────────────────────────────────────────────────────────

class UserOut(BaseModel):
    id: int
    name: str
    email: str
    role: str = "user"
    age: int | None = None
    gender: str | None = None
    occupation: str | None = None
    wellness_goal: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ProfileUpdateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    age: int | None = Field(default=None, ge=13, le=120)
    gender: str | None = Field(default=None, max_length=40)
    occupation: str | None = Field(default=None, max_length=120)
    wellness_goal: str | None = Field(default=None, max_length=120)

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Name must not be blank.")
        return v.strip()

    @field_validator("gender", "occupation", "wellness_goal")
    @classmethod
    def strip_optional(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.strip()
        return cleaned if cleaned else None


# ── Sentiment & Emotion ───────────────────────────────────────────────────────

class SentimentRequest(BaseModel):
    text: str = Field(..., min_length=1)


class SingleSentimentResult(BaseModel):
    original_text: str
    processed_text: str
    sentiment_label: str        # Positive | Negative | Neutral (VADER baseline)
    compound_score: float
    positive_score: float
    negative_score: float
    neutral_score: float
    # Detailed Emotion Classification & Guardrails
    emotions: dict[str, float] = Field(default_factory=dict)
    dominant_emotion: str = "neutral"
    crisis_flag: bool = False
    top_confidence: float = 0.0
    uncertainty_flag: bool = False
    confidence_note: str = ""
    saved_history_id: int | None = None


class SentimentResponse(BaseModel):
    results: list[SingleSentimentResult]
    summary: dict[str, int]     # {"Positive": n, "Negative": n, "Neutral": n}


# ── Analysis History ─────────────────────────────────────────────────────────

class AnalysisHistoryOut(BaseModel):
    id: int
    user_id: int
    original_text: str
    dominant_emotion: str
    emotion_scores: dict[str, float]
    sentiment_label: str
    compound_score: float
    source_type: str
    created_at: datetime

    model_config = {"from_attributes": True}


class AnalysisHistoryListResponse(BaseModel):
    items: list[AnalysisHistoryOut]
    total: int
    limit: int
    skip: int


class HistoryDeleteResponse(BaseModel):
    status: str = "deleted"
    id: int


# ── Wellness Recommendations & Feedback ──────────────────────────────────────

class RecommendationItem(BaseModel):
    id: int | None = None
    suggestion_id: str
    title: str
    category: str
    emotion_trigger: str
    description: str
    action_step: str
    status: str = "pending"
    created_at: datetime | None = None

    model_config = {"from_attributes": True}


class RecommendationRequest(BaseModel):
    analysis_id: int | None = None
    dominant_emotion: str | None = None
    emotions: dict[str, float] | None = None
    limit: int = Field(default=3, ge=1, le=10)


class RecommendationResponse(BaseModel):
    dominant_emotion: str
    analysis_id: int | None = None
    recommendations: list[RecommendationItem]


class FeedbackRequest(BaseModel):
    status: str = Field(..., pattern="^(accepted|rejected)$")
    note: str | None = None


class FeedbackResponse(BaseModel):
    id: int
    suggestion_id: str
    status: str
    updated_at: datetime

    model_config = {"from_attributes": True}


class AcceptanceAnalyticsResponse(BaseModel):
    total_decided: int
    accepted_count: int
    rejected_count: int
    pending_count: int
    acceptance_rate: float
    target_met: bool
    target_threshold: float = 80.0
    dominant_emotion_distribution: dict[str, int] = Field(default_factory=dict)

