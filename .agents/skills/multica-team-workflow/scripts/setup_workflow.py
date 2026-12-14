#!/usr/bin/env python3
import argparse
import json
import os
import shutil
import subprocess
import sys


def run_cmd(cmd, cwd=None, check=True):
    result = subprocess.run(
        cmd, cwd=cwd, text=True, capture_output=True
    )
    if check and result.returncode != 0:
        print(f"[ERROR] Command failed: {' '.join(cmd)}\n{result.stderr}", file=sys.stderr)
        sys.exit(result.returncode)
    return result


def parse_engines(raw):
    if not raw or raw.lower() in ("none", "null", "-"):
        return []
    return [x.strip() for x in raw.split(",") if x.strip()]


def ensure_worktree(repo_root, wt_name, branch_name):
    wt_path = os.path.abspath(os.path.join(repo_root, "..", wt_name))
    if os.path.exists(wt_path):
        print(f"[INFO] Worktree already exists: {wt_path}")
        return wt_path
    print(f"[INFO] Creating isolated git worktree at {wt_path} (branch: {branch_name})...")
    run_cmd(["git", "fetch", "origin"], cwd=repo_root, check=False)
    res = run_cmd(
        ["git", "worktree", "add", "-B", branch_name, wt_path, "origin/main"],
        cwd=repo_root,
        check=False,
    )
    if res.returncode != 0:
        run_cmd(
            ["git", "worktree", "add", "-B", branch_name, wt_path, "HEAD"],
            cwd=repo_root,
            check=True,
        )
    return wt_path


def main():
    parser = argparse.ArgumentParser(
        description="Initialize Multica QA-Dev-Verify workflow for a team workspace and project."
    )
    parser.add_argument("--workspace", required=True, help="Multica Workspace name or ID")
    parser.add_argument("--project", required=True, help="Multica Project name or ID")
    parser.add_argument("--member", required=True, help="Member short name (e.g., alice)")
    parser.add_argument("--qa-engines", default="", help="Comma-separated QA engines (e.g., antigravity,claude)")
    parser.add_argument("--dev-engines", default="", help="Comma-separated Dev engines (e.g., claude,codex,grok,omp)")
    parser.add_argument("--verify-engines", default="", help="Comma-separated Verify engines (e.g., claude)")
    parser.add_argument("--tech-lead", default="@TechLead", help="Human Tech Lead handle for escalation")
    parser.add_argument("--repo-dir", default=".", help="Path to the main git repository root")

    args = parser.parse_args()
    repo_root = os.path.abspath(args.repo_dir)

    git_check = run_cmd(["git", "rev-parse", "--show-toplevel"], cwd=repo_root, check=False)
    if git_check.returncode != 0:
        print(f"[ERROR] {repo_root} is not a valid Git repository.", file=sys.stderr)
        sys.exit(1)
    repo_root = git_check.stdout.strip()

    skill_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    templates_dir = os.path.join(skill_root, "templates", "skills")
    target_skills_dir = os.path.join(repo_root, ".multica", "skills")
    os.makedirs(target_skills_dir, exist_ok=True)

    # Copy and render sub-skills into .multica/skills/
    for skill_name in ["multica-qabot-runner", "multica-devbot-fixer", "multica-verifybot-gatekeeper"]:
        src_file = os.path.join(templates_dir, skill_name, "SKILL.md")
        dst_dir = os.path.join(target_skills_dir, skill_name)
        os.makedirs(dst_dir, exist_ok=True)
        dst_file = os.path.join(dst_dir, "SKILL.md")
        with open(src_file, "r", encoding="utf-8") as f:
            content = f.read()
        content = content.replace("__TECH_LEAD__", args.tech_lead)
        with open(dst_file, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"[OK] Installed sub-skill: {dst_file}")

    member_cap = args.member.strip().capitalize()
    qa_list = parse_engines(args.qa_engines)
    dev_list = parse_engines(args.dev_engines)
    verify_list = parse_engines(args.verify_engines)

    registered_agents = []

    if qa_list:
        wt_qa = ensure_worktree(repo_root, "wt-qa", "qa-workspace")
        for eng in qa_list:
            registered_agents.append({
                "agent_name": f"QA-{member_cap}-{eng.capitalize()}",
                "role": "QAbot",
                "engine": eng,
                "working_directory": wt_qa,
                "skill": "multica-qabot-runner",
            })

    if dev_list:
        wt_dev = ensure_worktree(repo_root, "wt-dev", "dev-workspace")
        for eng in dev_list:
            registered_agents.append({
                "agent_name": f"Dev-{member_cap}-{eng.capitalize()}",
                "role": "Devbot",
                "engine": eng,
                "working_directory": wt_dev,
                "skill": "multica-devbot-fixer",
            })

    if verify_list:
        wt_verify = ensure_worktree(repo_root, "wt-verify", "verify-workspace")
        for eng in verify_list:
            registered_agents.append({
                "agent_name": f"Verify-{member_cap}-{eng.capitalize()}",
                "role": "Verifybot",
                "engine": eng,
                "working_directory": wt_verify,
                "skill": "multica-verifybot-gatekeeper",
            })

    manifest = {
        "workspace": args.workspace,
        "project": args.project,
        "member": args.member,
        "tech_lead": args.tech_lead,
        "agents": registered_agents,
    }

    manifest_path = os.path.join(repo_root, ".multica", f"local-node-{args.member.lower()}.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    print("\n========================================================")
    print("Multica Team Workflow Local Setup Complete!")
    print(f"Manifest saved to: {manifest_path}")
    print("========================================================")
    print(json.dumps(manifest, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
