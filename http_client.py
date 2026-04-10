import asyncio
import random
from typing import Any

import requests

try:
    import aiohttp
except ImportError:  # pragma: no cover
    aiohttp = None

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_0) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1",
]


class RequestClient:
    def __init__(self, timeout: int = 10, retries: int = 2) -> None:
        self.timeout = timeout
        self.retries = max(1, retries)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": self.get_random_user_agent()})

    def get_random_user_agent(self) -> str:
        return random.choice(USER_AGENTS)

    def request(self, method: str, url: str, headers: dict | None = None, params: dict | None = None, data: Any | None = None, json: Any | None = None) -> requests.Response | None:
        if headers is None:
            headers = {}
        headers.setdefault("User-Agent", self.get_random_user_agent())

        for attempt in range(1, self.retries + 1):
            try:
                response = self.session.request(
                    method=method.upper(),
                    url=url,
                    headers=headers,
                    params=params,
                    data=data,
                    json=json,
                    timeout=self.timeout,
                )
                if response.status_code < 500:
                    return response
            except requests.RequestException:
                continue
        return None


class AsyncHttpClient:
    def __init__(self, timeout: int = 10, retries: int = 2) -> None:
        if aiohttp is None:
            raise RuntimeError("aiohttp 未安装，请通过 pip install aiohttp 安装依赖后再使用异步请求模块。")
        self.timeout = timeout
        self.retries = max(1, retries)

    async def request(self, method: str, url: str, headers: dict | None = None, params: dict | None = None, data: Any | None = None, json: Any | None = None) -> Any | None:
        if headers is None:
            headers = {}
        headers.setdefault("User-Agent", random.choice(USER_AGENTS))

        for attempt in range(1, self.retries + 1):
            try:
                async with aiohttp.ClientSession(headers=headers, timeout=aiohttp.ClientTimeout(total=self.timeout)) as session:
                    async with session.request(method.upper(), url, params=params, data=data, json=json) as response:
                        await response.read()
                        return response
            except aiohttp.ClientError:
                if attempt == self.retries:
                    return None
                await asyncio.sleep(1)
        return None

    def run(self, method: str, url: str, headers: dict | None = None, params: dict | None = None, data: Any | None = None, json: Any | None = None) -> Any:
        return asyncio.run(self.request(method, url, headers=headers, params=params, data=data, json=json))
