"""
屏幕边缘悬浮球 — 淡蓝色小球，吸附在屏幕右侧，点击展开主窗口
"""
from PySide6.QtWidgets import QWidget, QLabel, QVBoxLayout, QApplication
from PySide6.QtCore import Qt, QTimer, QPoint, Signal
from PySide6.QtGui import QPainter, QBrush, QColor, QPen, QFont, QPainterPath


class EdgeBall(QWidget):
    """屏幕右侧悬浮小球"""

    # 信号：点击球 → 显示主窗口
    ball_clicked = Signal()

    def __init__(self):
        super().__init__()
        self._dragging = False
        self._drag_start = QPoint()
        self._setup()

    def _setup(self):
        # 无边框、置顶、工具窗口（不显示在任务栏）
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.Tool |
            Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)

        self._ball_size = 44
        self.setFixedSize(self._ball_size, self._ball_size)

        # 内部标签（显示小图标）
        label = QLabel("CB")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet(
            "color: white; font-size: 14px; font-weight: bold; background: transparent;"
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(label)

        # 定位到屏幕右侧
        self._move_to_right_edge()

    def _move_to_right_edge(self):
        """将小球定位到屏幕右侧中间"""
        screen = QApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            x = geo.right() - self._ball_size - 6  # 右侧留 6px
            y = (geo.height() - self._ball_size) // 2  # 垂直居中
            self.move(x, y)
            self._default_pos = self.pos()

    # ================================================================
    # 绘制
    # ================================================================

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # 阴影
        shadow_path = QPainterPath()
        shadow_path.addEllipse(2, 2, self._ball_size - 4, self._ball_size - 4)
        painter.fillPath(shadow_path, QColor(0, 0, 0, 40))

        # 主体淡蓝色渐变圆
        ball_path = QPainterPath()
        ball_path.addEllipse(1, 1, self._ball_size - 4, self._ball_size - 4)
        painter.setBrush(QColor("#2196F3"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawPath(ball_path)

        # 高光（左上角亮色弧线，增加立体感）
        highlight_path = QPainterPath()
        highlight_path.addEllipse(6, 5, self._ball_size - 18, self._ball_size - 18)
        painter.setBrush(QColor(255, 255, 255, 45))
        painter.drawPath(highlight_path)

    # ================================================================
    # 交互
    # ================================================================

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._drag_start = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event):
        if self._dragging:
            delta = event.globalPosition().toPoint() - self._drag_start
            self.move(self.pos() + delta)
            self._drag_start = event.globalPosition().toPoint()

    def mouseReleaseEvent(self, event):
        if self._dragging:
            self._dragging = False
            # 判断是拖拽还是点击（移动小于 5px 视为点击）
            total_delta = event.globalPosition().toPoint() - self._drag_start
            if total_delta.manhattanLength() < 5:
                self.ball_clicked.emit()

    def enterEvent(self, event):
        """鼠标进入球 → 稍微放大"""
        self.setFixedSize(50, 50)
        self._ball_size = 50
        self.update()

    def leaveEvent(self, event):
        """鼠标离开球 → 恢复"""
        self.setFixedSize(44, 44)
        self._ball_size = 44
        self.update()
