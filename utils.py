import os
import re
from urllib.parse import urlparse


def ensure_directory(path: str) -> None:
    if not os.path.exists(path):
        os.makedirs(path, exist_ok=True)


def is_valid_url(url: str) -> bool:
    if not url:
        return False
    candidate = url.strip()
    if not candidate.startswith(("http://", "https://")):
        candidate = "http://" + candidate
    try:
        parsed = urlparse(candidate)
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except Exception:
        return False


def normalize_url(url: str) -> str:
    if not url:
        return ""
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        url = "http://" + url
    return url


def load_urls_from_txt(path: str) -> list[str]:
    urls: list[str] = []
    if not os.path.isfile(path):
        raise FileNotFoundError(f"URL 文件不存在: {path}")

    with open(path, "r", encoding="utf-8") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line:
                continue
            if is_valid_url(line):
                urls.append(normalize_url(line))
    return urls


def sanitize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()
