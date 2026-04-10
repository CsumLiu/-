from dataclasses import dataclass
from typing import Any


@dataclass
class Vulnerability:
    target_url: str
    vulnerability_type: str
    risk_level: str
    payload: str
    detail: str
    detection_time: str
    remediation: str


class BaseScanner:
    def __init__(self, client: Any) -> None:
        self.client = client

    def build_vulnerability(self, target_url: str, vulnerability_type: str, risk_level: str, payload: str, detail: str, remediation: str) -> Vulnerability:
        from datetime import datetime

        return Vulnerability(
            target_url=target_url,
            vulnerability_type=vulnerability_type,
            risk_level=risk_level,
            payload=payload,
            detail=detail,
            detection_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            remediation=remediation,
        )
