"""Run trusted checks on a disposable revision, locally or in Docker."""

import os
import re
import subprocess
import tempfile
import uuid

from multica_api import load


def docker(*args, timeout=60, capture=False, check=True):
    env = {k: os.environ[k] for k in ("PATH", "SystemRoot", "TEMP", "TMP") if k in os.environ}
    # Do not load user proxy settings or a remote Docker context.
    with tempfile.TemporaryDirectory() as config:
        return subprocess.run(
            ["docker", "--config", config, *args],
            env=env,
            timeout=timeout,
            check=check,
            capture_output=capture,
            encoding="utf-8",
            errors="replace",
            stdin=subprocess.DEVNULL,
        )


def load_checks(manifest):
    path = manifest.resolve().parent / "checks.json"
    if path.is_symlink() or path.resolve() != path or not path.is_file():
        raise ValueError(
            f"Missing or redirected trusted checks configuration: {path}. "
            'Create host checks JSON, e.g. {"executor":"host","commands":[["python","-m","unittest"]]} '
            "from the target repository's verified test/CI commands."
        )
    data = load(path)
    image = data.get("image") if isinstance(data, dict) else os.getenv("MTW_CHECK_IMAGE")
    commands = data.get("commands") if isinstance(data, dict) else data
    if (
        not isinstance(commands, list)
        or not commands
        or not all(
            isinstance(cmd, list)
            and cmd
            and all(isinstance(arg, str) and arg.strip() and "\0" not in arg for arg in cmd)
            and not cmd[0].startswith("-")
            for cmd in commands
        )
    ):
        raise ValueError(f"Expected non-empty argument arrays in {path}")
    if any(cmd[0] in {"true", "echo", ":", "exit"} for cmd in commands):
        raise ValueError(f"Replace placeholder checks in {path}")
    executor = data.get("executor", "docker" if image else "host") if isinstance(data, dict) else "docker"
    if executor == "host":
        if image:
            raise ValueError("Host checks must not specify a Docker image")
        return None, commands
    if executor != "docker":
        raise ValueError(f"Unknown checks executor: {executor}")
    if not isinstance(image, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._:/@-]*", image):
        raise ValueError("Configure a trusted local Linux image in checks.json or MTW_CHECK_IMAGE")
    result = docker(
        "image", "inspect", "--format", "{{.Os}} {{.Id}}", image, capture=True, check=False
    )
    match = re.fullmatch(r"linux (sha256:[a-f0-9]{64})", result.stdout.strip())
    if result.returncode or not match:
        raise ValueError(f"Local Docker Linux image unavailable: {image}. {result.stderr.strip()}")
    return match[1], commands


def run_checks(snapshot, sha, checks, check_owner):
    image, commands = checks
    if image is None:
        return run_host_checks(snapshot, sha, commands, check_owner)
    name = "mtw-" + uuid.uuid4().hex
    if "," in str(snapshot):
        raise ValueError("Docker snapshot path cannot contain commas")
    check_owner()
    try:
        docker(
            "run",
            "--detach",
            "--rm",
            "--pull=never",
            "--name",
            name,
            "--network=none",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--mount",
            f"type=bind,src={snapshot},dst=/snapshot,readonly",
            "--entrypoint",
            "sleep",
            image,
            str(3600 * len(commands) + 300),
        )
        # Only Git objects for this revision cross the boundary. Nothing is mounted writable.
        docker(
            "exec",
            name,
            "sh",
            "-ec",
            'mkdir /tmp/mtw && cd /tmp/mtw && cp -R /snapshot .git && git checkout --detach "$1"',
            "checkout",
            sha,
            timeout=300,
        )
        prefix = ("exec", "--workdir", "/tmp/mtw", name)
        for cmd in commands:
            check_owner()
            result = docker(*prefix, *cmd, timeout=3600, check=False)
            if result.returncode in (125, 126, 127):
                raise RuntimeError(f"Cannot run check {cmd[0]} in verification image")
            if result.returncode:
                return False
        docker(
            *prefix,
            "sh",
            "-ec",
            "head=$(git rev-parse HEAD) && branch=$(git branch --show-current) && "
            'status=$(git status --porcelain) && test "$head" = "$1" && '
            'test -z "$branch" && test -z "$status"',
            "verify",
            sha,
        )
        return True
    finally:
        docker("rm", "--force", name, check=False, capture=True)


def run_host_checks(snapshot, sha, commands, check_owner):
    """Materialize only the tested commit; never reset the user's working tree."""
    repo = snapshot.parent
    check_owner()
    subprocess.run(["git", "checkout", "--detach", sha], cwd=repo, check=True)
    for command in commands:
        check_owner()
        result = subprocess.run(command, cwd=repo, timeout=3600, check=False)
        if result.returncode:
            return False
    check_owner()
    for args, expected in ((["rev-parse", "HEAD"], sha), (["branch", "--show-current"], ""),
                           (["status", "--porcelain"], "")):
        actual = subprocess.check_output(["git", *args], cwd=repo, encoding="utf-8").strip()
        if actual != expected:
            raise ValueError("Checks changed the tested revision or left uncommitted files")
    return True
