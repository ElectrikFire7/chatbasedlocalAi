"""Signed images: the browser may only load an image that this server approved.

Only addresses that the search tools found during the same turn are signed. The model refers
to them by number, so it cannot build or alter an address to carry chat data.
"""

import hashlib
import hmac
import re
import secrets
from urllib.parse import urlencode

from app.core.config import IMAGE_SECRET, IMAGE_SECRET_FILE

# ![alt](url "title"), allowing one level of parentheses inside the url
_IMAGE_RE = re.compile(r'!\[([^\]]*)\]\(\s*<?((?:[^\s()<>]|\([^\s()<>]*\))+)>?(?:\s+"[^"]*")?\s*\)')


def _secret() -> bytes:
    if IMAGE_SECRET:
        return IMAGE_SECRET.encode()
    try:  # created once and kept, so images in saved chats keep working after a restart
        with IMAGE_SECRET_FILE.open("x") as f:
            f.write(secrets.token_hex(32))
    except FileExistsError:
        pass
    return IMAGE_SECRET_FILE.read_text().strip().encode()


def sign(url: str) -> str:
    return hmac.new(_secret(), url.encode(), hashlib.sha256).hexdigest()


def verify(url: str, signature: str) -> bool:
    return hmac.compare_digest(sign(url).encode(), signature.encode())


def sign_images(reply: str, images: list[str]) -> str:
    """Turn each img:N into a signed /image link; remove any other inline image."""

    def replace(match: re.Match) -> str:
        alt, target = match.groups()
        if target.startswith("img:") and target[4:].isdecimal() and 0 < int(target[4:]) <= len(images):
            url = images[int(target[4:]) - 1]
            return f"![{alt}](/image?{urlencode({'url': url, 'sig': sign(url)})})"
        if target.startswith("/image?"):  # copied from earlier in the chat; checked when loaded
            return match.group(0)
        return f"*(image unavailable: {alt})*" if alt else "*(image unavailable)*"

    return _IMAGE_RE.sub(replace, reply)
