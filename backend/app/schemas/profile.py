from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    email: EmailStr
    full_name: str
    college: str
    degree: str
    branch: str
    graduation_year: int
    target_role: str
    target_companies: str
    preferred_language: str
    daily_study_goal_minutes: int
    theme_preference: str
    streak_days: int
    overall_readiness_score: float


class ProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    college: str | None = Field(default=None, max_length=180)
    degree: str | None = Field(default=None, max_length=120)
    branch: str | None = Field(default=None, max_length=120)
    graduation_year: int | None = Field(default=None, ge=2024, le=2032)
    target_role: str | None = Field(default=None, max_length=120)
    target_companies: str | None = Field(default=None, max_length=500)
    preferred_language: str | None = Field(default=None, max_length=40)
    daily_study_goal_minutes: int | None = Field(default=None, ge=15, le=480)
    theme_preference: Literal["light", "dark", "system"] | None = None
