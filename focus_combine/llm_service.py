import os
import json
import warnings
from dotenv import load_dotenv
from pydantic import BaseModel, Field

from config import GEMINI_API_KEY, GEMINI_MODEL_ID

load_dotenv()


class FocusInsightReport(BaseModel):
    where_distracted: str = Field(
        ...,
        description="Concise description of the primary distraction sources across desktop apps and browser tabs.",
    )
    why_switching_happened: str = Field(
        ...,
        description="Diagnosis of why rapid context switches occurred between desktop tools and web tabs.",
    )
    focus_block_diagnosis: str = Field(
        ...,
        description="Explanation of sustained deep focus blocks or what caused work interruptions.",
    )
    actionable_recommendations: list[str] = Field(
        ...,
        description="2-3 specific, high-leverage interventions for digital attention management.",
    )


def _get_client():
    if not GEMINI_API_KEY:
        return None
    try:
        from google import genai
        return genai.Client(api_key=GEMINI_API_KEY)
    except Exception:
        return None


def _generate_heuristic_insights(session_summary: dict) -> dict:
    """
    Expert rule-based heuristic coach providing offline attention analysis
    evaluating both desktop apps and browser workflows.
    """
    metrics = session_summary.get("metrics", {})
    penalties = session_summary.get("penalties", {})
    distract_diag = session_summary.get("distraction_diagnostics", {})

    top_dist = metrics.get("top_distraction")
    top_dist_sec = metrics.get("top_distraction_seconds", 0)
    mins = round(top_dist_sec / 60)
    system_active = round(metrics.get("system_active_seconds", 0) / 60)
    browser_active = round(metrics.get("browser_active_seconds", 0) / 60)

    # 1. Distraction analysis
    if top_dist and top_dist_sec > 0:
        where = (
            f"Attention leaks were dominated by {top_dist} ({mins}m non-productive dwell). "
            f"Cross-environment split: {system_active}m on desktop tools vs {browser_active}m in browser tabs."
        )
    elif penalties.get("category_penalty", 0) > 0:
        where = (
            f"Multiple short distraction visits accumulated across monitored categories. "
            f"Active time: {system_active}m desktop, {browser_active}m browser."
        )
    else:
        where = (
            f"Disciplined focus maintained across both desktop applications ({system_active}m) "
            f"and browser research tabs ({browser_active}m) with zero distraction penalties."
        )

    # 2. Context switching analysis
    switch_rate = metrics.get("switches_per_hour", 0)
    sys_switches = metrics.get("system_switches", 0)
    browser_switches = metrics.get("browser_switches", 0)
    rapid = distract_diag.get("rapid_switch_hotspots", {})

    if switch_rate > 25:
        hotspots = ", ".join(list(rapid.keys())[:2]) if rapid else "foreground windows"
        why = (
            f"Severe attention fragmentation detected ({switch_rate} switches/hr: "
            f"{sys_switches} desktop app switches, {browser_switches} browser tab switches). "
            f"Frequent toggling between {hotspots} created high cognitive reorientation friction."
        )
    elif switch_rate > 14:
        why = (
            f"Moderate context switching ({switch_rate} switches/hr: {sys_switches} system, {browser_switches} browser) "
            f"indicated intermittent task-hopping during active workflows."
        )
    else:
        why = (
            f"Calm, deliberate pacing sustained with only {switch_rate} switches/hr. "
            f"Seamless transitions between desktop development and web research."
        )

    # 3. Focus block diagnosis
    deep_blocks = metrics.get("deep_focus_blocks", 0)
    interrupted = distract_diag.get("interrupted_sessions", [])

    if deep_blocks >= 2:
        blocks = f"Strong deep work stamina: {deep_blocks} uninterrupted focus sprint(s) achieved."
    elif deep_blocks == 1:
        blocks = "Single sustained focus block recorded; subsequent flow was broken by window transitions."
    elif interrupted:
        intr = interrupted[0]
        blocks = (
            f"Flow state was interrupted while working in {intr.get('work_window', 'primary task')} "
            f"after {round(intr.get('sustained_seconds', 0)/60)}m due to {intr.get('interrupted_by', 'external app')}."
        )
    else:
        blocks = "No sustained 10-minute focus blocks were formed due to short dwells across tasks."

    # 4. Actionable recommendations
    recs = []
    if top_dist and mins > 3:
        recs.append(f"Block or set a strict 5-minute timer on {top_dist} to prevent unplanned cognitive drain.")
    if switch_rate > 20:
        recs.append("Group active tabs into Chrome Tab Groups and keep only one primary IDE window visible.")
    if deep_blocks == 0:
        recs.append("Initiate dedicated 25-minute Pomodoro sprints using 'python main.py --pomodoro 25' to protect focus streaks.")
    if metrics.get("idle_percentage", 0) > 10:
        recs.append("Step away from the screen for designated 5-minute physical breaks rather than idling between open windows.")

    if len(recs) < 3:
        recs.append("Keep a single foreground IDE or document open and mute non-critical instant messaging notifications.")
    if len(recs) < 3:
        recs.append("Review session analytics with 'python main.py --stats' to track focus trajectory over time.")

    return {
        "where_distracted": where,
        "why_switching_happened": why,
        "focus_block_diagnosis": blocks,
        "actionable_recommendations": recs[:3],
    }


def generate_focus_insights(session_summary: dict) -> dict:
    """
    Generates structured end-of-session coaching insights from aggregated telemetry & Focus Score.
    Uses Gemini when API key is present, with automatic fallback to the heuristic expert engine.
    """
    client = _get_client()
    if client is None:
        return _generate_heuristic_insights(session_summary)

    prompt = (
        "You are FocusGuard, an AI digital attention coach analyzing a unified Windows desktop and "
        "browser attention session. Based ONLY on the computed session metrics, penalties, "
        "and distraction diagnostics below, explain:\n"
        "1. Where the user got distracted across desktop apps and browser tabs.\n"
        "2. Why frequent tab/window switching occurred.\n"
        "3. Why they struggled or succeeded to sustain uninterrupted focus blocks.\n"
        "4. Give 2-3 specific, practical recommendations.\n\n"
        f"Computed Session Report:\n{json.dumps(session_summary, indent=2)}"
    )

    try:
        from google.genai import types
        response = client.models.generate_content(
            model=GEMINI_MODEL_ID,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=FocusInsightReport,
                temperature=0.4,
            ),
        )
        report = FocusInsightReport.model_validate_json(response.text)
        return report.model_dump()

    except Exception:
        # Graceful fallback to heuristic coach if Gemini API call times out or fails
        return _generate_heuristic_insights(session_summary)
