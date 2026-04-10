import time
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from http_client import RequestClient
from scanner.base_scanner import BaseScanner, Vulnerability
from scanner.payloads import SQLI_PAYLOADS


class SQLInjectionScanner(BaseScanner):
    def __init__(self, client: RequestClient) -> None:
        super().__init__(client)

    def scan(self, target_url: str) -> list[Vulnerability]:
        findings: list[Vulnerability] = []
        baseline_response = self.client.request("GET", target_url)
        if baseline_response is None:
            return findings

        parsed = urlparse(target_url)
        query_parameters = dict(parse_qsl(parsed.query, keep_blank_values=True))
        if not query_parameters:
            query_parameters = {"id": "1"}

        for payload in SQLI_PAYLOADS["error_based"]:
            candidate = self._build_url(parsed, query_parameters, payload)
            response = self.client.request("GET", candidate)
            if response and self._contains_sql_error(response.text):
                findings.append(
                    self.build_vulnerability(
                        target_url,
                        "SQL注入 (报错注入)",
                        "高危",
                        payload,
                        "响应中包含典型 SQL 错误信息，可能存在报错注入漏洞。",
                        "对输入参数进行严格类型检查和参数化查询，避免直接拼接 SQL。",
                    )
                )
                break

        if not findings:
            findings.extend(self._check_boolean_blind(target_url, parsed, query_parameters, baseline_response))
        if not findings:
            findings.extend(self._check_time_blind(target_url, parsed, query_parameters))

        return findings

    def _build_url(self, parsed, parameters, payload):
        candidate_params = {k: payload if i == 0 else v for i, (k, v) in enumerate(parameters.items())}
        return urlunparse(parsed._replace(query=urlencode(candidate_params, doseq=True)))

    def _contains_sql_error(self, text: str) -> bool:
        errors = ["sql syntax", "mysql", "syntax error", "unclosed quotation", "sql error", "database error"]
        lower_text = text.lower()
        return any(token in lower_text for token in errors)

    def _check_boolean_blind(self, target_url: str, parsed, parameters, baseline_response) -> list[Vulnerability]:
        findings: list[Vulnerability] = []
        if not parameters:
            return findings

        standard_text = baseline_response.text
        for payload in SQLI_PAYLOADS["boolean_based"]:
            candidate = self._build_url(parsed, parameters, payload)
            response = self.client.request("GET", candidate)
            if response is None:
                continue
            if len(response.text) != len(standard_text):
                findings.append(
                    self.build_vulnerability(
                        target_url,
                        "SQL注入 (布尔盲注)",
                        "高危",
                        payload,
                        "响应长度与基线页不同，可能存在布尔盲注漏洞。",
                        "对所有用户输入执行参数化查询，并避免在 SQL 中直接拼接条件。",
                    )
                )
                break
        return findings

    def _check_time_blind(self, target_url: str, parsed, parameters) -> list[Vulnerability]:
        findings: list[Vulnerability] = []
        for payload in SQLI_PAYLOADS["time_based"]:
            candidate = self._build_url(parsed, parameters, payload)
            start = time.time()
            response = self.client.request("GET", candidate)
            elapsed = time.time() - start
            if response is not None and elapsed > 4.5:
                findings.append(
                    self.build_vulnerability(
                        target_url,
                        "SQL注入 (时间盲注)",
                        "高危",
                        payload,
                        f"请求耗时 {elapsed:.1f}s，可能存在时间盲注漏洞。",
                        "对数据库查询参数进行预编译并限制延迟函数执行。",
                    )
                )
                break
        return findings
