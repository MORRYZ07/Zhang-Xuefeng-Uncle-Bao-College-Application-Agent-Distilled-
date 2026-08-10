# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

雪峰 Agent — AI 高考志愿顾问 + 留学规划助手。核心思路：将张雪峰和暴叔的升学规划方法论 + 24 省官方录取数据库 + LLM 结合，提供数据驱动的志愿填报建议。

## 常用命令

```bash
# 启动 Web 服务（主程序，浏览器访问 http://127.0.0.1:8765）
python server.py

# CLI 对话模式（备用）
python agent.py
python agent.py --model qwen-plus    # 指定模型
python agent.py --no-search           # 禁用联网搜索

# 数据库重建（从原始 Excel 解析）
python rebuild_db.py

# 数据库清洗（去脏数据）
python clean_data.py

# 依赖安装（唯一需要的第三方库）
pip install openai
```

Windows 用户双击 `启动.bat` 即可一键启动。

## 架构概览

### 核心文件

| 文件 | 职责 |
|------|------|
| `server.py` | **主程序**。单文件 Web 服务器 + 完整内嵌 SPA（HTML/CSS/JS 全部硬编码在 `HTML_PAGE` 字符串变量中）。暴露 `/recommend`、`/query`、`/search`、`/ping` API 端点。 |
| `agent.py` | CLI 对话版本。独立于 server.py，共享相同的数据库和知识库加载逻辑。 |
| `gaokao_data.py` | 实时搜索模块，百度搜索 → 抓取网页 → 提取文本。`agent.py` 的 `query_real_data` 已内置数据库查询逻辑；此模块提供备用搜索能力。 |
| `rebuild_db.py` | 数据库完全重建。逐省解析原始 Excel 文件（`xlrd`/`openpyxl`），统一写入 SQLite。目前覆盖 8 省解析器（浙江/山东/河北/重庆/湖北/江苏/湖南/内蒙古）。 |
| `clean_data.py` | 清洗原始数据库，过滤脏数据（学校名不含大学/学院、专业名为空、位次异常等）。 |

### 数据流

```
用户输入 → [前端正则提取(省份/位次/专业)] → 本地 SQLite 查询(/recommend)
         → Tavily API 联网搜索（优先）或百度搜索（兜底）
         → 整合 DB 数据 + 联网结果 → 发送给 LLM（OpenAI 兼容 API，流式）
         → 前端打字机效果渲染回复（含 Markdown 解析）
```

### 数据库

- `admission_clean.db.gz`：压缩的 SQLite 数据库，24 省 × 42 万条记录。首次运行自动解压为 `admission_clean.db`。
- Schema：`admission(province, year, category, batch, school_name, major_name, score, rank, quota, source_file)`
- 冲稳保算法：位次法 — 冲(rank * 0.85 ~ rank)、稳(rank ~ rank * 1.3)、保(rank * 1.3 ~ rank * 1.6)。若位次无结果，回退到分数法。

### 前端关键设计

- **多模式**：5 种模式（报考/留学/张雪峰娱乐/暴叔娱乐/聊天室辩论），每种有独立的 system prompt（嵌入在 JS 变量 `PG`/`PB`/`PF`/`PFB`/`PCHAT` 中）。
- **状态存储**：对话历史、API 配置、深色模式均存 `localStorage`。无后端数据库。
- **流式渲染**：`fetch` + `ReadableStream` 实现 LLM 回复的逐字打字效果。
- **聊天室模式**：特殊处理 — LLM 返回辩论全文后，前端 `parseDebate()` 解析回合，`revealNext()` 逐条展示（模拟实时辩论）。

## 修改注意事项

1. **server.py 的 HTML 是原始字符串**：`HTML_PAGE = r'''...'''`。这意味着：
   - JS 中不能使用 `\` 转义引号，需要用字符串拼接或模板字面量
   - 修改前端 UI 需改这个 Python 字符串，不能直接编辑 HTML 文件
   - Python 端的 API 更改需要与前端 JS 的 fetch 调用保持一致

2. **agent.py 和 server.py 相互独立**：两者有各自的数据库查询逻辑（`query_real_data` vs `query_db`），修改数据库查询时需要两边同步。

3. **数据库是只读的**：运行时只查询，不写入。所有写入通过 `rebuild_db.py`（解析原始数据）或 `clean_data.py`（清洗）完成。

4. **前端 system prompt 是 JS 变量**：修改 AI 行为需改 `PG`（报考）、`PF`（张雪峰娱乐）、`PB`（暴叔留学）、`PFB`（暴叔娱乐）、`PCHAT`（聊天室）这几个变量。

5. **联网搜索**：百度搜索已失效（反爬），实际依赖 Tavily API（需用户在 API 设置中填写 `tvly-` 开头的 Key）。`/search` 端点已不可用。

6. **依赖极简**：只依赖 `openai` 库。`pywin32` 可选（用于 CLI 的剪贴板读取功能）。数据库重建额外需要 `xlrd` 和 `openpyxl`。

7. **端口**：Web 服务器默认绑定 `0.0.0.0:8765`。
