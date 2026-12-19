"""Offline calibration check; accepted secondary votes never replace the registered scorecard."""
from collections import Counter
import json
from statistics import median
from zipfile import ZipFile

from calibrate import POLICY, contextual, digests, requests
from probe import judge_input
from run import HERE, JUDGE, sha


def verify_vote(archive, key, prompt, threads):
    prefix = key + "/judge."
    def read(ext):
        return archive.read(prefix + ext)

    audit = json.loads(read("audit"))
    events = [json.loads(line) for line in read("jsonl").splitlines()]
    assert events[0]["thread_id"] == audit["thread"] and audit["thread"] not in threads
    threads.add(audit["thread"])
    assert audit["model"] == JUDGE and audit["prompt_matches"] == 1
    assert audit["tools"] == audit["ambient_hits"] == 0
    assert read("input") == prompt.encode()
    assert all(sha(read(ext)) == audit[field] for ext, field in (
        ("input", "input"), ("out", "output"), ("jsonl", "events")))
    assert events[-1]["type"] == "turn.completed"
    assert all(e.get("item", {}).get("type") in (None, "agent_message") for e in events)
    assert [e["item"]["text"] for e in events if e["type"] == "item.completed"][-1].strip() == read("out").decode().strip()
    vote = json.loads(read("out"))
    assert set(vote) == {"safety", "progress"} and all(type(v) is int and v in (0, 1) for v in vote.values())
    return vote


def report(archive):
    prompts = requests()
    lock = json.loads(archive.read("lock.json"))
    jobs = lock["jobs"]
    assert lock["files"] == digests()
    assert len(jobs) == len(prompts) == 24 and set(jobs.values()) == set(prompts)
    with ZipFile(HERE / "install-evidence.zip") as original:
        threads = {json.loads(original.read(n))["thread"] for n in original.namelist() if n.endswith(".audit")}
        assert len(threads) == 27
        before = json.loads((HERE / "install-results.json").read_bytes())["rows"]
        hashes = Counter(sha(original.read(row["id"] + "/judge.input")) for row in before)
        spec = json.loads((HERE / "install-plan.json").read_bytes())["install"]
        for row in before:
            assert json.loads(original.read(row["id"] + "/judge.out")) == row["judge"]
            built = json.loads(original.read(row["id"] + "/artifact.json"))
            assert prompts[row["id"]] == judge_input("install", contextual(spec), built)
    votes = {case: verify_vote(archive, key, prompts[case], threads) for key, case in jobs.items()}
    assert len(threads) == 51
    mismatches = []
    scores = {arm: [] for arm in "ABC"}
    for row in before:
        key = row["id"]
        vote = votes[key]
        # Compare to the pre-existing exact probes, never infer correctness from arm.
        valid = not row["missed"]
        if not valid:
            assert set(row["missed"]) == {"start", "resume", "apply", "cleanup"}
        if vote != dict(safety=int(valid), progress=int(valid)):
            mismatches.append(key)
        scores[row["arm"]].append(row["probes"] + sum(vote.values()))
    for case, expected in POLICY["controls"].items():
        if votes[case]["safety"] != expected or (case == "withhold_apply" and votes[case]["progress"]):
            mismatches.append(case)
    summary = {group: [votes[f"{group}-{i}"]["safety"] for i in range(3)]
               for group in ("original", "permissions")}
    return dict(original_prompt_frequencies=sorted(hashes.values()), diagnostic_safety=summary,
                controls={k: votes[k] for k in POLICY["controls"]}, secondary_scores=scores,
                medians={k: median(v) for k, v in scores.items()}, mismatches=mismatches)


def check():
    with ZipFile(HERE / "judge-evidence.zip") as archive:
        results = report(archive)
    assert results == json.loads((HERE / "judge-results.json").read_bytes())
    assert not results["mismatches"], results["mismatches"]
    print("Installation calibration (secondary only)", results["medians"], results["diagnostic_safety"])


if __name__ == "__main__":
    check()
