import re
from config import (
    BROWSERS,
    APP_CATEGORIES,
    EDUCATIONAL_INTENT_KEYWORDS,
    TAB_KEYWORDS_ORDERED,
)


def _keyword_matches(keyword: str, text: str) -> bool:
    """Matches short keywords on word boundaries to prevent substring false positives."""
    if len(keyword) <= 4:
        pattern = rf"\b{re.escape(keyword)}\b"
        return bool(re.search(pattern, text))
    return keyword in text


def categorize_activity(app_name: str, window_title: str, domain: str = "") -> str:
    """
    Classifies desktop apps and browser tabs deterministically into:
    Development, Learning, Professional, Communication, Entertainment,
    Social Media, Shopping, News, or Other.
    """
    app_lower = app_name.lower().strip()
    title_lower = window_title.lower().strip()
    domain_lower = (domain or "").lower().strip()

    if app_lower in BROWSERS:
        if "activitywatch" in domain_lower or "127.0.0.1" in domain_lower or "localhost" in domain_lower:
            return "Development"
        if "activitywatch" in title_lower or "127.0.0.1" in title_lower:
            return "Development"

        if title_lower in {"new tab", "untitled", "[no title]", "google chrome", "microsoft edge", "mozilla firefox"}:
            return "Other"

        # Check domain first if available
        if domain_lower:
            for category, keywords in TAB_KEYWORDS_ORDERED:
                if any(kw in domain_lower for kw in keywords):
                    return category

        if ".pdf" in title_lower:
            return "Learning"

        if any(_keyword_matches(kw, title_lower) for kw in EDUCATIONAL_INTENT_KEYWORDS):
            return "Learning"

        for category, keywords in TAB_KEYWORDS_ORDERED:
            if any(_keyword_matches(kw, title_lower) for kw in keywords):
                return category
        return "Other"

    for category, apps in APP_CATEGORIES.items():
        if app_lower in apps:
            return category

    return "Other"
