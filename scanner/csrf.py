from bs4 import BeautifulSoup

from http_client import RequestClient
from scanner.base_scanner import BaseScanner, Vulnerability
from scanner.payloads import CSRF_TOKEN_HINTS


class CSRFScanner(BaseScanner):
    def __init__(self, client: RequestClient) -> None:
        super().__init__(client)

    def scan(self, target_url: str) -> list[Vulnerability]:
        findings: list[Vulnerability] = []
        response = self.client.request("GET", target_url)
        if response is None:
            return findings

        soup = BeautifulSoup(response.text, "html.parser")
        forms = soup.find_all("form")
        if not forms:
            return findings

        for form in forms:
            hidden_inputs = form.find_all("input", type="hidden")
            if not any(self._is_csrf_field(inp.get("name", "")) or self._is_csrf_field(inp.get("id", "")) for inp in hidden_inputs):
                findings.append(
                    self.build_vulnerability(
                        target_url,
                        "CSRF 风险",
                        "中危",
                        "隐式表单检测",
                        "页面表单未检测到 CSRF Token 字段，可能存在 CSRF 漏洞风险。",
                        "引入 CSRF Token 校验并验证请求来源，或使用双重提交 cookie 机制。",
                    )
                )
                break
        return findings

    def _is_csrf_field(self, name: str) -> bool:
        name = (name or "").lower()
        return any(token in name for token in CSRF_TOKEN_HINTS)
