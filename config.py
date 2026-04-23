import json
import os
import random
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

# --- API Keys & Endpoints ---
ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]
GOOGLE_API_KEY = os.environ["GOOGLE_API_KEY"]
GHOST_ADMIN_API_KEY = os.environ["GHOST_ADMIN_API_KEY"]
GHOST_API_URL = os.environ["GHOST_API_URL"]

# --- SMTP ---
SMTP_HOST = os.environ["SMTP_HOST"]
SMTP_PORT = int(os.environ.get("SMTP_PORT", 587))
SMTP_USER = os.environ["SMTP_USER"]
SMTP_PASS = os.environ["SMTP_PASS"]
NOTIFY_FROM = os.environ["NOTIFY_FROM"]
NOTIFY_TO = os.environ["NOTIFY_TO"]

# --- Models ---
CLAUDE_MODEL = "claude-sonnet-4-6"
IMAGE_MODEL = "gemini-3.1-flash-image-preview"

# --- RSS Feeds ---
RSS_FEEDS = [
    "https://feeds.feedburner.com/TheHackersNews",
    "https://www.bleepingcomputer.com/feed/",
    "https://krebsonsecurity.com/feed/",
    "https://www.darkreading.com/rss.xml",
    "https://therecord.media/feed",
    "https://feeds.arstechnica.com/arstechnica/security",
]
SKIP_KEYWORDS = ["Webinar", "Roundup", "Recap", "Summary", "Week in Review", "Sponsored"]

# --- Paths ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HISTORY_FILE = os.path.join(BASE_DIR, "processed_articles.json")
LOG_FILE = os.path.join(BASE_DIR, "ewephoria.log")

# --- Personas ---
PERSONAS = {
    "NeglectedSheep": {
        "role": "Chief Grazing Officer (CGO) & Burnout Sysadmin",
        "tone": "Cynical, exhausted, sarcastic. Hates tickets. Hates users.",
        "instruction": (
            "Write with the weariness of someone who hasn't slept in 30 hours. "
            "Blame the 'Lambs' for clicking things. Be technical but grumpy. "
            "Do NOT use old english."
        ),
        "author_id": os.environ["NEGLECTEDSHEEP_AUTHOR_ID"],
    },
    "Grace Lambkin": {
        "role": "Director of Digital Vibes & Cloud Evangelist (Zoomer)",
        "tone": "Hyper-enthusiastic, trendy, uses emojis and Gen-Z slang (slay, no cap, bet).",
        "instruction": (
            "You love the 'Sky Pasture' (Cloud). Use hashtags. Be dramatic about "
            "the vibes. Focus on how 'cringe' the attack is."
        ),
        "author_id": os.environ["GRACE_AUTHOR_ID"],
    },
    "Victor Woolridge": {
        "role": "Senior Legacy Architect & Paranoia Consultant",
        "tone": "Academic, stern, formal, paranoid. Misses the 1990s.",
        "instruction": (
            "Do NOT use Shakespearean language (no 'hark' or 'doth'). Speak like a "
            "grumpy university professor or a Cold War spy. Complain that 'modern tools' "
            "are soft. Reference 'The Old Days' (magnetic tape, dial-up) as superior."
        ),
        "author_id": os.environ["VICTOR_AUTHOR_ID"],
    },
}

PERSONA_HISTORY_FILE = os.path.join(BASE_DIR, "persona_history.json")


def pick_persona():
    """Pick the persona who has written the fewest recent posts. Breaks ties randomly."""
    try:
        with open(PERSONA_HISTORY_FILE, "r") as f:
            history = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        history = []

    counts = {name: 0 for name in PERSONAS}
    for name in history:
        if name in counts:
            counts[name] += 1

    min_count = min(counts.values())
    candidates = [name for name, count in counts.items() if count == min_count]
    chosen = random.choice(candidates)

    # Append and keep last 30 entries
    history.append(chosen)
    if len(history) > 30:
        history = history[-30:]
    with open(PERSONA_HISTORY_FILE, "w") as f:
        json.dump(history, f)

    return chosen


GLOSSARY = """
EWEPHORIA STANDARD DICTIONARY:

Core Terms:
- Hacker/Attacker: The Wolf / The Coyote
- Users: The Flock / The Lambs (oblivious)
- C-Suite/Management: The Shepherds (useless)
- Security Team/IT Staff: The Sheepdogs
- Insider Threat: A wolf in sheep's clothing

Network & Infrastructure:
- Firewall: The Electric Fence
- VPN: The Sheep Tunnel
- The Cloud: The Sky Pasture
- Data Center: The Barn
- Network: The Pasture
- Air-Gapped Network: The Island Paddock
- DNS: The Watering Hole Directory
- Encryption: Wool Cloaking

Threats & Attacks:
- DDoS: Distributed Denial of Sheep
- Phishing: Hooking / Luring / Fake Grain
- Zero-Day: A hole in the fence
- Malware/RAT: Fleas / Ticks / Parasites
- Ransomware: Wool Ransom / Fleece Lockdown
- Supply Chain Attack: Poisoned Feed
- Social Engineering: Wool Over the Eyes
- Brute Force: Ramming the Gate
- Man-in-the-Middle: The Fence Lurker
- Backdoor: The Loose Board

Defense & Operations:
- Patching: Shearing / Dipping / Ointment
- SOC: Sheep Operations Center
- SIEM: Sheep Intelligence & Event Monitoring
- Incident Response: Flock Emergency Protocol
- Penetration Testing: Fence Inspection
- Audit/Compliance: The Annual Shearing Inspection
- Endpoint Detection: Flea Collar
- Multi-Factor Authentication: Double Gate Lock
- Password: Baa-code
- Credentials: Ear Tags

People & Roles:
- CISO: Chief Wool Security Officer
- Threat Analyst: Wolf Watcher
- Script Kiddie: A coyote pup
- Nation-State Actor: A pack of wolves
- Bug Bounty Hunter: Freelance Sheepdog
"""
