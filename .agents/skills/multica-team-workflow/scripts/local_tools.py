"""Verify required local host tools (ego-browser and cua-driver) before setup."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REQUIRED_TOOLS = ("ego-browser", "cua-driver")


def _fallback_candidates(name, *, platform_name, home, env):
    home_dir = Path(home)
    if platform_name.startswith("win"):
        local_app_data = env.get("LOCALAPPDATA")
        if name == "ego-browser":
            paths = [
                home_dir / ".local" / "share" / "ego" / "active_version_dir" / "ego-browser.exe",
                home_dir / ".local" / "share" / "ego" / "active_version" / "ego-browser.exe",
            ]
            if local_app_data:
                paths.append(Path(local_app_data) / "Citro Labs" / "ego lite" / "Application" / "ego-browser.exe")
            return paths
        if name == "cua-driver":
            paths = []
            if local_app_data:
                paths.append(Path(local_app_data) / "Programs" / "Cua" / "cua-driver" / "bin" / "cua-driver.exe")
            paths.append(home_dir / ".local" / "bin" / "cua-driver.exe")
            paths.append(home_dir / ".cua-driver" / "bin" / "cua-driver.exe")
            return paths
        return []
    if name == "ego-browser":
        return [home_dir / ".local" / "bin" / "ego-browser"]
    if name == "cua-driver":
        return [
            home_dir / ".local" / "bin" / "cua-driver",
            Path("/usr/local/bin/cua-driver"),
            home_dir / ".cua-driver" / "bin" / "cua-driver",
        ]
    return []


def find_executable(name, *, platform_name=None, home=None, env=None, which=None):
    platform_name = platform_name or sys.platform
    home = Path.home() if home is None else Path(home)
    env = os.environ if env is None else env
    which_fn = shutil.which if which is None else which

    found = which_fn(name)
    if found:
        return str(found), True

    for candidate in _fallback_candidates(name, platform_name=platform_name, home=home, env=env):
        if candidate.is_file() and (platform_name.startswith("win") or os.access(candidate, os.X_OK)):
            return str(candidate), False
    return None, False


def _run_command(cmd, *, runner=None, timeout=15):
    run_fn = subprocess.run if runner is None else runner
    try:
        result = run_fn(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        return result.returncode, result.stdout or "", result.stderr or ""
    except subprocess.TimeoutExpired:
        return 124, "", f"command timed out after {timeout}s"
    except OSError as exc:
        return 127, "", str(exc)


def _snippet(stdout, stderr):
    text = (stderr or stdout or "").strip()
    if not text:
        return ""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return " | ".join(lines[:3])[:240]


def _ego_install_hint(platform_name):
    if platform_name.startswith("win"):
        return (
            "按本机 ego-browser 技能运行 "
            'powershell -NoProfile -ExecutionPolicy Bypass -File "<ego-browser技能目录>\\scripts\\install.ps1"'
            "（提前提醒确认 UAC 弹窗；无本地脚本时从 https://lite.ego.app/ 安装），完成首次 GUI onboarding 后重试"
        )
    if platform_name == "darwin":
        return (
            '按本机 ego-browser 技能运行 sh "<ego-browser技能目录>/scripts/install.sh"'
            "（无本地脚本时从 https://lite.ego.app/ 安装），完成首次 GUI onboarding 后重试"
        )
    return "从 https://lite.ego.app/ 安装 ego lite 并完成首次 GUI onboarding 后重试"


def _cua_install_hint(platform_name):
    if platform_name.startswith("win"):
        return "在 PowerShell 执行：irm https://cua.ai/driver/install.ps1 | iex"
    return '在终端执行：/bin/bash -c "$(curl -fsSL https://cua.ai/driver/install.sh)"'


def check_ego_browser(*, runner=None, platform_name=None, home=None, env=None, which=None):
    platform_name = platform_name or sys.platform
    exe, on_path = find_executable("ego-browser", platform_name=platform_name, home=home, env=env, which=which)
    if not exe:
        return {
            "name": "ego-browser",
            "ok": False,
            "installed": False,
            "path": None,
            "on_path": False,
            "reason": "missing",
            "message": "未检测到 ego-browser 命令",
            "hint": _ego_install_hint(platform_name),
        }

    code, stdout, stderr = _run_command([exe, "skill"], runner=runner, timeout=15)
    combined = f"{stdout}\n{stderr}"
    if code != 0:
        if re.search(r"unknown command", combined, re.I):
            return {
                "name": "ego-browser",
                "ok": False,
                "installed": True,
                "path": exe,
                "on_path": on_path,
                "reason": "outdated",
                "message": "ego-browser 版本过旧，不支持 `ego-browser skill`",
                "hint": "经用户确认后执行 `ego-browser upgrade`（若不支持 upgrade 则按官方安装包重装）",
            }
        detail = _snippet(stdout, stderr)
        return {
            "name": "ego-browser",
            "ok": False,
            "installed": True,
            "path": exe,
            "on_path": on_path,
            "reason": "skill_failed",
            "message": f"`ego-browser skill` 检查失败（exit {code}）" + (f"：{detail}" if detail else ""),
            "hint": "请确认已完成 ego lite 首次 GUI onboarding 后重试 `ego-browser skill`",
        }

    if "[ego-browser:skill]" not in stdout or not stdout.strip():
        return {
            "name": "ego-browser",
            "ok": False,
            "installed": True,
            "path": exe,
            "on_path": on_path,
            "reason": "unexpected_output",
            "message": "`ego-browser skill` 未输出预期指南内容",
            "hint": "请确认已完成 ego lite 首次 GUI onboarding 后重试 `ego-browser skill`",
        }

    first_line = next((line.strip() for line in stdout.splitlines() if line.strip()), "")
    version_match = re.search(r"\bv([0-9]+(?:\.[0-9]+)+)\b", first_line)
    version = version_match.group(1) if version_match else None
    result = {
        "name": "ego-browser",
        "ok": True,
        "installed": True,
        "path": exe,
        "on_path": on_path,
        "version": version,
        "reason": "ok",
        "message": "ego-browser 已就绪" + (f" (v{version})" if version else ""),
    }
    if not on_path:
        result["note"] = (
            f"ego-browser 当前未在终端 PATH 中，已从 {exe} 验证通过；请确认新开的终端和 Multica daemon 可读取更新后的 PATH"
        )
    return result


def check_cua_driver(*, runner=None, platform_name=None, home=None, env=None, which=None):
    platform_name = platform_name or sys.platform
    exe, on_path = find_executable("cua-driver", platform_name=platform_name, home=home, env=env, which=which)
    if not exe:
        return {
            "name": "cua-driver",
            "ok": False,
            "installed": False,
            "path": None,
            "on_path": False,
            "reason": "missing",
            "message": "未检测到 cua-driver 命令",
            "hint": _cua_install_hint(platform_name),
        }

    v_code, v_stdout, v_stderr = _run_command([exe, "--version"], runner=runner, timeout=15)
    if v_code != 0:
        detail = _snippet(v_stdout, v_stderr)
        return {
            "name": "cua-driver",
            "ok": False,
            "installed": True,
            "path": exe,
            "on_path": on_path,
            "reason": "version_failed",
            "message": f"`cua-driver --version` 检查失败（exit {v_code}）" + (f"：{detail}" if detail else ""),
            "hint": _cua_install_hint(platform_name),
        }
    version = (v_stdout.strip().splitlines()[0] if v_stdout.strip() else "").strip() or None

    d_code, d_stdout, d_stderr = _run_command([exe, "doctor", "--json"], runner=runner, timeout=20)
    combined = f"{d_stdout}\n{d_stderr}"
    if d_code != 0 and re.search(r"unknown (?:flag|option)|unexpected argument|unrecognized", combined, re.I):
        d_code, d_stdout, d_stderr = _run_command([exe, "doctor"], runner=runner, timeout=20)
        parsed = None
    else:
        try:
            parsed = json.loads(d_stdout) if d_stdout.strip() else None
        except json.JSONDecodeError:
            parsed = None

    doctor_ok = d_code == 0 and (not isinstance(parsed, dict) or parsed.get("ok") is not False)
    if not doctor_ok:
        failed_probes = []
        if isinstance(parsed, dict):
            for probe in parsed.get("probes") or []:
                if isinstance(probe, dict) and probe.get("status") != "ok":
                    label = probe.get("label") or "probe"
                    msg = probe.get("message") or probe.get("status") or "failed"
                    failed_probes.append(f"{label}: {msg}")
        detail = "; ".join(failed_probes) if failed_probes else _snippet(d_stdout, d_stderr)
        hint = "请运行 `cua-driver doctor` 排查环境问题"
        if platform_name == "darwin":
            hint = "macOS 若缺少辅助功能或录屏权限，请执行 `cua-driver permissions grant`，再复核 `cua-driver doctor`"
        return {
            "name": "cua-driver",
            "ok": False,
            "installed": True,
            "path": exe,
            "on_path": on_path,
            "version": version,
            "reason": "doctor_failed",
            "message": f"`cua-driver doctor` 检查未通过（exit {d_code}）" + (f"：{detail}" if detail else ""),
            "hint": hint,
        }

    result = {
        "name": "cua-driver",
        "ok": True,
        "installed": True,
        "path": exe,
        "on_path": on_path,
        "version": version,
        "reason": "ok",
        "message": f"cua-driver 已就绪" + (f" ({version})" if version else ""),
    }
    if not on_path:
        result["note"] = (
            f"cua-driver 当前未在终端 PATH 中，已从 {exe} 验证通过；请确认新开的终端和 Multica daemon 可读取更新后的 PATH"
        )
    return result


def check_local_tools(*, runner=None, platform_name=None, home=None, env=None, which=None):
    platform_name = platform_name or sys.platform
    ego = check_ego_browser(runner=runner, platform_name=platform_name, home=home, env=env, which=which)
    cua = check_cua_driver(runner=runner, platform_name=platform_name, home=home, env=env, which=which)
    tools = [ego, cua]
    return {"ok": all(item["ok"] for item in tools), "tools": tools}


def format_missing_error(report):
    failing = [item for item in report["tools"] if not item["ok"]]
    lines = ["本机缺少或未就绪必需工具（安装/更新前需确保已安装 ego-browser 和 cua-driver）："]
    for item in failing:
        lines.append(f"- {item['name']}: {item['message']}")
        if item.get("hint"):
            lines.append(f"  处理建议：{item['hint']}")
    return "\n".join(lines)


def ensure_local_tools(*, runner=None, platform_name=None, home=None, env=None, which=None):
    report = check_local_tools(runner=runner, platform_name=platform_name, home=home, env=env, which=which)
    if not report["ok"]:
        raise RuntimeError(format_missing_error(report))
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Emit structured JSON status")
    args = parser.parse_args(argv)
    report = check_local_tools()
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for item in report["tools"]:
            prefix = "OK" if item["ok"] else "MISSING"
            print(f"[{prefix}] {item['name']}: {item['message']}")
            if item.get("path"):
                print(f"  path: {item['path']}")
            if item.get("note"):
                print(f"  note: {item['note']}")
            if not item["ok"] and item.get("hint"):
                print(f"  hint: {item['hint']}")
    raise SystemExit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
