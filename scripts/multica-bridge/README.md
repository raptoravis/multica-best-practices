# 工作区接口桥接 / Workspace interface bridge

首次推荐从根目录运行 `.\multica-setup.ps1 -Mode run -Bridge`，一次完成工具发现、共享认证、两区选择、开发/修复建队、产品初始化与接口配置；之后用统一 `-Mode status|start|stop`，用 `-Mode opt-in -Issue '<TEAM-ISSUE-ID>'` 接入本人活动任务。默认不启动服务、不改任务状态、不证明 runtime 监视或技能隔离。见[统一快速上手](../../quick-start.md#推荐统一入口)。以下为独立桥接入口参考。/ Prefer unified onboarding for discovery, shared auth, workspace selection, both Squads, product context and interface setup. Lifecycle and guarded task opt-in share the entry point; services are explicit, task status is preserved and actual runtime verification remains required. See the [English quick start](../../quick-start.en.md#recommended-unified-setup); standalone bridge commands remain below.

推荐流程：团队任务快照 → 个人区固定接口 Agent 父任务 → 开发或修复 Squad 执行子任务 → 显式公开反馈。Python 3.9+，仅标准库；复用已登录的原生 Multica CLI 0.14.0。/ Recommended flow: opted-in team snapshot → fixed private interface parent → development or fix Squad child → explicit public feedback. Python 3.9+, stdlib only; reuse authenticated native Multica CLI 0.14.0.

先在个人区建立两个不同的开发/修复 Squad，再从仓库根目录运行：/ Bootstrap two distinct development/fix Squads in the private workspace, then run from the repository root:

```powershell
.\scripts\multica-bridge\multica-interface-setup.ps1 -Interactive            # dry-run: read-only
.\scripts\multica-bridge\multica-interface-setup.ps1 -Interactive -Mode run  # provision + save v2 config
.\scripts\multica-bridge\multica-bridge.ps1                                 # runtime preview
.\scripts\multica-bridge\multica-bridge.ps1 -Mode once
.\scripts\multica-bridge\multica-bridge.ps1 -Mode start
.\scripts\multica-bridge\multica-bridge.ps1 -Mode status -Output json
.\scripts\multica-bridge\multica-bridge.ps1 -Mode stop
```

两区参数支持无人值守；默认当前成员，无需手查 Agent UUID。可选 `-DevelopmentSquad` / `-FixSquad` / `-InterfaceName` / `-InterfaceAgent` / `-Runtime`；run 仅创建或复用含 `MULTICA_BRIDGE_INTERFACE_V1` 标记的受管私有接口，不覆盖重名无关 Agent 或自定义 runtime args；仅按完整指南保留规范的禁用技能参数。/ Supply both workspace UUIDs for unattended setup. Use the current member without routine Agent UUID lookup; optional selectors choose routes, interface and runtime. Run creates/reuses only an owned interface and never overwrites unrelated same-name agents or custom runtime args; only the documented canonical skill-disabling form can be retained.

配置见 [v2 example](./config.example.json)：固定 `agent_id` 为接口，`routes.development` 与 `routes.bug_fix` 各固定 Squad 和 Leader，没有顶层 `squad_id`。接口父任务始终不改派；恢复或创建唯一子任务后写 `bridge_route` / `bridge_child_id` / `bridge_route_reason`。桥接验证真实父子关系、工作区和所有权。`BRIDGE_UPDATE:` JSON 仅公开接口选择的问题/进度/阻塞，指定成员回复以引用任务数据转入；最终需选定子任务和父任务均 done 及接口作者 `BRIDGE_RESULT:`。保留 G0/G4、独立评审和验收。/ V2 fixes the interface and two allowed Squad/Leader routes. Keep parent ownership, recover one child and validate actual links and ownership. Transport only explicit interface feedback and configured member replies; final completion needs both child and parent done plus an interface result, with normal gates retained.

旧根入口 `scripts/multica-bridge/multica-bridge-setup.ps1` 保留 v1 固定 Squad 和显式 `-Agent` 直接模式、原指纹及 final-only 行为，不自动迁移。运行入口与 status JSON 公共结构兼容两版。/ Legacy setup preserves v1 fixed-Squad and explicit direct-agent modes, fingerprints and final-only behavior without migration. Runtime commands and the public status JSON shape support both versions.

映射、事件写前持久化，评论使用稳定服务端幂等键；出站恢复先于入站，记录返回评论 ID 防回声。已知私有身份与 `mention://` 禁止公开，但不承诺识别所有秘密。损坏状态保留，不以删状态或改派抢回任务来恢复。配置/state/logs/真实证据必须 Git 忽略；不同配置不要覆盖同一源范围。/ Persist mappings/events before writes, use stable server idempotency, recover outbound before inbound and record returned IDs to prevent echoes. Reject known private identities and mention references without promising universal secret detection. Preserve corrupt state, never reclaim changed ownership, keep local data ignored and avoid overlapping configs.

为什么有效：Agent 负责私有分诊与澄清，Python 负责确定性传输、校验与去重；执行小队保留现有产物和门禁。常见失败：缺少修复 Squad、名称歧义、非受管接口、改动后的 Leader/父子关系、过早 done、错误摘要作者；这些情况应先修正身份/证据或人工核对映射。/ Why it works: private reasoning stays with the interface, deterministic transport stays in Python and Squads retain their artifact gates. Common failures include missing fix Squads, ambiguous names, unowned interfaces, changed identities/links, early completion and wrong result authors; fix the underlying evidence or reconcile mappings manually.

离线验证：/ Offline validation:

```powershell
python -m unittest discover -s scripts/multica-bridge/tests -v
python -m unittest discover -s scripts/multica-sync/tests -v
```

2026-12-04 已完成 v2 开发与修复真实联调：正确分诊、不同角色实现/独立测试/评审、共享区验收回复、接口汇总及自动回传，主仓桥接 197 项测试通过。两次均验证唯一父子任务、唯一最终回传、成员回复无回声、重复单轮去重及专用后台停止。范围与证据见完整指南；真实身份仅保存在 Git 忽略的本地证据中。/ Real v2 development and fix integrations passed on 2026-12-04, including correct routing, distinct implementation/test/review roles, shared-source acceptance, interface aggregation and automatic return, with 197 bridge tests passing in main. Verify unique parents/children/final returns, member-reply echo prevention, repeat-cycle deduplication and dedicated-worker stop for both cases. See the guides for scope; keep real identities in ignored local evidence only.

完整配置、协议、恢复边界和既有验证范围见[中文指南](../../docs/zh_CN/workspace-bridge.md) / [English guide](../../docs/en_US/workspace-bridge.md)。
