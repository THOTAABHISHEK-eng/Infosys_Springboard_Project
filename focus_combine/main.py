import os
import sys
import time
import argparse
import warnings
import webbrowser
import threading
from datetime import datetime
from dotenv import load_dotenv

# Enable Windows 10/11 ANSI Virtual Terminal Processing
if os.name == "nt":
    os.system("")

warnings.filterwarnings("ignore", category=SyntaxWarning, module="google.genai")
load_dotenv()

from config import POLL_INTERVAL_SECONDS, HEARTBEAT_INTERVAL_SECONDS
from monitors import WindowMonitor, IdleMonitor
from categorizer import categorize_activity
from storage import SessionStorage
from scorer import calculate_focus_score
from llm_service import generate_focus_insights
from notifier import FocusNotifier
from bridge_server import TelemetryBridgeServer, browser_cache, set_unified_state_provider


# ANSI Color Codes matching the Classic ActivityWatch Terminal
C_RESET = "\033[0m"
C_BOLD = "\033[1m"
C_DIM = "\033[2m"
FG_DIM = "\033[2m"
FG_WHITE = "\033[97m"
FG_CYAN = "\033[96m"
FG_EMERALD = "\033[92m"
FG_AMBER = "\033[93m"
FG_BLUE = "\033[94m"
FG_MUTED = "\033[90m"
BG_CARD = "\033[48;5;236m"


def format_duration(seconds: int) -> str:
    s = max(0, int(seconds))
    h = s // 3600
    m = (s % 3600) // 60
    rem_s = s % 60
    if h > 0:
        return f"{h}h {m}m {rem_s}s"
    if m > 0:
        return f"{m}m {rem_s}s"
    return f"{rem_s}s"


def render_console_dashboard(
    current_activity: dict | None,
    live_score_report: dict,
    total_active_sec: int,
    total_switches: int,
    sys_switches: int,
    web_switches: int,
    tracked_contexts_count: int,
    recent_events: list[dict],
    pomodoro_status: str,
    last_notification: str,
    mode: str = "combined",
    port: int = 5500,
) -> None:
    """Renders the aesthetic full-screen terminal dashboard matching the user's console layout."""
    now = datetime.now()
    date_now = now.strftime("%Y-%m-%d")
    time_now = now.strftime("%I:%M:%S %p")
    dur_formatted = format_duration(total_active_sec)
    score = live_score_report.get("focus_score", 100.0)
    rating = live_score_report.get("rating", "Excellent")

    rating_color = FG_EMERALD if score >= 80 else (FG_CYAN if score >= 60 else (FG_AMBER if score >= 40 else "\033[91m"))

    lines = []
    div = f"{FG_DIM}" + "-" * 90 + f"{C_RESET}"

    # 1. Header Banner
    mode_label = "UNIFIED SYSTEM & BROWSER" if mode == "combined" else ("BROWSER EXTENSION ONLY" if mode == "browser" else "DESKTOP SYSTEM ONLY")
    hdr_text = f"  ACTIVITYWATCH & FOCUSGUARD | [{mode_label}] | {date_now} {time_now}"
    lines.append(f"{C_BOLD}{FG_WHITE}{hdr_text}{C_RESET}")
    lines.append(div)

    # 2. Section: Monitoring Status & Session Statistics (2-column layout)
    lines.append(f"{FG_BLUE}{C_BOLD}[MONITORING STATUS AND SESSION STATISTICS]{C_RESET}")

    c1_status = f"* ACTIVE ({mode.upper()})".ljust(26)
    lines.append(
        f"  {FG_MUTED}- Status:         {C_RESET}{FG_EMERALD}{c1_status}{C_RESET}"
        f"{FG_MUTED}- Today Total Active:   {C_RESET}{FG_WHITE}{C_BOLD}{dur_formatted}{C_RESET}"
    )

    c1_sync = "* CONNECTED (SQLite+JSON)".ljust(26)
    if mode == "combined":
        switch_str = f"{total_switches} (Sys: {sys_switches}, Web: {web_switches})"
    elif mode == "browser":
        switch_str = f"{web_switches} (Browser Tab Switches)"
    else:
        switch_str = f"{sys_switches} (Desktop App Switches)"

    lines.append(
        f"  {FG_MUTED}- Storage Sync:   {C_RESET}{FG_CYAN}{c1_sync}{C_RESET}"
        f"{FG_MUTED}- Switch Count:         {C_RESET}{FG_WHITE}{C_BOLD}{switch_str}{C_RESET}"
    )

    c1_score = f"{score:.1f} / 100 [{rating}]".ljust(26)
    lines.append(
        f"  {FG_MUTED}- Focus Score:    {C_RESET}{rating_color}{C_BOLD}{c1_score}{C_RESET}"
        f"{FG_MUTED}- Tracked Contexts:     {C_RESET}{FG_WHITE}{C_BOLD}{tracked_contexts_count} apps/sites{C_RESET}"
    )

    pomo_str = pomodoro_status if pomodoro_status else "Standard Continuous Flow"
    c1_bridge = f"http://127.0.0.1:{port}/" if mode != "system" else "Offline (System Mode)"
    lines.append(
        f"  {FG_MUTED}- Dashboard Web:  {C_RESET}{FG_EMERALD}{c1_bridge.ljust(26)}{C_RESET}"
        f"{FG_MUTED}- Pomodoro Mode:        {C_RESET}{FG_AMBER}{C_BOLD}{pomo_str}{C_RESET}"
    )
    lines.append(div)

    # 3. Section: Current Active Application / Browser Tab
    lines.append(f"{FG_EMERALD}{C_BOLD}[CURRENT ACTIVE CONTEXT]{C_RESET}")
    if current_activity:
        app_name = current_activity.get("app_name", "Unknown")
        category = current_activity.get("category", "Other")
        source = current_activity.get("source", "system")
        title = current_activity.get("window_title", "")
        domain = current_activity.get("domain", "")
        url = current_activity.get("url", "")
        dwell_sec = current_activity.get("duration_seconds", 0)
        dwell_fmt = format_duration(dwell_sec)
        act_time = current_activity.get("start_time", "").split("T")[-1][:8]

        title_trunc = (title[:58] + "...") if len(title) > 61 else title
        src_label = "Browser Tab" if source == "browser" else "Desktop App"

        lines.append(
            f"  {FG_MUTED}- Target Entity: {C_RESET}{FG_WHITE}{C_BOLD}{app_name}{C_RESET} "
            f"{FG_DIM}[{src_label}]{C_RESET}  {FG_BLUE}[{category}]{C_RESET}"
        )
        lines.append(f"  {FG_MUTED}- Window Title:  {C_RESET}{FG_CYAN}{title_trunc}{C_RESET}")
        if url:
            url_trunc = (url[:58] + "...") if len(url) > 61 else url
            lines.append(f"  {FG_MUTED}- Exact URL:     {C_RESET}{FG_EMERALD}{url_trunc}{C_RESET}")
        elif domain:
            lines.append(f"  {FG_MUTED}- Domain:        {C_RESET}{FG_EMERALD}{domain}{C_RESET}")
        lines.append(
            f"  {FG_MUTED}- Active Dwell:  {C_RESET}{FG_EMERALD}{C_BOLD}{dwell_fmt}{C_RESET} ({dwell_sec} s)   "
            f"{FG_MUTED}| Activated: {FG_WHITE}{act_time}{C_RESET}"
        )
        lines.append(f"  {FG_MUTED}- Status:        {C_RESET}{FG_EMERALD}* Focused in Foreground{C_RESET}")
    else:
        lines.append(f"  {FG_MUTED}- Awaiting activity focus... (Interact with any app or browser tab){C_RESET}")
        lines.append("")
        lines.append("")
        lines.append("")
    lines.append(div)

    # 4. Section: Recent Activity History (Chronological Transitions)
    lines.append(f"{FG_CYAN}{C_BOLD}[RECENT ACTIVITY LOG]{C_RESET} {FG_DIM}(Chronological Transitions){C_RESET}")
    if not recent_events:
        lines.append(f"  {FG_DIM}(No transitions recorded yet){C_RESET}")
        lines.append("")
        lines.append("")
        lines.append("")
    else:
        display_events = recent_events[-4:]
        for ev in reversed(display_events):
            t_str = ev.get("start_time", "").split("T")[-1][:8]
            src = "[WEB]" if ev.get("source") == "browser" else "[SYS]"
            name = (ev.get("app_name", "Unknown"))[:16].ljust(16)
            domain = ev.get("domain", "")
            title = ev.get("window_title", "")
            summary = domain if domain else title
            summary_trunc = (summary[:32] + "...").ljust(35) if len(summary) > 35 else summary.ljust(35)
            dur_str = format_duration(ev.get("duration_seconds", 0))

            lines.append(
                f"  {FG_MUTED}{t_str}{C_RESET} {FG_AMBER}{src}{C_RESET} {FG_WHITE}{C_BOLD}{name}{C_RESET} "
                f"{FG_DIM}|{C_RESET} {FG_CYAN}{summary_trunc}{C_RESET} {FG_EMERALD}{dur_str}{C_RESET}"
            )
        for _ in range(4 - len(display_events)):
            lines.append("")
    lines.append(div)

    # 5. Section: Notifications & Event Stream
    lines.append(f"{FG_MUTED}{C_BOLD}[NOTIFICATIONS]{C_RESET}  {FG_CYAN}{last_notification}{C_RESET}")
    lines.append(div)
    lines.append(f"  {FG_DIM}Press Ctrl+C in this terminal window to stop monitoring cleanly.{C_RESET}")

    buf = "\033[H" + "\n".join(line + "\033[K" for line in lines)
    sys.stdout.write(buf)
    sys.stdout.flush()


def build_event_dict(
    window_info: dict,
    start_dt: datetime,
    end_dt: datetime,
    duration: int,
    idle_seconds: int,
    is_switch: bool,
) -> dict:
    domain = window_info.get("domain", "")
    source = window_info.get("source", "system")
    display_name = window_info.get("display_name", window_info["app_name"])
    category = categorize_activity(window_info["app_name"], window_info["title"], domain=domain)
    return {
        "source": source,
        "app_name": display_name,
        "process_name": window_info["app_name"],
        "window_title": window_info["title"],
        "domain": domain,
        "url": window_info.get("url", ""),
        "category": category,
        "start_time": start_dt.strftime("%Y-%m-%dT%H:%M:%S"),
        "end_time": end_dt.strftime("%Y-%m-%dT%H:%M:%S"),
        "duration_seconds": duration,
        "idle_seconds": idle_seconds,
        "active_seconds": max(0, duration - idle_seconds),
        "is_switch": is_switch,
    }


def show_historical_stats() -> None:
    """Displays multi-session historical analytics from SQLite database."""
    summary = SessionStorage.get_historical_summary()
    print("=" * 68)
    print("  FOCUSGUARD UNIFIED SYSTEM & BROWSER ANALYTICS (SQLite)")
    print("=" * 68)
    total_sess = summary.get("total_sessions", 0)
    if total_sess == 0:
        print("No completed sessions logged in database yet.")
        print("Run 'python main.py' to record your first focus session.")
        print("=" * 68)
        return

    print(f"Total Sessions Tracked:  {total_sess}")
    print(f"Total Active Time:       {summary.get('total_active_hours', 0.0)} hours")
    print(f"Average Focus Score:     {summary.get('avg_focus_score', 0.0)} / 100")
    print(f"Total Switches Recorded: {summary.get('total_switches', 0)}")
    print(f"  - Desktop App Switches: {summary.get('system_switches', 0)}")
    print(f"  - Browser Tab Switches: {summary.get('browser_switches', 0)}")
    print(f"Deep Focus Blocks (>=10m): {summary.get('deep_focus_blocks', 0)}")

    print("\nSession Quality Distribution:")
    for rating, count in summary.get("ratings", {}).items():
        pct = round((count / total_sess) * 100)
        bar = "#" * max(1, round(pct / 5))
        print(f"  - {rating:<10} : {count:>2} sessions ({pct:>3}%) [{bar}]")

    top_d = summary.get("top_distractions", {})
    if top_d:
        print("\nAll-Time Top Distraction Hotspots:")
        for app, sec in top_d.items():
            mins = round(sec / 60, 1)
            print(f"  - {app:<25} : {mins}m active")
    print("=" * 68)


def main() -> None:
    parser = argparse.ArgumentParser(description="FocusGuard AI Attention Monitor & Coach - Unified System & Browser Edition")
    parser.add_argument("--mode", choices=["combined", "browser", "system"], default="combined",
                        help="Operating mode: 'combined' (System+Browser), 'browser' (Browser Only), or 'system' (Desktop System Only)")
    parser.add_argument("--view", choices=["dashboard", "compact"], default="dashboard",
                        help="Terminal presentation: 'dashboard' (Full-screen rich view) or 'compact' (Single-line stream)")
    parser.add_argument("--stats", action="store_true", help="View multi-session historical analytics and exit")
    parser.add_argument("--pomodoro", type=int, nargs="?", const=25, default=None, help="Enable Pomodoro mode with sprint minutes (default: 25)")
    parser.add_argument("--break-mins", type=int, default=5, help="Rest break duration in minutes (default: 5)")
    parser.add_argument("--port", type=int, default=5500, help="Port for dashboard & extension bridge server (default: 5500)")
    parser.add_argument("--no-browser", action="store_true", help="Do not automatically open the web dashboard in your browser")
    args = parser.parse_args()

    if args.stats:
        show_historical_stats()
        return

    # Clear terminal initially for clean dashboard display if in dashboard view
    if args.view == "dashboard":
        os.system("cls" if os.name == "nt" else "clear")

    storage = SessionStorage()
    idle_monitor = None
    notifier = FocusNotifier()

    # Hardware idle monitor (used in combined and system modes)
    if args.mode in {"combined", "system"}:
        idle_monitor = IdleMonitor()
        idle_monitor.start()

    # Web Dashboard & Extension Bridge Server (used in combined and browser modes)
    bridge_server = None
    server_status_msg = "Bridge server offline (System Mode)"
    if args.mode in {"combined", "browser"}:
        bridge_server = TelemetryBridgeServer(host="127.0.0.1", port=args.port)
        started = bridge_server.start()
        if started:
            server_status_msg = f"Dashboard & Extension Bridge Live on http://127.0.0.1:{args.port}/"
            if not args.no_browser:
                threading.Timer(0.8, lambda: webbrowser.open(f"http://127.0.0.1:{args.port}/")).start()
        else:
            server_status_msg = f"Port {args.port} already active; synced with existing server"
            if not args.no_browser:
                threading.Timer(0.8, lambda: webbrowser.open(f"http://127.0.0.1:{args.port}/")).start()

    current_info = None
    current_state_key = None
    start_ts = None
    start_dt = None
    last_heartbeat_ts = 0.0
    switch_count = 0
    system_switch_count = 0
    browser_switch_count = 0
    total_active_sec = 0
    last_notification = server_status_msg

    # Pomodoro State
    pomodoro_active = args.pomodoro is not None
    pomo_sprint_sec = (args.pomodoro or 25) * 60
    pomo_break_sec = args.break_mins * 60
    pomo_phase = "sprint"
    pomo_start_ts = time.time()
    pomo_streak = 0

    # Provide real-time state callback for GET /api/state
    latest_live_report = {"focus_score": 100.0, "rating": "Excellent"}

    def get_live_state_snapshot():
        return {
            "mode": f"unified_{args.mode}",
            "session_id": storage.session_id,
            "live_focus_score": latest_live_report.get("focus_score", 100.0),
            "focus_score": round(latest_live_report.get("focus_score", 100.0)),
            "live_rating": latest_live_report.get("rating", "Excellent"),
            "total_switches": switch_count,
            "system_switches": system_switch_count,
            "browser_switches": browser_switch_count,
            "current_activity": storage.data.get("current_activity"),
            "pomodoro": {
                "active": pomodoro_active,
                "phase": pomo_phase if pomodoro_active else None,
                "streak": pomo_streak if pomodoro_active else 0,
            },
            "browser_stats": browser_cache.get_stats(),
        }

    set_unified_state_provider(get_live_state_snapshot)

    # Initial banner if in compact view
    if args.view == "compact":
        print("=" * 68)
        print(f"  FOCUSGUARD - {args.mode.upper()} ATTENTION ENGINE")
        print(f"  Mode: {args.mode.upper()} | View: COMPACT STREAM")
        if args.mode != "system":
            print(f"  Dashboard: http://127.0.0.1:{args.port}/")
        print("  Controls:  Press Ctrl+C to stop monitoring.")
        print("=" * 68 + "\n")

    try:
        while True:
            now_ts = time.time()
            now_dt = datetime.now()

            # Retrieve active context based on mode
            if args.mode == "combined":
                info = WindowMonitor.get_active_context(browser_cache=browser_cache)
            elif args.mode == "system":
                info = WindowMonitor.get_active_context(browser_cache=None)
                if info and info.get("is_browser"):
                    # Treat browser simply as an OS process without extension tab correlation
                    info["source"] = "system"
                    info["url"] = ""
            else:  # browser only
                active_tab = browser_cache.get_active_tab()
                if active_tab and active_tab.get("url"):
                    domain = active_tab.get("domain", "")
                    cat = categorize_activity("chrome.exe", active_tab.get("websiteName", ""), domain=domain)
                    info = {
                        "hwnd": 0,
                        "source": "browser",
                        "is_browser": True,
                        "app_name": active_tab.get("websiteName", domain or "Web Browser"),
                        "display_name": active_tab.get("websiteName", domain or "Web Browser"),
                        "title": active_tab.get("title") or active_tab.get("websiteName") or domain,
                        "domain": domain,
                        "url": active_tab.get("url", ""),
                        "category": cat,
                    }
                else:
                    info = {
                        "hwnd": 0,
                        "source": "browser",
                        "is_browser": True,
                        "app_name": "Web Browser (Idle)",
                        "display_name": "Web Browser",
                        "title": "Awaiting active tab from browser extension...",
                        "domain": "",
                        "url": "",
                        "category": "Other",
                    }

            # Pomodoro Interval Management
            pomo_status_str = ""
            pomo_badge = ""
            if pomodoro_active:
                elapsed_phase = now_ts - pomo_start_ts
                if pomo_phase == "sprint":
                    rem_sec = max(0, pomo_sprint_sec - elapsed_phase)
                    mins, sec = divmod(int(rem_sec), 60)
                    pomo_status_str = f"SPRINT: {mins:02d}:{sec:02d} left (Streak: {pomo_streak})"
                    pomo_badge = f"[POMO: {mins:02d}:{sec:02d} | S:{pomo_streak}] "
                    if rem_sec <= 0:
                        pomo_streak += 1
                        pomo_phase = "break"
                        pomo_start_ts = now_ts
                        notifier.notify_pomodoro_complete(args.pomodoro, args.break_mins)
                        last_notification = f"Pomodoro sprint complete! Take a {args.break_mins}m rest break."
                else:
                    rem_sec = max(0, pomo_break_sec - elapsed_phase)
                    mins, sec = divmod(int(rem_sec), 60)
                    pomo_status_str = f"REST BREAK: {mins:02d}:{sec:02d} left"
                    pomo_badge = f"[BREAK: {mins:02d}:{sec:02d}] "
                    if rem_sec <= 0:
                        pomo_phase = "sprint"
                        pomo_start_ts = now_ts
                        notifier.notify_break_over()
                        last_notification = "Break concluded. Ready for next deep work sprint!"

            if info:
                # Disambiguate state key across contexts
                if info.get("is_browser"):
                    state_key = (info.get("hwnd", 0), "browser", info.get("domain", ""), info.get("url") or info.get("title", ""))
                else:
                    state_key = (info.get("hwnd", 0), "system", info.get("app_name", ""), info.get("title", ""))

                if current_state_key is None:
                    current_info = info
                    current_state_key = state_key
                    start_ts = now_ts
                    start_dt = now_dt

                elif state_key != current_state_key:
                    duration = round(now_ts - start_ts)
                    recorded_idle = idle_monitor.flush_window_idle() if idle_monitor else 0
                    event = build_event_dict(
                        current_info, start_dt, now_dt, duration, recorded_idle, is_switch=True
                    )
                    logged = storage.append_event(event)
                    switch_count += 1
                    total_active_sec += logged.get("active_seconds", 0)

                    if logged.get("source") == "browser":
                        browser_switch_count += 1
                    else:
                        system_switch_count += 1

                    last_notification = (
                        f"Switched to {logged.get('source', 'app').upper()}: "
                        f"{logged.get('app_name')} | {logged.get('category')}"
                    )

                    # In compact view, print transition line
                    if args.view == "compact":
                        source_tag = "[BROWSER]" if logged.get("source") == "browser" else "[SYSTEM] "
                        domain_suffix = f" ({logged['domain']})" if logged.get("domain") else ""
                        sys.stdout.write("\r" + " " * 115 + "\r")
                        print(
                            f"{source_tag} {logged['app_name']:<16}{domain_suffix:<18} | "
                            f"{logged['category']:<13} | Dur: {logged['duration_seconds']}s | "
                            f"Switches: {switch_count}"
                        )

                    current_info = info
                    current_state_key = state_key
                    start_ts = now_ts
                    start_dt = now_dt

                # Real-Time Heartbeat
                if (now_ts - last_heartbeat_ts) >= HEARTBEAT_INTERVAL_SECONDS:
                    live_duration = round(now_ts - start_ts)
                    live_idle = idle_monitor.get_current_idle_seconds() if idle_monitor else 0
                    live_event = build_event_dict(
                        current_info, start_dt, now_dt, live_duration, live_idle, is_switch=False
                    )

                    live_report = calculate_focus_score(storage.data["events"] + [live_event])
                    latest_live_report = live_report
                    live_score = live_report["focus_score"]
                    live_rating = live_report["rating"]

                    storage.update_live_state(live_event, live_report)

                    # Trigger tiered Windows toast notifications
                    alert = notifier.evaluate_and_notify(
                        category=live_event["category"],
                        app_name=live_event["app_name"],
                        elapsed_seconds=live_duration,
                        live_score=live_score,
                        rating=live_rating,
                        is_pomodoro=pomodoro_active,
                    )
                    if alert:
                        last_notification = f"ALERT: {alert}"
                        if args.view == "compact":
                            sys.stdout.write("\r" + " " * 115 + "\r")
                            print(f"  [ALERT SENT] {alert}")

                    tracked_apps_count = len(
                        {ev.get("app_name") for ev in storage.data["events"]} | {live_event["app_name"]}
                    )
                    running_total_active = total_active_sec + max(0, live_duration - live_idle)

                    # Render selected presentation view
                    if args.view == "dashboard":
                        render_console_dashboard(
                            current_activity=live_event,
                            live_score_report=live_report,
                            total_active_sec=running_total_active,
                            total_switches=switch_count,
                            sys_switches=system_switch_count,
                            web_switches=browser_switch_count,
                            tracked_contexts_count=tracked_apps_count,
                            recent_events=storage.data["events"],
                            pomodoro_status=pomo_status_str,
                            last_notification=last_notification,
                            mode=args.mode,
                            port=args.port,
                        )
                    else:
                        src_prefix = "WEB" if live_event.get("source") == "browser" else "SYS"
                        target_name = live_event["app_name"]
                        if live_event.get("domain"):
                            target_name = f"{live_event['domain']}"

                        status_line = (
                            f"{pomo_badge}[LIVE] Score: {live_score:>5.1f} ({live_rating:<9}) | "
                            f"[{src_prefix}] {target_name:<16} [{live_event['category']}] | "
                            f"Elapsed: {live_duration}s | Switches: {switch_count}"
                        )
                        sys.stdout.write(f"\r{status_line:<115}")
                        sys.stdout.flush()

                    last_heartbeat_ts = now_ts

            time.sleep(POLL_INTERVAL_SECONDS)

    except KeyboardInterrupt:
        if args.view == "dashboard":
            os.system("cls" if os.name == "nt" else "clear")
        else:
            sys.stdout.write("\r" + " " * 115 + "\r\n")

        end_dt = datetime.now()

        if current_info is not None and start_ts is not None:
            duration = round(time.time() - start_ts)
            recorded_idle = idle_monitor.flush_window_idle() if idle_monitor else 0
            final_event = build_event_dict(
                current_info, start_dt, end_dt, duration, recorded_idle, is_switch=False
            )
            logged = storage.append_event(final_event)

        if idle_monitor:
            idle_monitor.stop()
        if bridge_server:
            bridge_server.stop()

        score_report = calculate_focus_score(storage.data["events"])
        metrics = score_report["metrics"]

        print("=" * 68)
        print(f"FINAL FOCUS SCORE: {score_report['focus_score']} / 100 ({score_report['rating']})")
        print("=" * 68)
        print(
            f"Total Session: {metrics['total_session_seconds']}s | "
            f"Active: {metrics['total_active_seconds']}s | "
            f"Idle: {metrics['total_idle_seconds']}s ({metrics.get('idle_percentage', 0)}%)"
        )
        print(f"Total Switches: {metrics['total_switches']} | Switches/hr: {metrics.get('switches_per_hour', 0)}")
        if args.mode == "combined":
            print(f"  - Desktop App Active: {round(metrics.get('system_active_seconds', 0)/60, 1)}m ({metrics.get('system_switches', 0)} switches)")
            print(f"  - Browser Active:     {round(metrics.get('browser_active_seconds', 0)/60, 1)}m ({metrics.get('browser_switches', 0)} tab switches)")
        print(f"Deep Focus Blocks (>=10m): {metrics.get('deep_focus_blocks', 0)}")
        print(f"Penalties Applied: {score_report['penalties']}")
        print("=" * 68)

        print("\nGenerating AI focus diagnostics...")
        insights = generate_focus_insights(score_report)
        print(f"\nWhere Distracted: {insights.get('where_distracted')}")
        print(f"Why Switching Happened: {insights.get('why_switching_happened')}")
        print(f"Focus Block Diagnosis: {insights.get('focus_block_diagnosis')}")
        print("\nActionable Recommendations:")
        for tip in insights.get("actionable_recommendations", []):
            print(f"  - {tip}")

        storage.finalize(end_dt, score_report, insights)
        print(f"\nSession saved to JSON ({storage.file_path}) and logged to SQLite (focusguard.db)")


if __name__ == "__main__":
    main()
