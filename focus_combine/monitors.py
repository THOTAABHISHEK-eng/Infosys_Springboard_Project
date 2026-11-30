import re
import time
import threading
import psutil
import win32gui
import win32process
from pynput import mouse, keyboard
from config import IDLE_THRESHOLD_SECONDS, BROWSERS


BROWSER_SUFFIXES = [
    " - Google Chrome",
    " - Brave",
    " - Microsoft Edge",
    " - Mozilla Firefox",
    " - Opera",
    " - Vivaldi",
]


class WindowMonitor:
    """Queries Windows OS for the focused foreground window and correlates browser extension telemetry."""

    @staticmethod
    def extract_domain_and_site(app_name: str, raw_title: str) -> tuple[str, str]:
        """Extracts clean site/app name and domain from browser window titles."""
        clean_title = raw_title.strip()
        app_lower = app_name.lower().strip()

        if app_lower in BROWSERS:
            for suffix in BROWSER_SUFFIXES:
                if clean_title.endswith(suffix):
                    clean_title = clean_title[: -len(suffix)].strip()
                    break

            t_lower = clean_title.lower()

            service_domains = [
                ("youtube", "youtube.com", "YouTube"),
                ("github", "github.com", "GitHub"),
                ("stackoverflow", "stackoverflow.com", "Stack Overflow"),
                ("chatgpt", "chatgpt.com", "ChatGPT"),
                ("claude", "claude.ai", "Claude AI"),
                ("gemini", "gemini.google.com", "Google Gemini"),
                ("leetcode", "leetcode.com", "LeetCode"),
                ("figma", "figma.com", "Figma"),
                ("notion", "notion.so", "Notion"),
                ("reddit", "reddit.com", "Reddit"),
                ("linkedin", "linkedin.com", "LinkedIn"),
                ("twitter", "x.com", "X (Twitter)"),
                ("x.com", "x.com", "X (Twitter)"),
                ("instagram", "instagram.com", "Instagram"),
                ("netflix", "netflix.com", "Netflix"),
                ("spotify", "spotify.com", "Spotify"),
                ("coursera", "coursera.org", "Coursera"),
                ("udemy", "udemy.com", "Udemy"),
                ("google docs", "docs.google.com", "Google Docs"),
                ("google sheets", "sheets.google.com", "Google Sheets"),
                ("google slides", "slides.google.com", "Google Slides"),
                ("amazon", "amazon.com", "Amazon"),
                ("flipkart", "flipkart.com", "Flipkart"),
                ("activitywatch", "127.0.0.1:5500", "ActivityWatch"),
                ("127.0.0.1", "127.0.0.1:5500", "ActivityWatch"),
                ("localhost", "localhost", "Localhost"),
            ]

            for keyword, domain, display_name in service_domains:
                if keyword in t_lower:
                    return domain, display_name

            # Regex search for general domains
            domain_match = re.search(r"\b([a-zA-Z0-9-]+\.(?:com|org|io|ai|dev|net|edu|gov|in|co))\b", t_lower)
            if domain_match:
                d = domain_match.group(1)
                return d, d.split(".")[0].capitalize()

            return "web", clean_title[:30] if clean_title else "Browser Tab"

        # Native desktop apps
        base_name = app_name.lower().replace(".exe", "").capitalize()
        return "desktop", base_name

    @staticmethod
    def get_active_context(browser_cache=None) -> dict | None:
        """
        Gets the current active context, dynamically correlating Windows OS
        foreground processes with live Browser Extension active tabs.
        """
        hwnd = win32gui.GetForegroundWindow()
        if not hwnd:
            return None

        title = win32gui.GetWindowText(hwnd) or "[No Title]"
        _, pid = win32process.GetWindowThreadProcessId(hwnd)

        app_name = "Unknown"
        try:
            app_name = psutil.Process(pid).name()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

        app_lower = app_name.lower().strip()
        is_browser = app_lower in BROWSERS

        if is_browser:
            source = "browser"
            active_tab = browser_cache.get_active_tab() if browser_cache else None

            if active_tab and active_tab.get("url"):
                url = active_tab.get("url", "")
                domain = active_tab.get("domain", "")
                display_name = active_tab.get("websiteName") or domain
                if not domain:
                    domain, fallback_name = WindowMonitor.extract_domain_and_site(app_name, title)
                    if not display_name:
                        display_name = fallback_name
            else:
                domain, display_name = WindowMonitor.extract_domain_and_site(app_name, title)
                url = f"https://{domain}" if domain and domain != "web" else ""

            return {
                "hwnd": hwnd,
                "source": source,
                "is_browser": True,
                "app_name": app_name,
                "display_name": display_name,
                "title": title,
                "domain": domain,
                "url": url,
            }

        # System Native Application
        source = "system"
        domain, display_name = WindowMonitor.extract_domain_and_site(app_name, title)

        return {
            "hwnd": hwnd,
            "source": source,
            "is_browser": False,
            "app_name": app_name,
            "display_name": display_name,
            "title": title,
            "domain": "",
            "url": "",
        }

    # Retain backwards compatible alias
    @staticmethod
    def get_active_window(browser_cache=None) -> dict | None:
        return WindowMonitor.get_active_context(browser_cache=browser_cache)


class IdleMonitor:
    """Thread-safe keyboard/mouse inactivity tracker."""

    def __init__(self, threshold_seconds: int = IDLE_THRESHOLD_SECONDS):
        self.threshold = threshold_seconds
        self._idle_timer = 0
        self._window_idle_seconds = 0
        self._lock = threading.Lock()
        self._stop_event = threading.Event()

        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._mouse_listener = mouse.Listener(
            on_move=self._on_activity,
            on_click=self._on_activity,
            on_scroll=self._on_activity,
        )
        self._keyboard_listener = keyboard.Listener(
            on_press=self._on_activity,
        )

    def _on_activity(self, *args, **kwargs) -> None:
        with self._lock:
            self._idle_timer = 0

    def _worker(self) -> None:
        while not self._stop_event.is_set():
            time.sleep(1.0)
            with self._lock:
                self._idle_timer += 1
                if self._idle_timer >= self.threshold:
                    self._window_idle_seconds += 1

    def flush_window_idle(self) -> int:
        with self._lock:
            val = self._window_idle_seconds
            self._window_idle_seconds = 0
            return val

    def get_current_idle_seconds(self) -> int:
        with self._lock:
            return self._window_idle_seconds

    def start(self) -> None:
        self._mouse_listener.start()
        self._keyboard_listener.start()
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        try:
            self._mouse_listener.stop()
        except Exception:
            pass
        try:
            self._keyboard_listener.stop()
        except Exception:
            pass
