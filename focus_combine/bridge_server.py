"""FocusCombine Telemetry Bridge Server.

Bridges the Chrome/Edge Browser Extension with the Windows System Monitor.
Serves the web dashboard on http://127.0.0.1:5500/, ingests live browser tab
telemetry via POST /api/sync, and exposes live unified system+browser state
via GET /api/state.
"""

import os
import json
import time
import threading
from datetime import datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class BrowserStateCache:
    """Thread-safe in-memory cache for live browser extension telemetry."""

    def __init__(self):
        self._lock = threading.Lock()
        self.last_sync_time = 0.0
        self.current_website = None
        self.previous_website = None
        self.total_tab_switches = 0
        self.total_idle_sec = 0
        self.site_usage = {}
        self.timeline = []
        self.last_payload = {}
        self.sync_count = 0

    def update_from_payload(self, payload: dict) -> None:
        with self._lock:
            self.last_sync_time = time.time()
            self.sync_count += 1
            self.last_payload = payload
            self.current_website = payload.get("currentWebsite")
            self.previous_website = payload.get("previousWebsite")
            self.total_tab_switches = payload.get("totalTabSwitches", self.total_tab_switches)
            self.total_idle_sec = payload.get("totalIdleSec", self.total_idle_sec)
            self.site_usage = payload.get("siteUsage", {})
            self.timeline = payload.get("timeline", [])

    def get_active_tab(self) -> dict | None:
        with self._lock:
            if not self.current_website:
                return None
            return dict(self.current_website)

    def get_stats(self) -> dict:
        with self._lock:
            return {
                "sync_count": self.sync_count,
                "last_sync_age": round(time.time() - self.last_sync_time, 1) if self.last_sync_time else None,
                "current_website": self.current_website,
                "previous_website": self.previous_website,
                "total_tab_switches": self.total_tab_switches,
                "total_idle_sec": self.total_idle_sec,
                "unique_domains_count": len(self.site_usage),
            }


# Global shared cache
browser_cache = BrowserStateCache()

# Thread-safe unified system status provider
_unified_state_provider = None


def set_unified_state_provider(fn):
    global _unified_state_provider
    _unified_state_provider = fn


class UnifiedDashboardHandler(SimpleHTTPRequestHandler):
    """Handles static dashboard files and extension API endpoints."""

    def __init__(self, *args, directory=None, **kwargs):
        if directory is None:
            # Root directory of the repository
            directory = str(Path(__file__).resolve().parent.parent)
        super().__init__(*args, directory=directory, **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        clean_path = self.path.split("?", 1)[0]

        if clean_path == "/api/state":
            state_data = {}
            if _unified_state_provider is not None:
                try:
                    state_data = _unified_state_provider()
                except Exception as err:
                    state_data = {"error": str(err)}
            else:
                state_data = {
                    "mode": "focus_combine_unified",
                    "browser_stats": browser_cache.get_stats(),
                }

            resp = json.dumps(state_data).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)
            return

        if clean_path == "/api/browser-cache":
            resp = json.dumps(browser_cache.get_stats()).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)
            return

        # Serve static files from root
        super().do_GET()

    def do_POST(self):
        clean_path = self.path.split("?", 1)[0]
        length = int(self.headers.get("Content-Length") or 0)
        body_bytes = self.rfile.read(length) if length else b"{}"

        if clean_path == "/api/sync":
            try:
                payload = json.loads(body_bytes.decode("utf-8"))
            except Exception:
                payload = {}

            # Ingest into cache
            browser_cache.update_from_payload(payload)

            # Persist to activity_data.json for backwards compatibility
            root_dir = Path(__file__).resolve().parent.parent
            activity_data_file = root_dir / "activity_data.json"
            save_record = {
                "received_at": datetime.now().isoformat(),
                "source": "browser_extension",
                "telemetry": payload,
            }
            try:
                activity_data_file.write_text(json.dumps(save_record, indent=2), encoding="utf-8")
            except Exception:
                pass

            live_score = 100.0
            live_rating = "Excellent"
            if _unified_state_provider is not None:
                try:
                    st = _unified_state_provider()
                    live_score = st.get("live_focus_score", st.get("focus_score", 100.0))
                    live_rating = st.get("live_rating", "Excellent")
                except Exception:
                    pass

            analysis_result = {
                "status": "success",
                "synced_at": datetime.now().isoformat(),
                "focus_score": round(live_score),
                "classification": live_rating,
                "real_tab_switches": payload.get("totalTabSwitches", 0),
                "in_tab_idle_seconds": payload.get("totalIdleSec", 0),
                "current_tab": payload.get("currentWebsite"),
            }

            resp = json.dumps({"status": "success", "result": analysis_result}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)
            return

        if clean_path == "/local/reset":
            root_dir = Path(__file__).resolve().parent.parent
            reset_flag = root_dir / "activity_reset.flag"
            try:
                reset_flag.write_text("reset", encoding="utf-8")
            except Exception:
                pass
            resp = json.dumps({"status": "reset"}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)
            return

        self.send_error(404)

    def log_message(self, fmt, *args):
        # Silence routine HTTP access logs
        pass


class TelemetryBridgeServer:
    """Manages the background HTTP server bridging the extension and dashboard."""

    def __init__(self, host: str = "127.0.0.1", port: int = 5500):
        self.host = host
        self.port = port
        self.server = None
        self.thread = None
        self.is_running = False

    def start(self) -> bool:
        try:
            self.server = ThreadingHTTPServer((self.host, self.port), UnifiedDashboardHandler)
            self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
            self.thread.start()
            self.is_running = True
            return True
        except OSError as err:
            self.is_running = False
            return False

    def stop(self) -> None:
        if self.server:
            try:
                self.server.shutdown()
                self.server.server_close()
            except Exception:
                pass
            self.is_running = False
