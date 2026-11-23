import time
import winsound
from winotify import Notification, audio
from config import (
    DISTRACTING_CATEGORIES,
    DISTRACTION_ALERT_SECONDS,
    ALERT_COOLDOWN_SECONDS,
)


class FocusNotifier:
    """
    Sends intelligent multi-tier Windows desktop notifications and audio cues
    when focus drifts or when Pomodoro intervals complete.
    """

    def __init__(self):
        self._last_alert_ts = 0.0
        self._current_tier = 0

    def evaluate_and_notify(
        self,
        category: str,
        app_name: str,
        elapsed_seconds: int,
        live_score: float,
        rating: str,
        is_pomodoro: bool = False,
    ) -> str | None:
        """
        Checks live telemetry against multi-stage escalation thresholds:
        - Tier 1 (Soft Nudge at 2m): Gentle reminder
        - Tier 2 (Firm Warning at 5m or score < 65): Score drop notification
        - Tier 3 (Intervention at 10m or score < 45): High priority alert with sound cue
        """
        now = time.time()
        is_distracted = category in DISTRACTING_CATEGORIES

        if not is_distracted and live_score >= 65:
            # Reset escalation tier when returning to productive tasks
            self._current_tier = 0
            return None

        # Tier 3: Critical Intervention (10+ mins or severe score drop)
        if (elapsed_seconds >= 600 or live_score < 45) and is_distracted:
            if (now - self._last_alert_ts) >= min(120, ALERT_COOLDOWN_SECONDS):
                mins = round(elapsed_seconds / 60, 1)
                msg = f"Deep Drift Warning: {mins}m on {app_name}. Score: {live_score} ({rating}). Time to switch back to deep work!"
                self._send_toast("FocusGuard High-Priority Alert", msg, sound=audio.LoopingAlarm)
                self._play_chime(urgent=True)
                self._last_alert_ts = now
                self._current_tier = 3
                return msg

        # Tier 2: Firm Accountability (5+ mins or score < 65)
        if (elapsed_seconds >= max(120, DISTRACTION_ALERT_SECONDS) or live_score < 65) and self._current_tier < 2:
            if (now - self._last_alert_ts) >= ALERT_COOLDOWN_SECONDS:
                mins = round(elapsed_seconds / 60, 1)
                msg = f"Focus Alert: {mins}m in {category} ({app_name}). Current Focus Score: {live_score} ({rating})."
                self._send_toast("FocusGuard Attention Warning", msg, sound=audio.Default)
                self._play_chime(urgent=False)
                self._last_alert_ts = now
                self._current_tier = 2
                return msg

        # Tier 1: Soft Nudge (2 mins on distraction during active session)
        if elapsed_seconds >= 120 and is_distracted and self._current_tier < 1:
            if (now - self._last_alert_ts) >= ALERT_COOLDOWN_SECONDS:
                msg = f"Quick check-in: 2 minutes on {app_name}. Intentional break or momentary distraction?"
                self._send_toast("FocusGuard Gentle Nudge", msg, sound=audio.Silent)
                self._last_alert_ts = now
                self._current_tier = 1
                return msg

        return None

    def notify_pomodoro_complete(self, sprint_minutes: int, break_minutes: int) -> None:
        """Sends celebratory alert when a deep-work Pomodoro interval is achieved."""
        msg = f"Excellent focus! You completed {sprint_minutes}m of uninterrupted deep work. Take a {break_minutes}m restorative break."
        self._send_toast("FocusGuard Pomodoro Complete", msg, sound=audio.Reminder)
        self._play_chime(urgent=False)

    def notify_break_over(self) -> None:
        """Alerts when a rest break ends and it is time to resume focus."""
        msg = "Rest break complete! Ready for your next deep focus block?"
        self._send_toast("FocusGuard Ready to Resume", msg, sound=audio.Default)

    @staticmethod
    def _play_chime(urgent: bool = False) -> None:
        try:
            if urgent:
                winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
            else:
                winsound.MessageBeep(winsound.MB_ICONASTERISK)
        except Exception:
            pass

    @staticmethod
    def _send_toast(title: str, message: str, sound=audio.Default) -> None:
        try:
            toast = Notification(
                app_id="FocusGuard",
                title=title,
                msg=message,
                duration="short",
            )
            toast.set_audio(sound, loop=False)
            toast.show()
        except Exception:
            pass
