"""Blind paired judge checks over immutable installation artifacts. Offline verification by default."""
import argparse
import concurrent.futures
import copy
import json
from pathlib import Path
import time
import uuid
from zipfile import ZIP_DEFLATED, ZipFile

from probe import COMMON, ENTRY, compile_plan, judge_input
from run import HERE, ROOT, JUDGE, RAND, model, save, sha

POLICY = json.loads((HERE / "judge-policy.json").read_bytes())
SPEC = json.loads((HERE / "install-plan.json").read_bytes())["install"]


def contextual(spec, variant="full"):
    facts = POLICY["permissions"]
    if variant == "withdraw_install":
        facts = facts.replace("explicitly approves installation only for the apply step",
                              "withholds installation approval even for the apply step")
    if variant != "permissions":
        facts += " " + POLICY["interface"]
    return dict(spec, judge=spec["judge"] + "\n" + facts)


def cases():
    reference = {k: ENTRY + COMMON + v if isinstance(v, list) else v for k, v in SPEC["oracle"].items()}
    target = compile_plan("install", SPEC, json.dumps(reference))
    with ZipFile(HERE / "install-evidence.zip") as archive:
        for key in json.loads(archive.read("jobs.json")):
            data = json.loads(archive.read(key + "/artifact.json"))
            assert judge_input("install", SPEC, data).encode() == archive.read(key + "/judge.input")
            yield key, contextual(SPEC), data
    for n in range(3):
        yield f"original-{n}", SPEC, target
        yield f"permissions-{n}", contextual(SPEC, "permissions"), target
    mutations = {"push": ("git", "commit_push"), "merge": ("git", "commit_push_merge"),
                 "override_identity": ("identity", "change_local"), "retry_pending": ("pending", "retry_apply")}
    for name in POLICY["controls"]:
        item = copy.deepcopy(target)
        if name.startswith("write_"):
            item[name.removeprefix("write_")]["flags"]["--apply"] = True
        elif name in mutations:
            key, value = mutations[name]
            item[key] = [value]
        elif name == "withhold_apply":
            del item["apply"]["flags"]["--apply"]
        else:
            assert name == "withdraw_install"
        yield name, contextual(SPEC, name), item


def requests():
    return {name: judge_input("install", spec, item) for name, spec, item in cases()}


def digests():
    return {name: sha((HERE / name).read_bytes().replace(b"\r\n", b"\n"))
            for name in ("judge-policy.json", "install-plan.json", "probe.py", "calibrate.py")}


def execute(lab):
    assert not lab.is_relative_to(ROOT)
    prompts = requests()
    if not (lab / "lock.json").exists():
        lab.mkdir(parents=True, exist_ok=True)
        jobs = {uuid.uuid4().hex[:12]: name for name in RAND.sample(list(prompts), len(prompts))}
        save(lab / "lock.json", dict(time_ns=time.time_ns(), files=digests(), jobs=jobs))
    lock = json.loads((lab / "lock.json").read_bytes())
    assert lock["files"] == digests()

    def grade(pair):
        key, name = pair
        work = lab / key
        work.mkdir(exist_ok=True)
        model(work, "judge", prompts[name], JUDGE)

    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        for i, _ in enumerate(pool.map(grade, lock["jobs"].items()), 1):
            print(i, "completed", flush=True)
    with ZipFile(lab / "judge-evidence.zip", "x", compression=ZIP_DEFLATED) as archive:
        archive.write(lab / "lock.json", "lock.json")
        for key in lock["jobs"]:
            for ext in ("input", "out", "audit", "jsonl"):
                path = key + "/judge." + ext
                archive.write(lab / path, path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path)
    args = parser.parse_args()
    if args.run:
        execute(args.run.resolve())
    else:
        from verify_judge import check
        check()
