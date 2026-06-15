# 历史粘贴板 (Clipboard History Manager)

一个简洁的 Windows 剪贴板历史管理工具，自动记录文字和图片复制内容，方便随时查找和再次粘贴。

## 功能

- 自动记录所有复制的文字和图片
- 卡片式历史浏览，时间降序排列
- 一键点击重新复制
- 搜索、置顶、删除
- 可设存储期限（1/3/5天）自动清理
- 系统托盘运行，不占任务栏

## 运行

```powershell
pip install -r requirements.txt
python src/main.py
```

## 技术栈

Python 3.11 + PySide6 + SQLite

## 项目结构

```
├── docs/          # 项目文档
├── dev-logs/      # 开发日志
├── src/           # 源代码
├── resources/     # 静态资源
└── requirements.txt
```
