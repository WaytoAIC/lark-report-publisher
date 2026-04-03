---
name: lark-report-publisher
description: Publish finished monitoring outputs, Markdown reports, and local report artifacts to Feishu using lark-cli. Use when Codex needs to turn Markdown into Feishu Docs, append daily or weekly updates to an existing Feishu doc, fuzzy-search a wiki or doc destination by title, or upload local report files such as PDF, XLSX, CSV, PPTX, or ZIP to Drive.
---

# Lark Report Publisher

## Overview

这个 skill 是发布层，不是报告生成器。它接收已经完成的 Markdown、日报周报正文、或本地报告文件，再把结果发布到飞书 Doc 或 Drive。

优先复用 `scripts/publish_to_lark.py`，不要在每个监控 skill 里重复手写 `lark-cli docs +create`、`docs +update`、`drive +upload` 命令。

## 先读哪些文件

- 先读 `$HOME/.agents/skills/lark-shared/SKILL.md`
  - 处理认证、身份、scope、权限报错
- 再根据路由读：
  - Doc 路由 -> `$HOME/.agents/skills/lark-doc/SKILL.md`
  - Drive 路由 -> `$HOME/.agents/skills/lark-drive/SKILL.md`
- 需要了解本 skill 的路由、模糊检索和参数约束时，读 `references/publish-rules.md`

## 何时使用

- 用户说“把这份日报发到飞书”
- 用户说“把 Markdown 转成飞书文档”
- 用户说“把这个 PDF 上传到飞书云空间”
- 用户说“把周报追加到已有飞书文档”
- 用户只给了一个模糊位置，如“发到飞书知识库里的日报归档”

## 固定工作流

### 1. 先判断输入来源

- 原始文本或最终 Markdown -> Doc 候选
- 本地 `.md` / `.markdown` / `.txt` -> Doc 候选
- 本地 `.pdf` / `.xlsx` / `.csv` / `.pptx` / `.zip` 等报告文件 -> Drive 候选
- 若给了已有飞书 Doc URL 或 token -> 直接进入 Doc append 路由

### 2. 按固定优先级选发布路由

优先级必须保持一致：

1. 明确给了 `--doc` -> `docs +update --mode append`
2. 明确给了 `--publish-mode doc` -> Doc create 或 update
3. 明确给了 `--publish-mode file` -> Drive upload
4. `auto` -> 文本进 Doc，二进制文件进 Drive

不要在同一次发布里同时走 Doc 和 Drive。

### 3. 解析目标位置

优先级必须保持一致：

1. `--doc`
2. `--destination-query`
3. `--wiki-node`
4. `--wiki-space`
5. `--folder-token`
6. 默认位置

默认值：

- Doc 发布默认到 `wiki-space my_library`
- 文件上传默认到 Drive 根目录

### 4. 处理模糊检索位置

当用户只给出模糊位置名时，优先使用 `--destination-query`，由脚本调用 `lark-cli docs +search` 做资源发现。

解析规则：

- 命中 `/wiki/` 链接 -> 视为 `wiki-node`
- 命中 `/doc/` 或 `/docx/` 链接 -> 视为 `doc`
- 命中多个结果时，优先更匹配标题；分数接近时优先 `wiki`

当前模糊检索只覆盖知识库节点和文档，不覆盖 Drive 文件夹。若用户明确要上传到某个 Drive 文件夹，仍然要求显式提供 `folder-token`。

### 5. 发布前整理内容

- Doc 正文使用 Lark-flavored Markdown
- 若提供了 `--title`，正文开头不要重复同名一级标题
- 报告型内容优先使用：
  - 标题层级
  - callout
  - 表格
  - 简短摘要 + 证据表 + 动作建议
- 已有 Doc 的持续更新场景，默认 append，不覆盖历史内容

## 调用约定

优先调用：

```bash
python3 /Users/wesleyzane/.codex/skills/lark-report-publisher/scripts/publish_to_lark.py ...
```

核心参数：

- `--input-file` 或 `--markdown` 二选一
- `--title`
- `--publish-mode auto|doc|file`
- `--doc`
- `--destination-query`
- `--wiki-node`
- `--wiki-space`
- `--folder-token`
- `--as user|bot`
- `--dry-run`

## 典型例子

```bash
# 把 Markdown 发布成个人知识库文档
python3 /Users/wesleyzane/.codex/skills/lark-report-publisher/scripts/publish_to_lark.py \
  --markdown "## 今日摘要\n\n- 指标稳定" \
  --title "竞品日报"

# 追加到已有飞书文档
python3 /Users/wesleyzane/.codex/skills/lark-report-publisher/scripts/publish_to_lark.py \
  --input-file ./outputs/daily-report.md \
  --doc "https://xxx.feishu.cn/docx/ABC123"

# 模糊检索知识库位置后创建文档
python3 /Users/wesleyzane/.codex/skills/lark-report-publisher/scripts/publish_to_lark.py \
  --input-file ./outputs/weekly-report.md \
  --title "品牌周报" \
  --destination-query "日报归档"

# 上传 PDF 到 Drive
python3 /Users/wesleyzane/.codex/skills/lark-report-publisher/scripts/publish_to_lark.py \
  --input-file ./outputs/review.pdf \
  --publish-mode file \
  --title "直播复盘"
```

## 何时继续读取 references

- 需要确认模糊检索、冲突参数、默认值或返回结构
  - 读取 `references/publish-rules.md`
- 需要理解脚本如何选路由或如何传参
  - 直接打开 `scripts/publish_to_lark.py`
