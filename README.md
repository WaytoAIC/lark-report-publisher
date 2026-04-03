# lark-report-publisher

## Way to AIC | 通往AI电商之路

Fixed README prefix for Way to AIC repositories.

- 官网 / Website: [waytoaic.com](https://waytoaic.com) | [www.waytoaic.com](https://www.waytoaic.com)
- 社群招募 / Community: `Way to AIC社群招募 | WaytoAIC.com`
- 公众号 / WeChat Official Account: `维正 WaytoAIC`
- 知识星球 / Xiaozhixing: `AI电商之路 WaytoAIC`
- AIC = `AI Commerce`

在 AI 重塑商业的时代，我们希望和每一个拥抱 AI 的卖家，找到场景，定义问题，积累能力，设计系统，共同通往 AI 电商之路。

Way to AIC 不是教学，不是工具，而是一条所有电商人共同走的进化之路。

后续 Way to AIC 相关 GitHub 项目，默认都应在 README 顶部保留这一前缀区块。

### WaytoAIC 理念 | Principles

| 中文 | English |
|---|---|
| 场景先于方法 | Context before method |
| AI 的价值来自真实业务场景，而不是技术本身。 | AI creates value through real business contexts, not through technology alone. |
| 问题先于答案 | Problem before answer |
| 定义问题，比拥有工具更重要。 | Defining the problem matters more than collecting tools. |
| 系统胜过技巧 | System over tricks |
| 技巧是术，系统才是道，决定卖家的上限。 | Tricks are tactical; systems define long-term leverage and ceiling. |
| 共创优于独行 | Co-creation over solo progress |
| 我们相信，真正的进化发生在共同探索的过程中。 | Real evolution happens through shared exploration. |

---

中文 | [English](#english)

## Quick Install

```bash
# Codex
curl -fsSL https://raw.githubusercontent.com/WaytoAIC/lark-report-publisher/main/install.sh | bash -s -- --target codex
```

```bash
# OpenClaw
curl -fsSL https://raw.githubusercontent.com/WaytoAIC/lark-report-publisher/main/install.sh | bash -s -- --target openclaw
```

```bash
# Custom skills directory
curl -fsSL https://raw.githubusercontent.com/WaytoAIC/lark-report-publisher/main/install.sh | bash -s -- --dest "$(pwd)/skills"
```

复制即用。安装后重启 Codex / OpenClaw。

---

一个专门负责“把最终报告发布到飞书”的 skill。它不生成报告，而是把已经完成的 Markdown、日报周报正文、或本地报告文件，自动发布为飞书 Doc 或上传到 Drive。

它适合接在各种监控、分析、复盘类 skill 的最后一步，让这些 skill 不再重复手写 `lark-cli docs +create`、`docs +update`、`drive +upload` 命令。

## 中文

### 这个 skill 会帮你做什么

- 把 Markdown、`.md`、`.txt` 自动发布为飞书 Doc
- 把 `.pdf`、`.xlsx`、`.csv`、`.pptx`、`.zip` 等本地报告文件上传到 Drive
- 当提供已有 Doc URL 或 token 时，自动以 append 方式追加内容
- 支持通过模糊检索知识库位置，把内容发到最接近的 wiki 节点或已有文档
- 把发布行为稳定封装进 `scripts/publish_to_lark.py`，方便别的 skill 复用

### 它的核心路由逻辑

1. 给了 `--doc`，就直接 append 到已有 Doc
2. 给了 `--publish-mode doc`，就走 Doc create/update
3. 给了 `--publish-mode file`，就走 Drive upload
4. 默认 `auto`：
   - 文本类输入进 Doc
   - 二进制报告文件进 Drive

### 支持的目标位置

- 显式 `--doc`
- 显式 `--wiki-node`
- 显式 `--wiki-space`
- 显式 `--folder-token`
- 模糊检索 `--destination-query`

说明：

- `destination-query` 用 `lark-cli docs +search` 解析知识库节点或已有文档
- 这个模糊检索目前只支持 `user` 身份
- Drive 文件夹暂不支持模糊检索，上传到指定文件夹时仍需显式传 `folder-token`

### 仓库内容

- 主 skill 入口：[SKILL.md](./SKILL.md)
- UI 元数据：[agents/openai.yaml](./agents/openai.yaml)
- 路由与约束说明：[references/publish-rules.md](./references/publish-rules.md)
- 发布脚本：[scripts/publish_to_lark.py](./scripts/publish_to_lark.py)
- 一键安装脚本：[install.sh](./install.sh)

### 推荐使用方式

直接在 Codex 里说：

- `用 $lark-report-publisher 把这份日报发到飞书`
- `用 $lark-report-publisher 把这个 Markdown 转成飞书文档`
- `用 $lark-report-publisher 把这个 PDF 上传到飞书云空间`
- `用 $lark-report-publisher 把周报追加到已有飞书文档`
- `用 $lark-report-publisher 模糊检索“日报归档”并发布这份周报`

### 直接调用脚本

```bash
python3 scripts/publish_to_lark.py \
  --input-file ./outputs/weekly-report.md \
  --title "品牌周报" \
  --destination-query "日报归档"
```

### 许可说明

- 当前仓库是公开可见、可学习和可使用的 `source-available` 仓库
- 默认不允许商用
- 如果你基于本仓库进行修改、二次分发或并入更大的功能后对外提供，需要公开对应源码

---

## English

This skill is a dedicated Feishu publishing layer. It does not generate reports. Instead, it takes finished Markdown, recurring report text, or local report artifacts and publishes them to Feishu Docs or Drive.

It is designed to sit behind monitoring, analysis, or review skills so they can reuse a stable publishing workflow instead of rebuilding `lark-cli` commands every time.

### What it helps with

- publishing Markdown, `.md`, and `.txt` inputs as Feishu Docs
- uploading local report artifacts such as `.pdf`, `.xlsx`, `.csv`, `.pptx`, and `.zip` to Drive
- appending to an existing Doc when a doc URL or token is provided
- fuzzy-searching a Feishu wiki or doc destination by title before publishing
- exposing a reusable wrapper script in `scripts/publish_to_lark.py` for other skills

### Included files

- Main skill entry: [SKILL.md](./SKILL.md)
- UI metadata: [agents/openai.yaml](./agents/openai.yaml)
- Routing rules: [references/publish-rules.md](./references/publish-rules.md)
- Publish wrapper: [scripts/publish_to_lark.py](./scripts/publish_to_lark.py)
- Installer: [install.sh](./install.sh)

### Suggested prompts

- `Use $lark-report-publisher to publish this finished daily report to Feishu.`
- `Use $lark-report-publisher to turn this Markdown summary into a Feishu Doc.`
- `Use $lark-report-publisher to upload this PDF report to Feishu Drive.`
- `Use $lark-report-publisher to append this weekly update to an existing Feishu doc.`
- `Use $lark-report-publisher to fuzzy-search a Feishu destination and publish this report there.`

### License note

- This repository is public and source-available
- Commercial use is not allowed by default
- Public redistribution or derivative distribution must keep the same license set and publish the corresponding source code
