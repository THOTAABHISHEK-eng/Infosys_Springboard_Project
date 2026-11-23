# FocusCombine - Unified System & Browser Attention Intelligence System

An end-to-end, enterprise-grade digital attention management system that bridges **Windows OS System Activity Monitoring** with **Real-Time Browser Extension Telemetry** into one coherent, synchronized engine.

Developed by integrating the **FocusGuard** Python engine (`akhileshjoshi_milestone1`) with the **Browser Extension & Web Dashboard**, upgraded with continuous scoring, tiered interventions, Pomodoro sprints, and cross-platform attention coaching.

---

## Architecture: How System + Browser Unification Works

```
                     +---------------------------------------------+
                     |         USER DIGITAL ACTIVITY               |
                     +----------------------+----------------------+
                                            |
                 +--------------------------+--------------------------+
                 |                                                     |
                 v                                                     v
    [WINDOWS DESKTOP WORKSPACE]                           [BROWSER RESEARCH & MEDIA]
   (VS Code, Terminals, Spotify,                         (Chrome, Edge, Brave Tabs,
    Discord, Notion, Games, etc.)                         GitHub, YouTube, Docs, etc.)
                 |                                                     |
                 v                                                     v
     Win32 API & pynput Listener                        Browser Extension Service Worker
  - Foreground Process Tracking                         - Active Tab URL & Domain
  - Window Titles & HWNDs                               - In-Tab Dwell & Tab Switches
  - Hardware Mouse/Key Activity                         - Background Sync to /api/sync
                 |                                                     |
                 +--------------------------+--------------------------+
                                            |
                                            v
                     +---------------------------------------------+
                     |    FOCUSGUARD UNIFIED PYTHON ENGINE         |
                     |             (focus_combine)                 |
                     |                                             |
                     | 1. Active Context Correlator (monitors.py)  |
                     | 2. 9-Category Classifier (categorizer.py)   |
                     | 3. Continuous Scorer (scorer.py)            |
                     | 4. Tiered Notifier + Audio (notifier.py)    |
                     | 5. Embedded Bridge Server (bridge_server.py)|
                     | 6. SQLite Multi-Session DB (storage.py)     |
                     | 7. AI & Heuristic Coach (llm_service.py)    |
                     +----------------------+----------------------+
                                            |
                 +--------------------------+--------------------------+
                 |                                                     |
                 v                                                     v
    [REAL-TIME TERMINAL CONSOLE]                           [LIVE WEB DASHBOARD]
   - Live Score & Flow Rating                             - http://127.0.0.1:5500/
   - [SYS] vs [WEB] Transition Badges                     - Visual Charts & Category Share
   - Pomodoro Sprint Countdown                            - Unified App & Site Timeline
   - Instant Tiered Audio Alerts                          - Audit Cards & JSON Inspection
```

---

## Key Unified Features

### 1. Dual-Source Telemetry Ingestion
- **System Apps**: Tracks all foreground Windows processes (`code.exe`, `pycharm64.exe`, `spotify.exe`, `windowsterminal.exe`, etc.) and hardware mouse/keyboard activity via `pynput`.
- **Browser Tabs**: Correlates active browser windows with live active tab metadata from the browser extension (`https://github.com/...`, `youtube.com`, `stackoverflow.com`, etc.).
- **Automatic Fallback**: If the browser extension is closed or not installed, the engine uses smart regex window title extraction to identify domains and websites.

### 2. Embedded Dashboard & Extension Bridge Server (`bridge_server.py`)
- Automatically starts a multi-threaded HTTP server on `http://127.0.0.1:5500/`.
- Serves the unified web dashboard directly from the project root.
- Handles `POST /api/sync` to ingest real-time browsing history from the Chrome/Edge extension.
- Exposes `GET /api/state` for instant inspection of the live system and browser state.

### 3. Unified 9-Category Attention Classifier (`categorizer.py`)
Harmonizes desktop apps and websites into 9 standard categories:
- **Development**: VS Code, Terminal, PyCharm, GitHub, Stack Overflow
- **Learning**: Coursera, ChatGPT, Claude AI, MDN Docs, LeetCode, Wikipedia
- **Professional**: Word, Excel, Notion, Google Docs, Figma, Jira
- **Communication**: Teams, Slack, Zoom, Discord, WhatsApp
- **Entertainment**: Spotify, Netflix, YouTube, Steam, VLC
- **Social Media**: Reddit, Twitter / X, Instagram, LinkedIn feed
- **Shopping**: Amazon, Flipkart
- **News**: BBC, CNN, TechCrunch, Hacker News
- **Utilities / Other**: Windows Explorer, Antigravity IDE, Settings

### 4. Continuous Cross-Platform Focus Scorer (`scorer.py`)
- Unifies desktop app dwell and browser tab dwell into continuous attention velocity.
- Evaluates context switching across both environments (`system_switches` + `browser_switches`).
- Applies continuous non-linear distraction penalties avoiding blunt cliff drops.
- Micro-break tolerance (<10% idle is free).
- Pomodoro flow resilience bonuses (+5 pts for >=25m sustained focus).

### 5. Tiered Escalation & Audio Alerts (`notifier.py`)
- **Stage 1 (Soft Nudge)**: Toast notification after 2 minutes on distraction.
- **Stage 2 (Firm Warning)**: Toast alert at 5 minutes on distraction or score < 65.
- **Stage 3 (Critical Recovery)**: High-urgency alert toast accompanied by an audible Windows alert chime (`winsound.MessageBeep`) at 10 minutes on distraction or score < 45.
- Signals Pomodoro sprint completions and rest break conclusions.

### 6. Built-In Pomodoro Deep Work Sprints (`main.py`)
- Launch targeted deep work blocks: `python main.py --pomodoro 25 --break-mins 5`.
- Live terminal countdown: `[POMO: 18:24 left | S:1] [SCORE: 92.5] [SYS] Code.exe`.
- Automatically transitions between focus sprints and rest periods.

### 7. Unified AI & Offline Heuristic Coach (`llm_service.py`)
- Resilient zero-failure architecture: automatically falls back to the rule-based heuristic coach if `GEMINI_API_KEY` is not present or network times out.
- Generates cross-environment diagnostic reports: evaluates desktop workflow (IDE/tools) vs web workflow (research/media) and identifies friction points.

### 8. Local SQLite Multi-Session Database & Analytics CLI (`storage.py`)
- Automatically records sessions and events to `focusguard.db` in SQLite.
- Run `python main.py --stats` to view lifetime focus metrics, switch counts (desktop vs browser), and session quality bars directly in the terminal.

---

## Quick Start & Usage

### 1. Install Dependencies
```bash
cd focus_combine
pip install -r requirements.txt
```

### 2. Run the Unified System & Browser Monitor
```bash
python main.py
```
*(Or double-click `run.bat`)*

This starts:
1. The Windows Win32 system monitor and `pynput` idle detector.
2. The embedded dashboard & extension bridge server on `http://127.0.0.1:5500/`.
3. Open `http://127.0.0.1:5500/` in your browser to view the live dashboard.
4. Load the extension in Chrome/Edge/Brave (`chrome://extensions` -> "Load unpacked" -> select `extension/` folder).
5. The extension and system tracker will sync automatically!

### 3. Run Pomodoro Deep Work Mode
```bash
python main.py --pomodoro 25 --break-mins 5
```

### 4. View Multi-Session Historical Analytics
```bash
python main.py --stats
```

### 5. Conclude a Session
Press `Ctrl + C` in the terminal to cleanly conclude the session, commit to SQLite, save the session JSON to `logs/`, and view the unified AI / Heuristic coaching report.
