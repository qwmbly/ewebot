import json
import logging
import time
from datetime import datetime, timedelta
import feedparser
from config import RSS_FEEDS, SKIP_KEYWORDS, HISTORY_FILE

MAX_ARTICLE_AGE_DAYS = 2

log = logging.getLogger(__name__)


def load_history():
    try:
        with open(HISTORY_FILE, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return []
    except Exception as e:
        log.error(f"Error loading history: {e}")
        return []


def save_to_history(url):
    history = load_history()
    if url not in history:
        history.append(url)
        if len(history) > 500:
            history = history[-500:]
        with open(HISTORY_FILE, "w") as f:
            json.dump(history, f, indent=4)


def get_candidates():
    """Fetch all new, unprocessed articles from all RSS feeds."""
    processed_urls = load_history()
    candidates = []

    for feed_url in RSS_FEEDS:
        log.info(f"Fetching: {feed_url}")
        try:
            feed = feedparser.parse(feed_url)
            if not feed.entries:
                log.warning(f"No entries from {feed_url}")
                continue

            cutoff = datetime.now() - timedelta(days=MAX_ARTICLE_AGE_DAYS)

            for entry in feed.entries:
                if entry.link in processed_urls:
                    continue

                # Filter by publish date if available
                published = getattr(entry, "published_parsed", None)
                if published:
                    pub_date = datetime(*published[:6])
                    if pub_date < cutoff:
                        continue

                if any(kw.lower() in entry.title.lower() for kw in SKIP_KEYWORDS):
                    log.info(f"Skipping filtered: {entry.title}")
                    continue

                candidates.append({
                    "title": entry.title,
                    "summary": getattr(entry, "summary", ""),
                    "link": entry.link,
                })

        except Exception as e:
            log.error(f"Error fetching {feed_url}: {e}")
            continue

    log.info(f"Collected {len(candidates)} candidates from {len(RSS_FEEDS)} feeds")
    return candidates
