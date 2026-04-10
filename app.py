from datetime import datetime
from typing import Callable

from collector import TargetCollector
from http_client import RequestClient
from report import ReportGenerator
from scanner.csrf import CSRFScanner
from scanner.sql_injection import SQLInjectionScanner
from scanner.xss import XSSScanner
from storage import StorageManager


class ScannerManager:
    def __init__(self) -> None:
        self.storage = StorageManager()
        self.report_generator = ReportGenerator(self.storage)
        self.collector = TargetCollector()

    def scan_targets(
        self,
        single_url: str | None = None,
        file_path: str | None = None,
        timeout: int = 10,
        retries: int = 2,
        max_depth: int = 2,
        max_pages: int = 50,
        update_callback: Callable[[str], None] | None = None,
    ) -> dict:
        start_time = datetime.now()
        target_urls = self.collector.load_targets(single_url, file_path, max_depth=max_depth, max_pages=max_pages)
        if update_callback:
            update_callback(f"已发现目标 {len(target_urls)} 个。")

        client = RequestClient(timeout=timeout, retries=retries)
        sql_scanner = SQLInjectionScanner(client)
        xss_scanner = XSSScanner(client)
        csrf_scanner = CSRFScanner(client)

        vulnerabilities = []
        valid_targets = 0

        for url in target_urls:
            if update_callback:
                update_callback(f"正在检测：{url}")
            valid_targets += 1
            vulnerabilities.extend(sql_scanner.scan(url))
            vulnerabilities.extend(xss_scanner.scan(url))
            vulnerabilities.extend(csrf_scanner.scan(url))

        end_time = datetime.now()
        summary = self.report_generator.generate_summary(vulnerabilities, len(target_urls), valid_targets, start_time, end_time)
        report_paths = self.report_generator.save_report(vulnerabilities, summary)

        return {
            "summary": summary,
            "report_paths": report_paths,
            "vulnerabilities": [v.__dict__ for v in vulnerabilities],
        }
