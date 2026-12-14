---
name: multica-team-workflow
description: 一键为指定的 Multica 团队 Workspace 和 Project 安装、初始化全自动 QA-Dev-Verify 闭环工作流（含多机空闲/额度路由、熔断退单、人类兜底及非 Fast-Forward 二次验收门禁）。
---

# Multica Team Workflow 安装与配置助手

当团队成员调用此 Skill 时，你的目标是引导其完成**指定 Multica Workspace 与 Project** 的全自动 `QA -> Dev -> Verify` 闭环部署，确保本地工作区隔离、角色命名规范、标签体系与自动化规则全部就绪。

---

## 一、 交互收集参数（执行前确认）

在执行安装脚本或生成配置前，向当前成员确认以下 **5 项参数**（若用户在提示词中已提供则直接提取，缺失项请简短询问）：

1. **Multica Workspace 名称 / ID**（例如：`acme-gamedev`）
2. **Multica Project 名称 / ID**（例如：`project-alpha`）
3. **当前成员代号**（英文简写，用于区分机器节点，例如：`alice`、`bob`）
4. **本机安装的 Coding Agent 引擎及对应承担的角色**（可多选）：
   - `QAbot`（探索提单）：例如 `antigravity` / `claude`
   - `Devbot`（修复代码）：例如 `claude` / `codex` / `grok` / `omp`
   - `Verifybot`（合并门禁与二次验收，全队通常指定 1~2 台主力机承担）：例如 `claude`
5. **人类技术负责人（Tech Lead）的 Multica 用户名**（例如：`@alice`，用于 3 次修复失败或全员额度耗尽时兜底转交）

---

## 二、 自动化安装执行步骤

收集完上述参数后，按以下 4 个步骤引导或直接调用终端工具完成安装：

### 步骤 1：运行跨平台本地环境初始化脚本
在项目主仓库根目录下，运行本 Skill 自带的 `scripts/setup_workflow.py`（兼容 macOS / Linux / Windows）：

```bash
python3 <SKILL_DIR>/scripts/setup_workflow.py \
  --workspace "<WORKSPACE_NAME>" \
  --project "<PROJECT_NAME>" \
  --member "<MEMBER_NAME>" \
  --qa-engines "<QA_ENGINES>" \
  --dev-engines "<DEV_ENGINES>" \
  --verify-engines "<VERIFY_ENGINES>" \
  --tech-lead "<TECH_LEAD_HANDLE>"
```

**该脚本会自动完成以下操作**：
1. 在当前 Git 仓库的同级目录下创建物理隔离的 `git worktree` 工作区（防止同机多 Agent 切换分支冲突）：
   - `../wt-qa`（供本机 `QA-*` 使用）
   - `../wt-dev`（供本机 `Dev-*` 使用）
   - `../wt-verify`（供本机 `Verify-*` 使用，仅当配置了 Verify 引擎时创建）
2. 将标准化的子角色 Skill（`multica-qabot-runner`、`multica-devbot-fixer`、`multica-verifybot-gatekeeper`）安装到项目的 `.multica/skills/` 目录，并自动注入当前团队的 `<TECH_LEAD_HANDLE>` 与仓库分支配置。
3. 生成本机专属的绑定清单 `.multica/local-node-<MEMBER_NAME>.json`，明确列出本机应在 Multica 中注册的 Agent 账号名称及各自绑定的工作目录路径。

### 步骤 2：在 Multica Workspace 中注册本机 Agent 节点
指导成员根据生成的 `.multica/local-node-<MEMBER_NAME>.json`，在 Multica 团队 Workspace 中创建/挂载对应的 Agent 成员，严格遵循命名规范：
- `QA-<Member>-<Engine>`（工作目录指向 `../wt-qa`）
- `Dev-<Member>-<Engine>`（工作目录指向 `../wt-dev`）
- `Verify-<Member>-<Engine>`（工作目录指向 `../wt-verify`）

### 步骤 3：初始化 Project 标签与 Automations（仅首位初始化的成员执行一次）
如果该 Project 尚未配置过本工作流，引导成员查阅并配置 `references/automations-checklist.md` 中的内容：
1. 创建标准 Labels（`type:qa-session`、`type:bug`、`regression`、`attempt:0~3`、`verify:stage-1`、`verify:stage-2`、`quota-retry`、`exhausted:*`、`need-human`）。
2. 在 Project 的 **Automations** 页面配置 5 条核心流转规则（定时 QA 探索、空闲与额度感知派发、PR 提审流转、45 分钟离线看门狗回收、每日凌晨重置冷却标记）。
3. 在 Git 托管平台开启 `main` 分支保护，仅允许 `Verify-*` 账号推送合并。

### 步骤 4：全链路冒烟验证
安装完成后，建议用户创建一个测试 Issue（标题 `[BUG][SmokeTest] 验证自动闭环`，状态 `Todo`，标签 `type:bug`, `attempt:0`，不指定 Assignee），观察是否自动派发给空闲 `Dev-*` 节点并完整走通 `Dev -> Verify Stage-1 -> 合并与非 FF 检测 -> Done`。
