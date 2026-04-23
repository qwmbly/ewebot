import logging
import requests
import jwt
from datetime import datetime
from config import GHOST_ADMIN_API_KEY, GHOST_API_URL, PERSONAS

log = logging.getLogger(__name__)


def _get_token():
    id, secret = GHOST_ADMIN_API_KEY.split(":")
    iat = int(datetime.now().timestamp())
    header = {"alg": "HS256", "typ": "JWT", "kid": id}
    payload = {"iat": iat, "exp": iat + 300, "aud": "/admin/"}
    return jwt.encode(payload, bytes.fromhex(secret), algorithm="HS256", headers=header)


def upload_image(image_bytes, filename="feature.png"):
    """Upload an image to Ghost and return its URL."""
    token = _get_token()
    url = f"{GHOST_API_URL}/ghost/api/admin/images/upload/"
    headers = {"Authorization": f"Ghost {token}"}
    files = {"file": (filename, image_bytes, "image/png")}

    r = requests.post(url, headers=headers, files=files)
    r.raise_for_status()

    image_url = r.json()["images"][0]["url"]
    log.info(f"Image uploaded: {image_url}")
    return image_url


def create_post(title, html_body, persona_name, feature_image_url=None, published_at=None):
    """Create and publish a post on Ghost. Optionally backdate with published_at (ISO 8601)."""
    token = _get_token()
    url = f"{GHOST_API_URL}/ghost/api/admin/posts/?source=html"
    headers = {"Authorization": f"Ghost {token}"}
    author_id = PERSONAS[persona_name]["author_id"]

    post_data = {
        "title": title,
        "html": html_body,
        "status": "published",
        "tags": [{"name": "Cybersecurity"}, {"name": persona_name}],
        "authors": [{"id": author_id}],
        "excerpt": f"A report by {persona_name}",
    }

    if feature_image_url:
        post_data["feature_image"] = feature_image_url

    if published_at:
        post_data["published_at"] = published_at

    r = requests.post(url, json={"posts": [post_data]}, headers=headers)
    r.raise_for_status()
    log.info(f"Published to Ghost: '{title}'")
    return True
