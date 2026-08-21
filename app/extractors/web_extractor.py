"""
Website text extractor using requests + BeautifulSoup.

Fetches a single page, strips scripts/styles/nav noise,
and returns the visible text content.
"""

import re
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

# Tags whose content is not useful visible text
_NOISE_TAGS = {
    "script", "style", "noscript", "iframe",
    "nav", "footer", "header",
    "svg", "path", "meta", "link",
}

_REQUEST_TIMEOUT = 15  # seconds
_MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB safety limit


def _validate_url(url: str) -> str:
    """Basic URL validation. Returns the normalised URL or raises ValueError."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"Invalid URL scheme '{parsed.scheme}'. Only http/https are supported.")
    if not parsed.netloc:
        raise ValueError("URL has no host.")
    return url


def extract_web(url: str) -> dict:
    """
    Fetch a web page and extract its visible text.

    Args:
        url: The page URL to fetch.

    Returns:
        Dict with source_type, url, title, and extracted text.

    Raises:
        ValueError: For invalid URLs.
        requests.RequestException: For network / HTTP errors.
    """
    url = _validate_url(url)

    response = requests.get(
        url,
        timeout=_REQUEST_TIMEOUT,
        headers={"User-Agent": "ForgeIQ/0.1 DataExtractor"},
    )
    response.raise_for_status()

    if len(response.content) > _MAX_CONTENT_LENGTH:
        raise ValueError("Page content exceeds 5 MB safety limit.")

    soup = BeautifulSoup(response.text, "html.parser")

    # Remove noise tags entirely
    for tag in soup.find_all(_NOISE_TAGS):
        tag.decompose()

    # Page title
    title = soup.title.string.strip() if soup.title and soup.title.string else None

    # Extract visible text
    raw_text = soup.get_text(separator="\n")

    # Collapse excessive whitespace / blank lines
    lines = [line.strip() for line in raw_text.splitlines()]
    clean_text = "\n".join(line for line in lines if line)

    return {
        "source_type": "web",
        "url": url,
        "title": title,
        "content_length": len(clean_text),
        "text": clean_text,
    }
