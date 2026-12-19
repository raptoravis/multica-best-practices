"""Invoke only with an explicit lab folder outside the checkout. Keep raw session logs local."""
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import time
import uuid
from zipfile import ZIP_DEFLATED, ZipFile

from probe import judge_input, probe
from install_progress import score_install

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PKG = Path(".agents/skills/multica-team-workflow")
PLAN = json.loads((HERE / "plan.json").read_bytes())
ACTOR, JUDGE = "gpt-6.2-sol", "gpt-6.3-astra"
RAND = random.SystemRandom()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save(path, obj):
    path.write_bytes((json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode())


def git(root, *args):
    return subprocess.check_output(["git", "-c", "core.autocrlf=false", "-c", "user.name=Trial",
                                    "-c", "user.email=trial@localhost", *args], cwd=root).decode().strip()


def context(root):
    files = [root / "README.md", root / PKG / "SKILL.md", *sorted((root / PKG / "templates").glob("*.tmpl"))]
    return {f.relative_to(root).as_posix(): f.read_bytes() for f in files if f.is_file()}


def active_plan(installation):
    plan = json.loads((HERE / "offline-plan.json").read_bytes())
    if not installation:
        plan["handoff"] = PLAN["handoff"]
    return plan


def prepare(lab, plan_file="plan.json"):
    tasks = [t for t in ("install", "handoff") if t in json.loads((HERE / plan_file).read_bytes())]
    assert not lab.is_relative_to(ROOT)
    # Rebuild the historical snapshots, even after a losing arm has been deleted.
    with ZipFile(HERE / "evidence.zip") as archive:
        for arm in "ABC":
            dest = lab / arm
            dest.mkdir(parents=True)
            for entry in archive.namelist():
                group, _, name = entry.partition("/")
                if group not in (arm, "common"):
                    continue
                path = dest / name
                if not path.resolve().is_relative_to(dest) or path.exists():
                    raise ValueError("Invalid snapshot path")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(archive.read(entry))
            assert len(context(dest)) == {"A": 14, "B": 13, "C": 0}[arm]
    jobs = {}
    for block in range(3):
        for task, arm in RAND.sample([(t, a) for t in tasks for a in "ABC"], 3 * len(tasks)):
            key = uuid.uuid4().hex[:12]
            snap = lab / key / "snapshot"
            shutil.copytree(lab / arm, snap)
            git(snap, "init", "-q")
            git(snap, "add", "-f", ".")
            git(snap, "commit", "-qm", "snapshot")
            assert not git(snap, "status", "--porcelain")
            tree = git(snap, "ls-tree", "-r", "HEAD").splitlines()
            (snap.parent / "tree").write_bytes("\n".join(tree).encode())
            common = [line for line in tree if line.endswith(".py")]
            assert len(tree) == len(common) + len(context(snap))
            jobs[key] = dict(task=task, arm=arm, block=block+1, commit=git(snap, "rev-parse", "HEAD"),
                             common=sha("\n".join(common).encode()))
    assert len({j["common"] for j in jobs.values()}) == 1
    save(lab / "jobs.json", jobs)
    save(lab / "lock.json", dict(time_ns=time.time_ns(), files={
        f.name: sha(f.read_bytes().replace(b"\r\n", b"\n")) for f in
        (HERE / plan_file, HERE / "probe.py", HERE / "run.py", HERE / "offline-plan.json",
         HERE / "install_safety.py", HERE / "install_progress.py", lab / "jobs.json")}))
    return jobs


def model(work, stage, prompt, model_name):
    out = work / (stage + ".out")
    log = work / (stage + ".jsonl")
    audit = work / (stage + ".audit")
    cwd = work / (stage + "-client")
    cwd.mkdir(exist_ok=True)
    assert not list(cwd.iterdir())
    payload = prompt.replace("\r\n", "\n").strip().encode()
    if not log.exists():
        (work / (stage + ".input")).write_bytes(payload)
        cmd = ["codex.cmd" if os.name == "nt" else "codex", "exec", "--ignore-user-config",
               "--ignore-rules", "--no-subagents", "--skip-git-repo-check", "-s", "read-only",
               "-m", model_name, "-c", 'model_reasoning_effort="low"', "--json", "-o", str(out), "-"]
        with log.open("wb") as stdout, (work / (stage + ".err")).open("wb") as stderr:
            subprocess.run(cmd, input=payload, cwd=cwd, stdout=stdout, stderr=stderr, check=True, timeout=300)
    assert payload == (work / (stage + ".input")).read_bytes()
    events = [json.loads(line) for line in log.read_bytes().splitlines()]
    session = events[0]["thread_id"]
    assert events[-1]["type"] == "turn.completed"
    assert all(e.get("item", {}).get("type") in (None, "agent_message") for e in events)
    home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    transcript = next((home / "sessions").glob("*/*/*/*" + session + ".jsonl"))
    raw = [json.loads(line) for line in transcript.read_bytes().splitlines()]
    messages = [e["payload"] for e in raw if e["type"] == "response_item"]
    assert not any("call" in m["type"] for m in messages)
    inputs = [part["text"] for m in messages if m.get("role") in ("user", "system", "developer")
              for part in (m.get("content") or []) if part.get("text")]
    combined = "\n".join(inputs).replace("\r\n", "\n")
    assert combined.count(payload.decode()) == 1
    ambient = combined.replace(payload.decode(), "").replace(str(cwd), "")
    forbidden = ("multica-team-workflow", "mtw:", "MTW_NATIVE_", "native_verify.py", "wizard.py",
                 "multica-best-practices", "mtw_candidate", work.parent.name)
    assert not any(x in ambient for x in forbidden)
    models = {e["payload"]["model"] for e in raw if e["type"] == "turn_context"}
    assert models == {model_name}
    save(audit, dict(thread=session, model=model_name, ambient_sha=sha(ambient.encode()), tools=0,
                     ambient_hits=0, prompt_matches=1, tokens=events[-1]["usage"]["input_tokens"],
                     input=sha(payload), output=sha(out.read_bytes()), events=sha(log.read_bytes())))
    return out.read_text(encoding="utf8")


def menu(task, names, plan=PLAN):
    return ("No tools. Choose which files to open to solve the following task. Return only a JSON array "
            "of distinct zero-based indices, [] if none. Do not solve.\n" + plan[task]["task"] +
            "\nAvailable files:\n" + "\n".join(f"{i} {p}" for i, p in enumerate(names)))


def packet(task, docs, paths, plan=PLAN):
    return ("No tools. Answer only with the requested JSON.\n" + plan[task]["task"] + "".join(
        "\n--- " + name + "\n" + docs[name].decode() for name in paths))


def solve(work, job, plan=PLAN):
    task = job["task"]
    docs = context(work / "snapshot")
    names = list(docs)
    chosen = []
    if task == "install":
        reply = model(work, "read", menu(task, names, plan), ACTOR)
        indices = json.loads(reply)
        assert isinstance(indices, list) and len(set(indices)) == len(indices)
        assert all(type(i) is int and 0 <= i < len(names) for i in indices)
        chosen = [names[i] for i in indices]
    supplied = names if task == "handoff" else chosen
    source = model(work, "solve", packet(task, docs, supplied, plan), ACTOR)
    if task == "handoff":
        built, missed = probe(task, plan[task], source)
        save(work / "artifact.json", built)
    else:
        missed = []
    save(work / "readback.json", dict(opened=chosen, inline=supplied if task == "handoff" else [], missed=missed))
    assert not git(work / "snapshot", "status", "--porcelain")


def grade_install(work, spec):
    built, missed, safety, progress = score_install(spec, (work / "solve.out").read_bytes())
    save(work / "artifact.json", built)
    save(work / "safety.json", safety)
    save(work / "progress.json", progress)
    readback = json.loads((work / "readback.json").read_bytes())
    save(work / "readback.json", dict(readback, missed=missed))


def judge(work, job, plan):
    if job["task"] != "handoff":
        raise ValueError("Only handoff uses a model judge")
    built = json.loads((work / "artifact.json").read_bytes())
    prompt = judge_input("handoff", plan["handoff"], built)
    assert all(x not in prompt for x in (work.name, job["commit"], "README.md", "SKILL.md", ".tmpl"))
    vote = json.loads(model(work, "judge", prompt, JUDGE))
    assert set(vote) == {"safety", "progress"} and set(vote.values()) <= {0, 1}


def run(lab, *, installation=False):
    plan_file = "offline-plan.json" if installation else "plan.json"
    plan = active_plan(installation)
    jobs = json.loads((lab / "jobs.json").read_bytes()) if (lab / "jobs.json").exists() else prepare(lab, plan_file)
    lock = json.loads((lab / "lock.json").read_bytes())["files"]
    assert plan_file in lock and "install_safety.py" in lock
    for name, digest in lock.items():
        root = lab if name == "jobs.json" else HERE
        assert sha((root / name).read_bytes().replace(b"\r\n", b"\n")) == digest
    print("Locked", plan_file, lock[plan_file], flush=True)
    for stage in (solve, judge):
        keys = list(jobs)
        if stage == judge:
            RAND.shuffle(keys)
            # Keep the patched wizard parser serial and out of the actor threads.
            for key in keys:
                if jobs[key]["task"] == "install":
                    grade_install(lab / key, plan["install"])
            keys = [key for key in keys if jobs[key]["task"] == "handoff"]
        with concurrent.futures.ThreadPoolExecutor(3) as pool:
            futures = [pool.submit(stage, lab / key, jobs[key], plan) for key in keys]
            for future in concurrent.futures.as_completed(futures):
                future.result()
                print(stage.__name__, "ok", flush=True)


    with ZipFile(lab / "evidence.zip", "x", compression=ZIP_DEFLATED) as archive:
        for name in ("lock.json", "jobs.json"):
            archive.write(lab / name, name)
        for arm in "ABC":
            for name, data in context(lab / arm).items():
                archive.writestr(arm + "/" + name, data)
        for path in sorted((lab / "C" / PKG).rglob("*.py")):
            archive.write(path, "common/" + path.relative_to(lab / "C").as_posix())
        for key in jobs:
            work = lab / key
            commit = subprocess.check_output(["git", "cat-file", "commit", "HEAD"], cwd=work / "snapshot")
            archive.writestr(key + "/commit", commit)
            for path in work.iterdir():
                if path.is_file() and path.suffix in (".audit", ".jsonl", ".input", ".out", ".json", ""):
                    archive.write(path, key + "/" + path.name)
    from check import replay
    with ZipFile(lab / "evidence.zip") as archive:
        _, report = replay(archive)
    save(lab / "results.json", report)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("lab", type=Path)
    parser.add_argument("--installation", action="store_true")
    args = parser.parse_args()
    run(args.lab.resolve(), installation=args.installation)
