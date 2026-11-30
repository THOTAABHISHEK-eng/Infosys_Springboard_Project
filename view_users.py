"""Quick CLI utility to view all registered users and their focus settings in SQLite."""

import os
import sys
from pathlib import Path

# Ensure project root is in path
ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.database import SessionLocal
from backend.models import User, UserGoals, UserRule


def list_users():
    db = SessionLocal()
    try:
        users = db.query(User).all()
        print("=" * 80)
        print(f"  AI ATTENTION MANAGEMENT SYSTEM - REGISTERED ACCOUNTS ({len(users)} Total)")
        print("=" * 80)
        print(f"{'ID':<4} {'Username':<16} {'Full Name':<20} {'Role':<15} {'Email'}")
        print("-" * 80)
        for u in users:
            print(f"{u.id:<4} {u.username:<16} {(u.full_name or ''):<20} {(u.role or ''):<15} {u.email}")
            goals = db.query(UserGoals).filter(UserGoals.user_id == u.id).first()
            rules_cnt = db.query(UserRule).filter(UserRule.user_id == u.id).count()
            if goals:
                print(f"     -> Focus: {goals.daily_focus_hours}h/day | Distraction Cap: {goals.daily_distraction_cap_minutes}m | Target Score: {goals.target_focus_score} | Rules: {rules_cnt}")
            print("-" * 80)
    finally:
        db.close()


if __name__ == "__main__":
    list_users()
