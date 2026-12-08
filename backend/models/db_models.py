"""
db_models.py – SQLAlchemy ORM model definitions.

Includes:
- User: Registered user accounts
- AnalysisHistory: Persistent per-user analysis records
- RecommendationFeedback: Curated wellness suggestions and user feedback
"""

from datetime import datetime, timezone
import json
from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from backend.database import Base


class User(Base):
    """
    Represents a registered user.

    Columns
    -------
    id            : auto-increment primary key
    name          : display name (required)
    email         : unique login identifier
    password_hash : bcrypt hash – plain-text passwords are never stored
    created_at    : UTC timestamp set on INSERT
    """

    __tablename__ = "users"

    id: int = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name: str = Column(String(120), nullable=False)
    email: str = Column(String(255), unique=True, nullable=False, index=True)
    password_hash: str = Column(String(255), nullable=False)
    role: str = Column(String(20), nullable=False, default="user", index=True)
    age: int | None = Column(Integer, nullable=True)
    gender: str | None = Column(String(40), nullable=True)
    occupation: str | None = Column(String(120), nullable=True)
    wellness_goal: str | None = Column(String(120), nullable=True)
    created_at: datetime = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    analyses = relationship(
        "AnalysisHistory",
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="desc(AnalysisHistory.created_at)",
    )
    recommendation_feedbacks = relationship(
        "RecommendationFeedback",
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="desc(RecommendationFeedback.created_at)",
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<User id={self.id} email={self.email!r}>"


class AnalysisHistory(Base):
    """
    Represents a saved analysis record associated with an authenticated user.

    Columns
    -------
    id                  : auto-increment primary key
    user_id             : foreign key to users.id
    original_text       : input text analyzed (truncated to 2000 chars)
    dominant_emotion    : highest-confidence emotion category
    emotion_scores_json : JSON string containing dictionary of all emotion probabilities
    sentiment_label     : VADER baseline polarity (Positive, Negative, Neutral)
    compound_score      : VADER compound score (-1 to 1)
    source_type         : 'text' or 'file'
    created_at          : UTC timestamp of analysis
    """

    __tablename__ = "analysis_history"

    id: int = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id: int = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    original_text: str = Column(Text, nullable=False)
    dominant_emotion: str = Column(String(50), nullable=False, index=True)
    emotion_scores_json: str = Column(Text, nullable=False)
    sentiment_label: str = Column(String(20), nullable=False)
    compound_score: float = Column(Float, nullable=False)
    source_type: str = Column(String(20), default="text", nullable=False)
    created_at: datetime = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )

    user = relationship("User", back_populates="analyses")
    recommendations = relationship(
        "RecommendationFeedback",
        back_populates="analysis",
        cascade="all, delete-orphan",
        order_by="desc(RecommendationFeedback.created_at)",
    )

    @property
    def emotion_scores(self) -> dict[str, float]:
        """Deserialize stored JSON emotion scores into a Python dictionary."""
        try:
            return json.loads(self.emotion_scores_json)
        except Exception:
            return {}

    def __repr__(self) -> str:  # pragma: no cover
        return f"<AnalysisHistory id={self.id} user_id={self.user_id} dominant={self.dominant_emotion!r}>"


class RecommendationFeedback(Base):
    """
    Represents an evidence-based recommendation presented to a user and their feedback.

    Columns
    -------
    id                : auto-increment primary key
    user_id           : foreign key to users.id
    analysis_id       : optional foreign key to analysis_history.id
    suggestion_id     : stable identifier for the curated intervention
    suggestion_title  : title displayed to the user
    suggestion_text   : full text / description of the intervention
    category          : intervention category (Mindfulness, Movement, etc.)
    emotion_trigger   : emotion that triggered this recommendation
    action_step       : concrete 2-5 min action step
    status            : 'pending' | 'accepted' | 'rejected'
    created_at        : UTC timestamp when suggestion was presented
    updated_at        : UTC timestamp when feedback was recorded
    """

    __tablename__ = "recommendation_feedback"

    id: int = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id: int = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    analysis_id: int = Column(Integer, ForeignKey("analysis_history.id", ondelete="CASCADE"), nullable=True, index=True)
    suggestion_id: str = Column(String(80), nullable=False)
    suggestion_title: str = Column(String(150), nullable=False)
    suggestion_text: str = Column(Text, nullable=False)
    category: str = Column(String(50), nullable=False)
    emotion_trigger: str = Column(String(50), nullable=False)
    action_step: str = Column(Text, nullable=False, default="")
    status: str = Column(String(20), default="pending", nullable=False, index=True)
    created_at: datetime = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: datetime = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    user = relationship("User", back_populates="recommendation_feedbacks")
    analysis = relationship("AnalysisHistory", back_populates="recommendations")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<RecommendationFeedback id={self.id} user_id={self.user_id} status={self.status!r}>"

