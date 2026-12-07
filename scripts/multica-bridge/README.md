# 工作区单任务桥接 / Workspace single-task bridge

默认配置位于仓库根目录 `.cache/bridge.local.json`，映射、锁和日志位于 `.cache/bridge.local.runtime/`。旧 scripts 路径只读兼容，写入时迁移；先停止运行中的旧桥接，不覆盖冲突状态。显式 `--config` 路径保持原语义。/ Default config is root `.cache/bridge.local.json`, with mappings/locks/logs in `.cache/bridge.local.runtime/`. Read legacy script paths without writes and migrate during explicit configuration; stop active legacy bridging first and preserve conflicts. Explicit `--config` paths retain their semantics.

首次推荐从根目录运行 `python multica-setup.py --mode run --bridge`，一次完成工具发现、共享认证、两区选择、开发/修复建队、产品初始化与单任务桥接配置；之后用统一 `--mode status|start|stop`，用 `--mode opt-in --issue '<TEAM-ISSUE-ID>'` 接入活动任务。默认不启动服务、不改任务状态、不证明 runtime 监视或实际执行通过。见[统一快速上手](../../QUICK-START.md#推荐统一入口)。以下为独立桥接入口参考。/ Prefer unified onboarding for discovery, shared auth, workspace selection, both Squads, product context and single-task bridge setup. Lifecycle and guarded task opt-in share the entry point; services are explicit, task status is preserved and actual runtime verification remains required. See the [English quick start](../../QUICK-START.en.md#recommended-unified-setup); standalone bridge commands remain below.

当前流程：团队任务快照 → 个人区**唯一**镜像 Issue → 按是否 `external` 分流（非 `external` 先经 `PrivateIntake` 调用 `multica-create-issue` 原位整理模板后派发固定开发/修复 Squad；`external` 免除模板整理直接派发固定 Squad Leader）→ 显式公开反馈与回传。不创建接口父镜像或执行子任务。Python 3.9+，仅标准库；复用已登录的原生 Multica CLI >=0.14.0。/ Current flow: opted-in team snapshot → **one** private mirror Issue → branch by `external` (non-`external` routes via `PrivateIntake` invoking `multica-create-issue` in place before Squad dispatch; `external` skips template intake straight to the fixed Squad Leader) → explicit public feedback and return. No interface parent mirrors or child tasks. Python 3.9+, stdlib only; reuse authenticated native Multica CLI >=0.14.0.

可选实验性外部实施：加 `external`（保留接入条件），免除个人区 `multica-create-issue` 模板整理并直通固定 Squad；用户复制需求到外部，内部 `blocked` 等待；负责人明确确认“外部已完成”即 G4，同一镜像任务完成后沿原协议回传。PR、commit hash、链接全部可选，不核验产物或补内部流程。其他实施活动全部留外部，真实模型联调待验证。见[单任务桥接说明](../../docs/zh_CN/single-task-bridge.md#外部实施)。/ Optional external mode: retain enrollment and add `external` to bypass private `multica-create-issue` template intake directly to the fixed Squad, copy requirements externally and wait `blocked` internally. Authorized human completion is G4; the same mirror Issue completes under existing return gates. PR/hash/links are optional notes without artifact verification or internal stages. Everything else stays external; live validation is pending. See the [English guide](../../docs/en_US/single-task-bridge.md#external-implementation).

先在个人区建立两个不同的开发/修复 Squad，再从仓库根目录运行：/ Bootstrap two distinct development/fix Squads in the private workspace, then run from the repository root:

```sh
python scripts/multica-bridge/bridge.py single-setup            # dry-run: read-only
python scripts/multica-bridge/bridge.py single-setup --setup-mode run  # provision + save bridge config
python scripts/multica-bridge/bridge.py                                # runtime preview
python scripts/multica-bridge/bridge.py once
python scripts/multica-bridge/bridge.py start
python scripts/multica-bridge/bridge.py status --output json
python scripts/multica-bridge/bridge.py stop
```

两区参数支持无人值守；默认当前成员，无需手查 Agent UUID。可选 `--development-squad` / `--fix-squad` / `--private-intake-name` / `--private-intake-agent` / `--runtime` / `--project`；`single-setup` 创建或复用受管个人区镜像接入 Agent（`MULTICA_PRIVATE_INTAKE`），安装并绑定 `multica-create-issue` 镜像接入分支（`MULTICA_CREATE_ISSUE_MIRROR`）与三份模板，以及默认启用的共享接单 Agent（`<用户名>接单Agent`）。不覆盖重名无关 Agent/Skill 或自定义 runtime args；Codex 接入 Agent 新建/空参数时写入并回读默认 `custom_args`。/ Supply both workspace UUIDs for unattended setup. Use the current member without routine Agent UUID lookup; optional selectors choose routes, private intake Agent, runtime and Project. `single-setup` provisions/reuses the owned private mirror-intake Agent (`MULTICA_PRIVATE_INTAKE`), installs/binds `multica-create-issue` (`MULTICA_CREATE_ISSUE_MIRROR`) with three templates, and provisions default shared Agent intake (`<username>接单Agent`), never overwriting unrelated same-name resources or custom runtime args.

配置见 [example](./config.example.json) 与 [Agent intake example](./config.agent-intake.example.json)：固定 `private_intake_agent_id`、`runtime_id`，`routes.development` 与 `routes.bug_fix` 各固定 Squad 和 Leader，可选 `project_id` 与共享 `intake_agent_id` / `intake_runtime_id`。`BRIDGE_UPDATE:`（优先首行 `BRIDGE_UPDATE: question|progress|blocked` 后换行写 Markdown，兼容旧 JSON）仅公开问题/进度/阻塞，指定成员回复以引用任务数据转入；最终需同一镜像 Issue `done`、有效 `bridge_delivery` 门禁引用与固定 Leader 作者 `BRIDGE_RESULT:`。G0 与 G4 均遵循「能客观确认则自动放行，仅遇真实高风险改动或无法确定时请人类确认」（内部任务独立核验 PASS 后可不附 `ready_ref`/`g4_ref` 自动完成；`external` 分支仍需人类完成确认）。/ See the config examples: pin `private_intake_agent_id`, `runtime_id`, fixed `development` / `bug_fix` routes and optional `project_id` / shared `intake_agent_id`. Only explicit `BRIDGE_UPDATE:` comments (multi-line Markdown `BRIDGE_UPDATE: question|progress|blocked` preferred; legacy JSON supported) become public and configured member replies forward as task data; final return requires the same mirror Issue `done`, valid `bridge_delivery` gate references and a fresh Leader-authored `BRIDGE_RESULT:`. Both G0 and G4 auto-pass when objectively confirmed, pausing for human confirmation only for real high-risk changes or uncertainty (internal tasks with independent PASS may omit `ready_ref`/`g4_ref` to auto-complete; `external` mode still requires human completion confirmation).

离线验证：/ Offline validation:

```sh
python -B -m unittest discover -s scripts/multica-bridge/tests -v
python -B -m unittest discover -s scripts/multica-sync/tests -v
```

完整配置、协议、恢复边界和验证范围见[中文指南](../../docs/zh_CN/single-task-bridge.md) / [English guide](../../docs/en_US/single-task-bridge.md)。
