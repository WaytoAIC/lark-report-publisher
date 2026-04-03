# Publish Rules

本文件定义 `lark-report-publisher` 的固定行为。调用方不应重新发明路由规则。

## 目标

把已经完成的内容发布到飞书，而不是在这里生成报告内容。

支持两类输入：

- Markdown 或纯文本
- 本地报告文件

支持两类输出：

- 飞书 Doc
- 飞书 Drive 文件

## 路由规则

按以下顺序判定，不得打破：

1. 给了 `--doc`
   - 一律走 `docs +update --mode append`
2. 给了 `--publish-mode doc`
   - 走 Doc 路由
3. 给了 `--publish-mode file`
   - 走 Drive 路由
4. `auto`
   - Markdown / 文本 -> Doc
   - 二进制报告文件 -> Drive

## 源文件识别

直接判定为 Doc 文本源：

- `--markdown`
- `.md`
- `.markdown`
- `.txt`

直接判定为 Drive 文件源：

- `.pdf`
- `.xlsx`
- `.xls`
- `.csv`
- `.pptx`
- `.ppt`
- `.zip`
- `.docx`
- `.png`
- `.jpg`
- `.jpeg`

若扩展名不明确，再做轻量文本探测。探测结果只用于 `auto`。

## 目标位置规则

显式目标最多只能给一种。冲突参数直接报错。

优先级：

1. `--doc`
2. `--destination-query`
3. `--wiki-node`
4. `--wiki-space`
5. `--folder-token`
6. 默认值

默认值：

- Doc -> `wiki-space my_library`
- File -> Drive root

## 模糊检索规则

当只知道“日报归档”“品牌周报”“竞品监控”等模糊位置名时，使用：

```bash
lark-cli docs +search --query "<query>" --page-size 5 --format json
```

选择规则：

- 优先标题更贴近查询词的结果
- 分数相近时优先 `wiki`
- `/wiki/` 命中 -> 作为 `wiki-node`
- `/doc/` 或 `/docx/` 命中 -> 作为 `doc`

限制：

- 当前不做 Drive 文件夹的模糊检索
- `destination-query` 依赖 `docs +search`，只支持 `user` 身份
- 如果用户明确要传到某个 Drive 文件夹，必须提供 `folder-token`

## 文档格式规则

- `--title` 用作飞书文档标题
- 正文开头不要重复同名一级标题
- 报告型内容优先按这个顺序组织：
  - 摘要
  - 关键表格
  - 证据
  - 动作建议
- 持续更新内容优先 append，不覆盖历史记录

## 错误处理规则

以下场景必须直接报错：

- `--input-file` 和 `--markdown` 都没给
- `--input-file` 与 `--markdown` 同时给
- 多个显式目标同时给出
- 二进制文件被强制要求走 `doc`
- `--markdown` 被强制要求走 `file`
- 文件路由却使用了 `--destination-query`

权限报错时：

- 原样保留 `lark-cli` 输出中的 `console_url`
- 若是 user 身份，提示可用 `lark-cli auth login --scope ...`
- 若是 bot 身份，只提示去后台开权限，不要建议 `auth login`

## 脚本返回结构

脚本应始终返回 JSON。

成功时至少包含：

- `ok`
- `route`
- `action`
- `destination`
- `resource`
- `command`

失败时至少包含：

- `ok`
- `error`
- `guidance`
- `command`
