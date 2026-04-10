from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from http_client import RequestClient
from scanner.base_scanner import BaseScanner, Vulnerability
from scanner.payloads import XSS_PAYLOADS


class XSSScanner(BaseScanner):
    def __init__(self, client: RequestClient) -> None:
        super().__init__(client)

    def scan(self, target_url: str) -> list[Vulnerability]:
        findings: list[Vulnerability] = []
        parsed = urlparse(target_url)
        parameters = dict(parse_qsl(parsed.query, keep_blank_values=True))
        if not parameters:
            parameters = {"q": "test"}

        for payload in XSS_PAYLOADS:
            candidate = self._build_url(parsed, parameters, payload)
            response = self.client.request("GET", candidate)
            if response and payload in response.text:
                findings.append(
                    self.build_vulnerability(
                        target_url,
                        "XSS跨站脚本",
                        "中危",
                        payload,
                        "响应包含提交的 XSS payload，页面可能未正确转义用户输入。",
                        "对所有可控输入进行 HTML 实体编码并使用 Content Security Policy (CSP)。",
                    )
                )
                break
        return findings

    def _build_url(self, parsed, parameters, payload):
        candidate_params = {k: (payload if i == 0 else v) for i, (k, v) in enumerate(parameters.items())}
        return urlunparse(parsed._replace(query=urlencode(candidate_params, doseq=True)))
