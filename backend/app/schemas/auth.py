from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    college: str = Field(default="", max_length=180)
    branch: str = Field(default="Computer Science", max_length=120)
    graduation_year: int = Field(default=2027, ge=2024, le=2032)
    target_role: str = Field(default="Software Development Engineer", max_length=120)


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    role: str = "student"
    is_demo: bool = False
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublic


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ForgotPasswordResponse(BaseModel):
    message: str
    delivery_mode: str  # "smtp" | "dev_preview" | "none"
    expires_in_minutes: int
    dev_reset_link: str | None = None


class ResetPasswordValidateResponse(BaseModel):
    valid: bool
    email_hint: str | None = None
    message: str


class ResetPasswordConfirmRequest(BaseModel):
    token: str = Field(..., min_length=16, max_length=256)
    new_password: str = Field(..., min_length=8, max_length=128)


class ResetPasswordConfirmResponse(BaseModel):
    message: str
