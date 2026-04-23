import logging
import traceback
import markdown

from config import LOG_FILE, pick_persona
from feed import get_candidates, save_to_history
from writer import pick_article, generate_blog_post, generate_image_prompt, generate_image_filename
from images import generate_image
from ghost_client import upload_image, create_post
from notifications import send_error_email

# --- Logging ---
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
console = logging.StreamHandler()
console.setLevel(logging.INFO)
logging.getLogger().addHandler(console)

log = logging.getLogger("ewephoria")


def run():
    log.info("EwePhoria Bot starting run")

    # 1. Fetch candidates from all feeds
    candidates = get_candidates()
    if not candidates:
        log.info("No new articles. Back to grazing.")
        return

    # 2. Claude picks the best article
    article = pick_article(candidates)
    if not article:
        log.info("No suitable article found.")
        return

    # 3. Pick a persona (balanced across recent history)
    persona = pick_persona()
    log.info(f"Persona: {persona}")

    # 4. Generate blog post
    blog_md = generate_blog_post(article, persona)

    # 5. Parse title from output
    lines = blog_md.strip().split("\n")
    title = lines[0].lstrip("#").strip()
    body_md = "\n".join(lines[1:])

    # 6. Append source link
    body_md += f"\n\n---\nOriginal Report: [{article['link']}]({article['link']})"

    # 7. Generate and upload feature image
    image_prompt = generate_image_prompt(article, persona)
    image_bytes = generate_image(image_prompt)
    filename = generate_image_filename(article)
    feature_image_url = upload_image(image_bytes, filename=filename)

    # 8. Convert to HTML and publish
    html_body = markdown.markdown(body_md)
    create_post(title, html_body, persona, feature_image_url)

    # 9. Mark as processed
    save_to_history(article["link"])
    log.info("Run complete.")


if __name__ == "__main__":
    try:
        run()
    except Exception as e:
        log.error(f"Fatal error: {e}")
        send_error_email(
            subject=f"Pipeline failure: {type(e).__name__}",
            body=f"The EwePhoria bot encountered a fatal error:\n\n{traceback.format_exc()}",
        )
        raise
