"""Describe installer auth paths without reading or copying provider credentials."""

import os
import copy
import json
from pathlib import Path


def codex_auth_context(environ=None, user_home=None):
    env = os.environ if environ is None else environ
    default = (Path(user_home) if user_home is not None else Path.home()) / ".codex"
    selected = Path(env.get("CODEX_HOME") or default).expanduser().resolve()
    default = default.resolve()
    return {
        "provider": "codex",
        "installer_home": str(selected),
        "default_home": str(default),
        "installer_uses_default_home": selected == default,
        # A desktop daemon is a different process. Its inherited environment,
        # per-run auth source and selected account cannot be inferred here.
        "runtime_account_verified": False,
    }


def auth_context_message(context):
    message = f"Codex 安装会话的认证目录：{context['installer_home']}；Runtime 账户尚未核对。"
    if not context["installer_uses_default_home"]:
        message += " 当前 CODEX_HOME 与默认 ~/.codex 不同，桌面 daemon 不一定使用此账户。"
    expected = context.get("expected_runtime")
    if expected:
        message += f" 已保存该 Runtime 的期望认证目录：{expected['codex_home']}；重跑沿用此绑定，不按安装会话改选账户。"
        if context["installer_home"] != expected["codex_home"]:
            message += " 安装会话目录与期望目录不同，须核对实际 Run 来源。"
    return message


def persistent_auth_context(previous, runtime_id, source_change=None, *, environ=None, user_home=None):
    """Preserve an authorized binding, never infer daemon identity from this process."""
    context = codex_auth_context(environ, user_home)
    expected = previous.get("expected_runtime", {})
    if expected.get("runtime_id") == runtime_id and expected.get("codex_home"):
        context["expected_runtime"] = copy.deepcopy(expected)
        if previous.get("last_verified_run"):
            context["last_verified_run"] = copy.deepcopy(previous["last_verified_run"])
        return context
    record = source_change or {}
    proof = record.get("verification") or {}
    # Migrate only an explicitly authorized binding proven by an actual Run.
    if (record.get("runtime_id") == runtime_id and record.get("user_authorized") is True
            and record.get("runtime_run_verified") is True and proof.get("runtime_id") == runtime_id
            and proof.get("run_id") and proof.get("matches_selected_orca") is True
            and record.get("selected_home") and record.get("selected_account_fingerprint")
            and record["selected_account_fingerprint"] == proof.get("account_fingerprint")
            and Path(proof.get("auth_resolved_path", "")).parent == Path(record["selected_home"])):
        context["expected_runtime"] = dict(
            runtime_id=runtime_id, codex_home=record["selected_home"],
            account_fingerprint=record["selected_account_fingerprint"],
            daemon_id=record.get("daemon_id"), daemon_profile=record.get("daemon_profile"),
        )
        context["last_verified_run"] = {key: proof[key] for key in
            ("run_id", "task_id", "verified_at", "account_fingerprint") if key in proof}
    return context


def saved_auth_context(home, previous, runtime_id):
    source_file = Path(home) / "runtime-source-change.json"
    if source_file.is_symlink() or source_file.resolve() != source_file:
        raise ValueError("Redirected Runtime source record")
    record = json.loads(source_file.read_text(encoding="utf-8-sig")) if source_file.exists() else None
    return persistent_auth_context(previous, runtime_id, record)


def quota_block_message():
    return ("Native activation remains quota_blocked：历史 Run 返回 usage limit，"
            "不代表当前所选账户没有额度。先核对该 Runtime 的实际认证来源与账户；"
            "确认绑定正确且获准恢复后使用 --resume-native。")
