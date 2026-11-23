import os

# --- Telemetry & Thresholds ---
LOG_DIR = "logs"
POLL_INTERVAL_SECONDS = 0.5
IDLE_THRESHOLD_SECONDS = 180       # 3 minutes of inactivity = idle
HEARTBEAT_INTERVAL_SECONDS = 2     # Update live score & JSON heartbeat every 2 seconds
DISTRACTION_ALERT_SECONDS = 180    # Nudge after 3 mins continuous distraction (set to 15 for quick testing!)
ALERT_COOLDOWN_SECONDS = 300       # Minimum 5 mins between repeated desktop alerts

# --- Focus Score Parameters ---
DEEP_FOCUS_MIN_SECONDS = 600       # 10 minutes continuous productive work = 1 block
MAX_SWITCHES_PER_MINUTE = 1.5
MAX_TOTAL_SWITCHES = 25
IDLE_RATIO_THRESHOLD = 0.10        # > 10% idle triggers -15 penalty

PRODUCTIVE_CATEGORIES = {"Development", "Learning", "Professional"}
DISTRACTING_CATEGORIES = {"Entertainment", "Social Media", "Shopping", "News"}

CATEGORY_PENALTY_WEIGHTS = {
    "Development": 0.0,
    "Learning": 0.0,
    "Professional": 0.0,
    "Communication": 2.0,
    "Other": 4.0,
    "News": 8.0,
    "Shopping": 15.0,
    "Social Media": 20.0,
    "Entertainment": 20.0,
}

# --- LLM Settings ---
GEMINI_MODEL_ID = "gemini-3.5-flash-lite"
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# --- Categorization Rules ---
BROWSERS = {
    "chrome.exe", "msedge.exe", "firefox.exe", "brave.exe",
    "opera.exe", "vivaldi.exe", "arc.exe"
}

APP_CATEGORIES = {
    "Development": {
        "code.exe", "pycharm64.exe", "idea64.exe", "webstorm64.exe", "clion64.exe",
        "windowsterminal.exe", "cmd.exe", "powershell.exe", "pwsh.exe",
        "git-bash.exe", "sublime_text.exe", "notepad++.exe", "postman.exe",
        "docker desktop.exe", "dbeaver.exe", "pgadmin4.exe", "cursor.exe"
    },
    "Learning": {
        "anki.exe", "obsidian.exe", "zotero.exe", "mendeley.exe",
        "sumatrapdf.exe", "acrord32.exe", "foxitpdfreader.exe"
    },
    "Professional": {
        "winword.exe", "excel.exe", "powerpnt.exe", "onenote.exe",
        "notion.exe", "figma.exe", "trello.exe", "todo.exe"
    },
    "Communication": {
        "teams.exe", "ms-teams.exe", "slack.exe", "discord.exe",
        "zoom.exe", "whatsapp.exe", "telegram.exe", "outlook.exe", "thunderbird.exe"
    },
    "Entertainment": {
        "spotify.exe", "vlc.exe", "netflix.exe", "mpv.exe",
        "steam.exe", "epicgameslauncher.exe", "riotclientservices.exe"
    }
}

EDUCATIONAL_INTENT_KEYWORDS = [
    "tutorial", "course", "lecture", "explained", "documentation",
    "docs", "how to", "guide", "bootcamp", "coding", "programming",
    "python", "machine learning", "data science", "algorithm", "mathematics"
]

TAB_KEYWORDS_ORDERED = [
    ("Development", [
        "github", "gitlab", "bitbucket", "stackoverflow", "stack overflow",
        "localhost", "127.0.0.1", "vercel", "render", "supabase", "aws",
        "docker", "pypi", "npm", "huggingface", "kaggle", "colab",
        "jupyter", "chatgpt", "claude", "gemini", "deepseek", "api docs", "documentation"
    ]),
    ("Learning", [
        "coursera", "udemy", "edx", "nptel", "khan academy", "leetcode",
        "hackerrank", "geeksforgeeks", "medium", "towards data science",
        "arxiv", "researchgate", "google scholar", "tutorial", "lecture",
        "course", "bootcamp", "w3schools", "mdn web docs", "wikipedia"
    ]),
    ("Professional", [
        "google docs", "google sheets", "google slides", "google drive",
        "notion", "jira", "confluence", "asana", "trello", "linear",
        "figma", "canva", "overleaf", "naukri", "indeed", "glassdoor",
        "internshala", "resume", "portfolio", "calendar"
    ]),
    ("Communication", [
        "gmail", "outlook", "yahoo mail", "protonmail", "whatsapp",
        "slack", "discord", "microsoft teams", "meet.google", "zoom",
        "telegram", "webmail"
    ]),
    ("Social Media", [
        "linkedin", "instagram", "facebook", "twitter", "x.com",
        "reddit", "threads", "snapchat", "pinterest", "quora"
    ]),
    ("Shopping", [
        "amazon", "flipkart", "myntra", "ajio", "meesho", "ebay",
        "nykaa", "bigbasket", "blinkit", "zepto", "swiggy", "zomato",
        "cart", "checkout"
    ]),
    ("News", [
        "bbc", "cnn", "reuters", "the hindu", "times of india",
        "indian express", "ndtv", "techcrunch", "the verge", "hacker news",
        "bloomberg", "economic times", "livemint", "google news", "breaking news"
    ]),
    ("Entertainment", [
        "youtube", "netflix", "prime video", "hotstar", "jiohotstar",
        "jiocinema", "sonyliv", "zee5", "spotify", "twitch", "cricbuzz", "espn"
    ])
]
