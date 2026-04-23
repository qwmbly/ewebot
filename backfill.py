"""
Backfill script: Fetch historical articles from The Hacker News and run them
through the EwePhoria pipeline with backdated publishing.

Usage:
    python backfill.py --start 2025-12-01 --end 2026-01-31
    python backfill.py --start 2025-12-01 --end 2026-01-31 --max 10
    python backfill.py --start 2025-12-01 --end 2026-01-31 --dry-run
"""

import argparse
import logging
import random
import time
import traceback
import xml.etree.ElementTree as ET
from datetime import datetime

import markdown
import requests
from bs4 import BeautifulSoup

from config import PERSONAS, SKIP_KEYWORDS, pick_persona
from feed import load_history, save_to_history
from writer import generate_blog_post, generate_image_prompt, generate_image_filename
from images import generate_image
from ghost_client import upload_image, create_post
from notifications import send_error_email

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("backfill")

SITEMAP_INDEX_URL = "https://thehackernews.com/sitemap.xml"
HEADERS = {"User-Agent": "EwePhoria Backfill Bot (educational/satire project)"}


def fetch_sitemap_index():
    """Fetch the top-level sitemap index and return monthly sitemap URLs."""
    log.info("Fetching sitemap index")
    r = requests.get(SITEMAP_INDEX_URL, headers=HEADERS)
    r.raise_for_status()
    root = ET.fromstring(r.content)
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    return [loc.text for loc in root.findall(".//sm:loc", ns)]


def fetch_sitemap(url):
    """Fetch a single sitemap and return list of (article_url, lastmod_date)."""
    r = requests.get(url, headers=HEADERS)
    r.raise_for_status()
    root = ET.fromstring(r.content)
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    entries = []
    for url_elem in root.findall("sm:url", ns):
        loc = url_elem.find("sm:loc", ns)
        lastmod = url_elem.find("sm:lastmod", ns)
        if loc is not None and lastmod is not None:
            entries.append((loc.text, lastmod.text))
    return entries


def scrape_article(url):
    """Scrape an article page for title and summary from meta tags."""
    r = requests.get(url, headers=HEADERS)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")

    title = None
    summary = None

    og_title = soup.find("meta", property="og:title")
    if og_title:
        title = og_title.get("content", "").strip()

    og_desc = soup.find("meta", property="og:description")
    if og_desc:
        summary = og_desc.get("content", "").strip()

    if not title:
        title_tag = soup.find("title")
        if title_tag:
            title = title_tag.text.strip()

    if not title or not summary:
        log.warning(f"Could not extract title/summary from {url}")
        return None

    return {"title": title, "summary": summary, "link": url}


def find_articles_in_range(start_date, end_date):
    """Find all THN articles published within the date range."""
    sitemap_urls = fetch_sitemap_index()
    articles = []
    processed = load_history()

    for sitemap_url in sitemap_urls:
        # Sitemaps are monthly; skip ones clearly outside our range by URL pattern
        # e.g. https://thehackernews.com/sitemap-news-2025-12.xml
        try:
            entries = fetch_sitemap(sitemap_url)
        except Exception as e:
            log.warning(f"Failed to fetch {sitemap_url}: {e}")
            continue

        for url, lastmod in entries:
            try:
                article_date = datetime.fromisoformat(lastmod.replace("Z", "+00:00")).date()
            except ValueError:
                # Try parsing just the date portion
                try:
                    article_date = datetime.strptime(lastmod[:10], "%Y-%m-%d").date()
                except ValueError:
                    continue

            if start_date <= article_date <= end_date:
                if url not in processed:
                    articles.append((url, article_date))

        time.sleep(0.5)  # Be polite to THN's server

    # Sort by date ascending
    articles.sort(key=lambda x: x[1])
    log.info(f"Found {len(articles)} total unprocessed articles in range")

    # Pick one random article per date to match normal daily cadence
    by_date = {}
    for url, date in articles:
        by_date.setdefault(date, []).append((url, date))
    picked = [random.choice(group) for group in by_date.values()]
    picked.sort(key=lambda x: x[1])
    log.info(f"Selected {len(picked)} articles (one per day)")
    return picked


def process_article(url, article_date, dry_run=False):
    """Run a single article through the full pipeline."""
    log.info(f"Processing: {url} ({article_date})")

    article = scrape_article(url)
    if not article:
        return False

    # Check skip keywords
    if any(kw.lower() in article["title"].lower() for kw in SKIP_KEYWORDS):
        log.info(f"Skipping filtered article: {article['title']}")
        save_to_history(url)
        return False

    if dry_run:
        log.info(f"[DRY RUN] Would process: {article['title']}")
        return True

    persona = pick_persona()
    log.info(f"Persona: {persona}")

    # Generate blog post
    blog_md = generate_blog_post(article, persona)
    lines = blog_md.strip().split("\n")
    title = lines[0].lstrip("#").strip()
    body_md = "\n".join(lines[1:])
    body_md += f"\n\n---\nOriginal Report: [{article['link']}]({article['link']})"

    # Generate and upload image
    image_prompt = generate_image_prompt(article, persona)
    image_bytes = generate_image(image_prompt)
    filename = generate_image_filename(article)
    feature_image_url = upload_image(image_bytes, filename=filename)

    # Publish with backdated timestamp
    html_body = markdown.markdown(body_md)
    published_at = datetime.combine(article_date, datetime.min.time()).isoformat() + "Z"
    create_post(title, html_body, persona, feature_image_url, published_at=published_at)

    save_to_history(url)
    log.info(f"Backfilled: '{title}' dated {article_date}")
    return True


def main():
    parser = argparse.ArgumentParser(description="Backfill EwePhoria posts from historical articles")
    parser.add_argument("--start", required=True, help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end", required=True, help="End date (YYYY-MM-DD)")
    parser.add_argument("--max", type=int, default=0, help="Max articles to process (0 = all)")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be processed without doing it")
    parser.add_argument("--delay", type=int, default=30, help="Seconds between articles (default: 30)")
    args = parser.parse_args()

    start_date = datetime.strptime(args.start, "%Y-%m-%d").date()
    end_date = datetime.strptime(args.end, "%Y-%m-%d").date()

    log.info(f"Backfill: {start_date} to {end_date}" + (f" (max {args.max})" if args.max else ""))

    try:
        articles = find_articles_in_range(start_date, end_date)

        if args.max:
            articles = articles[: args.max]

        processed = 0
        for i, (url, article_date) in enumerate(articles):
            try:
                if process_article(url, article_date, dry_run=args.dry_run):
                    processed += 1

                # Delay between articles (skip on last one or dry run)
                if not args.dry_run and i < len(articles) - 1:
                    log.info(f"Waiting {args.delay}s before next article...")
                    time.sleep(args.delay)

            except Exception as e:
                log.error(f"Failed on {url}: {e}")
                log.error(traceback.format_exc())
                continue  # Skip failures, keep going

        log.info(f"Backfill complete. Processed {processed}/{len(articles)} articles.")

    except Exception as e:
        log.error(f"Fatal backfill error: {e}")
        send_error_email(
            subject=f"Backfill failure: {type(e).__name__}",
            body=f"The backfill script encountered a fatal error:\n\n{traceback.format_exc()}",
        )
        raise


if __name__ == "__main__":
    main()
