# 技术规格说明书

## 技术栈选型

| 层级 | 技术 | 版本 | 选型理由 |
|------|------|------|----------|
| 语言 | Python | 3.11+ | 开发效率高，生态丰富，适合快速构建桌面应用 |
| GUI框架 | PySide6 | 6.6+ | Qt6 的 Python 绑定，原生 Windows 外观，完美支持系统托盘、剪贴板 API |
| 数据库 | SQLite | 内置 | 零配置，无需安装服务端，适合单机小数据量存储 |
| 配置存储 | JSON | 内置 | 简单易读，适合少量配置项 |
| 打包工具 | PyInstaller | 6.x | 可将 Python 程序打包为单个 .exe，用户无需安装 Python |

## 关键依赖

```
PySide6>=6.6.0          # Qt GUI 框架
PyInstaller>=6.0.0       # 打包工具（仅开发时使用）
```

> 不使用其他第三方库，所有功能基于 Python 标准库和 PySide6 实现。

## 核心技术方案

### 1. 剪贴板监听

- 使用 `QTimer` 每 **500ms** 触发一次检查
- 通过 `QApplication.clipboard()` 获取系统剪贴板对象
- 读取文字：`clipboard.text()`
- 读取图片：`clipboard.image()` → `QPixmap` → 保存为 PNG
- 去重策略：与上一次捕获的内容做哈希比对（文字：MD5；图片：像素数据 MD5）

### 2. 数据存储

- SQLite 数据库文件：`%APPDATA%/ClipboardManager/clipboard.db`
- 图片文件目录：`%APPDATA%/ClipboardManager/images/`
- 图片命名：`{timestamp}_{hash}.png`

#### 数据库表结构

```sql
CREATE TABLE clipboard_items (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    type        TEXT    NOT NULL,  -- 'text' 或 'image'
    content     TEXT,              -- 文字内容（type=text时）
    image_path  TEXT,              -- 图片文件路径（type=image时）
    hash        TEXT    NOT NULL,  -- 内容哈希，用于去重
    pinned      INTEGER DEFAULT 0,-- 是否置顶（0/1）
    created_at  TEXT    NOT NULL   -- ISO 8601 时间戳
);

CREATE INDEX idx_created_at ON clipboard_items(created_at DESC);
CREATE INDEX idx_pinned ON clipboard_items(pinned);
```

### 3. 配置管理

配置文件：`%APPDATA%/ClipboardManager/config.json`

```json
{
    "retention_days": 3,
    "window_width": 420,
    "window_height": 600,
    "first_run": true
}
```

### 4. 系统托盘

- 使用 `QSystemTrayIcon` 实现
- 图标：自定义 SVG/PNG 剪贴板图标
- 右键菜单：QMenu 包含三个选项

### 5. 自动清理

- 程序启动时执行一次检查
- 删除所有 `pinned=0` 且 `created_at` 早于 `当前时间 - retention_days` 的记录
- 同时删除对应图片文件

## 文件路径规范

| 用途 | Windows 路径 |
|------|-------------|
| 数据库 | `%APPDATA%\ClipboardManager\clipboard.db` |
| 图片存储 | `%APPDATA%\ClipboardManager\images\` |
| 配置文件 | `%APPDATA%\ClipboardManager\config.json` |
| 日志 | `%APPDATA%\ClipboardManager\app.log` |

---

> **文档版本**：v1.0
> **最后更新**：2026-06-15
