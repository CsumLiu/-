"""
配置管理 — JSON 文件读写
"""
import os
import json


DEFAULT_CONFIG = {
    "retention_days": 3,
    "window_width": 440,
    "window_height": 620,
    "auto_start": False,
}


class Config:
    """应用配置管理器"""

    def __init__(self, filepath):
        self._filepath = filepath
        self._data = DEFAULT_CONFIG.copy()
        self.load()

    def load(self):
        """从文件加载配置，文件不存在则使用默认值"""
        if os.path.isfile(self._filepath):
            try:
                with open(self._filepath, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                self._data.update(loaded)
            except (json.JSONDecodeError, IOError):
                pass  # 损坏则使用默认值

    def save(self):
        """保存配置到文件"""
        os.makedirs(os.path.dirname(self._filepath), exist_ok=True)
        with open(self._filepath, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)

    def get(self, key, default=None):
        return self._data.get(key, default)

    def set(self, key, value):
        self._data[key] = value
        self.save()
