# 漏洞检测项目

本项目是一个基于 Python 的漏洞检测系统，支持目标采集、HTTP 请求、SQL 注入、XSS、CSRF 风险扫描、数据存储、报告生成与 GUI 交互。

## 项目结构

- `main.py` - 程序入口，启动 GUI。
- `app.py` - 扫描管理器，负责目标收集、扫描调用与报告生成。
- `collector.py` - 目标采集模块，支持单 URL 输入、TXT 批量导入和广度优先爬取。
- `http_client.py` - HTTP 请求模块，支持 `requests` 和 `aiohttp`。
- `storage.py` - 文件存储与日志管理。
- `report.py` - 报告生成与输出。
- `gui.py` - `tkinter` GUI 界面。
- `scanner/` - 漏洞检测核心模块：SQL 注入、XSS、CSRF。
- `utils.py` - 通用工具函数。

## 安装依赖

建议创建虚拟环境并安装依赖：

```bash
python3.14 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## 运行方式

```bash
python main.py
```

## 功能说明

- 支持单 URL 输入与 TXT 批量导入。
- 导入时自动去重并对 URL 进行合法性校验。
- 采用广度优先算法爬取同域链接。
- 支持 GET、POST 等请求方法，并具备失败重试与随机 User-Agent 机制。
- 支持 SQL 注入报错注入、布尔盲注、时间盲注检测。
- 支持反射型 XSS、存储型 XSS 扫描逻辑。
- 支持 CSRF 风险检测，检查表单是否包含 CSRF Token 字段。
- 结果生成 JSON 与 CSV 报告，同时可在 GUI 中查看扫描过程。

## 目录说明

- `data/` - 运行时自动生成的 JSON/CSV 报告目录。
- `logs/` - 日志文件目录。

## 注意事项

该项目以概念性漏洞检测和演示为主，真实环境扫描时请遵守合法授权范围。
