# Roadmap / 路线图

- [ ] 真实路径与人工决策接续回归：覆盖只读重开没有补传、夹具额外可变请求造成假阳性、无认证请求与缓存用户名的误判、环境先行、已披露 FAIL 后人工批准 Git 交付、合并后明确 Done、旧 BLOCKED 不重开，以及正常结果单路由 / 故障兜底的自然触发和纯回执成本。2026-12-13 一例复盘采得 113 个运行记录（106 completed、4 failed、3 cancelled），Leader 59 个，明确原生唤醒来源 13 个；首次运行至人工关闭约 6 小时 38 分钟，不等于模型活跃时长。平台 usage 统计 106 条计量、4 条缺报告，input 6,373,098、output 1,027,091、cache read 415,249,920，全部未计价，不能据费用字段 0 推断免费。人工批准后已真实合并并关闭，证明人工路径可执行；新模板的自动遵从、减少无效运行和实际费用收益尚未实测。/ Validate real-path and human-decision continuation: read-only reopening without backfill, false positives from added mutable fixture requests, unauthenticated-request / cached-name misclassification, environment-first checks, authorized Git delivery after disclosed FAIL, explicit Done after merge, stale BLOCKED without reopening, and natural firing / receipt cost of one normal-result route plus fault fallback. A retrospective on 2026-12-13 captured 113 run records (106 completed, 4 failed, 3 cancelled), 59 Leader records and 13 explicit native-wakeup provenances. First run to human closure was roughly 6h38m, not active model time. Platform usage reports 106 metered and 4 missing reports: input 6,373,098, output 1,027,091 and cache reads 415,249,920, all unpriced; a zero cost field establishes no free execution. Explicit human approval produced actual merge and closure, proving the human path is possible. Automatic compliance with the revised templates, fewer avoidable runs and actual cost savings remain unmeasured.

- [ ] 固定矩阵与返工预算完整验证：同 AC / 状态机修复族同时累计缺口计数和两轮 / 30 分钟上限；新根因有进展仍不能清零，存量单仅收尾在途返修及一次独立汇总，逐行证据复用、运行额度与停止后守卫 / 队列清理。2026-12-13 已同步当前小队及技能、回读真实任务的固定 M0–M7 矩阵、STOPPED_BLOCKED 和平台 blocked：关键私有验收环境不可用时没有启动额外复验组，新增实现额度 0，启用等待 0，最终提交保留。此例仅验证缺环境停止分支；自动到期、并发补充回执不重开、无额外付费和成本对照仍须独立留证，不把配置读回当省钱证明。/ Complete validation of fixed matrices and rework budgets: count per-gap failures and the two-round / 30-minute limit for the same AC / state-machine repair family together. Progress on new causes cannot reset the budget. Over-budget Issues finish only in-flight repair and one consolidated independent check, with row-level evidence reuse, run allowances and stopped-budget guard / queue cleanup. On 2026-12-13, the current Squad and skill were synchronized and a real task's frozen M0–M7 matrix, STOPPED_BLOCKED and platform blocked state were read back: missing essential private acceptance infrastructure prevented another verification group; new implementation allowance and enabled waits were zero, and the final revision was preserved. This validates only the missing-environment stop path. Expiry, concurrent receipts without reopening, absence of extra paid work and cost comparison still require independent evidence; configuration read-back does not prove savings.

- [ ] 交付后接续守卫完整实测：覆盖成员正常结束却无后继、评论落库但响应丢失、已送达却未触发、排队未启动、后继已接手后的规则交替、并行返修、重复事件、断连 / 调度迟到与截止升级。2026-12-13 首次观察到成员已交付、Issue 仍进行中、零活跃运行及零启用等待，经用户催办恢复原 Leader；这段只证明故障事实与人工恢复。随后已核对独立交接守卫自然触发并实际完成监督、准确唤醒来源、已有业务后继复用、一次性接手复核登记，以及下一阶段独立评审 / 测试的真实运行与守卫。未手动触发监督或重复派发来冒充自然通过；定时复核的准点执行、真正无人缺口接管及完整故障矩阵仍待验证。/ Live-test handoff continuity: members ending without successors, committed comments with lost responses, delivered results without triggers, unstarted queues, guard transfer after acknowledgment, parallel repairs, duplicate events, disconnection / late scheduling and expiry escalation. The first observation on 2026-12-13 found delivered work on an in-progress Issue with zero active runs and zero enabled waits; a user reminder resumed the original Leader. That segment proves only the failure and manual resumption. Subsequent evidence establishes natural triggering and completed independent supervision, exact wakeup provenance, reuse of an existing business successor, registration of one acknowledgment check, and actual next-stage review / test runs with guards. No manual supervision trigger or duplicate dispatch manufactured this result. Timely scheduled confirmation, actual unowned-gap takeover and the complete fault matrix remain unvalidated.

- [ ] 推进契约 10 倍试点：对同范围 / 门禁 / 模型 / 环境任务，分别验证无新输入运行数、重复上下文读取量降至基线 10% 以下，记录端到端耗时、人工催办、独立 AC、探针集成与终态清理；零基线记不适用。2026-12-13 只读复盘一例已完成宿主同步修复：21 次运行（18 completed、1 failed、2 cancelled），首次实现交回约 10 分钟，首次派发至完成约 12 小时，期间相邻运行有约 9 小时空档，后续明确纠正了跨仓库授权限制。空档原因不能全由时间戳推断；18 条非空 usage 原值相加为 input 1,797,704、output 219,852、cache read 139,112,576，另 3 条缺失，累计口径与账单未验证。现有证据支持流程缺口分析，不证明新契约或模型外探针已上线、无人监督通过或已达 10 倍。/ Pilot the progress contract with comparable scope / gates / model / environment: separately target runs without new input and repeated context reads at no more than 10% of baseline; record end-to-end time, human reminders, independent ACs, probe integration and terminal cleanup. Zero baselines are not applicable. A read-only retrospective on 2026-12-13 found 21 runs (18 completed, 1 failed, 2 cancelled) for a completed host-sync fix: first implementation returned in roughly 10 minutes, dispatch-to-completion took roughly 12 hours, and adjacent runs had a roughly 9-hour gap before an explicit cross-repository authorization correction. Timestamps alone cannot explain the whole gap. Summing 18 nonempty raw usage records gives input 1,797,704, output 219,852 and cache reads 139,112,576; 3 records lack usage, and cumulative semantics / billing remain unverified. This supports gap analysis, not live deployment of the new contract / probes outside the model, unattended acceptance or a proven 10x gain.

- [ ] 交付阻断与终态回写完整回归：部署失败 / 并发已有修复 / 旧运行禁止盲重跑、正常长命令与无语义进展区分、接管前检查点和权限、受保护 env 物化前排除、冷启动重载后原样复验、完成评论误唤醒来源去重、进程树与监听清理。真实案例已完成 dev 合入、部署与固定快照验收，观察到一次验证停滞由上层接管及完成评论冗余接续；该案例当时仅验证人工监督路径；后续独立宿主接管演练见下条，不宣称模板能消除首次模型唤醒。/ Complete delivery-recovery and terminal-receipt regression: failed deployments / concurrent upstream fixes / no blind old-run retries, legitimate long work versus missing semantic progress, checkpoint and access before takeover, env exclusions before materialization, unchanged checks after cold-start reload, completion-comment provenance deduplication and process-tree / listener cleanup. A real case completed dev merge, deployment and pinned acceptance, with supervised takeover and redundant completion runs observed. That case validated the supervised path only; see the separate later host takeover drill below. Templates do not eliminate initial model invocations.

- [x] 2026-12-13 小队内自包含接管有限实测：Leader 自行登记原生事件到期兜底，Tester 被自然唤醒、留证并登记一次性二次确认；确认后由 Tester 取消确切旧运行，复用已核验的排队接续，新 Leader 读取检查点并自动 Done。四个实际执行回合；两条额外纯回执队列未启动，分别由平台和当前 Leader 撤回。最终零规则 / 活动运行 / 故障进程，无宿主定时任务、手动 trigger 或宿主取消 / 重跑。首轮因迟到和故障自行结束而正确停止，保留为未通过的先例；独立 at 探针另通过。仅证明本人同机私有 Leader 的本路径，观察到分钟级调度迟到与回执队列，未证明零模型空转或 10 倍。/ Limited self-contained takeover validated on 2026-12-13: the Leader registered native event expiry; Tester woke naturally, saved evidence and registered one-time confirmation. Tester then cancelled the exact old run, reused a verified pending continuation, and the new Leader read its checkpoint and marked Done. Four turns actually executed; two extra pure-receipt queues never started and were withdrawn by the platform and current Leader respectively. Final rules / active runs / fault processes were zero, without an OS task, manual trigger or host cancellation / rerun. The first late drill correctly stopped after its fault ended and remains an unsuccessful attempt; a separate native at probe passed. This validates only the owned private same-host Leader path, with observed minute-scale lateness and receipt queues, not zero wasted model work or a 10x gain.

- [ ] 原生监督完整矩阵：登记前停滞、平台 / runtime 整体离线、监督者失去响应 / 容量耗尽、跨发起人权限、正常长命令持续进展、未知取消 / 接续响应及提前 completed 的无人缺口接续，仍须分别实测。不可将受控故障演练外推为全部业务无人验收；回执不可变规则尚不能证明平台零唤醒。/ Complete native-supervision fault matrix: stalls before registration, whole-platform / runtime outages, a stalled supervisor / exhausted capacity, cross-initiator access, legitimate long-work progress, unknown cancel / resume responses and unowned gaps after premature completion still need separate live validation. The controlled drill does not establish unattended business acceptance or zero platform invocations from immutable receipts.


- [ ] 验收闭环无人提醒接续矩阵：验证原作者 / 跨层返修交接、错误类型隔离草稿自助修正、额度等待、未知付费结果防重、同缺口与新根因计数、默认路径验证辅助撤除及 Git 权限分离。已根据真实案例补齐双语规则；案例在外部监督下通过真实本地验收，不代表新规则的完整无人监督矩阵已验证。/ Validate unattended acceptance continuation: original-author / cross-layer repair handoffs, autonomous correction of wrong-type isolated drafts, credit waits, uncertain paid-outcome deduplication, same-gap versus new-cause counters, removal of default-path verification helpers and separate Git permissions. Bilingual rules reflect a real case that passed local acceptance under external supervision; the full unattended matrix for the new rules remains unvalidated.

- [ ] 控制面断连恢复实测：覆盖读超时、写已落库但响应丢失、重复重跑、等待无法登记、权限 / 配额拒绝与到期清理。已观察原 Leader 因连接失败退出且无恢复等待，显式恢复后确认 FrontendDev 实际运行；当前 BugfixSquad 已定向更新并回读恢复规则。模板规则不等于平台级故障自动恢复已验证，案例已完成 dev 合入、部署及固定本地快照验收。/ Live-test control-plane recovery: read timeouts, committed writes with lost responses, repeated reruns, unavailable wait registration, permission / quota rejection and expiry cleanup. Observed an original Leader exit on connection failures without a recovery wait; explicit resumption produced an actually running FrontendDev. Updated and read back recovery rules on the current BugfixSquad. Template rules do not establish validated platform-level automatic outage recovery; the case completed dev merge, deployment and pinned local acceptance.

2026-12-12 恢复演练补充证据：独立测试单使用真实平台定时唤醒，首轮可控依赖 HTTP 503 后静默 checkin，第二轮 HTTP 200 后自动 Done 并禁用周期与截止等待；相同幂等键重发评论返回同一记录。另一测试单以两分钟加速截止进入预期 BLOCKED / expired，等待清理后由发起者独立核验并关闭演练，记录实际启动较计划晚约 175 秒。临时本机服务已关闭，测试等待均已禁用。此证据仅覆盖可控依赖、真实调度及到期处理，不证明完整 15 分钟到期、平台全断网、未知写入的所有故障组合或产品修复验收通过。/ Additional recovery drill evidence on 2026-12-12: isolated Issues used actual platform timers; the first controlled-dependency HTTP 503 check silently checked in, and the second HTTP 200 check automatically closed Done and disabled periodic/deadline waits. Replaying a comment with the same idempotency key returned the same record. A separate two-minute accelerated expiry reached expected BLOCKED / expired; the initiator independently verified cleanup and closed the drill, recording roughly 175 seconds of scheduling delay. The temporary local server is stopped and all drill waits are disabled. This covers controlled dependencies, actual scheduling and expiry handling, not full 15-minute expiry, complete platform outages, every uncertain-write failure combination or product acceptance.

- [ ] dev 部署后同步本地验收真实验证：通知先到但版本仍旧时按原期限转有界定时 / 截止兜底、登记回读与去重、线上部署 SHA 包含修复后 fetch、干净 dev 快进 / 脏目录隔离、同步后及执行前后 HEAD 严格相等、LOCAL_DEV_ACCEPTANCE 本地报告两层评审与非产出者真实 AC、线上继续合入不打断验收、取消 / 到期清理及 G4 闭环。当前仅更新双语模板与核对 CLI 能力，未配置线上小队或 Issue。/ Live-validate local acceptance after dev deployment: notification-before-revision fallback with the original deadline, bounded timers / deadline guards, read-back and deduplication, fetch after online deployed inclusion, clean-dev fast-forward / dirty-work isolation, exact HEAD equality after sync and before / after execution, LOCAL_DEV_ACCEPTANCE two-layer local report review and non-producer real ACs, uninterrupted acceptance during later online merges, cancellation / expiry cleanup and G4 closure. Currently only bilingual templates and CLI capability checks; no live Squad or Issue configuration.

- [ ] Intake 身份链路完整回归：对照人类创建 / Agent 创建旧单、所有者 / 非所有者发起、正常入队不追加提及、权限拒绝后一次幂等交接与重复恢复。上游 Squad 分配启动路径仍按 Issue 创建来源解析身份，本库只做保留权限边界的客户端兼容，不宣称已修复服务端。/ Complete the Intake lineage regression matrix: human-/agent-created old Issues, owner/non-owner initiators, silent normal enqueue, one idempotent handoff after denial and repeated recovery. The upstream Squad assignment enqueue path still resolves Issue provenance; this library provides client compatibility preserving permission boundaries, not a server-side fix.

2026-12-12 真实恢复验证：同一所有者发起、同一私有 Leader 的对照中，人类创建的旧单可直接派发，Agent 创建的旧单曾分配成功但启动被拒。更新现有 Intake 指令后，在原失败单显式重跑，观察到一条精确小队交接评论、`queued` 响应及 Leader 实际 `running`，其人类发起者和 Intake 来源链路保持正确。仅证明该恢复路径；非所有者拒绝、后续新单自动回退及重复恢复矩阵尚待验证，不等于产品 Bug 已修复。/ Live recovery validation on 2026-12-12 compared owner-triggered dispatch to the same private Leader: a human-created old Issue dispatched directly, while an agent-created old Issue had assigned successfully but failed to enqueue. After updating existing Intake instructions, an explicit rerun on the failed Issue produced one exact Squad mention, a queued outcome and an actually running Leader with correct human originator and Intake lineage. This establishes that recovery path only; non-owner denial, automatic fallback on future assignments and repeated recovery still need validation. It does not establish a product Bug fix.

- [ ] `cleanup` Autopilot 清理真实验证：创建清单与 bot 创建依据、先删自动化再归档 bots / groups、无关引用 / 共享保护、触发器并发变化和断点续清。当前仅离线与原生 CLI 隔离 API 验证，未执行线上清理。/ Validate Autopilot cleanup in a real workspace: receipts and bot-creation evidence, automation-first deletion, unrelated-reference/shared-access protection, concurrent trigger changes and partial recovery. Current evidence is offline/native-CLI loopback only; no live cleanup performed.

- [ ] 初始化性能实测：在同一工作区、资源、模板版本与网络条件下比较重复 setup 的分阶段耗时，核对有界只读并发、无变化时零资源写入与异常阻断；离线回归不作为真实端到端提速证据。/ Measure repeated setup phase durations with matching workspace, resources, template revision and network conditions; verify bounded read concurrency, zero resource writes for unchanged state and failure handling. Offline regressions do not establish live end-to-end speedups.

- [ ] 单工作区直接建队与 `<登录用户>[<机器名>]-` 前缀命名真实验证：在团队工作区中验证多成员同区共建（前缀隔离、互不覆盖）、`multica-create-issue` 直接分配本人前缀小队，以及 `--cleanup` 仅清理本人前缀资源而不触碰其他成员的 bots/Squad。离线与隔离回归不替代真实工作区验收。/ Validate direct single-workspace Squad/bot creation with `<user>[<host>]-` prefixes in a shared workspace (collision-free multi-member coexistence, direct `multica-create-issue` assignment to your prefixed Squad, and `--cleanup` scoped only to your prefix). Offline/isolated regressions do not establish live workspace acceptance.

- [ ] 默认短流程成本对照：记录可比任务的总历时、人工/环境等待、Agent 活跃时长、运行/交接次数、输入/输出 Token 和返工；以耗时及 Token 各降低 50% 为目标，同时核对 AC 与独立验证质量。环境等待单独列出，缺用量数据不估算为已达标；尚未实测。/ Compare default short-flow cost on comparable tasks: elapsed time, human/environment waits, active agent time, runs/handoffs, input/output tokens and rework. Target 50% less time and tokens while preserving ACs and independent verification quality. Separate waiting time; do not claim savings without usage measurements. Not yet live-validated.

## 当前状态 / Current state

当前条目版本见 [CHANGELOG](./CHANGELOG.md)；`v0.1` 是待验证的里程碑，不是当前已发布版本。数量以共享模板和 `starter_names.py` 为准，初始化完成不代表真实交付验证通过。/ See CHANGELOG for the current entry version. `v0.1` is a validation milestone, not the current released version. Counts follow shared templates and `starter_names.py`; setup completion does not establish live delivery validation.

2026-12-05 已在真实服务核对宿主清单的 32 位 UUID 请求与原值轮询，读取 8 项 provider/universal 范围内技能；该观察不证明仓库 / 插件技能全量覆盖或实际任务隔离，宿主初始化 skill 与业务执行验证仍保持原有实验性边界。/ Live service validation on 2026-12-05 confirmed compact UUID requests and exact-key polling, observing eight provider/universal skills without establishing repository/plugin coverage, actual-task isolation or broader onboarding maturity.

```text
Shared templates
├── 29 Skills / language (host skills excluded)
├── 15 Squad roles + 1 personal Intake role / language
├── 3 Starters, each with squad.md / issue.md / README.md
└── 2 experimental host skills: multica-setup / multica-create-issue
```

| Starter | 默认小队名 / Default Squad | 角色数（含 Leader）/ Roles including Leader |
| --- | --- | --- |
| `software-development` | `DevSquad` | 9 |
| `software-development-reviewed` | `DevReviewSquad` | 15 |
| `bug-fix` | `BugfixSquad` | 5 |

统一入口默认建立开发队与修复队；独立 `launch.py` 每次选择一个 Starter。`bootstrap_squad.py` 不带 `--starter` 则原样使用配置，内置示例仍为 15 人评审版；不要将它当作统一入口的默认配置。/ Unified setup installs development and fix Squads; standalone launch selects one Starter. Bootstrap without `--starter` uses its configuration unchanged; the bundled example remains the 15-role reviewed workflow and is not the unified-entry default.

## 内部版回流迁移记录 / Internal-edition back-migration record

> 本仓库与一份内部版（CORP）同源分叉。下表保留迁移批次背景，现有能力与名称以当前模板索引为准，剩余英文资源差异见下方待办；表内旧名称仅为历史记录。/ This table records migration batches from the internal fork. Current capabilities and names follow the template inventory; remaining English asset gaps are tracked below. Old names in this table are historical only.

| 批次 | 内容 | i18n |
| --- | --- | --- |
| **B1** | 5 篇方法论文档（`FLOW` / `role-skills-architecture` / `test-automation-in-repo` / `multi-repo-and-issue-links` / `platform-collaboration`）+ `templates/<lang>/MULTICA.md` | 双语同步 |
| **B2** | 新增 9 个 skill：`multica-backend-impl`、`multica-frontend-impl`、`multica-test-orchestration`、`multica-test-t1-design`、`multica-test-t2-coverage`、`multica-test-t3-ui-automation`、`multica-test-t3-api-automation`、`multica-platform-apifox`、`multica-platform-figma` | zh_CN 先行 |
| **B3** | 升级现有 skill（6 个 `multica-review-*`、`multica-technical-design`、`multica-pm-requirement-spec`、3 个 `multica-artifact-*-sync`、`multica-platform-jira` / `-confluence` 脚本增强、`multica-manage-skills`） | zh_CN 先行 |
| **B4** | agents / squad 同步；移除被取代的 `multica-test-design` / `multica-test-automation` / `multica-artifact-test-sync`；README / AGENTS / CHANGELOG 收尾 | 双语同步 |

### 迁移红线 / Migration red lines

- 不引入内部域名 / IP / 账号体系变量，一律占位化 / no internal hosts, IPs, or account-system env vars — placeholders only
- 不迁移绑定公司内部系统的实现（`multica-design-ui-impl` 的内部设计系统、`multica-platform-knowledge-base` 的内网 Bridge、`import_to_jira.py` 的内部测试管理工具）/ skip company-coupled implementations
- 保留公开版既有 skill 名，只做内容升级、不做重命名 / keep public skill names; upgrade in place, no renames
- Skill 英文版可滞后，但 `docs/` 与根目录文档必须中英同步 / skill `en_US` may lag, but `docs/` and root docs stay in sync

## 近期 / Near term

- [ ] 可控配置真实复测：已完成本人自动化纯回执 metadata 规则与 runtime 并发上限的配置回读，原单已有回执写入 metadata 后未观察到新增运行；仍需下一轮真实巡检确认不追加纯回执评论、业务决定仍送达、相同配额失败不重复主动派发，并比较限流前后排队与总历时。不为验证额外触发模型任务；本次写入检查不代表长期零唤醒或服务端重试 / 计量已修复。/ Validate available configuration on the next ordinary patrol: owned automation receipt metadata rules and a runtime concurrency cap have been read back, with no new run observed after copying existing receipt references to metadata. Confirm no pure-receipt comments, preserved delivery of decisions, no repeated proactive dispatch on unchanged quota failures, and compare queueing/elapsed time. Do not invoke extra model tasks solely for validation; a write check does not prove permanent zero wakeups or fixed server retry/metering.

- [ ] 2026-12-10 长任务优化真实复测：保留独立验证与必需 CI，对照同范围 / 模型 / 环境的跨端 Bug，检查浏览器脚本分阶段恢复、相同阻塞两次修正上限、15 分钟检查点和配额恢复；平台另需验证同步回执在模型调用前过滤、429 退避、清理 worktree 后检查点保留与失败运行 usage 是否为累计快照。模板检查及在线指令回读不代表已证明节省比例。/ Validate long-task controls on comparable cross-end bugs with unchanged independent verification and required CI: staged browser recovery, two corrections per blocker, 15-minute checkpoints and quota recovery. Separately validate platform pre-model sync-receipt filtering, 429 backoff, checkpoint survival after worktree cleanup and whether failed-run usage is cumulative. Template checks and live instruction read-back do not prove savings.

- [x] 2026-12-09 优化后无代码复测：相同需求正文、产品版本、小队和模型，完整交付及独立验收通过；4 次运行且无接入评论引起的 Leader 空转，源 / 镜像 done、映射 synced，回执 / 摘要各一次。端到端 542 秒（首轮 585 秒），模型区间 295 秒（首轮 336 秒）；输入 175,970、输出 13,746、缓存读 1,613,952、缓存写 0 token，分别较首轮减少 8.84%、13.24%、21.60%（缓存写不变）。复测保留一次网络失败与原单恢复；两轮各一例，含不同恢复 / 缓存 / 执行波动，只记录观察差异，不声称稳定因果收益；无代码结论不外推至业务实现 / PR / 部署，宿主助手用量未知。下条保留首轮基线及当时未复测的状态。/ Post-optimization no-code run on 2026-12-09 used identical request text, product revision, Squad and model and passed full delivery/independent acceptance: four runs, no intake-comment Leader wake-up, source/mirror done, mapping synced and one receipt/summary. End-to-end elapsed time was 542 seconds versus 585; the model interval was 295 versus 336. Raw usage was 175,970 input, 13,746 output, 1,613,952 cache-read and zero cache-write tokens, reductions of 8.84%, 13.24% and 21.60%, with cache writes unchanged. Preserve the transient network failure and same-Issue recovery. One sample per version with differing recovery/cache/execution variation records an observation, not stable causal savings; no-code results do not validate business changes, PRs or deployment, and host-assistant usage is unknown. The following item preserves the initial baseline and its then-unverified comparison status.

- [x] 2026-12-09 真实共享区无代码交付基线：唯一无父子关系镜像，经接入、单一执行者、Leader 独立 PASS、自动 G4 和最终回传，源 / 镜像 done、映射 synced；源侧零模型运行，回执与最终摘要各一次。创建至源完成 585 秒，首轮模型开始至最后一轮结束 336 秒；5 次私有运行（含 1 次接入评论引起的 8 秒空转），平台字段合计输入 193,031、输出 15,843、缓存读 2,058,624、缓存写 0 token，不含宿主助手消耗。修复建单末尾换行误判，移除写入边界重复身份查询，并同步派发后不再通知的双语接入规则到受管接入角色 / 技能。只验证无代码协议链路，未验证业务实现、PR、部署或优化后的可比 A/B，不声称整体节省比例。/ Live shared-workspace no-code baseline on 2026-12-09: one parentless/childless mirror passed intake, one executor, independent Leader PASS, automatic G4 and final return; source/mirror done and mapping synced, zero source model runs and one receipt/final summary each. Creation-to-source completion took 585 seconds; first model start to last completion took 336 seconds. Five private runs included one 8-second redundant intake-comment wake-up; raw platform totals were 193,031 input, 15,843 output, 2,058,624 cache-read and zero cache-write tokens, excluding host-assistant usage. Fix terminal-newline intake conflicts, remove duplicate identity reads at write boundaries and synchronize bilingual no-post-dispatch-notification rules to the owned intake role/skill. Validates the no-code protocol only, not business implementation, PRs, deployment or comparable post-optimization A/B savings.

- [ ] 真实验证默认短流程：普通功能、单端 Bug、跨端接口变化及高风险升级，确认独立验证、G0/G4、reviewed 两层门禁无回退；同类任务记录实际唤起次数、输入 / 输出 token、耗时与返工率，建立基线后再声称节省比例。角色池数量保持不变，不等于每单全员执行。/ Validate the short default flow on ordinary features, single-end bugs, cross-end API changes and high-risk escalation, retaining independent verification, G0/G4 and reviewed two-layer gates. Measure actual dispatches, input/output tokens, elapsed time and rework on comparable tasks before claiming savings; roster sizes remain capability pools.

- [ ] 真实验证简短标题推断与最少澄清：明确异常修复、缺少关键业务决定及只读调查，确认事实 / 推断分离、不重复提问且保留 G0/G4；附件安装与文本断言不替代真实模型行为验收 / validate live short-title inference/minimal clarification, clear failures, essential business decisions and bounded investigation, with explicit evidence and human gates; package/text checks do not establish model behavior

- [ ] 在真实目标工作区验证 Project 创建 / 手工项目复用、GitHub / 本地多仓关联与未知写入恢复；隔离回归不替代实际模型调用与 G0/G4 验收 / validate live Project provisioning/manual reuse, GitHub/local multi-repository resources and uncertain-write recovery; offline regressions do not establish model execution or human acceptance

- [ ] 真实 coding agent 引导验证认证与设置分离：终端 `--mode auth` 仅隐藏输入 Token 后退出，`--mode discover` 查询候选，工作区 / runtime / 前缀等选择留在对话内，由宿主以 `--non-interactive` 执行；离线回归不替代真实 skill 接入 / validate live coding-agent guidance with auth-only masked terminal input, read-only candidate discovery, in-chat workspace/runtime/prefix choices and host-executed noninteractive setup; offline regressions do not establish live skill onboarding

- [ ] 在真实旧配置上验证全部本地数据迁移到根目录 `.cache/`：连接配置、创建记录、建单进度、只读预览、活动操作阻塞、冲突保护与新旧配置重置；离线与隔离终端回归不替代真实环境迁移验收 / validate moving all local connection configuration, creation receipts and intake progress into root .cache on real older setups, with read-only preview, active-operation blocking, conflict protection and both-location reset; isolated regressions do not establish live migration acceptance

- [ ] 真实目标工作区验证 `multica-setup` 的 `cleanup` / `cleancache`：新建归属、本前缀旧资源候选恢复、跨成员隔离、无关引用保护、归档 / 删除回读与失败恢复，以及本地凭据 / 配置重置与首次配置重入。已提供自动核验、进程锁保护和隔离测试；离线与原生 CLI 隔离 API 证据不替代真实工作区验收 / validate cleanup/cleancache in a real workspace, including creation/scoped-legacy candidate recovery, cross-member isolation, unrelated-reference protection, archive/delete read-back and failure recovery, local credential/config reset and fresh setup reentry; automatic corroboration, process locks and isolated tests do not establish live acceptance


已勾选条目保留交付当时的范围与测试数量，不表示当前总量；现状以上方状态表及最新检查为准。/ Completed items retain their delivery-time scope and test counts, not current totals; use the state table above and current checks for present behavior.

- [x] 补齐英文技能附件与翻译：2026-12-08 为 10 个技能补入 79 个缺失文件，翻译 27 份既有中文参考文档及新增说明/模板；两种语言 29 个技能包的全部附件路径对应，非 Markdown 文件字节一致。文档校验覆盖缺附件、机器文件漂移和英文正文漏译；精确口令/枚举保留协议原值。仅完成资源与离线验证，不代表真实平台验收。/ Complete English skill assets and translations: add 79 missing files across 10 skills and translate 27 existing Chinese reference documents plus new guides/templates. All 29 packages have matching asset paths and byte-identical non-Markdown files. Checks reject missing assets, machine-file drift and untranslated prose while preserving protocol literals. Resource/offline validation does not establish live platform acceptance.

- [ ] 实验性宿主 skill `multica-create-issue` 的真实建单验证：自然语言功能 / Bug、最少必要提问、普通 / 评审 / 修复队路由、创建结果未知后的恢复、并发接手保护，以及带前缀小队分配与真实小队派发的证据区分。已提供中英文指令、配套脚本和隔离测试；真实模型 / 工作区未验证前不纳入默认小队绑定 / validate natural-language feature/Bug intake, minimal questions, regular/reviewed/fix routing, uncertain creation recovery, concurrent-owner protection and prefixed Squad assignment versus actual Squad dispatch; bilingual instructions/helper and isolated tests exist, with default Squad binding deferred until real validation

- [x] 提供独立的 [GET-STARTED 中文版](./GET-STARTED.md)与[英文版](./GET-STARTED.en.md)，说明宿主 skills 的调用与必要人类步骤；真实接入验证仍单独跟踪 / provide separate Chinese and English guides to invoking host skills and required human actions; real onboarding validation remains separate

- [ ] 实验性宿主引导 skill `multica-setup` 的真实接入验证：单仓 / 多仓、探测器未识别的配置、缺认证 / 非终端、失败恢复与完整上下文零提问重跑；已提供中英文指令，验证前不纳入产品小队或宣称 Copy. Paste. Run. / Validate the experimental host onboarding skill on real single/multi-repo setup, detector gaps, missing auth/nonterminal operation, failure recovery and prompt-free complete repeats; bilingual instructions exist, but promotion into product Squads or proven Copy. Paste. Run. awaits evidence.

- [x] 默认初始化统一补齐必需项目事实与宿主只读预检：按项目标识发现多种目录布局，只询问无法确定的必需项；保留全部 Codex 技能及日常配置，分层报告证据并保留人工 G0/G4 / integrate manifest-driven required-context completion and read-only host preflight, preserve all Codex skills/configuration, and keep evidence distinctions and human G0/G4

- [x] 统一入口终端默认中文、output-lang独立选择语言，分阶段和窄终端排版；定位原生CLI认证失败，提供脱敏分类诊断与终端原位重输Token恢复 / localized readable console independent of template language, safe native failure categories and in-place masked token recovery

- [x] 项目初始化采用建议确认与编号引导，未知事实保留 PENDING 不妨碍先建队，重复运行不反复提问；开工前通过统一入口完善，避免用户填写内部字段或编造测试配置 / recommendation-based onboarding and numbered completion defer unknowns without blocking initial Squad setup, preserve prompt-free repeats and require execution facts before real work

- [x] 统一入口交互提问解释用途并给出示例、缺省 / 回车 / N/A 规则；`--help` 完整说明参数、实际缺省和缓存回退，并提供命令示例及字段参考 / explain interactive inputs with examples and default/Enter/N/A rules; provide complete option meanings, effective defaults/cache fallbacks, commands and field reference in help

- [x] macOS ARM64 真实验证：100 项初始化及 164 项桥接测试通过，官方 CLI 与隔离 API 的真实终端首次配置 / 零输入重跑通过；修复目录别名误报，保留手动工作流与双语证据说明 / actual macOS ARM64 regression and native-CLI cold/repeat terminal acceptance passed; fix ancestor-alias containment errors and retain the manual workflow and bilingual evidence guide ([validation](docs/en_US/onboarding-validation.md))

- [x] 统一入口与建队、登录辅助迁为跨平台 Python，直接复用项目与桥接 Python CLI；无需 PowerShell，保持首次交互补齐、缓存重跑与配置/状态兼容，同步双语文档和跨平台离线测试 / migrate unified onboarding and bootstrap/login helpers to Python, reuse project/bridge CLIs without PowerShell, preserve terminal completion, cached repeats and config/state compatibility, with bilingual docs and portable offline tests

- [x] 统一入口交互补齐 `MULTICA.md` 未知字段并保存，已知事实与用户说明保留，可选项集中声明不适用，完整上下文重复运行零提问；预览与无人值守缺项保持无写入 / complete unknown project facts through terminal prompts, preserve declared context and notes, group optional N/A choices and reuse complete files without questions; keep preview and incomplete unattended paths write-free

- [x] 快速上手仅说明当前统一入口用法，移除旧步骤对照与旧分步参考，详细辅助脚本说明通过专门文档链接访问 / keep quick starts focused on current unified usage, removing legacy comparisons and step references in favor of detailed guide links

- [x] 根目录只保留统一 Python 入口 `multica-setup.py`，其余辅助脚本进入 `scripts/`，同步调用链、测试夹具和双语高级参考；保持本地配置与桥接状态路径 / keep one root Python entry point, relocate helpers under scripts and align invocations, fixtures and bilingual references without moving config/state

- [x] 快速上手逐步自动化：统一入口发现工具、复用认证与目标选择、串联双队和产品初始化、接口配置、桥接启停与本人任务接入；默认只读，不把进程在线视为模型授权/工作区监视/宿主隔离通过 / unified onboarding, cached auth/selection, Squad and repo setup, interface, lifecycle and explicit task enrollment; read-only by default, with execution capabilities still unverified

- [x] Step 5 项目初始化脚本：只读探测与缺失 `MULTICA.md` 草稿创建，保留已有文件，报告选定平台与实际宿主的待核验项；本地检查不替代平台连通性、技能隔离或业务验收 / Step 5 project setup with read-only inspection, create-only context drafts and platform/host gaps; static checks do not establish connectivity, skill isolation or acceptance

- [x] 统一默认与推荐 Starter 为 `software-development`，同步双语入口、快速上手与桥接示例；专职评审版按需显式选择 / align the default and recommended Starter as `software-development` across bilingual entry points, quick start and bridge examples; dedicated review is an explicit option

- [x] 脚本分步快速上手：登录、一次性 API 配置、自动建队、可选 Codex 参数与后台桥接，附双语检查与排障 / bilingual script quick start covering login, one-time API settings, bootstrap, optional Codex arguments and background bridging, with checks and troubleshooting (QUICK-START.md / QUICK-START.en.md)

- [x] 独立跨工作区桥接入口：只读配置、预览、单次/持续/后台、显式公开摘要回传与离线恢复测试 / separate workspace bridge with read-only setup, preview, once/polling/background, explicit public results and offline recovery tests
- [ ] 真实业务需求交付试点：跨端接口、CI/CD部署和人类业务验收；本地CLI小功能按范围将这些阶段标为N/A / business-delivery pilot with cross-service contracts, CI/CD deployment and human business acceptance; those stages were N/A for the local CLI feature
- [x] 启动脚本按 Starter 同步选择小队指令和 9 / 15 / 5 人成员组合 / launcher selects matching instructions and 9 / 15 / 5-agent squads by Starter
- [x] 默认示例配置对齐专职评审指令与 15 人名单 / align the default example's reviewed instructions with its 15-agent roster
- [x] 建队直接设置新建 / 空参数 Codex Agent 的 custom_args 并回读；保留非空自定义参数与其他 Agent，不再依赖 --agent 开关或工作区批量覆盖 / bootstrap directly writes and verifies new/empty target Codex custom_args while preserving nonempty values and unrelated Agents; no flag or workspace sweep needed
- [x] 启动入口复用 CLI 默认工作区，建队与参数设置使用同一 UUID / reuse the current CLI workspace consistently across bootstrap and argument setup
- [x] 按 Starter 使用英文小队名 `DevSquad` / `DevReviewSquad` / `BugfixSquad`，不再自动追加 Starter 后缀，仅按当前名称创建或复用 / use English Starter display names without automatic Starter suffixes and create or reuse by current names only
- [x] Starter-first 结构：`templates/` 为唯一入口 / Starter-first structure with `templates/` as the only entry
- [x] Bug Fix Starter（跳过 Architect 的最小组合示范）/ minimal combo that skips Architect
- [x] 前后端拆分 + 条件路由（任意角色可缺失，Issue 声明「涉及端」）/ frontend/backend split with conditional routing
- [x] 国际化布局：README 双语切换 + `templates/`、`docs/` 按 `zh_CN/` / `en_US/` 双目录存放 / i18n layout with bilingual README and zh_CN/en_US template trees
- [ ] 产品流程编排验证：完整流程 / 无设计 / 无前端 / 无后端 四种小队跑真实需求 / validate four squad variants on real requirements
- [ ] Technical Research Starter（Researcher → Leader 判门（multica-verification skill）→ Human）
- [ ] 更多技术栈验证命令对照表（Java、Rust、monorepo）/ more stack-specific verification command tables
- [ ] 填好假数据的真实试点复盘示例 / real pilot retro example with sample data

## 更远 / Later

- [ ] 更多真实案例与社区反馈 / more real cases and community feedback
- [ ] 模型适配指南（弱模型 vs 强推理模型的分工建议）/ model-fit guide (weak vs strong models)
- [ ] 可选 Multica Skill 包发布到 Skill Registry / optional Skill pack on the Skill Registry

## 什么时候才算 Stable / When is it Stable

不是模板写完了，而是**不同项目、不同 Agent、不同模型跑过足够多真实 Issue**。
Not "templates are written," but enough real Issues run across different projects, agents, and models.

## 与相关项目的关系 / Relationship to related projects

- 与 **oh-my-multica**（确定性交付 Loop / DAG）互补 / complements oh-my-multica (deterministic delivery Loop / DAG)
- 与 **multica-agent-workflow-template**（Agent 数量与 Skill 路由设计）互补 / complements multica-agent-workflow-template (agent count & skill routing design)
- 本仓库聚焦：Squad Instructions、门禁约定、Starter 模板、团队推广 / this repo focuses on Squad Instructions, gate conventions, Starter templates, and team rollout

## 非目标 / Non-goals

- 不在本仓库内构建编排引擎 / no orchestration engine inside this repo
- 不绑定单一 CLI 或模型供应商 / no single CLI or model-vendor lock-in
