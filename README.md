# EwePhoria Threat Analytics

A fully automated, satirical cybersecurity blog pipeline. A cron job wakes up once a day, pulls real security news, has Claude rewrite the story as a sheep-themed satire piece through one of three rotating personas, generates a matching feature image with Google Gemini, and publishes the finished post to a [Ghost CMS](https://ghost.org) site. The live site is [ewephoriathreat.com](https://ewephoriathreat.com).

No human touches the pipeline between news event and published post.

## Pipeline

1. **Scout** (`feed.py`) - pulls candidate articles from several cybersecurity RSS feeds, drops anything older than 2 days, filters out webinars / recaps / sponsored posts.
2. **Editor** (`writer.pick_article`) - Claude picks the single best candidate, preferring real incidents over press releases.
3. **Voice** (`writer.generate_blog_post`) - Claude rewrites the story in the voice of one of three personas (picked by `pick_persona` to keep output balanced across the last 30 posts).
4. **Artist** (`images.py`) - Gemini generates a sheep-themed feature image. Filename is keyword-derived for SEO.
5. **Publisher** (`ghost_client.py`) - uploads the image, formats the post, and publishes to Ghost via the Admin API.

A second script, `backfill.py`, runs the same pipeline against historical articles pulled from The Hacker News sitemap, with backdated `published_at` timestamps. Useful for filling gaps in the archive.

Errors anywhere in the pipeline bubble up and trigger an email via SMTP (`notifications.py`).

## Personas

- **NeglectedSheep** - Chief Grazing Officer. Burnout sysadmin. Cynical, exhausted, blames the flock.
- **Grace Lambkin** - Director of Digital Vibes. Zoomer cloud evangelist. Hashtags and Gen-Z slang.
- **Victor Woolridge** - Senior Legacy Architect. Paranoid academic. Misses magnetic tape.

## Requirements

- Python 3.12+
- A [Ghost CMS](https://ghost.org) site with an Admin API key and one author account per persona
- An [Anthropic API](https://docs.anthropic.com/) key (uses Claude Sonnet 4.6 by default)
- A [Google Gemini API](https://ai.google.dev/) key (uses the Nano Banana image model by default)
- An SMTP server for error notifications (the project uses [MXRoute](https://mxroute.com) but any SMTP host works)

## Setup

```bash
git clone https://github.com/qwmbly/ewebot.git
cd ewebot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Fill in .env with your API keys, Ghost info, SMTP creds, and author IDs
```

### Getting Ghost author IDs

Each persona publishes under its own author on Ghost. To get an author ID, create the author in Ghost admin, then query:

```bash
curl -H "Authorization: Ghost $JWT" "https://your-ghost-site.com/ghost/api/admin/users/"
```

Paste the three IDs into `.env` as `NEGLECTEDSHEEP_AUTHOR_ID`, `GRACE_AUTHOR_ID`, `VICTOR_AUTHOR_ID`.

## Running

Manual run:

```bash
python ewebot.py
```

Scheduled (cron, daily at 08:00):

```
0 8 * * * /path/to/.venv/bin/python /path/to/ewebot/ewebot.py >> /path/to/ewebot/cron.log 2>&1
```

Backfill a date range:

```bash
python backfill.py --start 2025-12-01 --end 2026-01-31
python backfill.py --start 2025-12-01 --end 2026-01-31 --dry-run
python backfill.py --start 2025-12-01 --end 2026-01-31 --max 10 --delay 60
```

## Configuration

Most tunables live in `config.py`:

- `CLAUDE_MODEL` / `IMAGE_MODEL` - model IDs
- `RSS_FEEDS` - list of feeds the scout polls
- `SKIP_KEYWORDS` - title substrings that disqualify an article
- `PERSONAS` - persona definitions (role, tone, instructions)
- `GLOSSARY` - the sheep-metaphor dictionary injected into every prompt

Article age cutoff lives in `feed.py` (`MAX_ARTICLE_AGE_DAYS`).

## Files

```
ewebot.py           # pipeline entrypoint
backfill.py         # historical article backfill
config.py           # models, feeds, personas, glossary
feed.py             # RSS fetch + dedup history
writer.py           # Claude: article selection, blog generation, image prompt, filename
images.py           # Gemini image generation
ghost_client.py     # Ghost Admin API (upload image, create post)
notifications.py    # SMTP error notifications
requirements.txt
.env.example
```

## Notes

- `processed_articles.json` and `persona_history.json` are created at runtime and gitignored. Delete them if you want a clean slate.
- The bot saves an article to history only after a successful publish, so a mid-pipeline failure means the article is retried next run.
- Claude picks the article with `temperature=0` for determinism; the persona rotation and image generation are where the variety comes from.

## License

Do whatever you want with it. It's sheep puns and API calls.
