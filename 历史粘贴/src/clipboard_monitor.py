"""
剪贴板监听模块 — 定时轮询系统剪贴板，捕获文字和图片内容
"""
import os
import hashlib
import traceback
from datetime import datetime
from PySide6.QtCore import QTimer, QObject, Signal, QBuffer, QByteArray, QIODevice
from PySide6.QtGui import QPixmap


class ClipboardMonitor(QObject):
    """剪贴板监听器：每 500ms 轮询一次"""

    content_captured = Signal(dict)

    def __init__(self, image_dir=None, parent=None):
        super().__init__(parent)
        self._last_hash = None
        self._image_dir = image_dir
        self._app = None

        if self._image_dir:
            try:
                os.makedirs(self._image_dir, exist_ok=True)
            except OSError as e:
                print(f"[错误] 无法创建图片目录 {self._image_dir}: {e}")

    def start(self, app):
        """启动定时轮询"""
        self._app = app
        self._timer = QTimer()
        self._timer.timeout.connect(self._check_clipboard)
        self._timer.start(500)

    def stop(self):
        """停止监听"""
        if hasattr(self, '_timer') and self._timer.isActive():
            self._timer.stop()

    # ================================================================
    # 主检测逻辑
    # ================================================================

    def _check_clipboard(self):
        """检查剪贴板是否有新内容"""
        if self._app is None:
            return

        try:
            clipboard = self._app.clipboard()
            mime = clipboard.mimeData()

            # 图片检测
            pixmap = self._extract_image(clipboard, mime)
            if pixmap is not None:
                self._handle_image(pixmap)
                return

            # 文字检测
            if mime.hasText():
                text = mime.text()
                if text and text.strip():
                    self._handle_text(text)
        except Exception:
            print("[错误] _check_clipboard 异常:")
            traceback.print_exc()

    # ================================================================
    # 图片提取（按可靠性排序）
    # ================================================================

    def _extract_image(self, clipboard, mime):
        """
        从剪贴板提取图片。Windows 上 CF_DIB 最可靠。
        返回 QPixmap 或 None。
        """
        try:
            # 策略 1：clipboard.pixmap() — Windows CF_DIB，最可靠
            pix = clipboard.pixmap()
            if pix is not None and not pix.isNull():
                return pix
        except Exception:
            pass

        try:
            # 策略 2：clipboard.image() → QPixmap
            img = clipboard.image()
            if img is not None and not img.isNull():
                return QPixmap.fromImage(img)
        except Exception:
            pass

        try:
            # 策略 3：mimeData().imageData()
            if mime.hasImage():
                img = mime.imageData()
                if img is not None and not img.isNull():
                    return QPixmap.fromImage(img)
        except Exception:
            pass

        try:
            # 策略 4：检查 URLs 中的本地图片文件
            if mime.hasUrls():
                for url in mime.urls():
                    path = url.toLocalFile()
                    if path and os.path.isfile(path):
                        ext = os.path.splitext(path)[1].lower()
                        if ext in (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"):
                            pix = QPixmap(path)
                            if not pix.isNull():
                                return pix
        except Exception:
            pass

        return None

    # ================================================================
    # 内容处理
    # ================================================================

    def _handle_text(self, text):
        """处理文字捕获"""
        content_hash = self._hash_text(text)
        if content_hash == self._last_hash:
            return

        self._last_hash = content_hash
        self.content_captured.emit({
            "type": "text",
            "content": text,
            "hash": content_hash,
        })

    def _handle_image(self, pixmap):
        """处理图片捕获"""
        try:
            # 转 PNG 字节计算哈希
            png_bytes = self._pixmap_to_png_bytes(pixmap)
            content_hash = self._hash_bytes(png_bytes)

            if content_hash == self._last_hash:
                return
            self._last_hash = content_hash

            # 保存图片文件
            image_path = ""
            if self._image_dir:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:18]
                filename = f"{timestamp}_{content_hash[:8]}.png"
                image_path = os.path.join(self._image_dir, filename)
                ok = pixmap.save(image_path, "PNG")
                if not ok:
                    print(f"[错误] 图片保存失败: {image_path}")
                    return

            print(f"[捕获] 图片 {pixmap.width()}x{pixmap.height()} -> {os.path.basename(image_path)}")

            self.content_captured.emit({
                "type": "image",
                "image_path": image_path,
                "hash": content_hash,
            })
        except Exception:
            print("[错误] _handle_image 异常:")
            traceback.print_exc()

    # ================================================================
    # 工具方法
    # ================================================================

    @staticmethod
    def _hash_text(text):
        return hashlib.md5(text.encode("utf-8", errors="replace")).hexdigest()

    @staticmethod
    def _hash_bytes(data):
        return hashlib.md5(data).hexdigest()

    @staticmethod
    def _pixmap_to_png_bytes(pixmap):
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        pixmap.save(buffer, "PNG")
        return buffer.data().data()
