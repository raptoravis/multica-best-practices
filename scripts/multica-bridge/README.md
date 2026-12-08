# 工作区单任务桥接 / Workspace single-task bridge

默认配置位于仓库根目录 `.cache/bridge.local.json`，映射、锁和日志位于 `.cache/bridge.local.runtime/`。旧 scripts 路径只读兼容，写入时迁移；先停止运行中的旧桥接，不覆盖冲突状态。显式 `--config` 路径保持原语义。/ Default config is root `.cache/bridge.local.json`, with mappings/locks/logs in `.cache/bridge.local.runtime/`. Read legacy script paths without writes and migrate during explicit configuration; stop active legacy bridging first and preserve conflicts. Explicit `--config` paths retain their semantics.

首次推荐从根目录运行 `python multica-setup.py --mode run --bridge`，一次完成工具发现、共享认证、两区选择、开发/修复建队、产品初始化与单任务桥接配置；之后用统一 `--mode status|start|stop|flush`，用 `--mode opt-in --issue '<TEAM-ISSUE-ID>'` 接入活动任务。默认不启动服务、不改任务状态、不证明 runtime 监视或实际执行通过。见[统一快速上手](../../QUICK-START.md#推荐统一入口)。以下为独立桥接入口参考。/ Prefer unified onboarding for discovery, shared auth, workspace selection, both Squads, product context and single-task bridge setup. Lifecycle and guarded task opt-in share the entry point; services are explicit, task status is preserved and actual runtime verification remains required. See the [English quick start](../../QUICK-START.en.md#recommended-unified-setup); standalone bridge commands remain below.

当前流程：团队任务快照 → 个人区**唯一**镜像 Issue → 经 `PrivateIntake` 调用 `multica-create-issue` 原位整理模板后派发固定开发/修复 Squad → 显式公开反馈与回传。不创建接口父镜像或执行子任务。Python 3.9+，仅标准库；复用已登录的原生 Multica CLI >=0.14.0。/ Current flow: opted-in team snapshot → **one** private mirror Issue → `PrivateIntake` invoking `multica-create-issue` in place before fixed-Squad dispatch → explicit public feedback and return. No interface parent mirrors or child tasks. Python 3.9+, stdlib only; reuse authenticated native Multica CLI >=0.14.0.

外部处理的任务留在共享团队工作区：手工复制 Issue 到外部 coding agent，完成后在共享区手工更新状态并关闭；不指派接单 Agent，也不通过成员 + `hand-off` 接入。已进入个人区的任务转外部前，须先停止并记录已有内部执行；保留镜像和历史记录。 / Keep externally handled tasks in the shared team workspace: manually copy the Issue to an external coding agent, then update and close the shared Issue manually after completion. Do not assign the intake Agent or enroll with member + `hand-off`. Before moving already-dispatched work outside, stop and record existing internal execution; retain the mirror and history.

先在个人区建立两个不同的开发/修复 Squad，再从仓库根目录运行：/ Bootstrap two distinct development/fix Squads in the private workspace, then run from the repository root:

```sh
python scripts/multica-bridge/bridge.py single-setup            # dry-run: read-only
python scripts/multica-bridge/bridge.py single-setup --setup-mode run  # provision + save bridge config
python scripts/multica-bridge/bridge.py                                # runtime preview
python scripts/multica-bridge/bridge.py once
python scripts/multica-bridge/bridge.py start
python scripts/multica-bridge/bridge.py flush
python scripts/multica-bridge/bridge.py status --output json
python scripts/multica-bridge/bridge.py stop
```

两区参数支持无人值守，默认当前成员。可选 `--development-squad`、`--fix-squad`、`--private-intake-name`、`--private-intake-agent`、`--runtime` 和 `--project`。`single-setup` 创建或复用个人区 `PrivateIntake` 和默认启用的共享接单 Agent，按各自 runtime 写入并回读[角色模型和推理强度](../multica-sync/README.md#各角色的模型与推理强度--role-models-and-effort)。/ Supply both workspace UUIDs for unattended setup. Setup uses the current member and supports selectors for routes, private intake, runtime, and Project. It provisions or reuses both owned intake Agents and verifies their [model and effort by role](../multica-sync/README.md#各角色的模型与推理强度--role-models-and-effort).

配置见 [example](./config.example.json) 与 [Agent intake example](./config.agent-intake.example.json)：固定 `private_intake_agent_id`、`runtime_id`，`routes.development` 与 `routes.bug_fix` 各固定 Squad 和 Leader，可选 `project_id` 与共享 `intake_agent_id` / `intake_runtime_id`。`BRIDGE_UPDATE:`（优先首行 `BRIDGE_UPDATE: question|progress|blocked` 后换行写 Markdown，兼容旧 JSON）仅公开问题/进度/阻塞，指定成员回复以引用任务数据转入；最终需同一镜像 Issue `done`、有效 `bridge_delivery` 门禁引用与固定 Leader 作者 `BRIDGE_RESULT:`。G0 与 G4 均遵循「能客观确认则自动放行，仅遇真实高风险改动或无法确定时请人类确认」（内部任务独立核验 PASS 后可不附 `ready_ref`/`g4_ref` 自动完成）。/ See the config examples: pin `private_intake_agent_id`, `runtime_id`, fixed `development` / `bug_fix` routes and optional `project_id` / shared `intake_agent_id`. Only explicit `BRIDGE_UPDATE:` comments (multi-line Markdown `BRIDGE_UPDATE: question|progress|blocked` preferred; legacy JSON supported) become public and configured member replies forward as task data; final return requires the same mirror Issue `done`, valid `bridge_delivery` gate references and a fresh Leader-authored `BRIDGE_RESULT:`. Both G0 and G4 auto-pass when objectively confirmed, pausing for human confirmation only for real high-risk changes or uncertainty (internal tasks with independent PASS may omit `ready_ref`/`g4_ref` to auto-complete).

离线验证：/ Offline validation:

```sh
python -B -m unittest discover -s scripts/multica-bridge/tests -v
python -B -m unittest discover -s scripts/multica-sync/tests -v
```

完整配置、协议、恢复边界和验证范围见[中文指南](../../docs/zh_CN/single-task-bridge.md) / [English guide](../../docs/en_US/single-task-bridge.md)。

稳定任务无变化时提前退出：每轮以源/镜像及两边完整评论的内容指纹探测变化，省去完整校验和同步；基线仅存进程内，每 5 分钟、显式 `flush`、失败重试、待发送事件或附件临期时保留完整复查。/ Unchanged stable tasks exit early after fingerprinting source/mirror Issues and both full comment streams. Baselines stay in process memory; full checks remain mandatory every five minutes, on explicit `flush`, after failures, for pending events and for expiring attachments.

`flush` 请求正在运行的桥接立即同步，不等待轮询间隔；当前轮次结束后串行处理，重复请求可合并。命令返回只表示请求已发出，同步结果查看 `status` 和日志。未启动或正在停止时拒绝；升级前已启动的旧进程需先 `stop` 再 `start`。 / `flush` requests immediate synchronization from the running bridge without waiting for the poll interval. It runs serially after any current cycle; repeated requests may coalesce. Return means requested, not completed; inspect `status` and logs for results. Stopped/stopping bridges reject it. Restart workers launched before this upgrade with `stop` then `start`.
