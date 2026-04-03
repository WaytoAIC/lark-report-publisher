#!/usr/bin/env python3
"""Publish Markdown or local report files to Feishu via lark-cli."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any


TEXT_EXTENSIONS = {".md", ".markdown", ".txt"}
FILE_EXTENSIONS = {
    ".pdf",
    ".xlsx",
    ".xls",
    ".csv",
    ".pptx",
    ".ppt",
    ".zip",
    ".docx",
    ".png",
    ".jpg",
    ".jpeg",
}


def emit(payload: dict[str, Any], exit_code: int = 0) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    raise SystemExit(exit_code)


def strip_tags(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text or "")


def sanitize_markdown(markdown: str, title: str | None) -> str:
    if not title:
        return markdown
    lines = markdown.splitlines()
    first_non_empty = None
    for index, line in enumerate(lines):
        if line.strip():
            first_non_empty = index
            break
    if first_non_empty is None:
        return markdown

    match = re.match(r"^#{1,6}\s+(.*)$", lines[first_non_empty].strip())
    if not match or match.group(1).strip() != title.strip():
        return markdown

    pruned = lines[:first_non_empty] + lines[first_non_empty + 1 :]
    while pruned and not pruned[0].strip():
        pruned.pop(0)
    return "\n".join(pruned).strip()


def is_probably_text(path: Path) -> bool:
    try:
        sample = path.read_bytes()[:4096]
    except OSError:
        return False
    if b"\x00" in sample:
        return False
    try:
        text = sample.decode("utf-8")
    except UnicodeDecodeError:
        return False
    printable = sum(char.isprintable() or char in "\r\n\t" for char in text)
    return printable / max(len(text), 1) > 0.9


def classify_input_file(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in TEXT_EXTENSIONS:
        return "text"
    if suffix in FILE_EXTENSIONS:
        return "file"
    return "text" if is_probably_text(path) else "file"


def parse_json_blob(text: str) -> dict[str, Any] | None:
    text = text.strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def find_first_key(payload: Any, keys: set[str]) -> Any:
    if isinstance(payload, dict):
        for key, value in payload.items():
            if key in keys:
                return value
            found = find_first_key(value, keys)
            if found is not None:
                return found
    elif isinstance(payload, list):
        for item in payload:
            found = find_first_key(item, keys)
            if found is not None:
                return found
    return None


def command_error_guidance(stdout: str, stderr: str, identity: str) -> str | None:
    merged = "\n".join(part for part in [stdout.strip(), stderr.strip()] if part).lower()
    if "only supports: user" in merged or "--as bot is not supported" in merged:
        return "当前操作只支持 user 身份。请改用 --as user，或直接传 --doc / --wiki-node / --wiki-space，避免依赖 destination-query。"
    if "permission" not in merged and "scope" not in merged and "console_url" not in merged:
        return None
    if identity == "user":
        return "检测到权限或 scope 问题。先阅读 $HOME/.agents/skills/lark-shared/SKILL.md，并按缺失 scope 运行 lark-cli auth login --scope \"...\"。"
    return "检测到 bot 身份权限问题。不要执行 auth login，请去飞书开发者后台按 console_url 开通缺失 scope。"


def run_command(command: list[str]) -> tuple[dict[str, Any] | None, subprocess.CompletedProcess[str]]:
    completed = subprocess.run(command, capture_output=True, text=True)
    parsed = parse_json_blob(completed.stdout)
    return parsed, completed


def normalize_title_from_path(path: Path) -> str:
    return path.stem.replace("-", " ").replace("_", " ").strip() or "Published Report"


def score_result(query: str, title: str, kind: str) -> int:
    query_lc = query.strip().lower()
    title_lc = title.strip().lower()
    if not title_lc:
        return 0
    score = 0
    if title_lc == query_lc:
        score += 100
    elif title_lc.startswith(query_lc):
        score += 80
    elif query_lc in title_lc:
        score += 70
    else:
        query_words = [word for word in re.split(r"\s+", query_lc) if word]
        score += sum(10 for word in query_words if word in title_lc)
    if kind == "wiki-node":
        score += 5
    return score


def resolve_destination_query(query: str, identity: str, search_limit: int) -> dict[str, Any]:
    command = [
        "lark-cli",
        "docs",
        "+search",
        "--query",
        query,
        "--page-size",
        str(search_limit),
        "--format",
        "json",
        "--as",
        identity,
    ]
    parsed, completed = run_command(command)
    if completed.returncode != 0:
        emit(
            {
                "ok": False,
                "error": "模糊检索知识库位置失败",
                "guidance": command_error_guidance(completed.stdout, completed.stderr, identity),
                "command": command,
                "stdout": completed.stdout.strip(),
                "stderr": completed.stderr.strip(),
            },
            exit_code=1,
        )

    results = ((parsed or {}).get("data") or {}).get("results") or []
    candidates: list[dict[str, Any]] = []
    for result in results:
        meta = result.get("result_meta") or {}
        url = meta.get("url") or ""
        title = strip_tags(result.get("title_highlighted") or result.get("title") or "")
        if "/wiki/" in url:
            kind = "wiki-node"
            value = url
        elif "/docx/" in url or "/doc/" in url:
            kind = "doc"
            value = url
        else:
            continue
        candidates.append(
            {
                "kind": kind,
                "value": value,
                "title": title,
                "url": url,
                "token": meta.get("token"),
                "last_open_time": meta.get("last_open_time", 0),
                "score": score_result(query, title, kind),
            }
        )

    if not candidates:
        emit(
            {
                "ok": False,
                "error": f"未找到与 destination query 匹配的知识库节点或文档：{query}",
                "guidance": "换一个更接近标题的关键词，或直接传 --doc / --wiki-node / --wiki-space。",
                "command": command,
                "search_response": parsed,
            },
            exit_code=1,
        )

    candidates.sort(key=lambda item: (item["score"], item["last_open_time"]), reverse=True)
    best = candidates[0]
    return {
        "query": query,
        "kind": best["kind"],
        "value": best["value"],
        "title": best["title"],
        "url": best["url"],
        "token": best["token"],
        "alternatives": [
            {"kind": item["kind"], "title": item["title"], "url": item["url"], "score": item["score"]}
            for item in candidates[:3]
        ],
        "command": command,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Publish Markdown or local artifacts to Feishu")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--input-file", help="Local file to publish")
    group.add_argument("--markdown", help="Inline markdown content to publish")
    parser.add_argument("--title", help="Document title or uploaded filename stem")
    parser.add_argument("--publish-mode", choices=["auto", "doc", "file"], default="auto")
    parser.add_argument("--doc", help="Existing doc URL or token; forces append")
    parser.add_argument("--destination-query", help="Fuzzy-search an existing wiki/doc destination by title")
    parser.add_argument("--wiki-node", help="Wiki node token or URL for doc creation")
    parser.add_argument("--wiki-space", help="Wiki space id for doc creation")
    parser.add_argument("--folder-token", help="Drive folder token or doc parent folder token")
    parser.add_argument("--as", dest="identity", choices=["user", "bot"], default="user")
    parser.add_argument("--search-limit", type=int, default=5, help="Number of docs+search results to inspect")
    parser.add_argument("--dry-run", action="store_true", help="Resolve route and print planned command only")
    return parser


def main() -> None:
    args = build_parser().parse_args()

    explicit_destinations = [
        name
        for name, value in [
            ("doc", args.doc),
            ("destination-query", args.destination_query),
            ("wiki-node", args.wiki_node),
            ("wiki-space", args.wiki_space),
            ("folder-token", args.folder_token),
        ]
        if value
    ]
    if len(explicit_destinations) > 1:
        emit(
            {
                "ok": False,
                "error": "显式目标参数冲突",
                "guidance": "doc、destination-query、wiki-node、wiki-space、folder-token 只能给一种。",
                "conflicting_destinations": explicit_destinations,
            },
            exit_code=1,
        )

    markdown: str | None = args.markdown
    input_path: Path | None = None
    source_kind = "text"
    if args.input_file:
        input_path = Path(args.input_file).expanduser().resolve()
        if not input_path.exists():
            emit({"ok": False, "error": f"输入文件不存在：{input_path}"}, exit_code=1)
        source_kind = classify_input_file(input_path)
        if source_kind == "text":
            try:
                markdown = input_path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                emit(
                    {
                        "ok": False,
                        "error": f"文本文件无法按 UTF-8 读取：{input_path}",
                        "guidance": "请转成 UTF-8 文本后重试，或改用 --publish-mode file。",
                    },
                    exit_code=1,
                )

    if args.doc:
        route = "doc"
        action = "append"
    elif args.publish_mode == "doc":
        route = "doc"
        action = "create"
    elif args.publish_mode == "file":
        route = "file"
        action = "upload"
    elif source_kind == "text":
        route = "doc"
        action = "create"
    else:
        route = "file"
        action = "upload"

    if route == "doc" and source_kind != "text":
        emit(
            {
                "ok": False,
                "error": "二进制报告文件不能直接发布为飞书 Doc",
                "guidance": "改用 --publish-mode file，或先把内容转成 Markdown / TXT。",
            },
            exit_code=1,
        )
    if route == "file" and args.markdown is not None:
        emit(
            {
                "ok": False,
                "error": "内联 Markdown 不能直接走文件上传路由",
                "guidance": "去掉 --publish-mode file，或先把内容写成本地文件再上传。",
            },
            exit_code=1,
        )
    if route == "file" and args.destination_query:
        emit(
            {
                "ok": False,
                "error": "destination-query 仅支持知识库节点或文档模糊定位",
                "guidance": "文件上传请直接提供 --folder-token，或不传以使用 Drive 根目录。",
            },
            exit_code=1,
        )

    resolved_destination: dict[str, Any]
    if args.doc:
        resolved_destination = {"kind": "doc", "value": args.doc, "source": "explicit"}
        action = "append"
    elif args.destination_query:
        result = resolve_destination_query(args.destination_query, args.identity, args.search_limit)
        resolved_destination = {
            "kind": result["kind"],
            "value": result["value"],
            "source": "search",
            "query": result["query"],
            "title": result["title"],
            "url": result["url"],
            "alternatives": result["alternatives"],
            "search_command": result["command"],
        }
        if resolved_destination["kind"] == "doc":
            action = "append"
        else:
            action = "create"
    elif args.wiki_node:
        resolved_destination = {"kind": "wiki-node", "value": args.wiki_node, "source": "explicit"}
    elif args.wiki_space:
        resolved_destination = {"kind": "wiki-space", "value": args.wiki_space, "source": "explicit"}
    elif args.folder_token:
        resolved_destination = {"kind": "folder-token", "value": args.folder_token, "source": "explicit"}
    elif route == "doc":
        resolved_destination = {"kind": "wiki-space", "value": "my_library", "source": "default"}
    else:
        resolved_destination = {"kind": "folder-token", "value": "root", "source": "default"}

    title = args.title
    if not title and input_path is not None:
        title = normalize_title_from_path(input_path)
    if route == "doc":
        title = title or "Published Report"
        markdown = sanitize_markdown(markdown or "", title)

    command: list[str]
    if route == "doc" and action == "append":
        command = [
            "lark-cli",
            "docs",
            "+update",
            "--doc",
            resolved_destination["value"],
            "--mode",
            "append",
            "--markdown",
            markdown or "",
            "--as",
            args.identity,
        ]
    elif route == "doc":
        command = [
            "lark-cli",
            "docs",
            "+create",
            "--title",
            title or "Published Report",
            "--markdown",
            markdown or "",
            "--as",
            args.identity,
        ]
        if resolved_destination["kind"] == "wiki-node":
            command.extend(["--wiki-node", resolved_destination["value"]])
        elif resolved_destination["kind"] == "wiki-space":
            command.extend(["--wiki-space", resolved_destination["value"]])
        elif resolved_destination["kind"] == "folder-token":
            command.extend(["--folder-token", resolved_destination["value"]])
    else:
        upload_name = title
        if upload_name and input_path is not None and not Path(upload_name).suffix and input_path.suffix:
            upload_name = f"{upload_name}{input_path.suffix}"
        command = [
            "lark-cli",
            "drive",
            "+upload",
            "--file",
            str(input_path),
            "--as",
            args.identity,
        ]
        if resolved_destination["kind"] == "folder-token" and resolved_destination["value"] != "root":
            command.extend(["--folder-token", resolved_destination["value"]])
        if upload_name:
            command.extend(["--name", upload_name])

    response_base = {
        "ok": True,
        "route": route,
        "action": action,
        "source_kind": "markdown" if args.markdown is not None else source_kind,
        "destination": resolved_destination,
        "command": command,
    }

    if args.dry_run:
        emit(response_base)

    parsed, completed = run_command(command)
    if completed.returncode != 0:
        emit(
            {
                "ok": False,
                "route": route,
                "action": action,
                "destination": resolved_destination,
                "command": command,
                "error": "lark-cli 执行失败",
                "guidance": command_error_guidance(completed.stdout, completed.stderr, args.identity),
                "stdout": completed.stdout.strip(),
                "stderr": completed.stderr.strip(),
                "raw_response": parsed,
            },
            exit_code=1,
        )

    resource = {
        "id": find_first_key(parsed, {"doc_id", "file_token", "token"}),
        "url": find_first_key(parsed, {"doc_url", "url"}),
        "title": title,
    }
    payload = response_base | {"resource": resource, "raw_response": parsed}
    emit(payload)


if __name__ == "__main__":
    main()
