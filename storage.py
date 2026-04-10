import csv
import json
import logging
import os
from datetime import datetime

from utils import ensure_directory


class StorageManager:
    def __init__(self, base_dir: str = "data", log_dir: str = "logs"):
        self.base_dir = base_dir
        self.log_dir = log_dir
        ensure_directory(self.base_dir)
        ensure_directory(self.log_dir)
        self.setup_logger()

    def setup_logger(self) -> None:
        log_path = os.path.join(self.log_dir, "scanner.log")
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(message)s",
            handlers=[
                logging.FileHandler(log_path, encoding="utf-8"),
                logging.StreamHandler(),
            ],
        )
        self.logger = logging.getLogger("scanner")

    def save_json(self, name: str, data: object) -> str:
        path = os.path.join(self.base_dir, name)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
        return path

    def load_json(self, name: str) -> object | None:
        path = os.path.join(self.base_dir, name)
        if not os.path.isfile(path):
            return None
        with open(path, "r", encoding="utf-8") as handle:
            return json.load(handle)

    def save_csv(self, name: str, records: list[dict], fieldnames: list[str]) -> str:
        path = os.path.join(self.base_dir, name)
        with open(path, "w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            for record in records:
                writer.writerow(record)
        return path

    def append_log(self, message: str, level: str = "info") -> None:
        if level.lower() == "warning":
            self.logger.warning(message)
        elif level.lower() == "error":
            self.logger.error(message)
        else:
            self.logger.info(message)

    def create_timestamped_report_path(self, prefix: str, extension: str) -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{prefix}_{timestamp}.{extension}"
        return os.path.join(self.base_dir, filename)
