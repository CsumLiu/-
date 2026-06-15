# CLAUDE.md — AI 开发指引

## 项目基本信息

- **项目名称**：历史粘贴板 (Clipboard History Manager)
- **目标平台**：Windows 11
- **技术栈**：Python 3.11 + PySide6 + SQLite
- **项目路径**：`d:\桌面\历史粘贴\`

---

## 标准文档路径

每次开始开发前，请先阅读以下文档以理解项目全貌：

| 优先级 | 文档路径 | 何时阅读 |
|--------|----------|----------|
| ★★★ | `docs/requirements.md` | 每次开发前必读 — 确认功能需求不偏离 |
| ★★★ | `docs/design-standards.md` | 编写任何 UI 代码前必读 — 颜色/字体/间距/交互规范 |
| ★★ | `docs/tech-spec.md` | 编写后端代码前必读 — 数据库/API/技术细节 |
| ★★ | `docs/architecture.md` | 理解模块划分和数据流 |
| ★★ | `docs/dev-plan.md` | 了解当前所在阶段和下一步计划 |
| ★ | `dev-logs/` | 追踪开发进度和遗留问题 |

---

## 开发约定

### 代码规范
- 所有代码注释使用**中文**
- 变量和函数命名使用 **snake_case**
- 类名使用 **PascalCase**
- 每个模块文件顶部包含一句简要说明
- UI 代码与业务逻辑分离（ui/ 目录下只放界面代码）

### 分步推进原则
- **每次只完成一个阶段**，不跨阶段编写代码
- 每个阶段完成后更新 `dev-logs/YYYY-MM-DD.md`
- 阶段完成时请用户验收，验收通过后再继续

### 开发日志
- 每天在 `dev-logs/` 目录下创建 `YYYY-MM-DD.md` 文件
- 日志内容包括：
  - 当日完成事项
  - 待办事项
  - 遇到的问题
  - 下一阶段计划

### Git
- 本项目不要求使用 Git，但建议用户定期备份

---

## 常用命令

```powershell
# 安装依赖
pip install -r requirements.txt

# 运行程序
python src/main.py

# 打包为 exe
pyinstaller --onefile --windowed --icon=resources/icon.png src/main.py
```

---

## 模块依赖关系

```
main.py
  ├── config.py          (无依赖)
  ├── storage.py         (无依赖)
  ├── clipboard_monitor.py (依赖 storage)
  ├── tray_icon.py       (无依赖)
  └── ui/main_window.py  (依赖 storage, clipboard_monitor, card_widget, search_bar)
       ├── ui/card_widget.py  (依赖 storage)
       └── ui/search_bar.py   (无依赖)
```

---

## 用户偏好（已确认）

- 系统托盘方式运行
- 不需要开机自启
- 不需要快捷键
- 卡片显示：内容预览 + 复制时间
- 主色调：淡蓝色
- 风格：简洁直观
- 存储期限：1天 / 3天 / 5天可选

---

> **最后更新**：2026-06-15
