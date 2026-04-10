import os
from datetime import datetime

from scanner.base_scanner import Vulnerability
from storage import StorageManager
from utils import ensure_directory


class ReportGenerator:
    def __init__(self, storage: StorageManager) -> None:
        self.storage = storage

    def generate_summary(self, vulnerabilities: list[Vulnerability], total_targets: int, valid_targets: int, start_time: datetime, end_time: datetime) -> dict:
        risk_counts = {"高危": 0, "中危": 0, "低危": 0}
        for vuln in vulnerabilities:
            risk_counts[vuln.risk_level] = risk_counts.get(vuln.risk_level, 0) + 1

        return {
            "total_targets": total_targets,
            "valid_targets": valid_targets,
            "scan_duration_seconds": int((end_time - start_time).total_seconds()),
            "vulnerability_count": len(vulnerabilities),
            "risk_counts": risk_counts,
            "created_at": end_time.strftime("%Y-%m-%d %H:%M:%S"),
        }

    def save_report(self, vulnerabilities: list[Vulnerability], summary: dict, output_dir: str | None = None) -> dict:
        if output_dir:
            ensure_directory(output_dir)
        else:
            output_dir = self.storage.base_dir

        record_data = [v.__dict__ if hasattr(v, "__dict__") else v for v in vulnerabilities]
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        json_path = os.path.join(output_dir, f"vulnerability_report_{timestamp}.json")
        csv_path = os.path.join(output_dir, f"vulnerability_report_{timestamp}.csv")

        with open(json_path, "w", encoding="utf-8") as handle:
            import json

            json.dump({"summary": summary, "vulnerabilities": record_data}, handle, ensure_ascii=False, indent=2)

        fieldnames = ["target_url", "vulnerability_type", "risk_level", "payload", "detail", "detection_time", "remediation"]
        with open(csv_path, "w", newline="", encoding="utf-8") as csv_handle:
            import csv

            writer = csv.DictWriter(csv_handle, fieldnames=fieldnames)
            writer.writeheader()
            for record in record_data:
                writer.writerow(record)

        return {"json_path": json_path, "csv_path": csv_path}
