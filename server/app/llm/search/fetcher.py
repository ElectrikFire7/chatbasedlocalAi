"""Download from the public web: pages reduced to plain text, and images.

The URL can come from search results, so it is untrusted. Every request (including each
redirect) must go to a public IP address, and the connection is made to the address that
was checked, so a hostname cannot be re-pointed at the local network in between.
"""

import ipaddress
import re
import socket
import time
from html.parser import HTMLParser
from urllib.parse import urljoin

import httpx

from app.llm import config

MAX_BYTES = 2_000_000
MAX_REDIRECTS = 5
MAX_IMAGE_BYTES = 5_000_000
MAX_PAGE_IMAGES = 3
MAX_IMAGE_URL_CHARS = 300
IMAGE_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}


def _public_ip(host: str, port: int) -> str:
    addresses = [info[4][0] for info in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)]
    for address in addresses:
        ip = ipaddress.ip_address(address)
        ip = getattr(ip, "ipv4_mapped", None) or ip
        if not ip.is_global or ip.is_multicast:
            raise ValueError(f"{host} is not a public address")
    return addresses[0]


_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
_HIDDEN_STYLE = re.compile(r"display\s*:\s*none|visibility\s*:\s*hidden|font-size\s*:\s*0(?![.\d])", re.I)


class _TextExtractor(HTMLParser):
    """Collect the visible text and image addresses of a page.

    Hidden elements are dropped when the markup itself says so; text hidden by a
    stylesheet is not detected.
    """

    SKIP = {"script", "style", "noscript", "template", "svg"}

    def __init__(self, base_url: str):
        super().__init__()
        self.base_url = base_url
        self.title = ""
        self.parts: list[str] = []
        self.images: list[str] = []
        self.main_image = ""
        self._open: list[tuple[str, bool]] = []  # (tag, is hidden)
        self._hidden = 0

    def handle_starttag(self, tag, attrs):
        attrs = {k: v or "" for k, v in attrs}
        hidden = (
            tag in self.SKIP
            or "hidden" in attrs
            or attrs.get("aria-hidden") == "true"
            or bool(_HIDDEN_STYLE.search(attrs.get("style", "")))
        )
        if tag == "meta" and attrs.get("property") == "og:image":
            self.main_image = self._absolute(attrs.get("content", ""))
        elif tag == "img" and not hidden and not self._hidden:
            self.images.append(self._absolute(attrs.get("src", "")))
        if tag not in _VOID:
            self._open.append((tag, hidden))
            self._hidden += hidden

    def handle_endtag(self, tag):
        if any(name == tag for name, _ in self._open):
            while self._open:
                name, hidden = self._open.pop()
                self._hidden -= hidden
                if name == tag:
                    break

    def handle_data(self, data):
        text = " ".join(data.split())
        if not text or self._hidden:
            return
        if self._open and self._open[-1][0] == "title":
            self.title += text
        else:
            self.parts.append(text)

    def _absolute(self, src: str) -> str:
        return urljoin(self.base_url, src.strip()) if src.strip() else ""

    def best_images(self) -> list[str]:
        """The page's preview image first, then others; only usable http(s) addresses."""
        found = dict.fromkeys([self.main_image, *self.images])
        return [
            u
            for u in found
            if u.startswith(("http://", "https://"))
            and len(u) <= MAX_IMAGE_URL_CHARS
            and not any(c in u for c in " <>\"")
            and not u.split("?")[0].lower().endswith(".svg")
        ][:MAX_PAGE_IMAGES]


def _download(url: str, accept: str, allowed, max_bytes: int) -> tuple[str, str, str, bytes]:
    """GET a public URL. Returns (final url, content type, charset, body of up to max_bytes + 1)."""
    deadline = time.monotonic() + config.SEARCH_TIMEOUT
    for _ in range(MAX_REDIRECTS + 1):
        target = httpx.URL(url)
        if target.scheme not in ("http", "https") or target.userinfo or target.port not in (None, 80, 443):
            raise ValueError("only plain http(s) URLs on standard ports can be fetched")
        ip = _public_ip(target.host, target.port or (443 if target.scheme == "https" else 80))

        with httpx.Client(timeout=config.SEARCH_TIMEOUT, trust_env=False) as client:
            with client.stream(
                "GET",
                target.copy_with(host=ip),
                headers={
                    "Host": target.netloc.decode("ascii"),
                    "User-Agent": config.FETCH_USER_AGENT,
                    "Accept": accept,
                    "Accept-Encoding": "gzip",
                },
                extensions={"sni_hostname": target.raw_host.decode("ascii")},
            ) as response:
                if response.has_redirect_location:
                    url = str(target.join(response.headers["location"]))
                    continue
                response.raise_for_status()
                kind = response.headers.get("content-type", "").split(";")[0].strip().lower()
                if not allowed(kind):
                    raise ValueError(f"unsupported content type: {kind or 'unknown'}")
                body = bytearray()
                for chunk in response.iter_bytes(65536):
                    body += chunk
                    if len(body) > max_bytes:
                        break
                    if time.monotonic() > deadline:
                        raise TimeoutError("download took too long")
                return url, kind, response.charset_encoding or "utf-8", bytes(body[: max_bytes + 1])
    raise ValueError("too many redirects")


def fetch_text(url: str) -> tuple[str, str, list[str]]:
    """Return (title, text, image addresses) for an http(s) page. Raises on anything else."""
    url, kind, encoding, body = _download(
        url,
        "text/html,text/plain",
        lambda k: k.startswith("text/") or k == "application/xhtml+xml",
        MAX_BYTES,
    )
    try:
        content = body[:MAX_BYTES].decode(encoding, errors="replace")
    except LookupError:  # the server named a charset Python doesn't know
        content = body[:MAX_BYTES].decode("utf-8", errors="replace")
    if kind == "text/plain":
        return "", content, []
    parser = _TextExtractor(url)
    parser.feed(content)
    return parser.title, "\n".join(parser.parts), parser.best_images()


def fetch_image(url: str) -> tuple[str, bytes]:
    """Return (content type, bytes) for a JPEG, PNG, GIF or WebP image."""
    _, kind, _, body = _download(url, ",".join(IMAGE_TYPES), IMAGE_TYPES.__contains__, MAX_IMAGE_BYTES)
    if len(body) > MAX_IMAGE_BYTES:
        raise ValueError("image is too large")
    return kind, body
