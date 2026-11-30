"""
SQLAlchemy ORM Data Models for Attention Management
"""

from sqlalchemy import Column, Integer, String, Boolean, Float, DateTime, Text
from datetime import datetime
from .database import Base

class ActivityRecord(Base):
    __tablename__ = "activity_records"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(String(100), unique=True, index=True)
    session_id = Column(String(100), index=True)
    source = Column(String(20), default="browser")  # "browser" or "system"
    browser_name = Column(String(50), default="Google Chrome")
    app_name = Column(String(150), nullable=True)
    window_title = Column(String(300), nullable=True)
    process_name = Column(String(100), nullable=True)
    tab_id = Column(Integer, default=1)
    website_name = Column(String(200))
    domain = Column(String(150), index=True)
    url = Column(Text)
    event_type = Column(String(50), default="TAB_DWELL")
    category = Column(String(50), index=True)
    is_productive = Column(Boolean, default=True)
    duration_seconds = Column(Integer, default=1)
    idle_seconds = Column(Integer, default=0)
    user_id = Column(Integer, default=1, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow)

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), default="")
    bio = Column(Text, default="")
    role = Column(String(50), default="Software Developer")
    department = Column(String(100), default="Infosys Springboard")
    avatar_url = Column(String(300), default="")
    created_at = Column(DateTime, default=datetime.utcnow)

class UserGoals(Base):
    __tablename__ = "user_goals"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, unique=True, index=True, nullable=False)
    daily_focus_hours = Column(Float, default=4.0)
    daily_distraction_cap_minutes = Column(Integer, default=45)
    target_focus_score = Column(Integer, default=85)
    pomodoro_work_minutes = Column(Integer, default=25)
    pomodoro_break_minutes = Column(Integer, default=5)
    updated_at = Column(DateTime, default=datetime.utcnow)

class UserRule(Base):
    __tablename__ = "user_rules"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True, nullable=False)
    domain = Column(String(150), index=True, nullable=False)
    category = Column(String(50), default="OTHER")
    is_productive = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class FocusSession(Base):
    __tablename__ = "focus_sessions"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), unique=True, index=True)
    goal = Column(String(255))
    target_duration_minutes = Column(Integer, default=25)
    actual_duration_seconds = Column(Integer, default=0)
    interruptions_count = Column(Integer, default=0)
    focus_score = Column(Float, default=100.0)
    status = Column(String(50), default="COMPLETED") # COMPLETED, INTERRUPTED, IN_PROGRESS
    start_time = Column(DateTime, default=datetime.utcnow)
    end_time = Column(DateTime, nullable=True)

class DistractionEvent(Base):
    __tablename__ = "distraction_events"

    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String(100)) # RAPID_BOUNCE, FOCUS_VIOLATION, EXCESSIVE_SWITCH, PROLONGED_DISTRACTION
    severity = Column(String(20)) # LOW, MEDIUM, HIGH
    title = Column(String(200))
    description = Column(Text)
    domain = Column(String(150))
    timestamp = Column(DateTime, default=datetime.utcnow)

class CategoryOverride(Base):
    __tablename__ = "category_overrides"

    id = Column(Integer, primary_key=True, index=True)
    domain = Column(String(150), unique=True, index=True)
    category = Column(String(50))
    is_productive = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

