import os
import json
import time
import sqlite3
from datetime import datetime
from config import LOG_DIR


class SessionStorage:
    """Handles crash-safe atomic JSON persistence and SQLite multi-session storage."""

    def __init__(self, log_dir: str = LOG_DIR):
        os.makedirs(log_dir, exist_ok=True)
        now = datetime.now()
        self.session_id = f"session_{now.strftime('%Y-%m-%d_%H-%M-%S')}"
        self.file_path = os.path.join(log_dir, f"{self.session_id}.json")
        self.db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "focusguard.db")
        self.backend_db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend", "attention_system.db")
        self._init_sqlite()

        self.data = {
            "session_id": self.session_id,
            "mode": "unified_system_and_browser",
            "start_time": now.strftime("%Y-%m-%dT%H:%M:%S"),
            "end_time": None,
            "total_session_seconds": 0,
            "total_active_seconds": 0,
            "total_idle_seconds": 0,
            "status": "in_progress",
            "events": [],
        }
        self._save()

    def _init_sqlite(self) -> None:
        """Initializes SQLite database schema for persistent multi-session analytics."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS sessions (
                        session_id TEXT PRIMARY KEY,
                        start_time TEXT,
                        end_time TEXT,
                        total_active_seconds INTEGER,
                        total_idle_seconds INTEGER,
                        total_switches INTEGER,
                        system_switches INTEGER,
                        browser_switches INTEGER,
                        focus_score REAL,
                        rating TEXT,
                        top_distraction TEXT,
                        deep_focus_blocks INTEGER,
                        created_at TEXT
                    )
                """)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS events (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        session_id TEXT,
                        source TEXT,
                        app_name TEXT,
                        window_title TEXT,
                        domain TEXT,
                        url TEXT,
                        category TEXT,
                        duration_seconds INTEGER,
                        active_seconds INTEGER,
                        idle_seconds INTEGER,
                        start_time TEXT,
                        is_switch INTEGER,
                        FOREIGN KEY(session_id) REFERENCES sessions(session_id)
                    )
                """)
                conn.commit()
        except Exception:
            pass

    def append_event(self, event: dict) -> dict:
        event["event_id"] = len(self.data["events"]) + 1
        self.data["events"].append(event)
        self._save()

        # Also persist to backend SQLite attention_system.db for unified REST & ML analytics
        try:
            if os.path.exists(os.path.dirname(self.backend_db_path)):
                with sqlite3.connect(self.backend_db_path) as conn:
                    cur = conn.cursor()
                    src = event.get("source", "system")
                    app_name = event.get("display_name") or event.get("app_name", "Unknown")
                    dur = event.get("duration_seconds", 1)
                    idle = event.get("idle_seconds", 0)
                    cat = event.get("category", "OTHER")
                    domain = event.get("domain", "")
                    url = event.get("url", "")
                    title = event.get("window_title", "")
                    is_prod = cat not in ["Entertainment", "Social Media", "Shopping"]
                    evt_id = f"{src}_{int(time.time() * 1000)}_{len(self.data['events'])}"
                    cur.execute("""
                        INSERT OR IGNORE INTO activity_records (
                            event_id, session_id, source, browser_name, app_name, window_title,
                            domain, url, event_type, category, is_productive, duration_seconds,
                            idle_seconds, timestamp
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        evt_id, self.session_id, src, "Google Chrome" if src == "browser" else "Desktop",
                        app_name, title, domain, url, "WINDOW_SWITCH" if event.get("is_switch") else "DWELL",
                        cat, 1 if is_prod else 0, dur, idle, datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
                    ))
                    conn.commit()
        except Exception:
            pass

        # Also commit to backend SQLite focus_sessions table
        try:
            if os.path.exists(os.path.dirname(self.backend_db_path)):
                with sqlite3.connect(self.backend_db_path) as conn:
                    cur = conn.cursor()
                    cur.execute("""
                        INSERT OR REPLACE INTO focus_sessions (
                            session_id, goal, target_duration_minutes, actual_duration_seconds,
                            interruptions_count, focus_score, status, start_time, end_time
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        self.session_id,
                        "Deep Focus Session",
                        round(m.get("total_session_seconds", 0) / 60.0) or 25,
                        m.get("total_active_seconds", 0),
                        m.get("total_switches", 0),
                        score_report.get("focus_score", 100.0),
                        "COMPLETED",
                        self.data["start_time"],
                        self.data["end_time"]
                    ))
                    conn.commit()
        except Exception:
            pass

        return event

    def update_live_state(self, current_activity: dict, live_score_report: dict) -> None:
        """Updates live telemetry in memory and syncs state for the local web dashboard."""
        self.data["current_activity"] = current_activity
        self.data["live_focus_score"] = live_score_report.get("focus_score", 100.0)
        self.data["live_rating"] = live_score_report.get("rating", "Excellent")
        self._sync_dashboard_state(current_activity, live_score_report)

    def _sync_dashboard_state(self, current_activity: dict, live_score_report: dict) -> None:
        try:
            curr_dir = os.path.dirname(os.path.abspath(__file__))
            parent_dir = os.path.dirname(curr_dir)
            parent_state = os.path.join(parent_dir, "activity_state.json")
            state_file = parent_state if os.path.exists(parent_state) else os.path.join(curr_dir, "activity_state.json")
            events = self.data.get("events", [])
            all_events = events + ([current_activity] if current_activity else [])

            app_usage_map = {}
            for ev in all_events:
                display_name = ev.get("display_name") or ev.get("app_name", "Unknown")
                dur = ev.get("active_seconds", ev.get("duration_seconds", 0))
                source = ev.get("source", "system")
                domain = ev.get("domain", "")

                key = f"{source}:{display_name}"
                if key not in app_usage_map:
                    app_usage_map[key] = {
                        "name": display_name,
                        "source": source,
                        "domain": domain,
                        "category": ev.get("category", "Other"),
                        "totalSeconds": 0,
                        "switchCount": 0,
                        "lastSeen": datetime.now().strftime("%I:%M:%S %p")
                    }
                app_usage_map[key]["totalSeconds"] += dur
                if ev.get("is_switch", False):
                    app_usage_map[key]["switchCount"] += 1

            app_list = sorted(app_usage_map.values(), key=lambda a: a["totalSeconds"], reverse=True)
            total_active = sum(a["totalSeconds"] for a in app_list)
            top_app = app_list[0] if app_list else None
            top_pct = round((top_app["totalSeconds"] / max(1, total_active)) * 100) if top_app else 0

            def fmt_dur(s):
                h, rem = divmod(int(s), 3600)
                m, sec = divmod(rem, 60)
                if h > 0:
                    return f"{h}h {m}m"
                if m > 0:
                    return f"{m}m {sec}s"
                return f"{int(sec)}s"

            cur_data = None
            if current_activity:
                cur_dur = current_activity.get("duration_seconds", 0)
                cur_data = {
                    "appName": current_activity.get("display_name", current_activity.get("app_name")),
                    "source": current_activity.get("source", "system"),
                    "category": current_activity.get("category"),
                    "title": current_activity.get("window_title"),
                    "process": current_activity.get("process_name", current_activity.get("app_name")),
                    "domain": current_activity.get("domain", ""),
                    "url": current_activity.get("url", ""),
                    "dwellSeconds": cur_dur,
                    "dwellFormatted": fmt_dur(cur_dur),
                    "activatedTime": current_activity.get("start_time"),
                    "lastUpdated": datetime.now().strftime("%I:%M:%S %p")
                }

            # Build timeline items (last 10 transitions)
            timeline_items = []
            for ev in events[-10:]:
                start_str = ev.get("start_time", "")
                time_part = start_str.split("T")[-1] if "T" in start_str else start_str
                dur = ev.get("duration_seconds", 0)
                timeline_items.append({
                    "time": time_part[:8],
                    "appName": ev.get("display_name", ev.get("app_name")),
                    "source": ev.get("source", "system"),
                    "category": ev.get("category"),
                    "title": ev.get("window_title"),
                    "domain": ev.get("domain", ""),
                    "url": ev.get("url", ""),
                    "durationSeconds": dur,
                    "durationFormatted": fmt_dur(dur)
                })

            # Find the last distinct previous event that is not the current activity
            prev_item = None
            cur_name = cur_data.get("appName") if cur_data else None
            for item in reversed(timeline_items):
                if not cur_name or item.get("appName") != cur_name:
                    prev_item = item
                    break

            today_str = datetime.now().strftime("%Y-%m-%d")
            payload = {
                "date": today_str,
                "timestamp": datetime.now().isoformat(),
                "mode": "unified_system_and_browser",
                "live_focus_score": live_score_report.get("focus_score", 100.0),
                "focus_score": round(live_score_report.get("focus_score", 100.0)),
                "live_rating": live_score_report.get("rating", "Excellent"),
                "penalties": live_score_report.get("penalties", {}),
                "distraction_diagnostics": live_score_report.get("distraction_diagnostics", {}),
                "current": cur_data,
                "previous": prev_item,
                "summary": {
                    "totalActiveSeconds": total_active,
                    "totalActiveFormatted": fmt_dur(total_active),
                    "totalSwitches": sum(1 for e in events if e.get("is_switch", False)),
                    "distinctAppsCount": len(app_list),
                    "mostUsedApp": {
                        "name": top_app["name"],
                        "source": top_app.get("source", "system"),
                        "category": top_app["category"],
                        "totalSeconds": top_app["totalSeconds"],
                        "totalFormatted": fmt_dur(top_app["totalSeconds"]),
                        "percentage": top_pct
                    } if top_app else None
                },
                "appUsage": app_list,
                "timeline": timeline_items
            }

            tmp_file = f"{state_file}.tmp"
            with open(tmp_file, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2)
            os.replace(tmp_file, state_file)

        except Exception:
            pass

    def _save(self) -> None:
        """Atomic crash-safe write to log file."""
        tmp = f"{self.file_path}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2)
        os.replace(tmp, self.file_path)

    def finalize(self, end_time: datetime, score_report: dict, insights: dict) -> None:
        """Commits session data to both JSON and SQLite."""
        self.data["end_time"] = end_time.strftime("%Y-%m-%dT%H:%M:%S")
        self.data["status"] = "completed"
        self.data["focus_score"] = score_report["focus_score"]
        self.data["rating"] = score_report["rating"]
        self.data["metrics"] = score_report["metrics"]
        self.data["penalties"] = score_report["penalties"]
        self.data["insights"] = insights

        m = score_report.get("metrics", {})
        self.data["total_session_seconds"] = m.get("total_session_seconds", 0)
        self.data["total_active_seconds"] = m.get("total_active_seconds", 0)
        self.data["total_idle_seconds"] = m.get("total_idle_seconds", 0)
        self._save()

        # Commit to SQLite
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT OR REPLACE INTO sessions (
                        session_id, start_time, end_time,
                        total_active_seconds, total_idle_seconds,
                        total_switches, system_switches, browser_switches,
                        focus_score, rating, top_distraction,
                        deep_focus_blocks, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    self.session_id,
                    self.data["start_time"],
                    self.data["end_time"],
                    m.get("total_active_seconds", 0),
                    m.get("total_idle_seconds", 0),
                    m.get("total_switches", 0),
                    m.get("system_switches", 0),
                    m.get("browser_switches", 0),
                    score_report.get("focus_score", 0.0),
                    score_report.get("rating", "Poor"),
                    m.get("top_distraction", "None"),
                    m.get("deep_focus_blocks", 0),
                    datetime.now().isoformat(),
                ))

                for ev in self.data["events"]:
                    cursor.execute("""
                        INSERT INTO events (
                            session_id, source, app_name, window_title, domain, url,
                            category, duration_seconds, active_seconds, idle_seconds,
                            start_time, is_switch
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        self.session_id,
                        ev.get("source", "system"),
                        ev.get("app_name", ""),
                        ev.get("window_title", ""),
                        ev.get("domain", ""),
                        ev.get("url", ""),
                        ev.get("category", "Other"),
                        ev.get("duration_seconds", 0),
                        ev.get("active_seconds", 0),
                        ev.get("idle_seconds", 0),
                        ev.get("start_time", ""),
                        1 if ev.get("is_switch") else 0,
                    ))
                conn.commit()
        except Exception:
            pass

        # Also commit to backend SQLite focus_sessions table
        try:
            if os.path.exists(os.path.dirname(self.backend_db_path)):
                with sqlite3.connect(self.backend_db_path) as conn:
                    cur = conn.cursor()
                    cur.execute("""
                        INSERT OR REPLACE INTO focus_sessions (
                            session_id, goal, target_duration_minutes, actual_duration_seconds,
                            interruptions_count, focus_score, status, start_time, end_time
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        self.session_id,
                        "Deep Focus Session",
                        round(m.get("total_session_seconds", 0) / 60.0) or 25,
                        m.get("total_active_seconds", 0),
                        m.get("total_switches", 0),
                        score_report.get("focus_score", 100.0),
                        "COMPLETED",
                        self.data["start_time"],
                        self.data["end_time"]
                    ))
                    conn.commit()
        except Exception:
            pass

    @staticmethod
    def get_historical_summary() -> dict:
        """Retrieves lifetime aggregated focus analytics from SQLite."""
        db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "focusguard.db")
        if not os.path.exists(db_path):
            return {"total_sessions": 0}

        try:
            with sqlite3.connect(db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT 
                        COUNT(*), 
                        AVG(focus_score), 
                        SUM(total_active_seconds),
                        SUM(total_switches),
                        SUM(system_switches),
                        SUM(browser_switches),
                        SUM(deep_focus_blocks)
                    FROM sessions
                """)
                row = cursor.fetchone()
                total_sess = row[0] or 0
                if total_sess == 0:
                    return {"total_sessions": 0}

                avg_score = round(row[1] or 0.0, 1)
                total_active = row[2] or 0
                total_switches = row[3] or 0
                system_switches = row[4] or 0
                browser_switches = row[5] or 0
                deep_blocks = row[6] or 0

                cursor.execute("SELECT rating, COUNT(*) FROM sessions GROUP BY rating")
                ratings = {r[0]: r[1] for r in cursor.fetchall()}

                cursor.execute("""
                    SELECT app_name, SUM(active_seconds) 
                    FROM events 
                    WHERE category IN ('Entertainment', 'Social Media', 'Shopping', 'News')
                    GROUP BY app_name 
                    ORDER BY SUM(active_seconds) DESC 
                    LIMIT 3
                """)
                top_distractions = {r[0]: r[1] for r in cursor.fetchall()}

                return {
                    "total_sessions": total_sess,
                    "avg_focus_score": avg_score,
                    "total_active_hours": round(total_active / 3600.0, 1),
                    "total_switches": total_switches,
                    "system_switches": system_switches,
                    "browser_switches": browser_switches,
                    "deep_focus_blocks": deep_blocks,
                    "ratings": ratings,
                    "top_distractions": top_distractions,
                }
        except Exception:
            return {"total_sessions": 0}
