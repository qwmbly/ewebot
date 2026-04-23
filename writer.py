import json
import logging
import anthropic
from config import ANTHROPIC_API_KEY, CLAUDE_MODEL, PERSONAS, GLOSSARY

log = logging.getLogger(__name__)

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY, max_retries=5)


def pick_article(candidates):
    """Have Claude pick the best article for EwePhoria from a list of candidates."""
    if not candidates:
        return None
    if len(candidates) == 1:
        return candidates[0]

    # Build a numbered list for Claude
    article_list = "\n".join(
        f"{i+1}. [{c['title']}] - {c['summary'][:150]}"
        for i, c in enumerate(candidates)
    )

    message = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=32,
        temperature=0,
        system=(
            "You are an editor for a satirical sheep-themed cybersecurity blog. "
            "Pick the ONE article that would make the funniest, most engaging blog post. "
            "Prefer real incidents, breaches, and vulnerabilities over product announcements, "
            "opinion pieces, or compliance/policy articles. "
            "Respond with ONLY the number of your pick. Nothing else."
        ),
        messages=[{"role": "user", "content": article_list}],
    )

    try:
        pick = int(message.content[0].text.strip()) - 1
        chosen = candidates[pick]
        log.info(f"Claude picked: '{chosen['title']}'")
        return chosen
    except (ValueError, IndexError):
        log.warning("Claude returned an invalid pick, falling back to first candidate")
        return candidates[0]


def generate_blog_post(article, persona_name):
    persona = PERSONAS[persona_name]
    log.info(f"Waking up {persona_name} to write about '{article['title']}'")

    system_prompt = f"""You are a satirical cybersecurity blogger for "EwePhoria Threat Analytics."
Your persona name is: {persona_name}
Your Role: {persona['role']}
Your Tone Guidelines: {persona['tone']}
Specific Instructions: {persona['instruction']}

Do not break character.
Use the glossary below to translate technical terms into sheep metaphors implicitly.
{GLOSSARY}

VOICE AND TONE PRIORITY:
You are a CHARACTER first, a reporter second. Your personality drives the article.
- Lead with your reaction to the news, not a summary of it.
- Weave the facts into your persona's rant, complaints, enthusiasm, or paranoia.
- Personal asides, jokes, and in-character tangents are ENCOURAGED. These make the article fun.
- Cover the key facts but do NOT write a comprehensive security briefing. Hit the highlights and move on.
- Keep it around 400-500 words total (including remediation). Shorter is better than longer.

STYLE RULES:
1. NO EM DASHES. Use commas, colons, or periods instead.
2. Short paragraphs. 1-3 sentences max. White space is your friend.
3. Do NOT start with a byline ("Posted by...", "By...", "Filed under..."). Jump straight in.
4. You may end with a short, in-character sign-off (one line max). Keep it casual and funny. No formal signature blocks, no title/company/quotes. No leading punctuation before the sign-off.

OUTPUT FORMAT:
- Line 1: The article title as a Markdown heading (# Title Here)
- Then the body content in your persona's voice
- End with a ## Remediation section styled to your persona
- Optionally a brief sign-off line after remediation
- Return ONLY the blog post in Markdown. No preamble."""

    user_prompt = f"""Here is a summary of a real-world cybersecurity event:
TITLE: {article['title']}
SUMMARY: {article['summary']}
ORIGINAL LINK: {article['link']}

Rewrite this into a satirical blog post for EwePhoria."""

    message = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=4096,
        temperature=0.7,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )

    text = message.content[0].text
    log.info(f"Blog post generated ({len(text)} chars)")
    return text


def generate_image_filename(article):
    """Have Claude extract 2-4 SEO keywords from the article for the image filename."""
    log.info("Generating SEO image filename")

    message = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=32,
        temperature=0,
        system=(
            "Extract 2-4 concise SEO keywords from this cybersecurity article. "
            "Return them lowercase, separated by hyphens, no other text. "
            "Example: cisco-vulnerability-apt"
        ),
        messages=[
            {
                "role": "user",
                "content": f"Title: {article['title']}\nSummary: {article['summary'][:200]}",
            }
        ],
    )

    slug = message.content[0].text.strip().lower()
    # Sanitize: only keep alphanumeric and hyphens
    slug = "-".join(word for word in slug.split("-") if word.isalnum())
    filename = f"{slug}.png"
    log.info(f"Image filename: {filename}")
    return filename


def generate_image_prompt(article, persona_name):
    """Ask Claude to create a sheep-themed image prompt for the article."""
    log.info("Generating image prompt")

    message = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=512,
        temperature=0.8,
        system=(
            "You generate image prompts for a satirical sheep-themed cybersecurity blog. "
            "Every image should feature anthropomorphic sheep in cybersecurity scenarios. "
            "The style should be colorful, slightly cartoonish, and editorial. "
            "Do NOT include any text or words in the image."
        ),
        messages=[
            {
                "role": "user",
                "content": (
                    f"Create a single image generation prompt for this article:\n"
                    f"Title: {article['title']}\n"
                    f"Persona writing it: {persona_name}\n\n"
                    f"Return ONLY the image prompt, nothing else."
                ),
            }
        ],
    )

    prompt = message.content[0].text.strip()
    log.info(f"Image prompt: {prompt[:100]}...")
    return prompt
