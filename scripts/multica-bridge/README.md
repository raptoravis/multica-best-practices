# 工作区接口桥接 / Workspace interface bridge

默认配置位于仓库根目录 `.cache/bridge.local.json`，映射、锁和日志位于 `.cache/bridge.local.runtime/`。旧 scripts 路径只读兼容，写入时迁移；先停止运行中的旧桥接，不覆盖冲突状态。显式 --config 路径保持原语义。/ Default config is root .cache/bridge.local.json, with mappings/locks/logs in .cache/bridge.local.runtime/. Read legacy script paths without writes and migrate during explicit configuration; stop active legacy bridging first and preserve conflicts. Explicit --config paths retain their semantics.

首次推荐从根目录运行 `python multica-setup.py --mode run --bridge`，一次完成工具发现、共享认证、两区选择、开发/修复建队、产品初始化与接口配置；之后用统一 `--mode status|start|stop`，用 `--mode opt-in --issue '<TEAM-ISSUE-ID>'` 接入本人活动任务。默认不启动服务、不改任务状态、不证明 runtime 监视或技能隔离。见[统一快速上手](../../QUICK-START.md#推荐统一入口)。以下为独立桥接入口参考。/ Prefer unified onboarding for discovery, shared auth, workspace selection, both Squads, product context and interface setup. Lifecycle and guarded task opt-in share the entry point; services are explicit, task status is preserved and actual runtime verification remains required. See the [English quick start](../../QUICK-START.en.md#recommended-unified-setup); standalone bridge commands remain below.

推荐流程：团队任务快照 → 个人区固定接口 Agent 父任务 → 开发或修复 Squad 执行子任务 → 显式公开反馈。Python 3.9+，仅标准库；复用已登录的原生 Multica CLI >=0.14.0。/ Recommended flow: opted-in team snapshot → fixed private interface parent → development or fix Squad child → explicit public feedback. Python 3.9+, stdlib only; reuse authenticated native Multica CLI >=0.14.0.

可选实验性外部实施：加 `external`（保留接入 label），用户复制需求到外部，内部等待；负责人明确确认“外部已完成”即 G4，原子任务/接口完成后沿原协议回传。PR、commit hash、链接全部可选，不核验产物或补内部流程。其他实施活动全部留外部，真实模型联调待验证。见[人工交接说明](../../docs/zh_CN/workspace-bridge.md#可选外部实施label-external)。/ Optional external mode: retain enrollment and add `external`, copy requirements externally and wait internally. Authorized human completion is G4; original child/interface complete under existing return gates. PR/hash/links are optional notes without artifact verification or internal stages. Everything else stays external; live validation is pending. See the [English guide](../../docs/en_US/workspace-bridge.md#optional-external-implementation-label-external).

接口子任务统一由 `multica-create-issue` 的 task-scoped 分支处理；`interface-setup` 安装受管专用包与三份模板、增量绑定接口并刷新受管 Instructions，非受管同名 skill 不覆盖。宿主预检与运行期缺绑定即 BLOCKED；保留原有父子映射和执行派发，不套用宿主 `--no-start`。/ Interface child intake must use the portable skill branch. Setup provisions the owned package/templates, adds the interface binding and refreshes owned Instructions; unowned same-name skills block. Missing bindings hold preflight/runtime; retain mappings and bridge dispatch rather than host no-start semantics.

先在个人区建立两个不同的开发/修复 Squad，再从仓库根目录运行：/ Bootstrap two distinct development/fix Squads in the private workspace, then run from the repository root:

```sh
python scripts/multica-bridge/bridge.py interface-setup            # dry-run: read-only
python scripts/multica-bridge/bridge.py interface-setup --setup-mode run  # provision + save v2 config
python scripts/multica-bridge/bridge.py                                 # runtime preview
python scripts/multica-bridge/bridge.py once
python scripts/multica-bridge/bridge.py start
python scripts/multica-bridge/bridge.py status --output json
python scripts/multica-bridge/bridge.py stop
```

两区参数支持无人值守；默认当前成员，无需手查 Agent UUID。可选 `--development-squad` / `--fix-squad` / `--interface-name` / `--interface-agent` / `--runtime`；run 仅创建或复用含 `MULTICA_BRIDGE_INTERFACE_V1` 标记的受管私有接口，不覆盖重名无关 Agent 或自定义 runtime args；Codex 接口新建 / 空参数时写入并回读默认 custom_args，仅接受空参数或受管默认数组；其他非空参数保留并拒绝复用。/ Supply both workspace UUIDs for unattended setup. Use the current member without routine Agent UUID lookup; optional selectors choose routes, interface and runtime. Run creates/reuses only an owned interface and never overwrites unrelated same-name agents or custom runtime args; new/empty Codex interfaces receive verified custom_args defaults; accept only empty/managed arguments and refuse reuse without overwriting other nonempty values.

每轮和写前重新读取接口与建单技能，核验标记、权限、受管参数及固定 interface_runtime_id；旧 v2 可重跑 interface-setup 补齐 runtime 约束，原指纹和映射不变。/ Each cycle/write rereads the interface and intake package to verify ownership, permissions, managed arguments and pinned interface_runtime_id; reconfigure older v2 to add the runtime constraint without changing fingerprints/mappings.

配置见 [v2 example](./config.example.json)：固定 `agent_id` 为接口，`routes.development` 与 `routes.bug_fix` 各固定 Squad 和 Leader，没有顶层 `squad_id`。接口父任务始终不改派；恢复或创建唯一子任务后写 `bridge_route` / `bridge_child_id` / `bridge_route_reason`。桥接验证真实父子关系、工作区和所有权。`BRIDGE_UPDATE:` JSON 仅公开接口选择的问题/进度/阻塞，指定成员回复以引用任务数据转入；最终需选定子任务和父任务均 done 及接口作者 `BRIDGE_RESULT:`。保留 G0/G4、独立评审和验收。/ V2 fixes the interface and two allowed Squad/Leader routes. Keep parent ownership, recover one child and validate actual links and ownership. Transport only explicit interface feedback and configured member replies; final completion needs both child and parent done plus an interface result, with normal gates retained.

兼容配置子命令 `scripts/multica-bridge/bridge.py setup` 保留 v1 固定 Squad 和显式 `--agent` 直接模式、原指纹及 final-only 行为，不自动迁移。运行入口与 status JSON 公共结构兼容两版。/ Legacy setup preserves v1 fixed-squad and explicit direct-agent modes, fingerprints and final-only behavior without migration. Runtime commands and the public status JSON shape support both versions.

映射、事件写前持久化，评论使用稳定服务端幂等键；出站恢复先于入站，记录返回评论 ID 防回声。已知私有身份与 `mention://` 禁止公开，但不承诺识别所有秘密。损坏状态保留，不以删状态或改派抢回任务来恢复。配置/state/logs/真实证据必须 Git 忽略；不同配置不要覆盖同一源范围。/ Persist mappings/events before writes, use stable server idempotency, recover outbound before inbound and record returned IDs to prevent echoes. Reject known private identities and mention references without promising universal secret detection. Preserve corrupt state, never reclaim changed ownership, keep local data ignored and avoid overlapping configs.

为什么有效：Agent 负责私有分诊与澄清，Python 负责确定性传输、校验与去重；执行小队保留现有产物和门禁。常见失败：缺少修复 Squad、名称歧义、非受管接口、改动后的 Leader/父子关系、过早 done、错误摘要作者；这些情况应先修正身份/证据或人工核对映射。/ Why it works: private reasoning stays with the interface, deterministic transport stays in Python and Squads retain their artifact gates. Common failures include missing fix Squads, ambiguous names, unowned interfaces, changed identities/links, early completion and wrong result authors; fix the underlying evidence or reconcile mappings manually.

离线验证：/ Offline validation:

```sh
python -m unittest discover -s scripts/multica-bridge/tests -v
python -m unittest discover -s scripts/multica-sync/tests -v
```

2026-12-04 已完成 v2 开发与修复真实联调：正确分诊、不同角色实现/独立测试/评审、共享区验收回复、接口汇总及自动回传，主仓桥接 197 项测试通过。两次均验证唯一父子任务、唯一最终回传、成员回复无回声、重复单轮去重及专用后台停止。范围与证据见完整指南；真实身份仅保存在 Git 忽略的本地证据中。/ Real v2 development and fix integrations passed on 2026-12-04, including correct routing, distinct implementation/test/review roles, shared-source acceptance, interface aggregation and automatic return, with 197 bridge tests passing in main. Verify unique parents/children/final returns, member-reply echo prevention, repeat-cycle deduplication and dedicated-worker stop for both cases. See the guides for scope; keep real identities in ignored local evidence only.

完整配置、协议、恢复边界和既有验证范围见[中文指南](../../docs/zh_CN/workspace-bridge.md) / [English guide](../../docs/en_US/workspace-bridge.md)。
v2 `interface-setup --project <PROJECT_UUID>` 固定执行区 Project；统一 setup 自动传入已回读的绑定。父镜像和执行子任务必须在同一 Project，归属变化时停止写入。旧版不带 Project 的独立入口保持兼容；增加绑定仅允许已停止且无映射的 v2 配置。/ v2 interface-setup accepts an exact execution Project UUID; unified setup supplies its verified binding. Parent/child Project mismatches hold writes. Older standalone configs remain compatible; adding a binding requires a stopped v2 bridge without mappings.
