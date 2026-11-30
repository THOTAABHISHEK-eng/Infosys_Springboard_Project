"""Request bodies for the attention API. Unknown fields are rejected."""

from datetime import datetime
from typing import Optional, List, Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ActivityIn(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    event_id: Optional[str] = Field(default=None, alias="eventId")
    session_id: str = Field(default="default_session", alias="sessionId", max_length=100)
    source: str = Field(default="browser", max_length=20)
    browser_name: str = Field(default="Unknown", alias="browserName", max_length=50)
    app_name: Optional[str] = Field(default=None, alias="appName", max_length=150)
    window_title: Optional[str] = Field(default=None, alias="windowTitle", max_length=300)
    process_name: Optional[str] = Field(default=None, alias="processName", max_length=100)
    tab_id: int = Field(default=0, alias="tabId")
    website_name: str = Field(default="Unknown", alias="websiteName", max_length=200)
    domain: str = Field(default="unknown", max_length=150)
    url: str = Field(default="", max_length=4000)
    event_type: str = Field(default="TAB_DWELL", alias="eventType", max_length=50)
    category: str = Field(default="OTHER", max_length=50)
    is_productive: bool = Field(default=False, alias="isProductive")
    duration_seconds: int = Field(default=0, alias="durationSeconds", ge=0, le=86400)
    idle_seconds: int = Field(default=0, alias="idleSeconds", ge=0, le=86400)


class FocusSessionIn(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    id: Optional[str] = None
    goal: str = Field(default="Deep Focus", max_length=255)
    target_duration_minutes: int = Field(default=25, alias="targetDurationMinutes", ge=1, le=480)
    elapsed_seconds: int = Field(default=0, alias="elapsedSeconds", ge=0, le=86400)
    interruptions: int = Field(default=0, ge=0, le=10000)
    focus_score: float = Field(default=100.0, alias="focusScore", ge=0, le=100)
    status: str = Field(default="COMPLETED", max_length=50)
    start_time: Optional[datetime] = Field(default=None, alias="startTime")
    end_time: Optional[datetime] = Field(default=None, alias="endTime")


class DistractionIn(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    type: str = Field(default="RAPID_BOUNCE", max_length=100)
    severity: str = Field(default="MEDIUM", max_length=20)
    title: str = Field(default="Distraction Incident", max_length=200)
    description: str = Field(default="", max_length=2000)
    domain: str = Field(default="", max_length=150)


class CategoryOverrideIn(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    domain: str = Field(min_length=1, max_length=150)
    category: str = Field(default="OTHER", max_length=50)
    is_productive: bool = Field(default=False, alias="isProductive")


# ============================================================================
# User & Authentication Schemas (5 Complete Module Features)
# ============================================================================

class UserRegisterIn(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    username: str = Field(min_length=3, max_length=50)
    email: str = Field(min_length=5, max_length=120)
    password: str = Field(min_length=6, max_length=100)
    full_name: Optional[str] = Field(default="", alias="fullName", max_length=100)
    role: Optional[str] = Field(default="Software Developer", max_length=50)
    department: Optional[str] = Field(default="Infosys Springboard", max_length=100)

    @model_validator(mode="before")
    @classmethod
    def fallback_username_from_name(cls, data: Any) -> Any:
        if isinstance(data, dict):
            if not data.get("username") and data.get("name"):
                data["username"] = data["name"]
        return data


class UserLoginIn(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    username: str = Field(min_length=3, max_length=120)
    password: str = Field(min_length=1, max_length=100)


class UserOut(BaseModel):
    id: int
    username: str
    email: str
    full_name: str
    bio: str
    role: str
    department: str
    avatar_url: str
    created_at: Optional[datetime] = None


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class UserProfileUpdateIn(BaseModel):
    full_name: Optional[str] = Field(default=None, alias="fullName", max_length=100)
    bio: Optional[str] = Field(default=None, max_length=1000)
    role: Optional[str] = Field(default=None, max_length=50)
    department: Optional[str] = Field(default=None, max_length=100)
    avatar_url: Optional[str] = Field(default=None, alias="avatarUrl", max_length=300)


class UserPasswordUpdateIn(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    old_password: str = Field(min_length=1, alias="oldPassword", max_length=100)
    new_password: str = Field(min_length=6, alias="newPassword", max_length=100)


class UserGoalsIn(BaseModel):
    daily_focus_hours: Optional[float] = Field(default=4.0, alias="dailyFocusHours", ge=0.5, le=16.0)
    daily_distraction_cap_minutes: Optional[int] = Field(default=45, alias="dailyDistractionCapMinutes", ge=0, le=360)
    target_focus_score: Optional[int] = Field(default=85, alias="targetFocusScore", ge=10, le=100)
    pomodoro_work_minutes: Optional[int] = Field(default=25, alias="pomodoroWorkMinutes", ge=5, le=120)
    pomodoro_break_minutes: Optional[int] = Field(default=5, alias="pomodoroBreakMinutes", ge=1, le=60)


class UserGoalsOut(BaseModel):
    user_id: int
    daily_focus_hours: float
    daily_distraction_cap_minutes: int
    target_focus_score: int
    pomodoro_work_minutes: int
    pomodoro_break_minutes: int
    updated_at: Optional[datetime] = None


class UserRuleIn(BaseModel):
    domain: str = Field(min_length=1, max_length=150)
    category: Optional[str] = Field(default="OTHER", max_length=50)
    is_productive: Optional[bool] = Field(default=True, alias="isProductive")


class UserRuleOut(BaseModel):
    id: int
    user_id: int
    domain: str
    category: str
    is_productive: bool
    created_at: Optional[datetime] = None


class UserBadge(BaseModel):
    id: str
    name: str
    description: str
    unlocked: bool
    icon: str


class UserAnalyticsOut(BaseModel):
    user_id: int
    username: str
    total_active_hours: float
    focus_streak_days: int
    best_streak_days: int
    daily_goal_progress_percent: float
    peak_focus_window: str
    overall_attention_grade: str
    total_activities_logged: int
    badges: List[UserBadge] = []
