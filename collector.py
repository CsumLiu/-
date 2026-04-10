import queue
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

from utils import is_valid_url, load_urls_from_txt, normalize_url


class TargetCollector:
    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "Mozilla/5.0 (compatible; Scanner/1.0)"})

    def load_targets(self, single_url: str | None = None, file_path: str | None = None, max_depth: int = 2, max_pages: int = 50) -> list[str]:
        targets: set[str] = set()
        if file_path:
            targets.update(load_urls_from_txt(file_path))

        if single_url:
            normalized = normalize_url(single_url)
            if is_valid_url(normalized):
                targets.add(normalized)
                targets.update(self.crawl_urls([normalized], max_depth=max_depth, max_pages=max_pages))

        return sorted(targets)

    def crawl_urls(self, start_urls: list[str], max_depth: int = 2, max_pages: int = 50) -> set[str]:
        discovered: set[str] = set()
        queue_items = queue.Queue()

        for url in start_urls:
            queue_items.put((url, 0))
            discovered.add(url)

        while not queue_items.empty() and len(discovered) < max_pages:
            current_url, depth = queue_items.get()
            if depth >= max_depth:
                continue
            try:
                response = self.session.get(current_url, timeout=10)
                if response.status_code != 200:
                    continue
                soup = BeautifulSoup(response.text, "html.parser")
                base_domain = urlparse(current_url).netloc

                for link in soup.find_all("a", href=True):
                    link_url = urljoin(current_url, link["href"]).split("#")[0]
                    if not is_valid_url(link_url):
                        continue
                    if urlparse(link_url).netloc != base_domain:
                        continue
                    if link_url not in discovered:
                        discovered.add(link_url)
                        queue_items.put((link_url, depth + 1))
                        if len(discovered) >= max_pages:
                            break
            except requests.RequestException:
                continue

        return discovered
