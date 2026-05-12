from __future__ import annotations

from pydantic import BaseModel, Field


class SignalPatch(BaseModel):
    favorite: bool | None = None
    read: bool | None = None
    ignored: bool | None = None
    difficulty_rating: int | None = Field(default=None, ge=1, le=5)
    topic_preference: str | None = None


class ProgressPatch(BaseModel):
    status: str | None = Field(default=None, pattern="^(not_started|active|blocked|done)$")
    mastery_score: float | None = Field(default=None, ge=0, le=1)
    notes: str | None = None


class TaskPatch(BaseModel):
    status: str | None = Field(default=None, pattern="^(not_started|active|done|skipped)$")
