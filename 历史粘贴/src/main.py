"""
历史粘贴板 — 程序入口
"""
import sys
import os
import subprocess
from datetime import datetime
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QSystemTrayIcon, QMenu,
    QLabel, QVBoxLayout, QHBoxLayout, QWidget, QScrollArea,
    QPushButton, QLineEdit, QMessageBox, QFrame, QDialog,
    QCheckBox, QComboBox, QDialogButtonBox, QFormLayout
)
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import (
    QIcon, QPixmap, QPainter, QColor, QAction
)

from clipboard_monitor import ClipboardMonitor
from storage import Storage
from config import Config
from edge_ball import EdgeBall


# ============================================================
# 开机自启工具
# ============================================================

def get_startup_lnk_path():
    """获取开机启动文件夹中本程序的快捷方式路径"""
    startup_dir = os.path.join(
        os.environ.get("APPDATA", ""),
        "Microsoft", "Windows", "Start Menu", "Programs", "Startup"
    )
    return os.path.join(startup_dir, "ClipboardManager.lnk")


def set_auto_start(enable):
    """启用或禁用开机自启（通过创建/删除启动文件夹快捷方式）"""
    lnk_path = get_startup_lnk_path()
    if enable:
        # 获取 pythonw.exe 路径（无控制台窗口）
        pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        if not os.path.isfile(pythonw):
            pythonw = sys.executable  # 兜底用 python.exe

        script = os.path.abspath(__file__)
        # 用 PowerShell 创建快捷方式
        ps_cmd = (
            f'$ws = New-Object -ComObject WScript.Shell; '
            f'$s = $ws.CreateShortcut("{lnk_path}"); '
            f'$s.TargetPath = "{pythonw}"; '
            f'$s.Arguments = "{script}"; '
            f'$s.WorkingDirectory = "{os.path.dirname(script)}"; '
            f'$s.WindowStyle = 7; '
            f'$s.Save()'
        )
        subprocess.run(
            ["powershell", "-Command", ps_cmd],
            capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW
        )
    else:
        if os.path.isfile(lnk_path):
            try:
                os.remove(lnk_path)
            except OSError:
                pass


def is_auto_start():
    """检查当前是否已设置开机自启"""
    return os.path.isfile(get_startup_lnk_path())


# ============================================================
# 设置对话框
# ============================================================

class SettingsDialog(QDialog):
    """设置窗口：存储期限 + 开机自启"""

    def __init__(self, config, parent=None):
        super().__init__(parent)
        self._config = config
        self._setup()

    def _setup(self):
        self.setWindowTitle("设置")
        self.setFixedSize(340, 180)
        self.setStyleSheet("""
            QDialog { background-color: #E3F2FD; }
            QLabel { font-size: 13px; color: #212121; }
            QCheckBox { font-size: 13px; color: #212121; }
            QComboBox {
                font-size: 13px; padding: 4px 8px;
                border: 1px solid #BBDEFB; border-radius: 4px;
                background: white;
            }
        """)

        layout = QFormLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        # 存储期限
        self._retention_combo = QComboBox()
        self._retention_combo.addItems(["1 天", "3 天", "5 天"])
        current_days = self._config.get("retention_days", 3)
        index_map = {1: 0, 3: 1, 5: 2}
        self._retention_combo.setCurrentIndex(index_map.get(current_days, 1))
        layout.addRow("存储期限：", self._retention_combo)

        # 开机自启
        self._auto_start_cb = QCheckBox("开机时自动启动历史粘贴板")
        self._auto_start_cb.setChecked(self._config.get("auto_start", False))
        layout.addRow("", self._auto_start_cb)

        # 按钮
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._save_and_close)
        buttons.rejected.connect(self.reject)
        buttons.setStyleSheet("""
            QPushButton {
                padding: 6px 20px; font-size: 13px;
                border-radius: 4px; background: #2196F3; color: white;
                border: none;
            }
            QPushButton:hover { background: #1565C0; }
        """)
        layout.addRow(buttons)

    def _save_and_close(self):
        idx = self._retention_combo.currentIndex()
        days_map = {0: 1, 1: 3, 2: 5}
        self._config.set("retention_days", days_map.get(idx, 3))

        auto = self._auto_start_cb.isChecked()
        self._config.set("auto_start", auto)
        set_auto_start(auto)

        self.accept()


# ============================================================
# 工具
# ============================================================

def create_tray_icon():
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setBrush(QColor("#2196F3"))
    painter.setPen(Qt.NoPen)
    painter.drawRoundedRect(12, 8, 40, 48, 5, 5)
    painter.setBrush(QColor("#1565C0"))
    painter.drawRoundedRect(24, 4, 16, 8, 3, 3)
    painter.setBrush(QColor("#FFFFFF"))
    painter.drawRoundedRect(18, 21, 28, 3, 1, 1)
    painter.drawRoundedRect(18, 28, 28, 3, 1, 1)
    painter.drawRoundedRect(18, 35, 20, 3, 1, 1)
    painter.end()
    return QIcon(pixmap)


def get_app_dir():
    appdata = os.environ.get("APPDATA", os.path.expanduser("~"))
    path = os.path.join(appdata, "ClipboardManager")
    os.makedirs(path, exist_ok=True)
    return path


# ============================================================
# 卡片
# ============================================================

class ClipboardCard(QFrame):
    list_changed = Signal()

    def __init__(self, item, storage, app_ref):
        super().__init__()
        self._item = item
        self._storage = storage
        self._app = app_ref
        self._flash_timer = None
        self._build()

    def _build(self):
        pinned = bool(self._item.get("pinned", 0))
        border = "#FF9800" if pinned else "#DDE4EB"
        bg = "#FFF8E1" if pinned else "#FFFFFF"

        self.setStyleSheet(f"""
            ClipboardCard {{
                background-color: {bg};
                border: 2px solid {border}; border-radius: 8px;
            }}
            ClipboardCard:hover {{
                background-color: #F0F7FF; border: 2px solid #64B5F6;
            }}
        """)
        self.setCursor(Qt.PointingHandCursor)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self._on_right_click)

        row = QHBoxLayout(self)
        row.setContentsMargins(12, 10, 8, 10)
        row.setSpacing(10)

        left = QVBoxLayout()
        left.setSpacing(4)

        if self._item["type"] == "text":
            text = self._item.get("content", "")
            preview = text[:100].replace("\n", " ")
            if len(text) > 100:
                preview += "..."
            lbl = QLabel(preview)
            lbl.setWordWrap(True)
            lbl.setStyleSheet("font-size: 13px; color: #212121; border: none; background: transparent;")
        else:
            img_path = self._item.get("image_path", "")
            lbl = QLabel()
            if img_path and os.path.isfile(img_path):
                p = QPixmap(img_path)
                if not p.isNull():
                    lbl.setPixmap(p.scaledToHeight(70, Qt.SmoothTransformation))
            if lbl.pixmap() is None:
                lbl.setText("[图片]")
            lbl.setStyleSheet("border: none; background: transparent;")
        left.addWidget(lbl)

        time_lbl = QLabel(self._item.get("created_at", ""))
        time_lbl.setStyleSheet("font-size: 11px; color: #757575; border: none; background: transparent;")
        left.addWidget(time_lbl)
        row.addLayout(left, 1)

        btn_area = QVBoxLayout()
        btn_area.setSpacing(6)

        pin_text = "已置顶" if pinned else "置顶"
        self._pin_btn = QPushButton(pin_text)
        self._pin_btn.setFixedSize(72, 30)
        self._pin_btn.setStyleSheet("""
            QPushButton {
                background-color: #FFF3E0; color: #E65100;
                border: 1px solid #FFCC80; border-radius: 5px;
                font-size: 12px; font-weight: bold;
            }
            QPushButton:hover { background-color: #FF9800; color: white; }
        """)
        self._pin_btn.clicked.connect(self._toggle_pin)
        btn_area.addWidget(self._pin_btn)

        self._del_btn = QPushButton("删除")
        self._del_btn.setFixedSize(72, 30)
        self._del_btn.setStyleSheet("""
            QPushButton {
                background-color: #FFEBEE; color: #C62828;
                border: 1px solid #EF9A9A; border-radius: 5px;
                font-size: 12px; font-weight: bold;
            }
            QPushButton:hover { background-color: #F44336; color: white; }
        """)
        self._del_btn.clicked.connect(self._confirm_delete)
        btn_area.addWidget(self._del_btn)
        row.addLayout(btn_area)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._copy()

    def _copy(self):
        cb = self._app.clipboard()
        if self._item["type"] == "text":
            cb.setText(self._item.get("content", ""))
        else:
            p = self._item.get("image_path", "")
            if p and os.path.isfile(p):
                pix = QPixmap(p)
                if not pix.isNull():
                    cb.setPixmap(pix)
        self._flash()

    def _flash(self):
        self.setStyleSheet(
            "background-color: #BBDEFB; border: 2px solid #2196F3; border-radius: 8px;"
        )
        self._flash_timer = QTimer()
        self._flash_timer.setSingleShot(True)
        self._flash_timer.timeout.connect(self._build)
        self._flash_timer.start(350)

    def _toggle_pin(self):
        new = not bool(self._item.get("pinned", 0))
        self._storage.pin_item(self._item["id"], new)
        self.list_changed.emit()

    def _confirm_delete(self):
        r = QMessageBox.question(
            self, "确认删除", "确定要删除这条记录吗？",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if r == QMessageBox.Yes:
            self._storage.delete_item(self._item["id"])
            self.list_changed.emit()

    def _on_right_click(self, pos):
        menu = QMenu(self)
        pinned = bool(self._item.get("pinned", 0))
        a1 = menu.addAction("取消置顶" if pinned else "置顶")
        menu.addSeparator()
        a2 = menu.addAction("删除")
        action = menu.exec(self.mapToGlobal(pos))
        if action == a1:
            self._toggle_pin()
        elif action == a2:
            self._confirm_delete()


# ============================================================
# 搜索栏
# ============================================================

class SearchBar(QLineEdit):
    search_changed = Signal(str)

    def __init__(self):
        super().__init__()
        self.setPlaceholderText("搜索历史记录...")
        self.setFixedHeight(40)
        self.setStyleSheet("""
            QLineEdit {
                border: 2px solid #BBDEFB; border-radius: 20px;
                padding: 0 18px; font-size: 14px;
                background-color: #FFFFFF; color: #212121;
            }
            QLineEdit:focus { border: 2px solid #2196F3; }
        """)
        self._timer = QTimer()
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(lambda: self.search_changed.emit(self.text()))
        self.textChanged.connect(lambda: self._timer.start(250))


# ============================================================
# 主窗口
# ============================================================

class MainWindow(QMainWindow):
    window_closed = Signal()  # 窗口关闭 → 通知显示小球

    def __init__(self, app, storage, config):
        super().__init__()
        self._app = app
        self._storage = storage
        self._config = config
        self._search_text = ""

        self.setWindowTitle("历史粘贴板")
        self.setMinimumSize(400, 520)
        self.resize(config.get("window_width", 440), config.get("window_height", 620))
        self._setup()
        self._refresh()

    def _setup(self):
        c = QWidget()
        self.setCentralWidget(c)
        l = QVBoxLayout(c)
        l.setContentsMargins(12, 10, 12, 10)
        l.setSpacing(8)

        self._search_bar = SearchBar()
        self._search_bar.search_changed.connect(self._on_search)
        l.addWidget(self._search_bar)

        self._card_container = QWidget()
        self._card_layout = QVBoxLayout(self._card_container)
        self._card_layout.setContentsMargins(0, 0, 0, 0)
        self._card_layout.setSpacing(8)
        self._card_layout.setAlignment(Qt.AlignTop)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self._card_container)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        l.addWidget(scroll, 1)

        self._status = QLabel("")
        self._status.setAlignment(Qt.AlignCenter)
        self._status.setStyleSheet(
            "font-size: 12px; color: #757575; padding: 6px; background: transparent;"
        )
        l.addWidget(self._status)

        self.setStyleSheet("QMainWindow { background-color: #E3F2FD; }")

    def _refresh(self):
        while self._card_layout.count():
            it = self._card_layout.takeAt(0)
            w = it.widget()
            if w:
                w.deleteLater()

        items = self._storage.get_items(search=self._search_text)
        count = len(items)

        if count == 0:
            hint = QLabel("还没有记录\n\n复制一段文字或图片试试吧\n\nCtrl+C 复制后这里就会出现卡片")
            hint.setAlignment(Qt.AlignCenter)
            hint.setStyleSheet(
                "font-size: 14px; color: #9E9E9E; padding: 80px 20px;"
                "border: none; background: transparent;"
            )
            self._card_layout.addWidget(hint)
        else:
            for item in items:
                card = ClipboardCard(item, self._storage, self._app)
                card.list_changed.connect(self._refresh)
                self._card_layout.addWidget(card)

        self._card_layout.addStretch()

        r = self._config.get("retention_days", 3)
        self._status.setText(
            f"共 {count} 条  |  存储期限 {r} 天  |  置顶不过期  |  左键=复制  右键=操作"
        )

    def on_content_captured(self, info):
        self._storage.add_item(info)
        self._refresh()

    def _on_search(self, text):
        self._search_text = text
        self._refresh()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._config.set("window_width", self.width())
        self._config.set("window_height", self.height())

    def closeEvent(self, e):
        e.ignore()
        self.hide()
        self.window_closed.emit()


# ============================================================
# 入口
# ============================================================

def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    app_dir = get_app_dir()
    db_path = os.path.join(app_dir, "clipboard.db")
    image_dir = os.path.join(app_dir, "images")
    config_path = os.path.join(app_dir, "config.json")

    config = Config(config_path)

    # 同步开机自启状态（用户可能手动改变了）
    config.set("auto_start", is_auto_start())

    storage = Storage(db_path)

    retention = config.get("retention_days", 3)
    c = storage.cleanup_expired(retention)
    if c:
        print(f"[清理] 删除了 {c} 条过期记录")

    # ---- 悬浮球 ----
    ball = EdgeBall()

    # ---- 托盘 ----
    tray = QSystemTrayIcon()
    tray.setIcon(create_tray_icon())
    tray.setToolTip("历史粘贴板")

    tray_menu = QMenu()
    a_show = tray_menu.addAction("显示主窗口")
    a_settings = tray_menu.addAction("设置")
    tray_menu.addSeparator()
    a_quit = tray_menu.addAction("退出")
    tray.setContextMenu(tray_menu)

    # ---- 主窗口 ----
    window = MainWindow(app, storage, config)

    # ---- 监听 ----
    monitor = ClipboardMonitor(image_dir=image_dir)
    monitor.content_captured.connect(window.on_content_captured)

    # ================================================================
    # 信号：球 ↔ 窗口 ↔ 托盘
    # ================================================================

    def show_window():
        """显示主窗口，隐藏悬浮球"""
        ball.hide()
        window.show()
        window.activateWindow()
        window.raise_()

    def hide_window():
        """隐藏窗口，显示悬浮球"""
        window.hide()
        ball.show()

    ball.ball_clicked.connect(show_window)
    window.window_closed.connect(lambda: ball.show())
    a_show.triggered.connect(show_window)

    tray.activated.connect(
        lambda r: show_window() if r == QSystemTrayIcon.ActivationReason.DoubleClick else None
    )

    # ---- 设置 ----
    def open_settings():
        dlg = SettingsDialog(config)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            # 设置变更后清理
            r = config.get("retention_days", 3)
            cleaned = storage.cleanup_expired(r)
            if cleaned:
                print(f"[清理] 设置变更后删除了 {cleaned} 条过期记录")
            window._refresh()

    a_settings.triggered.connect(open_settings)

    # ---- 退出 ----
    def on_quit():
        monitor.stop()
        ball.close()
        app.quit()
    a_quit.triggered.connect(on_quit)

    # ---- 启动 ----
    tray.show()
    ball.show()  # 默认显示小球
    monitor.start(app)

    print("[OK] 历史粘贴板已启动")
    print(f"   数据库: {db_path}")
    print(f"   图片目录: {image_dir}")
    print(f"   存储期限: {retention} 天")
    print(f"   开机自启: {'是' if config.get('auto_start') else '否'}")
    print(f"   悬浮球已显示在屏幕右侧 -> 点击打开主窗口")

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
