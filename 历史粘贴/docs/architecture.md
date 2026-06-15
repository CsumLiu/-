# 系统架构设计

## 架构概览

```
┌──────────────────────────────────────────────────┐
│                   主入口 main.py                   │
│    初始化 QApplication、各模块、启动托盘           │
└──────────────────────────────────────────────────┘
                        │
        ┌───────────────┼───────────────┐
        ▼               ▼               ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│ 剪贴板监听   │ │  系统托盘     │ │   UI 层       │
│ monitor.py   │ │  tray_icon.py │ │  ui/*.py      │
│              │ │               │ │               │
│ - 定时轮询   │ │ - 托盘图标   │ │ - 主窗口      │
│ - 内容捕获   │ │ - 右键菜单   │ │ - 卡片组件    │
│ - 哈希去重   │ │ - 事件处理   │ │ - 搜索栏      │
└──────┬───────┘ └──────┬───────┘ └──────┬────────┘
       │                │               │
       └────────────────┼───────────────┘
                        │
                        ▼
              ┌──────────────────┐
              │    存储层         │
              │   storage.py      │
              │                  │
              │ - SQLite CRUD    │
              │ - 过期清理       │
              │ - 图片文件管理   │
              └──────────────────┘
                        │
                        ▼
              ┌──────────────────┐
              │    配置管理       │
              │   config.py       │
              │                  │
              │ - JSON 读写      │
              │ - 默认值         │
              └──────────────────┘
```

## 模块职责

### `main.py` — 程序入口
- 创建 `QApplication` 实例
- 初始化配置 (`Config`)
- 初始化数据库 (`Storage`)
- 创建剪贴板监听器 (`ClipboardMonitor`)
- 创建系统托盘 (`TrayIcon`)
- 创建主窗口 (`MainWindow`)
- 连接各模块信号/槽
- 启动事件循环 `app.exec()`

### `clipboard_monitor.py` — 剪贴板监听
- **类** `ClipboardMonitor(QObject)`
- 用 `QTimer` 每 500ms 检查剪贴板
- 检测到新内容时发出 `content_captured` 信号
- 去重逻辑：对比上次内容的 MD5 哈希
- 信号数据格式：`{"type": "text", "content": "..."}` 或 `{"type": "image", "path": "..."}`

### `storage.py` — 数据存储
- **类** `Storage`
- `add_item(type, content, image_path, hash)` → int (id)
- `get_items(search="", pinned_only=False, limit=500)` → list
- `pin_item(id, pinned)` → None
- `delete_item(id)` → None
- `cleanup_expired(retention_days)` → int (删除数量)
- `get_image_path(id)` → str

### `tray_icon.py` — 系统托盘
- **类** `TrayIcon(QSystemTrayIcon)`
- 创建托盘图标和右键菜单
- 信号：`show_window_requested`、`quit_requested`
- 双击托盘 → 显示主窗口

### `ui/main_window.py` — 主窗口
- **类** `MainWindow(QWidget)`
- 顶部搜索栏 + 中间卡片列表 + 底部状态栏
- 监听搜索文本变化 → 刷新卡片列表
- 监听新内容捕获 → 自动刷新列表
- 关闭事件 → 隐藏到托盘

### `ui/card_widget.py` — 卡片组件
- **类** `ClipboardCard(QFrame)`
- 根据类型（文字/图片）渲染不同内容
- 右键菜单（置顶/删除）
- 左键点击 → 复制到剪贴板
- 鼠标悬停高亮

### `ui/search_bar.py` — 搜索栏
- **类** `SearchBar(QLineEdit)`
- 带搜索图标和占位文字
- 输入防抖 300ms
- `text_changed` 信号（防抖后触发）

### `config.py` — 配置管理
- **类** `Config`
- `load()` → dict
- `save(key, value)` → None
- `get(key, default=None)` → value
- 自动创建默认配置

## 数据流

### 复制流程图
```
用户按 Ctrl+C
    → 系统剪贴板更新
    → ClipboardMonitor 轮询检测到变化
    → 哈希对比（判断是否新内容）
    → 文字：直接保存；图片：保存PNG文件
    → Storage.add_item() 写入 SQLite
    → 发出 content_captured 信号
    → MainWindow 收到信号，刷新卡片列表
```

### 粘贴流程图
```
用户点击卡片
    → CardWidget.mousePressEvent
    → 调用 QApplication.clipboard().setText() / setImage()
    → 卡片短暂高亮反馈
```

## 线程模型

- **仅使用主线程**（Qt GUI 线程）
- 剪贴板轮询使用 `QTimer`，不需要额外线程
- 图片保存使用异步方式，避免阻塞 UI
- 所有 UI 操作在主线程执行，无需线程锁

---

> **文档版本**：v1.0
> **最后更新**：2026-06-15
