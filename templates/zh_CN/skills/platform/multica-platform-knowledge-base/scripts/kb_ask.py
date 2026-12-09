#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""通过 Knowledge Base Bridge（知识库 Bridge） 发起 Wiki 知识库问答（仅 stdlib，跨平台）。"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_BRIDGE = "http://kb-bridge.example.com:3910"
MIN_TASK_ID = 500_000_000
DEFAULT_POLL_TIMEOUT_SEC = 120
_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.yaml"


def _load_config_defaults() -> tuple[str, int, int]:
    """Read simple scalar defaults from config.yaml without third-party dependencies."""
    bridge = DEFAULT_BRIDGE
    min_task_id = MIN_TASK_ID
    timeout_sec = DEFAULT_POLL_TIMEOUT_SEC
    if not _CONFIG_PATH.is_file():
        return bridge, min_task_id, timeout_sec
    try:
        text = _CONFIG_PATH.read_text(encoding="utf-8")
    except OSError:
        return bridge, min_task_id, timeout_sec
    m_url = re.search(r'^\s*default_url\s*:\s*["\']?([^"\'#\n]+?)["\']?\s*(?:#.*)?$', text, re.MULTILINE)
    if m_url:
        bridge = m_url.group(1).strip()
    m_min = re.search(r"^\s*min_task_id\s*:\s*(\d+)", text, re.MULTILINE)
    if m_min:
        min_task_id = int(m_min.group(1))
    m_timeout = re.search(r"^\s*default_timeout_sec\s*:\s*(\d+)", text, re.MULTILINE)
    if m_timeout:
        timeout_sec = int(m_timeout.group(1))
    return bridge, min_task_id, timeout_sec


def _bridge_url() -> str:
    cfg_bridge, _, _ = _load_config_defaults()
    return os.environ.get("KB_BRIDGE", cfg_bridge).rstrip("/")


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    return int(raw)


def http_json(method: str, url: str, body: dict | None = None, timeout: int = 60) -> dict:
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} {url}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(
            f"无法连接 Bridge ({url})：{exc.reason}。"
            f"请确认内网可达 {DEFAULT_BRIDGE}，并设置 KB_BRIDGE（如需要）。"
        ) from exc


def build_prompt(question: str, system_code: str) -> str:
    prompt = "【Wiki 知识库问答】"
    if system_code and system_code.upper() != "ALL":
        prompt += f"系统：{system_code}。"
    prompt += question.strip()
    return prompt


def check_health(bridge: str | None = None, verbose: bool = True) -> dict:
    base = (bridge or _bridge_url()).rstrip("/")
    health = http_json("GET", f"{base}/health")
    if not health.get("ok"):
        raise RuntimeError(f"Bridge 健康检查失败: {json.dumps(health, ensure_ascii=False)}")
    if verbose:
        print(
            f"bridge=ok cwd={health.get('cwd')} node={health.get('node')}",
            file=sys.stderr,
        )
    return health


def ask(
    question: str,
    system_code: str = "ALL",
    *,
    bridge: str | None = None,
    task_id: int | None = None,
    poll_interval: int | None = None,
    poll_timeout: int | None = None,
    verbose: bool = True,
) -> dict:
    _, cfg_min_task_id, cfg_timeout = _load_config_defaults()
    base = (bridge or _bridge_url()).rstrip("/")
    poll_interval = poll_interval if poll_interval is not None else _env_int("KB_POLL_INTERVAL", 2)
    poll_interval = max(1, poll_interval)
    poll_timeout = poll_timeout if poll_timeout is not None else _env_int("KB_POLL_TIMEOUT", cfg_timeout)
    poll_timeout = max(1, poll_timeout)
    task_id = task_id if task_id is not None else int(
        os.environ.get("KB_TASK_ID") or (cfg_min_task_id + random.randint(0, 999_999))
    )
    if task_id < cfg_min_task_id:
        raise ValueError(f"taskId 须 >= {cfg_min_task_id}，当前 {task_id}")

    check_health(base, verbose=verbose)

    output_dir = f"/tmp/cursor_kb_qa/{task_id}"
    http_json(
        "POST",
        f"{base}/v1/sessions",
        {"taskId": task_id, "outputDir": output_dir},
    )

    prompt = build_prompt(question, system_code)
    run_resp = http_json(
        "POST",
        f"{base}/v1/sessions/{task_id}/runs",
        {"prompt": prompt},
    )
    run_id = run_resp.get("runId")
    if not run_id:
        raise RuntimeError(f"未返回 runId: {json.dumps(run_resp, ensure_ascii=False)}")

    if verbose:
        print(f"runId={run_id} taskId={task_id}", file=sys.stderr)

    start = time.monotonic()
    deadline = start + poll_timeout
    while time.monotonic() < deadline:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        time.sleep(min(poll_interval, remaining))
        elapsed = int(time.monotonic() - start)
        run = http_json("GET", f"{base}/v1/runs/{run_id}")
        status = run.get("status")
        if verbose:
            print(f"status={status} elapsed={elapsed}s", file=sys.stderr)

        if status == "finished":
            answer = run.get("streamingText") or run.get("result") or ""
            if isinstance(answer, dict):
                answer = json.dumps(answer, ensure_ascii=False, indent=2)
            return {
                "bridge": base,
                "taskId": task_id,
                "runId": run_id,
                "status": status,
                "prompt": prompt,
                "answer": str(answer),
                "error": run.get("error"),
            }

        if status in ("failed", "error", "cancelled"):
            raise RuntimeError(json.dumps(run, ensure_ascii=False))

    raise RuntimeError(f"轮询超时（{poll_timeout}s），runId={run_id}")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Knowledge Base Bridge Wiki 知识库问答")
    parser.add_argument("question", nargs="?", help="用户问题")
    parser.add_argument(
        "system_code",
        nargs="?",
        default="ALL",
        help="系统代码（CRM/MES/…），默认 ALL",
    )
    parser.add_argument("--health", action="store_true", help="仅执行步骤 1 健康检查")
    parser.add_argument("--json", action="store_true", help="以 JSON 输出完整结果")
    parser.add_argument("-q", "--quiet", action="store_true", help="不输出进度到 stderr")
    args = parser.parse_args()

    verbose = not args.quiet
    try:
        if args.health:
            health = check_health(verbose=verbose)
            if args.json:
                print(json.dumps(health, ensure_ascii=False, indent=2))
            else:
                print(json.dumps(health, ensure_ascii=False))
            return 0

        if not args.question:
            parser.error("缺少 question；仅健康检查请用 --health")

        result = ask(args.question, args.system_code, verbose=verbose)
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(result["answer"])
        return 0
    except Exception as exc:  # noqa: BLE001 — CLI 统一错误出口
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
