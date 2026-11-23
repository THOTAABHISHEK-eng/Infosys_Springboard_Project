import math
from collections import Counter
from config import (
    PRODUCTIVE_CATEGORIES,
    DISTRACTING_CATEGORIES,
    CATEGORY_PENALTY_WEIGHTS,
    DEEP_FOCUS_MIN_SECONDS,
    MAX_SWITCHES_PER_MINUTE,
    MAX_TOTAL_SWITCHES,
    IDLE_RATIO_THRESHOLD,
)


def get_focus_rating(score: float) -> str:
    """Maps a numeric 0-100 score into a qualitative rating band."""
    if score >= 80:
        return "Excellent"
    elif score >= 60:
        return "Good"
    elif score >= 40:
        return "Average"
    return "Poor"


def _extract_session_aggregates(events: list[dict]) -> dict:
    """Aggregates durations, switches, focus streaks, and distraction hotspots from raw events."""
    total_duration = sum(e.get("duration_seconds", 0) for e in events)
    total_idle = sum(e.get("idle_seconds", 0) for e in events)
    total_active = sum(e.get("active_seconds", 0) for e in events)
    total_switches = sum(1 for e in events if e.get("is_switch", False))

    # Dual-source breakdown
    system_active = sum(e.get("active_seconds", 0) for e in events if e.get("source") == "system")
    browser_active = sum(e.get("active_seconds", 0) for e in events if e.get("source") == "browser")
    system_switches = sum(1 for e in events if e.get("is_switch", False) and e.get("source") == "system")
    browser_switches = sum(1 for e in events if e.get("is_switch", False) and e.get("source") == "browser")

    category_active_seconds = {cat: 0 for cat in CATEGORY_PENALTY_WEIGHTS}
    distraction_sources = Counter()
    rapid_switch_targets = Counter()
    interrupted_work_sessions = []

    deep_focus_blocks = 0
    current_focus_streak = 0
    max_focus_streak = 0
    last_productive_title = None

    for event in events:
        cat = event.get("category", "Other")
        app = event.get("app_name", "Unknown")
        display_name = event.get("display_name", app)
        title = event.get("window_title", "")
        source = event.get("source", "system")
        domain = event.get("domain", "")
        active_sec = event.get("active_seconds", 0)
        idle_sec = event.get("idle_seconds", 0)
        duration_sec = event.get("duration_seconds", 0)

        category_active_seconds[cat] = category_active_seconds.get(cat, 0) + active_sec

        target_label = f"[{source.upper()}] {display_name}"
        if domain:
            target_label += f" ({domain})"

        if cat in DISTRACTING_CATEGORIES and active_sec > 0:
            distraction_sources[target_label] += active_sec

        if event.get("is_switch", False) and duration_sec < 15:
            rapid_switch_targets[target_label] += 1

        if cat in PRODUCTIVE_CATEGORIES and idle_sec == 0:
            current_focus_streak += active_sec
            if current_focus_streak > max_focus_streak:
                max_focus_streak = current_focus_streak
            last_productive_title = target_label
        else:
            if current_focus_streak >= DEEP_FOCUS_MIN_SECONDS:
                deep_focus_blocks += 1
            elif current_focus_streak > 30 and last_productive_title:
                interrupted_work_sessions.append({
                    "work_window": last_productive_title,
                    "sustained_seconds": current_focus_streak,
                    "interrupted_by": f"{cat}: {target_label}",
                })
            current_focus_streak = 0
            last_productive_title = None

    if current_focus_streak >= DEEP_FOCUS_MIN_SECONDS:
        deep_focus_blocks += 1

    return {
        "total_duration": total_duration,
        "total_idle": total_idle,
        "total_active": total_active,
        "total_switches": total_switches,
        "system_active_seconds": system_active,
        "browser_active_seconds": browser_active,
        "system_switches": system_switches,
        "browser_switches": browser_switches,
        "category_active_seconds": category_active_seconds,
        "deep_focus_blocks": deep_focus_blocks,
        "max_focus_streak": max_focus_streak,
        "distraction_sources": distraction_sources,
        "rapid_switch_targets": rapid_switch_targets,
        "interrupted_work_sessions": interrupted_work_sessions,
    }


def calculate_focus_score(events: list[dict]) -> dict:
    """
    Computes a continuous, velocity-normalized Focus Score (0-100) combining
    both Windows desktop apps and browser tabs into a unified attention metric.
    """
    if not events:
        return {
            "focus_score": 100.0,
            "rating": "Excellent",
            "requires_recommendations": False,
            "metrics": {
                "total_session_seconds": 0,
                "total_active_seconds": 0,
                "total_idle_seconds": 0,
                "system_active_seconds": 0,
                "browser_active_seconds": 0,
                "system_switches": 0,
                "browser_switches": 0,
            },
            "penalties": {
                "category_penalty": 0.0,
                "switch_penalty": 0.0,
                "idle_penalty": 0.0,
                "dwell_penalty": 0.0,
                "flow_bonus": 0.0,
            },
            "distraction_diagnostics": {},
        }

    agg = _extract_session_aggregates(events)
    total_active = agg["total_active"]
    total_duration = max(1, agg["total_duration"])
    total_idle = agg["total_idle"]
    total_switches = agg["total_switches"]
    active_hours = max(0.05, total_active / 3600.0)

    # 1. Distraction Penalty: Continuous power curve
    distraction_active_sec = sum(
        agg["category_active_seconds"].get(cat, 0) for cat in DISTRACTING_CATEGORIES
    )
    distract_ratio = distraction_active_sec / max(1, total_active) if total_active > 0 else 0.0
    category_penalty = min(30.0, round((distract_ratio ** 0.85) * 32.0, 1))

    # 2. Context-Switching Velocity: switches per active hour
    switches_per_hour = round(total_switches / active_hours, 1)
    if switches_per_hour <= 8.0:
        switch_penalty = 0.0
    elif switches_per_hour <= 18.0:
        switch_penalty = round((switches_per_hour - 8.0) * 0.6, 1)
    elif switches_per_hour <= 35.0:
        switch_penalty = round(6.0 + (switches_per_hour - 18.0) * 0.7, 1)
    else:
        excess = min(30.0, switches_per_hour - 35.0)
        switch_penalty = round(18.0 + (excess * 0.4), 1)
    switch_penalty = min(25.0, switch_penalty)

    # 3. Micro-Break Tolerant Inactivity Penalty
    idle_ratio = total_idle / total_duration
    if idle_ratio <= 0.10:
        idle_penalty = 0.0
    elif idle_ratio <= 0.30:
        idle_penalty = round(((idle_ratio - 0.10) / 0.20) * 12.0, 1)
    else:
        idle_penalty = min(20.0, round(12.0 + ((idle_ratio - 0.30) / 0.70) * 8.0, 1))

    # 4. Cognitive Friction Dwell Penalty
    num_events = len(events)
    avg_dwell_sec = round(total_active / max(1, num_events), 1)
    if avg_dwell_sec < 45 and num_events >= 4:
        dwell_penalty = 10.0
    elif avg_dwell_sec < 90 and num_events >= 3:
        dwell_penalty = 5.0
    elif avg_dwell_sec < 180 and num_events >= 2:
        dwell_penalty = 2.0
    else:
        dwell_penalty = 0.0

    # 5. Pomodoro Flow Resilience Bonus
    flow_bonus = 0.0
    if agg["max_focus_streak"] >= 1500:  # 25-minute Pomodoro sprint
        flow_bonus += 5.0
    elif agg["max_focus_streak"] >= 900:  # 15-minute solid focus
        flow_bonus += 3.0
    if agg["deep_focus_blocks"] >= 2:
        flow_bonus += 2.0
    flow_bonus = min(7.0, flow_bonus)

    # Compute Final Score
    raw_score = 100.0 - category_penalty - switch_penalty - idle_penalty - dwell_penalty + flow_bonus
    final_score = round(max(0.0, min(100.0, raw_score)), 1)
    rating = get_focus_rating(final_score)

    top_distraction_item = agg["distraction_sources"].most_common(1)
    top_distraction = top_distraction_item[0][0] if top_distraction_item else None
    top_distraction_sec = top_distraction_item[0][1] if top_distraction_item else 0

    return {
        "focus_score": final_score,
        "rating": rating,
        "requires_recommendations": final_score < 75.0 or category_penalty > 8.0 or switch_penalty > 8.0,
        "metrics": {
            "total_session_seconds": total_duration,
            "total_active_seconds": total_active,
            "total_idle_seconds": total_idle,
            "system_active_seconds": agg["system_active_seconds"],
            "browser_active_seconds": agg["browser_active_seconds"],
            "system_switches": agg["system_switches"],
            "browser_switches": agg["browser_switches"],
            "idle_percentage": round(idle_ratio * 100, 1),
            "total_switches": total_switches,
            "switches_per_hour": switches_per_hour,
            "deep_focus_blocks": agg["deep_focus_blocks"],
            "max_focus_streak_seconds": agg["max_focus_streak"],
            "avg_dwell_seconds": avg_dwell_sec,
            "top_distraction": top_distraction,
            "top_distraction_seconds": top_distraction_sec,
            "category_breakdown": agg["category_active_seconds"],
        },
        "penalties": {
            "category_penalty": category_penalty,
            "switch_penalty": switch_penalty,
            "idle_penalty": idle_penalty,
            "dwell_penalty": dwell_penalty,
            "flow_bonus": flow_bonus,
        },
        "distraction_diagnostics": {
            "top_distractions": dict(agg["distraction_sources"].most_common(3)),
            "rapid_switch_hotspots": dict(agg["rapid_switch_targets"].most_common(3)),
            "interrupted_sessions": agg["interrupted_work_sessions"][:3],
        },
    }
