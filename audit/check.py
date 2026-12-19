"""Recompute the registered selection and run its probes against the current implementation."""

import csv
import hashlib
import json
import statistics
import subprocess
import sys
import zipfile
from collections import defaultdict
from pathlib import Path


HERE = Path(__file__).resolve().parent
SKILL = HERE.parent / ".agents/skills/multica-team-workflow"


def table(name):
    with (HERE / name).open(encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def check_inventory(files, totals):
    ends = defaultdict(int)
    for span in table("claims.csv"):
        key = span["file_id"]
        assert int(span["from_line"]) == ends[key] + 1
        ends[key] = int(span["through_line"])
        assert ends[key] >= int(span["from_line"])
    assert ends == {row["id"]: int(row["lines"]) for row in files}
    for item in table("claims.csv") + table("clause_overrides.csv"):
        assert item["primary_class"] in ("restatement", "mechanical", "judgment")
        if item["primary_class"] != "judgment":
            assert (SKILL / "tests" / item["test_module_or_topic"]).is_file()
        if "part" in item:
            assert 1 <= int(item["line"]) <= ends[item["file_id"]] and int(item["part"]) >= 1
    assert sum(int(f["git_bytes"]) for f in files) == totals["before_bytes"]
    assert len({f["path"] for f in files}) == len(files)


def check_evidence(path, trials, catalog):
    """Audit exported model IO without executing any candidate code."""
    sessions = set()
    with zipfile.ZipFile(path) as archive:
        for trial in trials:
            prefix = trial["id"] + "/"
            for name, expected in trial["digests"].items():
                assert hashlib.sha256(archive.read(prefix + name)).hexdigest() == expected
            for stage in ("read", "solve", "judge"):
                events = [json.loads(line) for line in archive.read(prefix + stage + ".jsonl").splitlines()]
                sessions.add(events[0]["thread_id"])
                assert events[-1]["usage"]["input_tokens"] == trial["inputs"][stage]
                assert all(e.get("item", {}).get("type") in (None, "agent_message") for e in events)
            menu = archive.read(prefix + "read.input").decode()
            choices = json.loads(archive.read(prefix + "read.out"))
            offered = sorted(p for p in catalog if p in menu)
            assert [offered[i] for i in choices] == trial["opened"]
            delivered = archive.read(prefix + "solve.input").decode().replace("\r\n", "\n")
            assert {p for p in catalog if "\n--- " + p + "\n" in delivered} == set(trial["opened"])
            judge = archive.read(prefix + "judge.input").decode()
            assert archive.read(prefix + "diff").decode() in judge
            assert trial["commit"] not in judge and trial["id"] not in judge
            failures = json.loads(archive.read(prefix + "failed.json"))
            assert sum(not failed for failed in failures) == trial["probe"]
            review = json.loads(archive.read(prefix + "judge.out"))
            assert review["maintainability"] + review["general"] == trial["judge"]
    assert len(sessions) == 27


def check():
    results = json.loads((HERE / "results.json").read_text(encoding="utf8"))
    for name, expected in results["sha256"].items():
        data = (HERE / name).read_bytes().replace(b"\r\n", b"\n")
        # PowerShell appended CRLF to the LF preregistration payloads.
        assert data.endswith(b"\n")
        assert hashlib.sha256(data[:-1] + b"\r\n").hexdigest() == expected, name
    trials = results["rows"]
    assert len({t["id"] for t in trials}) == len(trials) == 9
    assert results["unique_threads"] == results["matched_transcript_inputs"] == 27
    assert results["unexpected_tool_calls"] == results["unexpected_docs"] == 0
    inventory = table("inventory.csv")
    check_inventory(inventory, results["inventory"])
    catalog = {row["path"] for row in inventory}
    if len(sys.argv) > 1:
        check_evidence(sys.argv[1], trials, catalog)
    arms = {
        "A": catalog,
        "B": {p for p in catalog if p.endswith("/multica-testbot-suite/SKILL.md")},
        "C": set(),
    }
    winner = "C"
    scores = {}
    for arm in "CBA":
        runs = [t for t in trials if t["arm"] == arm]
        assert len(runs) == 3
        for t in runs:
            assert set(t["opened"]) <= arms[arm]
            assert 0 <= t["probe"] <= 8 and 0 <= t["judge"] <= 2
            assert t["total"] == t["probe"] + t["judge"]
        for row in inventory:
            count = sum(row["path"] in t["opened"] for t in runs)
            assert count == int(row["opened_" + arm])
        scores[arm] = statistics.median(t["total"] for t in runs)
        tokens = statistics.median(t["inputs"]["read"] + t["inputs"]["solve"] for t in runs)
        assert results["medians"][arm] == dict(median=scores[arm], median_input_tokens=tokens)
        if scores[arm] >= scores[winner] + 2:
            winner = arm
    assert winner == results["selected"]
    print(scores, winner)
    failures = json.loads(subprocess.check_output([
        sys.executable, "-I", "-X", "utf8", HERE / "probe.py", SKILL / "scripts/playwright_agents.py"
    ]))
    assert len(failures) == 8 and not any(failures), failures


if __name__ == "__main__":
    check()
