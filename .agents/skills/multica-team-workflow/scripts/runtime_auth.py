"""Describe installer auth paths without reading or copying provider credentials."""

import os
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
    return message


def quota_block_message():
    return ("Native activation remains quota_blocked：历史 Run 返回 usage limit，"
            "不代表当前所选账户没有额度。先核对该 Runtime 的实际认证来源与账户；"
            "确认绑定正确且获准恢复后使用 --resume-native。")
