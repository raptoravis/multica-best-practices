# Changelog / 更新日志

All notable changes to this project will be documented in this file.
本文件记录本项目的所有重要变更。新条目采用中英结合写法（Chinese-first, English alongside）。

## v0.0.175 - 2026-12-13 · 真实路径、人工裁决与低唤醒接续 / Real paths, human decisions and fewer wakeups

### Changed / 变更

- 首次派发前检查固定环境和实际认证方式，矩阵记录真实调用方法、关键头及副作用归属；失败后恢复必须沿产品会发出的请求核验，额外可变 GET 不能代替只读重开。/ Check pinned environment and actual authentication before first dispatch; matrices record actual methods, significant headers and side-effect ownership. Verify recovery through product requests, not an extra mutable GET standing in for read-only reopening.
- 分列技术证据、人工验收 / 关闭、逐操作授权和真实交付。用户接受已披露缺口并授权交付后，不再以同一 G2 FAIL 或旧返修预算拒绝；保留 FAIL 和远端硬门禁，明确 Done 用 --no-start 回写读回，历史 BLOCKED 不重开终态。/ Separate technical evidence, human acceptance / closure, per-operation authority and actual delivery. After explicit acceptance of disclosed gaps and delivery authorization, do not refuse for the same G2 FAIL or old repair budget. Preserve FAIL and remote hard gates; apply and read back explicit Done with --no-start, without reopening from stale BLOCKED.
- 正常结果单一路由，独立监督默认故障事件及一次性超时，不对正常 completed 复制监督运行；控制回执计预算，检查点保留当前事实和历史指针，超限写入改用稳定附件。压缩 Leader / Starter 重复公共指令，完整协议集中于验证技能参考；静态字符减少不等于实际 token 或费用收益，低唤醒路由仍待自然触发实测。/ Use one normal-result route and independent failure / one-time timeout supervision without duplicating normal completed handling. Count control receipts in budgets; keep current checkpoint facts and history pointers, using stable attachments on size limits. Shorten repeated Leader / Starter guidance while retaining full protocols in verification references. Fewer static characters establish no token / cost savings, and the lower-invocation route still needs natural-trigger validation.
- 已定向更新并全文回读当前 Squad、Leader、Tester 及验证技能，保留模型、runtime、权限和并发设置；已完成任务仍为 Done，零活动运行和启用等待。双语文档检查及 14 项既有离线回归通过；未启动业务或探针模型演练，不能把配置生效当作新策略的无人执行或成本收益已证明。/ Updated and fully read back the current Squad, Leader, Tester and verification skill while preserving model, runtime, access and concurrency settings. The completed Issue remains Done with no active runs or enabled waits. Bilingual documentation checks and 14 existing offline regressions passed. No business or model-probe drill was started; configuration rollout proves no unattended behavior or cost gain for the revised policy.

## v0.0.174 - 2026-12-13 · 固定矩阵与返工预算 / Fixed matrix and rework budget

### Changed / 变更

- 双语同步 Leader、Tester、三套 Starter、验证技能和接续参考：首次 FAIL 后冻结按 AC / 状态机归组的矩阵，覆盖归属、拒绝保全、共享引用、恢复 / 重试 / 丢弃、最后引用清理及历史诊断；逐行复用证据，不再逐样例启动全套验证。/ Synchronize bilingual Leader, Tester, all three Starters, verification and continuation references: freeze an AC / state-machine matrix after the first FAIL covering ownership, rejection and preservation, shared references, recovery / retry / discard, final-reference retirement and historical diagnostics. Reuse evidence row by row instead of starting a full check for each example.
- 自动返工默认最多两轮或 30 分钟，先到即停；新根因、客观进展、换人 / 换 SHA 和恢复不重置。同修复族新增实现及验证运行有明确额度，存量超限单仅允许在途返修与一次汇总独立复验；再次失败、需新实现、缺关键环境或到期即 BLOCKED，保留证据而非冒报 Done。监督遵守相同停止状态，不通过接管重启业务。/ Automatic rework stops at two rounds or 30 minutes, whichever comes first. New causes, objective progress, changed owners / SHAs and recovery never reset the budget. Implementation and verification assignments have explicit allowances. Already over-budget Issues may finish only in-flight repair and one consolidated independent check; another failure, new implementation need, missing essential environment or expiry means BLOCKED with preserved evidence rather than false Done. Supervision obeys the same stop state without restarting business through takeover.
- 已定向同步并回读当前小队及验证技能的矩阵和预算规则，向现有 Leader 投递最后一轮收尾指令。工单 metadata 已满时保留旧记录，以稳定评论和预算附件承载新检查点；模板和投递不等于真实产品验收或成本收益已证明。/ Updated and read back the current Squad and verification skill's matrix / budget rules, and delivered the final-closeout instruction to the existing Leader. Preserve full Issue metadata and use a stable comment plus budget attachment when the metadata limit is reached. Templates and dispatch do not establish product acceptance or measured savings.
- 真实任务已回读固定矩阵、停止预算和平台 blocked 状态：关键验收环境不可用后未启动额外复验组，业务等待均已关闭，原作者最终提交和缺口证据保留。此例证明缺环境分支确实停止自动推进，不证明所有预算到期 / 并发 / 计费情形或产品验收通过。/ A real task established the frozen matrix, stopped budget and platform blocked state: unavailable essential acceptance infrastructure prevented another verification group, business waits were closed, and the author's final revision and gap evidence were retained. This validates the missing-environment stop path, not every expiry / concurrency / billing case or product acceptance.

## v0.0.173 - 2026-12-13 · 交付后的接续守卫 / Guard continuation after delivery

### Changed / 变更

- 同步双语 Leader、Tester、三套 Starter、验证技能及监督说明：分别核验派发接受、产物送达与后继实际接手；退出前先登记并读回成员结果的独立终态 / 一次性到期兜底，再关闭旧执行监督。结果已送达却无人接续时先对账、保存检查点并恢复唯一原 Leader，保留原授权、计数及绝对截止，不重复实现或付费动作；后继接手并建立适用监督 / 等待后才清理交接守卫。用户要求时通过授权平台渠道通知实质进展，完整无人故障矩阵仍待验证。/ Synchronize bilingual Leader, Tester, all three Starters, verification and supervision guidance: verify dispatch acceptance, artifact delivery and actual successor acknowledgment separately. Register and read back independent member-result terminal / one-time timeout fallback before closing old execution supervision. Reconcile a delivered result without continuation, checkpoint and resume one original Leader within existing authority, counters and absolute deadline without repeating implementation or paid actions. Clean the handoff guard only after acknowledgment and applicable supervision / waiting. Notify requested material progress through authorized platform channels; full unattended fault coverage remains unvalidated.
- 已定向更新并回读当前小队补充规则及其绑定验证技能的主说明、原生监督与推进契约参考；保留现有自定义规则和其他资源。登记 / 配置回读与实际自然触发、无人恢复证据分开记录。/ Updated and read back the current Squad supplement and its bound verification skill's main guidance, native-supervision and progress-contract references, preserving existing custom rules and other resources. Configuration read-back is recorded separately from natural firing and unattended recovery evidence.
- 明确 once 规则触发后必须检查是否失效；接手仍未确认时在原预算内实际登记并读回一次性确认，不能把保留的规则 ID 当作仍有覆盖。推进契约不再把已完成成员交接视为正在执行。两项后补细则在连接恢复后已完成远端增量同步和全文回读，保留版本冲突保护。/ Explicitly check whether a once rule disabled after firing. If acknowledgment remains unverified, actually register and read back one confirmation within the original budget rather than treating a retained rule ID as coverage. The progress contract no longer treats completed member handoffs as work in flight. After connectivity returned, both follow-up clarifications were incrementally synchronized and fully read back with revision-conflict protection.
- 真实工单已核对独立交接守卫的自然事件触发、监督运行来源、既有业务后继复用、一次性接手复核登记以及下一阶段评审 / 测试守卫与用户通知。未手动 trigger、取消或重跑来冒充自然恢复；定时复核的准点执行和完整断连 / 接管矩阵仍不作通过承诺。/ A real Issue established natural triggering of the independent handoff guard, supervisor provenance, reuse of an existing business successor, registration of one acknowledgment check, and next-stage review / test guards plus user notifications. No manual trigger, cancellation or rerun was used to manufacture natural recovery. Timely scheduled execution and the full outage / takeover matrix remain unproven.

## v0.0.172 - 2026-12-13 · 监督诊断与恢复截止分离 / Separate diagnosis and recovery deadlines

### Changed / 变更

- 同步中英文原生监督协议：分别保存首次诊断绝对时间与最终恢复截止，事件规则在首次诊断时间到期唤醒，为至少 60 秒二次确认、取消收敛、后继启动及调度迟到预留预算；恢复到期或剩余预算不足时保留检查点并 BLOCKED，不延长截止或跳过确认。本次仅修订模板，未登记线上规则或执行接管演练。/ Synchronize the Chinese and English native-supervision protocol: retain separate absolute times for first diagnosis and final recovery expiry, trigger event timeout at first diagnosis and reserve budget for confirmation after at least 60 seconds, cancellation convergence, successor startup and scheduling delays. Preserve a checkpoint and report BLOCKED on recovery expiry or insufficient remaining budget without extending the deadline or skipping confirmation. This change updates templates only; no live rules or takeover drills were run.

## v0.0.171 - 2026-12-13 · 移除旧外部监控 / Remove legacy external monitoring

### Removed / 移除

- 删除外部宿主监控实现、Windows 注册脚本、专属测试、根入口分支和双语安装说明；移除宿主 skill、AGENTS、同步说明与 ROADMAP 中保留该备选方案的规则，仅维护 Multica 原生自包含监督。清除本机旧注册配置、清单、锁与临时启动 / 同步脚本，确认无旧定时任务或进程。历史变更与被动验收记录保留，原生验收脚本改为直接核查旧 OS 任务不存在，不再依赖已删除入口。/ Remove the external host monitor, Windows registration script, dedicated tests, root dispatcher and bilingual installation guide. Remove alternative-monitor rules from the host skill, AGENTS, sync guide and ROADMAP, retaining only native Multica supervision. Clear old local registration, manifests, lock and temporary launch / sync scripts, verifying no old task or process. Preserve historical changes and passive acceptance evidence; native acceptance now checks OS-task absence directly without the removed entry point.

## v0.0.170 - 2026-12-13 · 小队内自包含监督 / Self-contained Squad supervision

### Added / 新增

- 增加双语原生监督协议：Leader 开工以任务身份登记精确 run 终态事件及一次性超时，复用小队内非产出者 Tester 执行有界二次确认、检查点接管、未知写入对账、退出核实和唯一后继；明确诊断仍消耗模型，不宣称平台无模型检测或登记前 / 全平台离线恢复。/ Add bilingual native supervision: the Leader registers exact-run terminal events and a one-time timeout under its task identity; reuse a same-Squad non-producer Tester for bounded confirmation, checkpointed takeover, uncertain-write reconciliation, exit verification and one successor. Diagnosis still consumes model resources and does not establish model-free detection or recovery before registration / during complete outages.

### Changed / 变更

- Leader、Tester、三套 Squad、验证入口、宿主 skill 与上手说明改用自包含边界。原 Windows 定时任务已停用并按精确归属注销，证据保留；外部 watchdog 仅作为历史实验，不再作为本次交付或复制运行前置。/ Update Leader, Tester, all three Squads, verification entry, host skill and onboarding to the self-contained boundary. Disable and unregister the exact owned Windows task while retaining evidence; the external watchdog remains a historical experiment, not this delivery or a copy-and-run prerequisite.

- 初次原生演练观察到迟到唤醒：Tester 在截止后、故障已自行结束时正确停止，未将其算作接管通过。修正最初零运行观察，保留实际启动与截止证据；补齐调度余量、同线程监督回执和精确复用既有接续，继续独立演练。中途连接故障恢复后已回读首轮规则和运行清理。/ The first native drill observed a late wakeup: Tester correctly stopped after the deadline and after the fault ended, without a takeover PASS. Correct the earlier zero-run observation while retaining actual startup / deadline evidence; add scheduling slack, threaded supervisor receipts and exact pending-continuation reuse before another independent drill. After the transient connection failure recovered, first-drill rule and run cleanup was read back.

- 第二轮真实原生接管通过：Leader 自行登记事件到期兜底，Tester 自然唤醒后留证、登记一次性确认并取消确切旧运行；复用已核验的排队接续，新 Leader 从检查点自动 Done。四个实际执行回合，两条未启动回执队列分别由平台和 Leader 收尾；最终零规则、活动运行和故障进程，无宿主定时任务或手动触发 / 取消 / 重跑。独立 at 探针另通过。补齐结果回执不可反复编辑与终态守卫，完整故障矩阵及零空转 / 10 倍目标仍未证明。/ The second live native takeover passed: the Leader registered event expiry; Tester woke naturally, saved evidence, registered one-time confirmation and cancelled the exact old run. A verified queued continuation was reused and the new Leader reached Done from its checkpoint. Four turns executed; two unstarted receipt queues were closed by the platform and Leader respectively. Final rules, active runs and fault processes were zero, without an OS task or manual trigger / cancel / rerun. A separate native at probe passed. Add immutable result receipts and terminal guards; the full fault matrix, zero wasted runs and 10x targets remain unproven.

## v0.0.169 - 2026-12-13 · 可执行宿主监控 / Executable host watchdog

### Added / 新增

- 增加显式启用的 Windows 宿主监控：根入口提供范围预览、注册、启停和查询，OS 每分钟执行，保护本人同机私有 Leader；持久检查点、精确中断、本地退出确认、唯一后继核对、未知写入防重与有限恢复预算。双语指南和宿主 skill 同步说明登录态及独立生命周期，默认 setup 仍只读预检。/ Add an explicitly enabled Windows host watchdog with root-entry scope preview, registration, lifecycle and status. OS ticks supervise owned private Leaders on one local runtime with persistent checkpoints, exact interruption, local-exit confirmation, successor reconciliation, uncertain-write deduplication and bounded recovery. Bilingual guides and host skills explain login requirements and separate lifecycle; default setup retains read-only preflight.

### Changed / 变更

- 实测发现原生 CLI 将复合 metadata 保存为 JSON 字符串，补齐数据解析及严格回读兼容与回归；线上验证技能同步检查点接续说明。/ Live testing exposed composite metadata stored as a JSON string by the native CLI; add data parsing, strict read-back compatibility and regressions, and synchronize checkpoint continuation guidance to the live verification skill.

- 真实隔离演练由自然 OS 调度完成旧 Leader 取消、一次后继启动、检查点接续和自动 Done，终态后再次检查无重复；保存本地证据并恢复生产阈值。仅验证本人同机私有 Leader 的该恢复路径，完整故障矩阵仍待验证。/ A live isolated drill used natural OS scheduling to cancel the old Leader, start one successor, resume its checkpoint and reach Done, with no duplicate after a terminal-state tick. Preserve local evidence and restore production thresholds. This validates that owned private same-host Leader recovery path only; the full fault matrix remains pending.

## v0.0.168 - 2026-12-13 · 推进契约与 10 倍试点 / Progress contract and 10x pilot

### Added / 新增

- 基于真实工单只读复盘增加双语推进契约：恢复前判断新输入 / 已有 Owner / 下一动作，维护单一恢复点，前置检查可预见阻断，优先复用确定性通知 / 探针，分开测量无效运行与重复上下文。10 倍仅作待实测目标，平台能力与计量缺口在 ROADMAP 明示。/ Add a bilingual progress contract from a read-only real-Issue retrospective: classify new input / existing Owner / next action before resumption, keep one checkpoint, preflight predictable blockers, prefer existing deterministic notifications / probes and separately measure wasted runs and repeated context. Treat 10x as an unvalidated target and track platform / measurement gaps in ROADMAP.

### Changed / 变更

- Leader、三套 Squad、验证入口与 FLOW 接入紧凑接续规则，保留现有中英文改动、授权、绝对截止和独立门禁；未修改线上小队或工单。/ Connect Leader, all three Squads, verification and FLOW to compact continuation rules, preserving existing bilingual changes, authorization, absolute deadlines and independent gates; no live Squad or Issue changes.

## v0.0.167 - 2026-12-13 · 交付阻断接续与完成去重 / Delivery recovery and completion deduplication

### Changed / 变更

- 双语 Leader、三套 Squad、验证技能与部署参考补齐：部署失败的父基线 / 最新分支取证、可修复门禁实际返修与新部署复用；已有权限的监督者核查无进展后保存恢复点并精确接管；受保护 env 先排除再物化、冷启动失败留证后原样复验；最终证据 / 状态 / 等待 / 真实子进程清理回读和完成评论来源去重。同步 Starter README、FLOW、CI / 门禁说明及英文 AGENTS 入口，保留权限、reviewed 门禁和等待上限。/ Extend bilingual Leader, all three Squads, verification and deployment references with parent-baseline / latest-branch failure evidence, actual repair handoffs and reuse of newer deployments, checkpointed exact-run takeover by an authorized supervisor, env exclusions before materialization, unchanged re-verification after cold-start failure, final evidence / state / waits / actual child-process cleanup read-back and completion-comment provenance deduplication. Synchronize Starter READMEs, FLOW, CI / gate guidance and English AGENTS while preserving permissions, reviewed gates and wait limits.

## v0.0.166 - 2026-12-13 · 交付授权作用域 / Delivery authorization scope

### Changed / 变更

- 双语 `multica-verification` 明确按目标仓库、分支、操作和任务核实既有授权，复用已获批准的自动交付流程，不把编排仓库的 Git 限制扩大到其他产品仓库；保留目标内明确禁令与各操作独立授权，缺口必须引用具体适用来源。/ Clarify in bilingual `multica-verification` that existing authorization is checked per target repository, branch, operation and task. Reuse approved automatic delivery flows without exporting orchestration-repository Git restrictions to other product repositories. Preserve explicit applicable prohibitions and separate operation authorization; cite the specific source of any authorization gap.

## v0.0.165 - 2026-12-13 · 验收闭环自动接续 / Automatic acceptance continuation

### Added / 新增

- 双语 `multica-verification` 增加验收接续参考，明确逐项真实证据、隔离数据准备、完整付费预算与未知结果防重、返修交接核验、按影响范围复用证据及普通产品路径验收。/ Add a bilingual acceptance-continuation reference to `multica-verification`, covering per-AC real evidence, isolated test prerequisites, full paid-work budgets and uncertain-outcome deduplication, verified repair handoffs, evidence reuse by impact and ordinary product paths.

### Changed / 变更

- 双语 Leader、三套 Squad、FLOW 与常见错误说明串联验收责任：运行结束不结束工作流，技术性 FAIL 自动派修并核实接续；默认短流程的升级计数针对同一缺口，确认的新根因在范围内继续，禁止改名重置计数。保留 reviewed Required 门禁、真实高风险升级、权限与独立 Git 授权。/ Connect acceptance ownership across bilingual Leader, all three Squads, FLOW and common-mistakes guidance: ending a run does not end the workflow; technical FAILs produce verified repair handoffs. Default short-flow escalation counts the same gap, confirmed new causes within scope continue, and renaming cannot reset counters. Preserve reviewed Required gates, real high-risk escalation, permissions and independent Git authorization.

## v0.0.164 - 2026-12-13 · 默认应用路径的验收证据 / Default-path acceptance evidence

### Changed / 变更

- 双语 Leader、三套 Squad、验证技能与 FLOW 要求记录验证辅助及环境参数：标准临时目录隔离可用，但未纳入交付差异且改变错误或清理语义的 shim / monkeypatch 只能用于诊断，不得据此把默认应用路径判为 PASS；恢复原路径独立复跑或补最小修复后再验证。/ Require bilingual Leader, all three Squads, verification and FLOW to record helpers and runtime settings. Standard temporary-directory isolation is allowed, but a shim / monkeypatch absent from the delivery diff that changes error or cleanup semantics is diagnostic evidence only. Independently rerun the native path or deliver and verify a minimal fix before declaring PASS.

## v0.0.163 - 2026-12-12 · 控制面断连恢复 / Control-plane recovery

### Changed / 变更

- 双语 Leader、三套 Squad、验证技能与 FLOW 补齐控制面连接失败分类、最多两次只读探测、未知写入回读与幂等防重、单一 Owner 的有界恢复等待（5 分钟 / 3 次 / 15 分钟绝对截止）、清理与无等待能力时明确人工恢复交接。保留权限、技能和评审门禁；不把运行结束当作修复完成。/ Update bilingual Leader, all three Squads, verification and FLOW with control-plane failure classification, at most two read-only probes, read-back and idempotency for uncertain writes, one Owner's bounded recovery wait (5 minutes / 3 checks / 15-minute absolute deadline), cleanup and explicit manual recovery when no wait can be registered. Preserve permission, skill and review gates; run completion does not establish fix completion.
- 实测真实平台定时唤醒对本机可控依赖的 503 → 静默 checkin → 200 自动收口、等待禁用及评论幂等防重；另以两分钟加速演练验证到期 BLOCKED / expired 和清理，观察到一次性唤醒延迟约三分钟。补齐周期过期静默停止时的独立截止兜底、总探测预算与延迟启动仍按原截止判定；真实全断网与完整故障矩阵仍待验证。/ Live-test platform-scheduled recovery against a controlled local dependency: 503 → silent check-in → 200 closure, disabled waits and idempotent comments. A separate two-minute accelerated drill verifies expiry BLOCKED / expired and cleanup, observing roughly three minutes of one-shot scheduling delay. Add a separate deadline guard for silent recurring expiry, a shared probe budget and evaluation against the original deadline after late startup. Full platform outages and the complete failure matrix remain unvalidated.

## v0.0.162 - 2026-12-12 · 设置版本号与幂等快速跳过 / Per-setting versions and idempotent early exit

### Added / 新增

- 新增 `scripts/multica-sync/setup_versions.py` 与本地版本台账 `.cache/setup-versions.local.json`：为 Skill、Agent、技能绑定、Squad、小队成员、Intake、Project / 仓库关联、产品上下文与 Starter 计算确定性版本号（`v1-<hash>`），并在远端 Skill 的 `config.multica_setup_version` 写入版本标记（保留既有自定义键）。新增离线单元测试 `scripts/multica-sync/tests/test_setup_versions.py`。/ Add `scripts/multica-sync/setup_versions.py` and local version ledger `.cache/setup-versions.local.json`: compute deterministic `v1-<hash>` version numbers for Skills, Agents, bindings, Squads, members, Intake, Project/repo resources, product context and Starters, stamping `config.multica_setup_version` on remote Skills while preserving unrelated config keys. Add offline unit tests in `scripts/multica-sync/tests/test_setup_versions.py`.

### Changed / 变更

- 统一入口 `setup_wizard.py`、`bootstrap_squad.py`、`sync_skills.py`、`sync_agents.py`、`intake_setup.py`、`project_binding.py` 与 `runtime_preflight.py` 接入实时版本比对与快速跳过（early exit）：Skill 版本一致且 `updated_at` 无漂移时跳过逐包拉取与写入；Agent / 绑定 / Squad / Intake / Project 与整套 Starter 在远端实时列表完全匹配期望版本时直接跳过冗余子进程、逐项 GET 与写操作，并在 `runtime_preflight` 复用本次实时已验快照；外部 UI 修改导致 `updated_at` 或字段变化时自动回退完整核验与更新。`--cleancache` 一并清理 `.cache/setup-versions.local.json`；同步双语 `QUICK-START`、`scripts/multica-sync/README.md` 与 `AGENTS.md`。/ Integrate live version comparison and fast early exit across `setup_wizard.py`, `bootstrap_squad.py`, `sync_skills.py`, `sync_agents.py`, `intake_setup.py`, `project_binding.py`, and `runtime_preflight.py`: unchanged Skills with matching `config.multica_setup_version` and non-drifted `updated_at` skip per-skill GET/PUT; unchanged Agents, bindings, Squads, Intake, Project resources, and whole Starters early-exit from live listings without redundant subprocesses or per-item reads/writes, reusing the verified live snapshot in preflight; out-of-band edits or mismatches automatically fall back to full verification and update. Clear `.cache/setup-versions.local.json` in `--cleancache` and synchronize bilingual `QUICK-START`, `scripts/multica-sync/README.md`, and `AGENTS.md`.

## v0.0.161 - 2026-12-12 · Tester 确定通过后自动推进 / Continue automatically after confirmed Tester acceptance

### Changed / 变更

- 双语 Tester / Leader、测试编排 / 专业评审与可复制指令、三套 Squad、验收报告及方法论明确：Tester 以逐项实际证据确认 PASS 后自动推进后续必需门禁，全部条件齐备即 G4 / Done，不额外索要人类验收或“继续”确认。明确 FAIL 自动返修复验，暂时阻塞有界恢复；只有无法确认验收通过、需要人类裁决具体疑点时才暂停。保留 reviewed 独立两层门禁与操作授权边界，已有适用批准复用。报告增加自动下一步与必要的人类待决项，更新根 README 与 AGENTS。/ Clarify across bilingual Tester / Leader, test orchestration / professional review and copyable instructions, all three Squads, acceptance reports and methodology: evidence-backed per-AC Tester PASS automatically advances required gates and closes G4 / Done once every condition is met, without duplicate human acceptance or resume requests. Definite FAIL automatically returns for repair and re-verification; transient blocks recover within bounds. Pause only for concrete human decisions when acceptance cannot be confirmed. Retain reviewed independent two-layer gates and operation-authorization boundaries, reusing applicable approvals. Add automatic next steps and necessary human decisions to reports; synchronize root READMEs and AGENTS.
- 修正双语 `MULTICA.md` 中 `deploy branch` 单元格以 `` `dev` `` 开头供 `project_setup.py` 精确提取默认值，补齐自动化清理错误的中文终端提示，加固部署恢复并发重复 BLOCKED 防护、切分支前 `refs/heads/dev` 祖先核验与临时 worktree / 本地进程清理，同步英文 `multica-review-test` 阶段表与 `reviewed` 流水线第 6–8 步线性顺序。/ Fix bilingual `MULTICA.md` `deploy branch` cells to start with `` `dev` `` for `project_setup.py` extraction, add Chinese terminal localization for automation cleanup errors, harden post-deployment wakeup duplicate-BLOCKED guards, pre-switch `refs/heads/dev` ancestry checks and temporary worktree/process cleanup, and align the English `multica-review-test` stage table and linear steps 6–8 in `software-development-reviewed`.

## v0.0.160 - 2026-12-12 · 贯通本地验收与有界恢复 / Complete local acceptance and bounded recovery

### Changed / 变更

- 初始化推荐 deploy branch 与双语模板统一为 `dev`，保留已有显式 release / 自定义分支；回归覆盖实际展示、保存与已有配置不变。/ Align onboarding's recommended deploy branch with bilingual templates at `dev`, preserving existing explicit release / custom branches; cover displayed and saved values plus existing configuration preservation.
- 双语 Tester / TestReviewer、测试编排 / 专业评审技能及可复制指令贯通 `LOCAL_DEV_ACCEPTANCE`：reviewed 本地报告仍先过 Leader 通用门禁再独立专业评审，不要求无关 G2.5 / deploy_url / Apifox 或 T1 导入口令，保留已启用 Required T1 / T2 与显式线上 AC。/ Connect bilingual Tester / TestReviewer, orchestration / professional review skills and copyable instructions through `LOCAL_DEV_ACCEPTANCE`: reviewed local reports retain Leader generic gate then independent professional review without unrelated G2.5 / deploy_url / Apifox or T1 import passphrases, preserving enabled Required T1 / T2 and explicit online ACs.
- 一次性部署通知触发后仍读到旧版本或暂时无法判定时，按原绝对截止时间转入有界定时检查与截止兜底，回读并保存规则，不重置期限或在 event 上调用 checkin。本地同步先检查等于或落后目标，领先 / 分叉 / 脏目录隔离；同步后及执行前后必须核对实际 HEAD 完全等于固定验收 SHA。同步双语恢复说明与 MULTICA 上下文，真实调度验证仍列入 ROADMAP；本次未改线上小队或 Issue。/ When a one-shot deployment notification sees an old or temporarily inconclusive revision, transition to bounded timed checks and a deadline guard with the original absolute deadline, read back and retain rules, and never renew the deadline or checkin on an event. Local synchronization first requires equality or ancestry to the target, isolating ahead / diverged / dirty work; actual HEAD must exactly equal the pinned acceptance SHA after sync and before / after execution. Synchronize bilingual recovery guidance and MULTICA context, with live scheduling validation retained in ROADMAP; no live Squad or Issue changes.

## v0.0.159 - 2026-12-12 · dev 部署后同步本地验收 / Synchronize local acceptance after dev deployment

### Changed / 变更

- 默认工作流改为本地修改与合入前独立核验、PR 必需 CI、合入 dev，待线上 dev 部署包含修复后立即同步本地 dev、固定 SHA 并由非产出者在本地验收。记录 merge / 线上部署 / 本地验收 SHA，不追逐共享线上 dev 的持续合入，不要求线上环境持续稳定；test / sit、线上 AC 与部署型 T3 仅按明确范围启用。同步双语 Leader、Squad / Starter、MULTICA 上下文、DevOps / CI 编排、README 与方法论。/ Default to local changes and independent pre-merge verification, required PR CI and dev merge; once online dev deployment contains the fix, immediately synchronize local dev, pin its SHA and perform non-producer acceptance locally. Record merge / online deployed / local acceptance SHAs without chasing shared online dev merges or requiring continuous online stability. Enable test / sit, online ACs and deployed T3 only for explicit scope. Synchronize bilingual Leader, Squad / Starter, MULTICA context, DevOps / CI orchestration, READMEs and methodology.

### Added / 新增

- 双语 `multica-verification` 恢复说明：实际部署 SHA 包含 merge SHA、可信通知优先、有界定时检查与截止兜底、静默 checkin、登记回读与去重；就绪后 fetch 并仅快进干净本地 dev，脏目录 / 分叉使用隔离快照，不 reset / clean / 强推。固定本地 SHA 上执行真实 AC，保留 reviewed 两层门禁。真实验证列入 ROADMAP，仅修改仓库，未配置线上小队或 Issue。/ Add bilingual `multica-verification` resumption guidance: deployed SHA inclusion, trusted notifications first, bounded timer checks and a deadline guard, silent checkin, read-back and deduplication. On readiness fetch and only fast-forward clean local dev; preserve dirty / diverged work through an isolated snapshot without reset / clean / force-push. Execute real ACs at the pinned local SHA while retaining reviewed two-layer gates. Live validation remains in ROADMAP; repository changes only, with no live Squad or Issue configuration.

## v0.0.158 - 2026-12-12 · 合入前验证范围与 CI 硬超时 / Pre-merge scope and hard CI timeout

### Changed / 变更

- 明确合入前范围 PASS 与全单验收的区别：仅将客观依赖合入后部署的 AC 保留待验并记录恢复信息，其他缺口仍阻断；同步 reviewed 流水线的条件顺序，保留 Required 两层评审与全 AC 闭环后的 G4 / Done。/ Distinguish pre-merge scope PASS from whole-Issue acceptance: defer only ACs that objectively require post-merge deployment, record recovery details, and keep other gaps blocking. Synchronize the reviewed pipeline's conditional ordering while retaining Required two-layer reviews and G4 / Done only after every AC closes.
- 修正双语 CI 等待示例：watch 必须由执行器施加不超过 60 秒的进程终止硬超时；不支持时单次查询后异步恢复。超时保存 PR / HEAD / 未完成检查与恢复点，无恢复机制则 BLOCKED，不以返回会话 ID 冒充超时。/ Correct bilingual CI wait examples: watch requires an executor-enforced process-terminating timeout of at most 60 seconds; otherwise query once and resume asynchronously. Preserve PR / HEAD / unfinished checks and a recovery point on timeout, report BLOCKED without a recovery mechanism, and never mistake session-ID yielding for a timeout.

## v0.0.157 - 2026-12-12 · 集成分支 PR 自动合入与 CI 等待防空等 / Auto-merge integration PRs and prevent CI wakeup stalls

### Changed / 变更

- 双语 Leader、三个 Starter `squad.md`、`multica-verification`、方法论文档（`FLOW.md`、`gates-and-evidence.md`）、`README.md` / `README.en.md` 与 `AGENTS.md` 明确「非必要不打断人类，一路到底完成修复、独立核验、提 PR、等必需 CI 绿灯并自动合入非生产集成分支（如 `dev`）」：等待 PR CI 优先采用一次短超时有界等待（如 `gh pr checks --watch`），确需异步等待时仅在平台已同步关联 PR 时登记 PR 事件唤醒，未同步 PR 时改用短间隔定时唤醒直查远端 PR，严禁在 PR 未关联时挂长超时事件唤醒空等。/ Clarify across bilingual Leader, all three Starter `squad.md` files, `multica-verification`, methodology docs (`FLOW.md`, `gates-and-evidence.md`), `README.md` / `README.en.md`, and `AGENTS.md` that ordinary non-high-risk work runs straight through fix, independent verification, PR creation, required CI verification, and auto-merge into non-production integration branches (e.g. `dev`) without interrupting humans unless necessary. Prefer one short bounded CI wait (e.g. `gh pr checks --watch`); for asynchronous waiting, register a PR event wakeup only after confirming the platform has synced the PR, otherwise use a short timed wakeup querying the remote PR directly rather than stalling on a long-timeout unlinked PR event wakeup.
- 解绑「自动合入非生产集成分支（如 `dev`）」与「依赖先合入才能部署的下游环境复验（如 `test` 浏览器复验）」：独立验证 PASS 且当前 HEAD 远端必需 CI 绿灯无冲突后，非高风险集成分支 PR 由 Leader 直接自动合入并核对远端 merge commit SHA，全部 AC 闭环即 G4 自动放行 Done，有合入后下游部署复验则先合入再继续/交接复验；明确不得把面向手动交互的辅助 PR 指南作为阻塞自动合入 `dev` 的理由，仅在远端分支保护/权限硬性阻断、真实高风险、生产主分支（如 `main`）、产品 `MULTICA.md` 明确要求 Multica 自动流程人工审批或改动本身不确定时进入 `in_review` 请人类确认。/ Decouple auto-merging into non-production integration branches (e.g. `dev`) from post-merge downstream deployment re-checks (e.g. `test` browser verification). Once independent verification PASSes and required remote CI on the current PR HEAD is green with no conflicts, the Leader directly auto-merges non-high-risk integration-branch PRs and verifies the remote merge commit SHA, marking Done when all ACs close or continuing post-deployment re-checks if needed. Interactive human PR guides must not block auto-merging into `dev`; enter `in_review` only for hard remote branch-protection/permission blocks, real high risk, production main branches (e.g. `main`), explicit `MULTICA.md` human-approval mandates for automated Multica flows, or uncertainty about the change itself.

## v0.0.156 - 2026-12-12 · 核验 Intake 启动与兼容交接 / Verify Intake starts and recover handoff

### Changed / 变更

- 双语 Intake 分别核验分配归属与启动结果；针对 Squad 启动路径按 Issue 创建来源重算发起者造成的拒绝，仅在明确未启动且无交接运行时，使用当前任务来源发送一次幂等精确小队提及并核验评论触发结果。保留正常派发后无评论、私有小队、真实权限拒绝与 G0/G4；明确其他成员可用 Intake 不代表可用其私有 Leader。同步快速上手、初始化说明与恢复边界；服务端修复仍由上游处理。/ Bilingual Intake verifies ownership and start outcomes separately. When Squad enqueue re-resolves Issue creation provenance and denies a confirmed unstarted dispatch with no handoff run, send one idempotent precise Squad mention carrying current-task lineage and verify its trigger outcome. Preserve silent normal dispatch, private Squads, real permission denials and G0/G4. Clarify that Intake access does not grant private Leader access. Synchronize quick-start/setup guidance and recovery boundaries; the server-side fix remains upstream work.
- 已定向更新现有 Intake 指令并回读，保留 runtime / 模型 / 权限；在原失败单显式重跑后，观察到单条交接评论及 Leader 实际启动，且人类发起者与 Intake 来源链路正确。完整防重及非所有者矩阵保留在 ROADMAP。/ Update and read back the existing Intake instructions while preserving runtime, model and permissions. An explicit rerun on the failed Issue produced one handoff comment and an actually started Leader with correct human and Intake lineage. The complete deduplication/non-owner matrix remains on ROADMAP.

## v0.0.155 - 2026-12-12 · 设置交付使用自然语言 / Plain-language setup handoff

### Changed / 变更

- `multica-setup` 双语技能与日常交付说明要求用自然语言解释已完成事项、具体缺口、开工影响及下一步，不直接展示内部状态码、布尔字段或退出码；保留内部核验区分，并明确配置完整不代表测试或真实任务已通过，查询失败不代表资源缺失。补充有证据支持的交付示例。/ Update the bilingual `multica-setup` skill and daily handoff guidance to explain completed work, specific gaps, their impact on starting work and next actions in plain language, without displaying internal status codes, Boolean fields or exit codes. Preserve internal verification distinctions: complete configuration does not prove tests or real execution passed, and failed queries do not prove resources are missing. Add evidence-dependent handoff examples.

## v0.0.154 - 2026-12-11 · 清理已创建的自动化 / Clean owned automations

### Added / 新增

- `multica-setup cleanup` / `--cleanup` 支持 Autopilot 创建记录及由待清理 bot 创建、指派给同范围 bot / Squad 的旧自动化候选；先删除自动化，再归档 bots / groups（Agent / Squad）并删除 Skills。自动化读取、触发器指纹、无关引用 / 共享保护及逐项恢复沿用预览和明确确认流程。同步双语 skill、帮助与使用说明；增加离线和原生 CLI 隔离 API 回归。/ Extend cleanup with Autopilot receipts and corroborated legacy automations created by cleanup bots and assigned within the same scope. Delete automations before archiving bots/groups (Agents/Squads) and deleting Skills; retain previews, explicit confirmation, trigger fingerprints, unrelated-reference/shared-access protection and per-item recovery. Synchronize bilingual skills, help and guides, with offline and native-CLI loopback regressions.

## v0.0.153 - 2026-12-10 · 消除门禁与接单指令冲突 / Resolve gate and intake instruction conflicts

### Changed / 变更

- 双语 Leader 与默认开发 / 修复 Squad 明确：真实高风险、范围冲突或关键信息缺失仍须升级 G0，普通 Bug 修复不自动构成高风险。/ Clarify in bilingual Leader and default development/fix Squads that real high risk, scope conflicts or missing essential input still require G0 escalation; an ordinary bug fix alone is not high risk.
- 双语 Intake 对结构完整且无缺口的 Issue 跳过正文更新，直接分配并回读；只补真实缺口，避免重复嵌套原文或为套模板重写。/ Bilingual Intake skips description updates for complete Issues without gaps and proceeds directly to assignment and read-back; fill only genuine gaps without nesting original wording or rewriting to fit a template.

## v0.0.152 - 2026-12-10 · 可控配置止损 / Reduce overhead through available configuration

### Changed / 变更

- 核查现有 CLI、Issue wakeup / 订阅、Autopilot 与本人 runtime 配置；在目标本人自动化中将两支本人小队的纯汇报回执改为 metadata 审计与防重记录，保留业务裁决 / 交付通知和原巡检周期，禁止同一活动重复汇报及配额条件未恢复时主动重派。回填原问题已有回执引用，写后未观察到新增运行。/ Audit CLI, Issue wakeups/subscribers, Autopilot and owned runtime settings. Scope metadata audit/deduplication receipts to the owner's two Squads in an owned automation, preserving business decisions/delivery notifications and the existing patrol schedule. Prevent duplicate reporting and proactive redispatch before quota recovery. Copy existing receipt references on the original Issue; no new run was observed after the write.
- 目标本人 Antigravity runtime 从未设并发上限调整为 3 并读回；只作为本次环境的消耗爆发限制，不设为通用初始化默认值。双语 FLOW 说明 metadata wakeup 检查、订阅保留、并发与排队的取舍，以及现有配置不能修复服务端 429 重试和历史 usage 的边界。未运行额外模型任务，不声称已证明整体节省比例。/ Set and read back a concurrency cap of three on the targeted owned Antigravity runtime as an environment-specific burst control, not an onboarding default. Bilingual FLOW documents metadata wakeup checks, retained subscriptions, queueing tradeoffs and unavailable server-side retry/historical usage controls. No extra model task was run and no overall savings claim is established.

## v0.0.151 - 2026-12-10 · 长任务止损与恢复 / Bound long tasks and recovery

### Changed / 变更

- 基于真实跨端 Bug 运行记录，双语 Leader / 默认两队增加触发先分类、最小验收矩阵、阶段检查点及配额错误停止重试；前后端角色增加 15 分钟检查点、相同阻塞最多两次针对性修正、浏览器分阶段验证、定向回归与有界输出。接单保留已有完整结构，避免重复诊断和正文扩写；独立验证只补实际缺口，必需 CI 与 reviewed 门禁保留。/ Based on a live cross-end bug audit, bilingual Leader/default Squads classify triggers before reads, require minimum acceptance matrices and phase checkpoints, and stop quota retries. Implementers checkpoint after 15 minutes, allow two targeted corrections per blocker, stage browser verification, target regressions and bound output. Intake preserves complete descriptions without duplicate diagnosis; independent verification fills actual gaps while retaining required CI and reviewed gates.
- FLOW 区分可由模板约束的执行行为与仍需平台实现的事件过滤、配额退避和检查点保留；标记不同失败运行上报相同 usage 的计量疑点，不将缓存读或平台汇总直接当作费用。真实优化后对照仍列 ROADMAP，未声称已实现减半。/ FLOW separates template controls from platform event filtering, quota backoff and checkpoint retention. Flag identical usage on distinct failed runs rather than pricing cache reads or platform totals as charges. Comparable post-change validation remains on ROADMAP; no measured halving claim.

## v0.0.150 - 2026-12-10 · 识别 Desktop 本机归属 / Recognize Desktop device ownership

### Changed / 变更

- 修复预检仅识别原生 CLI daemon、将本机 Desktop runtime 报为 `UNOBSERVED` 的遗漏：与 Project 目录绑定共用 Desktop 同机元数据校验，报告 `DESKTOP_SAME_DEVICE`，保留原生 `EXACT_LOCAL` 的更强匹配语义。终端与双语说明明确 `execution_ready=false` / 实际任务 `UNOBSERVED` 代表 setup 没有运行真实任务，不是设置失败；不启动服务或任务，不伪造执行证据。补充 Desktop、本机/远端/工作区不匹配与原生 daemon 回归。/ Fix host preflight recognizing only native CLI daemons and reporting local Desktop runtimes as unobserved. Share Desktop device-metadata checks with Project directory binding and report `DESKTOP_SAME_DEVICE`, retaining the stronger native `EXACT_LOCAL` meaning. Terminal and bilingual guidance explain that execution_ready=false and unobserved actual tasks mean setup has not run a real task, not a setup failure. Never start services/tasks or fabricate execution evidence. Add Desktop, device/workspace mismatch and native-daemon regressions.

## v0.0.149 - 2026-12-10 · 重复设置读取提速 / Faster repeated setup reads

### Changed / 变更

- 技能包与角色预检的独立读取最多并发 4 项，写入保持串行；技能包批量读取全部成功后才进入写入阶段，变化包写前重新回读并阻断并发编辑。Agent 参数与模型已匹配时复用本次新鲜回读，真正写入后保留回读验证。补充无变化重跑零写入、并发上限、读取失败、身份异常及并发编辑回归。/ Bound independent skill-package and role-preflight reads to four workers, keeping writes sequential. Validate the full skill-read batch before writes and recheck changed packages to block concurrent edits. Reuse a fresh authoritative read for matching Agent settings while retaining post-write verification. Add regressions for unchanged reruns without writes, concurrency limits, read failures, identity mismatches and concurrent edits.
- 宿主 setup skill 双语说明改为复用本次 `run` 的回读与预检证据，完整时不再强制追加全量 `dry-run`；历史缓存不能替代核验。快速上手和同步说明区分幂等与耗时，真实端到端性能对照仍列为 ROADMAP 待办。/ Bilingual host setup guidance reuses current-run read-back/preflight evidence instead of requiring another full dry-run when complete; historical caches cannot replace verification. Clarify idempotency versus latency in quick starts and sync documentation, retaining live end-to-end benchmarking on the roadmap.

## v0.0.148 - 2026-12-10 · G4 远端 CI 硬前置与集成分支自动合入闭环 / Require green PR CI & auto-merge integration PRs before Done

### Changed / 变更

- 修复“G4 自动放行直接标 `Done` 但 PR 未过 CI 且未合入”的流程断层：代码任务推送非保护分支并建 PR 后，必须等待并核对当前 HEAD 对应 PR 的远端必需 CI 全部绿灯且无合并冲突（严禁在“CI 运行中”或 CI 失败时放行 G4、合入或标为 `Done`；CI 失败退回实现者修复并重验受影响项；无远端 CI 时显式记录）。/ Fix the workflow gap where tasks could auto-pass G4 and be marked `Done` while their PR CI was still running/failing and the PR remained unmerged: after pushing a non-protected branch and opening a PR, Leaders must wait for and verify that all required remote CI checks on the current PR HEAD are green with no merge conflicts (never pass G4, merge, or mark `Done` while CI is pending/running or failed; return CI failures to the implementer and reverify affected checks; explicitly record when no remote CI exists).
- 明确采用方案 B 合入治理并将代码任务的 `Done` 与 PR 合入强绑定：非高风险改动且目标为非生产集成分支（如 `dev` / `develop` / `staging`，或按产品 `MULTICA.md` 约定）时，在独立验证 PASS、远端必需 CI 全绿无冲突且全部 AC 客观达标后，G4 自动放行并自动合入 PR，核对远端合并状态并回填 PR 链接与 merge commit SHA 后再标为 `Done`；若因分支保护、缺 merge 权限或需人工审批无法自动合入，则切入 `in_review` 请人类审批/合入，禁止静默标为 `Done`。遇真实高风险改动、目标为生产主分支（如 `main` / `master` / `prod`）或存在验收不确定性时，在 CI 绿灯后携 PR 链接进入 `in_review` 等待人类 G4 验收与合入授权，严禁未经授权自动合入生产分支或上线。同步更新双语 Leader / 三套 Squad 模板、`multica-verification`、`MULTICA.md`、Starter/根 README、`FLOW.md`、`gates-and-evidence.md` 及 `AGENTS.md`。/ Adopt Option B merge governance and bind code-task `Done` to a merged PR: for non-high-risk changes targeting non-production integration branches (e.g. `dev` / `develop` / `staging`, or per product `MULTICA.md`), once independent verification PASSes, required remote CI is all green with no conflicts, and all ACs are objectively met, G4 auto-passes and auto-merges the PR, marking `Done` only after verifying remote merge state and recording the PR link plus merge commit SHA (if branch protection, missing permissions or required human review prevents auto-merge, move to `in_review` instead of marking `Done`). Real high-risk changes, PRs targeting production main branches (e.g. `main` / `master` / `prod`), or acceptance uncertainty enter `in_review` after CI turns green for human G4 acceptance and merge authorization; never auto-merge into production branches or ship without authorization. Synchronized bilingual Leader/Squad templates, `multica-verification`, `MULTICA.md`, Starter/root READMEs, `FLOW.md`, `gates-and-evidence.md`, and `AGENTS.md`.

## v0.0.147 - 2026-12-10 · 单工作区直建与用户前缀命名 / Direct single-workspace setup & user-prefixed naming

### Added / 新增

- 建队与初始化自动为小队及全部 bots 添加 `<登录用户>[<机器名>]-` 前缀（如 `alice[pc-work]-Intake`、`alice[pc-work]-DevSquad`、`alice[pc-work]-Leader`），来源于已登录 Multica 用户资料（优先 `username`，回退 `name`）与本机 `hostname`；统一入口 `multica-setup.py`、`launch.py` 与 `bootstrap_squad.py` 均支持 `--name-prefix` 覆盖（`bootstrap_squad.py` 另支持 `--no-name-prefix`），并将 `name_prefix` 缓存在 `.cache/setup.local.json`。
- 权限分层与个人接单入口：统一入口新增轻量个人接单 bot（`<前缀>-Intake`，模板见 `templates/{zh_CN,en_US}/agents/intake.md`），设为工作区可见/可用（`permission_mode: "public_to"` + workspace target，回读核验），负责在同工作区内原位套模板整理并分流给本人带前缀的开发队或修复队，不新建重复单且不加入小队成员；开发队 / 修复队下的全部 bots 默认设为 Only for me（`permission_mode: "private"`、`visibility: "private"`，回读核验），防止被同工作区其他成员看到或调用。/ Automatically prefix created Squads and bots with `<user>[<host>]-` (derived from the logged-in Multica profile and local hostname, e.g. `alice[pc-work]-Intake`, `alice[pc-work]-DevSquad`, `alice[pc-work]-Leader`). `multica-setup.py`, `launch.py` and `bootstrap_squad.py` support `--name-prefix` (`bootstrap_squad.py` also supports `--no-name-prefix`), persisting `name_prefix` in `.cache/setup.local.json`. Unified setup also provisions a lightweight workspace-visible personal Intake bot (`<prefix>-Intake`, `permission_mode: "public_to"` + workspace target, read-back verified, outside Squad membership) for in-place normalization and fixed-Squad dispatch, while all Squad member bots default to Only for me (`permission_mode: "private"`, `visibility: "private"`, read-back verified) so other workspace members cannot see or invoke them.

### Changed / 变更

- 不再区分“共享团队工作区”与“个人独立工作区”：直接把小队和 bots 创建在指定目标工作区内，同工作区内多人通过 `<登录用户>[<机器名>]-` 前缀互不冲突。`--cleanup` 的旧资源候选恢复仅限定当前用户前缀与无前缀旧名称，不触碰其他成员带不同前缀的资源；`multica-create-issue` 直接在同工作区创建任务并分配给带前缀的本人小队。/ Stop distinguishing shared team workspaces from personal isolated workspaces: create Squads and bots directly in the target workspace, using `<user>[<host>]-` prefixes to isolate members. `--cleanup` legacy recovery is scoped to the current prefix (plus legacy unprefixed names) without touching other members' resources; `multica-create-issue` creates Issues and assigns your prefixed Squad directly in the same workspace.
- 简化统一入口 `multica-setup.py` 模式为 `dry-run` / `run` / `auth` / `discover` / `start`（`--start-daemon`），容忍并清理历史缓存中的旧桥接键；`cleancache` 保留对遗留 `.cache/bridge.local.json` 与 `.cache/bridge.local.runtime/state.json` 的清理与归档能力。同步更新双语模板、宿主 skill、README、快速上手、架构/命名/验证文档及离线回归。/ Simplify `multica-setup.py` modes to `dry-run` / `run` / `auth` / `discover` / `start` (`--start-daemon`), silently dropping legacy bridge keys from cached selections while keeping `cleancache` able to remove/archive leftover `.cache/bridge.local.json` and `.cache/bridge.local.runtime/state.json`. Synchronize bilingual templates, host skills, READMEs, quick starts, architecture/naming/validation docs and offline regressions.

### Removed / 移除

- 彻底移除跨工作区桥接实现、模板、文档与参数：删除 `scripts/multica-bridge/`、`scripts/multica-sync/single_configure.py`、`templates/{zh_CN,en_US}/agents/bridge-*.md`、`docs/{zh_CN,en_US}/{single-task-bridge,workspace-bridge}.md`、`.agents/skills/multica-create-issue/references/mirror-intake.*.md`，以及 `--bridge` / `--no-bridge` / `--team-workspace` / `--agent-intake` / `--no-agent-intake` / `--intake-runtime` / `--start-bridge` / `--foreground` / `--issue` / `--apply` 与 `status` / `stop` / `flush` / `opt-in` / `bridge-config` 模式。/ Remove cross-workspace bridging code, templates, documentation and CLI flags: delete `scripts/multica-bridge/`, `scripts/multica-sync/single_configure.py`, `templates/{zh_CN,en_US}/agents/bridge-*.md`, `docs/{zh_CN,en_US}/{single-task-bridge,workspace-bridge}.md`, `.agents/skills/multica-create-issue/references/mirror-intake.*.md`, and the `--bridge` / `--no-bridge` / `--team-workspace` / `--agent-intake` / `--no-agent-intake` / `--intake-runtime` / `--start-bridge` / `--foreground` / `--issue` / `--apply` flags and `status` / `stop` / `flush` / `opt-in` / `bridge-config` modes.

## v0.0.146 - 2026-12-09 · 优化后交付复测 / Post-optimization delivery comparison

### Added / 新增

- 使用相同无代码需求正文、产品版本、小队及模型完成第二轮真实交付，独立核验 / 自动 G4 / 唯一镜像 / 一次回执和摘要保持通过。运行次数 5 → 4，未观察到接入评论引起的 Leader 空转；建单至共享源完成 585 → 542 秒（减少 7.35%），模型执行区间 336 → 295 秒（减少 12.20%）。平台字段输入 193,031 → 175,970（减少 8.84%）、输出 15,843 → 13,746（减少 13.24%）、缓存读 2,058,624 → 1,613,952（减少 21.60%），缓存写均为 0。首轮含换行冲突恢复，复测含一次成员查询网络失败后原单恢复；各一例且有缓存 / 执行波动，不把全部差异归因于优化或视作稳定收益，不含宿主助手用量。/ Complete a second live delivery with identical no-code request text, product revision, Squad and model, retaining independent verification, automatic G4, one mirror and one receipt/summary. Runs fell from 5 to 4 without an observed intake-comment Leader wake-up. Creation-to-source completion fell from 585 to 542 seconds (7.35%); the model execution interval fell from 336 to 295 seconds (12.20%). Raw input tokens fell from 193,031 to 175,970 (8.84%), output from 15,843 to 13,746 (13.24%), and cache reads from 2,058,624 to 1,613,952 (21.60%); cache writes remained zero. The baseline includes newline-conflict recovery; the second run includes one member-query network failure recovered on the same Issue. One sample per version with cache/execution variation does not establish causal or stable savings; host-assistant usage is excluded.

## v0.0.145 - 2026-12-09 · 共享交付实测与开销优化 / Shared delivery validation and overhead reduction

### Changed / 变更

- 真实共享区流程检查发现原生 CLI 回读省略正文末尾换行，导致已创建源任务被误判为正文冲突而无法接入。建单恢复只忽略终止换行差异，继续严格校验正文、Markdown 尾部空格、请求标记及原任务身份；恢复同一任务，不重复创建。新增省略终止换行的创建 / 重试和实质内容变化阻断回归。/ Live shared-workspace validation found that native CLI read-back omits terminal newlines, falsely blocking enrollment of an already-created source. Intake recovery ignores only terminal newline differences while preserving strict checks for content, Markdown trailing spaces, request markers and original identity; resume the same Issue without duplication. Add trimmed-newline creation/retry and substantive-change rejection regressions.
- 接入写入边界复用完整桥接校验中当轮的两区 / 成员身份检查，移除每轮四个重复串行 CLI 查询；不跨写入边界缓存，不削弱归属、路线与并发变化保护。四个被移除查询的真实只读采样共 4.304 秒，不作为端到端提速比例。/ Reuse the current full bridge validation's workspace/member checks at intake write boundaries, removing four duplicate serial CLI reads per validation without cross-boundary caching or weakening ownership, routing or concurrency guards. A live read-only sample of the removed queries took 4.304 seconds; this is not an end-to-end speedup claim.
- 接入角色与镜像接入技能明确：派发小队并回读成功后直接结束，不追加通知评论或再次 @Leader。真实基线中派发后的接入评论触发一次 8 秒空转，平台记录输入 6,623、输出 128、缓存读取 145,920 token；这是可消除的单次开销，尚非优化后端到端节省比例。必要问题 / 阻塞仍在派发前按协议发送，双语同步。/ Intake role and mirror-intake skill now end after successful Squad assignment read-back without another notification comment or Leader mention. The live baseline observed one 8-second redundant run caused by a post-dispatch intake comment, with 6,623 input, 128 output and 145,920 cache-read tokens. This is an avoidable individual cost, not a measured end-to-end saving after optimization. Necessary questions/blockers still follow the protocol before dispatch; both languages stay aligned.

## v0.0.144 - 2026-12-09 · 隔离无法读取的桥接任务 / Isolate unavailable bridge Issues

### Changed / 变更

- 源任务或已记录镜像的只读查询明确返回 not-found 时，保留映射、阶段及原始幂等事件，记录受阻原因，以 `degraded` 提示而不累计整轮失败；其他任务继续，每五分钟或显式 `flush` 复查，可见性恢复后自动解除。未知、认证、权限与网络失败仍阻断；不推断删除、不重建镜像、不冒充验收。补充双语说明及异常隔离、退避、恢复和提示回归。/ Hold explicit not-found reads of journaled source/mirror Issues without deleting mappings, advancing phases or changing idempotent events. Report `degraded` without cycle-failure accumulation, continue other tasks and retry every five minutes or on explicit `flush`; recover automatically when readable. Unknown, authentication, permission and network failures retain blocking behavior. Never infer deletion, recreate mirrors or fabricate acceptance. Add bilingual guidance and regressions for isolation, backoff, recovery and status reporting.

## v0.0.143 - 2026-12-08 · 修复命令注入与失效验收重试 / Fix command injection and stale acceptance retries

### Changed / 变更

- Apifox 的 `.cmd` / `.bat` 入口改为解析同目录 npm 包中的 JavaScript 入口并通过 Node 执行；找不到入口时阻断，参数不再交给 shell。同步双语脚本并覆盖含空格路径和 shell 元字符参数。/ Resolve Apifox batch shims to the adjacent npm package's JavaScript entry and execute with Node without a shell; fail closed when missing, with bilingual scripts and regressions for spaces and shell metacharacters.
- 桥接最终摘要重试前先核验最新回复、验收和执行证据；只读识别丢响应回声，通过门禁后沿用原始正文和幂等 key 重试。覆盖发送失败后撤回验收、执行状态变化及已发送摘要丢响应恢复。/ Revalidate current replies, acceptance and execution evidence before retrying final summaries; recognize lost-response echoes read-only and replay the original body and idempotency key only after gates pass. Cover withdrawn acceptance, execution-state changes and lost responses.

## v0.0.142 - 2026-12-08 · 英文技能包补齐与翻译 / Complete English skill assets and translations

### Added / 新增

- 为 10 个英文技能补齐 79 个缺失附件，覆盖 Jira、Confluence、Jenkins、PRD 发布、CI/CD、架构发布及评审资料；全部 29 个技能包的附件路径与中文源对应，脚本和配置保持字节一致。/ Add 79 missing assets across 10 English skills; all 29 packages now match Chinese-source file paths with byte-identical scripts and configuration.
- 文档校验新增附件完整性、非 Markdown 文件一致性及英文正文漏译检查，并加入导入包、协议枚举与示例 JSON 回归。/ Add checks and regressions for asset completeness, machine-file parity, translated English prose, import payloads and protocol/example compatibility.

### Changed / 变更

- 翻译 27 份已有中文参考文档及新增说明、评审清单和 6 份 Confluence 模板；保留共享脚本要求的精确口令、枚举与接单名称后缀。同步英文技能依赖元数据与根文档、技能索引、QUICK-START、GET-STARTED、ROADMAP 的资源状态；完整包不代表真实平台验收。/ Translate 27 existing Chinese reference documents and new guides/checklists/templates, preserving required protocol literals; align dependency metadata and language-status documentation without claiming live platform acceptance.
- 修正双语文档中的旧 API 管理命令、Jenkins 参数、Confluence 拉取参数、T1 步骤/预期与统计示例、P0 优先级及阶段 A 提前生成 XMind 的矛盾。/ Correct bilingual CLI examples, T1 step/expectation counts and totals, priorities, and Phase A XMind contradictions.

## v0.0.141 - 2026-12-08 · 全量代码与文档审校修复 / Full code & documentation review remediation

### Fixed / 修复

- **集成回归补齐**：修复 Confluence / Jira / PRD 发布脚本中 heredoc 抢占 JSON 管道 stdin 的问题，以及 Git Bash 路径传给 Windows 原生 Python 时的路径兼容问题；新增离线正文、JSON 链接、真实换行、跨域重定向凭据隔离与 Jira ADF 回归，CI 在三个系统运行完整 Bridge 测试。/ Fix heredocs consuming JSON pipeline stdin and Git Bash paths passed to native Windows Python; add offline regressions for page bodies, JSON links, real newlines, credential isolation across redirects and Jira ADF, and run the full bridge suite in the three-platform CI matrix.
- **单任务桥接可靠性与门禁加固**：修复最终摘要丢响应/被新结果覆盖后的回声死锁、非预期网络/HTTP/JSON 异常导致 worker 崩溃、私有镜像 `/note` 绕过 G0/G4 排除、编号审批与英文条件拒绝误判、`intake_agent.py` 哈希字段不匹配、`_cycle()` 单任务异常阻塞其余任务与不安全 `BRIDGE_RESULT:` 跳过补交提醒，以及 `task_preflight.collect()` 调用 `daemon status` 触发的 `UNOBSERVED` 误报。/ Harden single-task bridge final-echo recovery, transient network/HTTP/JSON resilience, private-mirror `/note` exclusion for G0/G4, numbered/conditional approval parsing, `intake_agent.py` identity hashing, per-task `_cycle()` isolation and completion-repair triggers, and `task_preflight.collect()` `daemon status` inspection.
- **初始化、同步脚本与 CI 回归修复**：修复现有测试套件失败（`test_create_issue.py`、`test_launch.py`、`test_setup_console.py`）、`clone_squad.py` 返回元组/方法缺失崩溃、`squad_mapping.py` 通用 Reviewer 误映射、`single_configure.py` 传递 `--intake-runtime None`、`bootstrap_squad.py` slug 工作区重跑校验、`sync_skills.py` 符号链接祖先目录误丢附件，以及 `verify_onboarding.py` 验收夹具漂移。/ Fix failing setup/sync test suites (`test_create_issue.py`, `test_launch.py`, `test_setup_console.py`), `clone_squad.py` tuple/method errors, general Reviewer mapping in `squad_mapping.py`, `--intake-runtime None` in `single_configure.py`, slug workspace re-runs in `bootstrap_squad.py`, symlink-ancestor attachment filtering in `sync_skills.py`, and `verify_onboarding.py` fixture drift.
- **模板技能脚本安全、可移植性与脱敏**：修复 Confluence 图片下载向第三方 URL 泄露认证头、`fetch_page_by_url.py` HTML 标签正则误用、Jira ADF 解析 `NameError`、`publish-prd.sh` 与 `confluence.sh` 输出格式不匹配、Shell 内联 Python 变量注入、Apifox 硬编码示例域名与 Windows `.cmd` 执行兼容性、Jenkins 脚本配置/目录校验崩溃，并清理模板与脚本中残留的内部系统名、账号、路径与项目键；同步 `.gitattributes` 保障 `.sh` 脚本 LF 换行并在 `.gitignore` 增加 `.ruff_cache/`。/ Fix Confluence auth-header leakage to external image URLs and broken tag stripping, Jira ADF `NameError`, `publish-prd.sh`/`confluence.sh` output mismatch, shell-to-Python injection, Apifox hardcoded base URL and Windows `.cmd` invocation, Jenkins script crashes, and residual internal identifiers/paths in template scripts/configs; enforce LF for `.sh` in `.gitattributes` and ignore `.ruff_cache/` in `.gitignore`.

### Changed / 变更

- **文档、模板与双语契约对齐**：统一根文档、`docs/{zh_CN,en_US}/`、Starter、Agent 与 Skill 模板的 G0/G4 自动放行与高风险/不确定升级规则、经 `PrivateIntake` 原位整理再派发固定小队的单任务桥接路径、内部文档 + `bridge_context` SHA-256 预检存储、无父子任务约束、9 角色 Starter 能力池、四层技能清单与 5 种 Provider 表述；修正 `QUICK-START` / `single-task-bridge` 中 `--mode flush` 与 `--mode stop` 顺序、断链/错误语言链接/损坏表格、`en_US` 模板契约漂移与未翻译中文词条、`ROADMAP.md` 英文参考文档追踪，以及 `CHANGELOG.md` / `ROADMAP.md` 中历史遗留的内网地址、前缀与公司系统名脱敏。/ Align root docs, `docs/{zh_CN,en_US}/`, Starters, agents and skills on auto-pass + high-risk/uncertainty human-escalation G0/G4, `PrivateIntake` in-place formatting → fixed-Squad dispatch, internal-document + `bridge_context` SHA-256 preflight storage, single-mirror (no parent/child) semantics, 9-role Starter capability pool, four-layer skill inventories, and 5-provider wording; fix `--mode flush` before `--mode stop`, language/broken links and tables, `en_US` skill contract drift and untranslated tokens, `ROADMAP.md` tracking of untranslated `en_US` reference docs, and redaction of residual internal hosts/prefixes/system names in `CHANGELOG.md` and `ROADMAP.md`.

## v0.0.140 - 2026-12-08 · 无变化桥接轮询提前退出 / Exit unchanged bridge polls early

### Changed / 变更

- 稳定任务以源任务、镜像、两边完整评论和本地事件日志的内容指纹探测变化，无变化时跳过完整同步与远端写入；不依赖未确认的更新时间语义。缓存仅驻留当前进程且仅在完整轮询成功后建立，每 5 分钟和显式 `flush` 强制复查；失败、重启、待重试事件、附件临期及任务变化保留完整校验和原有写入门禁。同步双语说明，覆盖评论新增/编辑/删除、身份及绑定漂移、失败恢复、附件续期与手动复查。/ Fingerprint source and mirror Issues, both full comment streams and the local event journal to skip full synchronization and writes when stable, without assuming undocumented update timestamps. Keep successful baselines in process memory only; force full checks every five minutes and on explicit `flush`. Failures, restarts, retry intents, expiring attachments and task changes retain full validation and existing write gates. Update bilingual guidance and cover comment changes, identity/binding drift, recovery, attachment renewal and forced checks.

## v0.0.139 - 2026-12-08 · 修复完成协议漏交 / Repair omitted bridge completion protocol

### Changed / 变更

- Leader 与全部 Starter 明确桥接结单顺序：真实独立核验、回读 `bridge_delivery`、新 `BRIDGE_RESULT:`、同一任务 Done；进度评论不能代替最终结果。私有单已 Done 但缺最终结果或门禁无效时，桥接以持久化幂等提醒在同一私有任务唤醒固定 Leader 一次，补交后沿用严格门禁自动完成共享源，不伪造证据或批准。同步双语指引与回归。/ Clarify bridge completion in the Leader and all Starters: actual independent verification, read-back of `bridge_delivery`, a fresh `BRIDGE_RESULT:`, then Done on the same Issue. Progress comments cannot replace final results. For Done Issues missing a final result or valid gates, persist an idempotent private reminder to wake the fixed Leader once; repaired delivery completes the source through unchanged strict gates without inventing evidence or approval. Update bilingual guidance and regressions.

## v0.0.138 - 2026-12-08 · 加速桥接只读校验 / Accelerate bridge validation reads

### Changed / 变更

- 桥接身份与路线校验改为最多 4 路并行读取，同次校验合并共用 Leader 等重复请求；不跨轮或跨写入边界缓存，保留失败阻断、技能内容校验及串行写入/回读/门禁，补充并发上限、去重、重新校验与读取失败阻断回归。/ Run independent bridge identity and route reads with at most four concurrent requests and deduplicate shared-Leader reads per validation. Preserve fresh reads across cycles/write boundaries, failure blocking, skill-content verification and sequential mutations/read-backs/gates, with regression coverage for concurrency bounds, deduplication, fresh validation and read failures.
- 原生 CLI 测试夹具的追加日志加入跨进程锁，避免并行只读调用在 Windows 上写坏 JSON 行；受影响的重复设置及任务接入集成用例复验通过。/ Serialize the native CLI fixture's append log across processes to prevent concurrent read calls from corrupting JSON lines on Windows; revalidate the affected repeat-setup and task-enrollment integration test.

## v0.0.137 - 2026-12-08 · 修复桥接重试与格式兼容检查 / Fix bridge retries and format compatibility checks

### Changed / 变更

- 创建镜像前先完成附件读取与源复核，再持久化创建意图；附件 API 短暂失败可正常重试，实际创建结果不确定时仍保留防重复创建机制。/ Complete attachment reads and source revalidation before persisting a mirror create intent, allowing retries after temporary attachment API failures while preserving duplicate prevention for uncertain create outcomes.
- 接入预检要求已安装 Instructions 与镜像接入技能均携带 `MULTICA_BRIDGE_CONTEXT_JSON_V1` 格式标记，阻止仍使用原始文档哈希规则的旧指引派发；同步双语模板、技能与文档，补充附件失败恢复及中英文旧指引阻断/同步后恢复回归。/ Require the `MULTICA_BRIDGE_CONTEXT_JSON_V1` marker in both installed intake Instructions and skill content to block legacy raw-document hash readers. Update bilingual templates, skills and documentation, with regressions for attachment failure recovery and legacy readers blocked in both languages until synchronized.

## v0.0.136 - 2026-12-08 · Tester 自动清理满额存档 / Tester clears full save slots

### Changed / 变更

- Tester 当前测试账号存档已满时，可自行删除一个优先选取的测试或旧存档，确认释放名额后重试并继续验证，无需再次确认或仅因满额阻塞；保留当前验证依赖的存档与证据，报告清理与重试结果。同步中英文角色模板。/ Authorize Tester to delete one save when the current test account reaches its save limit, preferring test-generated or old unneeded saves, then verify capacity and retry without another confirmation or blocking solely on quota. Preserve saves and evidence needed for current verification, report cleanup and retry results, and synchronize both role templates.

## v0.0.135 - 2026-12-08 · 修复跨工作区截图链接 / Fix cross-workspace screenshot links

### Changed / 变更

- 镜像源快照将源附件的鉴权下载入口解析为接口提供的签名下载地址，避免跨工作区图片返回 401；活动镜像补修旧入口并刷新临近过期的签名，使用条件写入、`--no-start` 和回读验证，保留正文其余内容与任务证据。有效签名不反复改写，预览及已完成历史不写入；新增离线回归与双语说明。/ Resolve source attachment endpoints to API-provided signed downloads in mirror snapshots to avoid cross-workspace image 401s. Repair active mirrors and renew expiring signatures with conditional writes, `--no-start` and verified read-back while preserving other content and task evidence. Retain healthy signatures, keep previews and completed history read-only, and add offline regressions and bilingual guidance.

## v0.0.134 - 2026-12-08 · 桥接立即同步 / Immediate bridge synchronization

### Added / 新增

- 新增统一入口 `--mode flush` 与独立桥接 `flush`，唤醒运行中的 worker 跳过轮询等待；忙时串行追加一轮，重复请求可合并，停止/停止中拒绝。命令回报请求已发出，不冒充同步完成；保持现有同步门禁与锁，补充真实进程离线回归及双语说明。/ Add unified `--mode flush` and standalone bridge `flush` to wake the running worker without waiting for the poll interval. Serialize a follow-up when busy, coalesce repeated requests and reject stopped/stopping workers. Report requests rather than completed sync; preserve gates/locks and add real-process offline regressions and bilingual guidance.

### Changed / 变更

- 内部上下文改用 JSON 代码块封装，防止平台 Markdown 编辑破坏原始证据；同步接入与 Leader 解码指引，增加旧接入 Instructions/技能的派发前兼容检查及回归。重启桥接不能替代已安装远端指引的同步。/ Wrap internal context in JSON code blocks to protect raw evidence from Markdown editing; synchronize intake/Leader decoding guidance and add pre-dispatch compatibility checks and regressions for legacy intake Instructions/skills. Bridge restarts do not replace installed remote guidance synchronization.

- 镜像内部绑定、执行协议与完整预检改存同工作区内部文档，string metadata `bridge_context` 只存文档引用与 SHA-256，避开 8KB 限制；回读成功后移除正文中的旧可信区或隐藏注释，不依赖 HTML 注释渲染。保留源快照、身份与证据校验，持久化文档创建意图，不确定写入阻断而不重复创建；补充迁移、失败与重试回归，同步双语接入指引。/ Store mirror bindings, execution protocol and full preflight in a same-workspace internal document, with only its reference and SHA-256 in string metadata `bridge_context` to respect the 8KB limit. Remove legacy trusted prefixes or hidden comments after verified read-back, independent of HTML comment rendering. Preserve snapshots, identity and evidence checks; persist document create intents and block uncertain writes without duplicates. Cover migration, failures and retries and update bilingual guidance.

## v0.0.133 - 2026-12-08 · 按 Provider 与职责配置模型 / Models by provider and responsibility

### Changed / 变更

- 各 Provider 的 Tester 使用高档并识别旧中档预设迁移；Codex 的 astra 禁用规则扩展到全部受管角色与接单 Agent，CLI astra 覆盖阻塞而不静默保留，继续保护其他手工设置。同步双语说明并补充跨 Provider、迁移及幂等回归。/ Use high-effort Tester presets across providers and migrate legacy medium defaults. Extend the Codex astra prohibition to every managed role and intake Agent; block CLI astra overrides while preserving other manual settings. Update bilingual guidance and cross-provider, migration and idempotency regressions.

## v0.0.132 - 2026-12-08 · 扩展 astra 迁移角色 / Extend astra migration roles

### Changed / 变更

- 重新设置 Codex Provider 时，将已有 Architect、通用及专职 Reviewer 纳入 `gpt-6.2-astra` → `gpt-6.2-sol` 自动迁移，与 Leader 一致；保留推理强度和自定义 CLI 参数保护，扩展 reviewed Starter 回归并同步双语说明。/ Extend automatic `gpt-6.2-astra` → `gpt-6.2-sol` migration on Codex provider setup to existing Architects and general/dedicated Reviewers alongside Leaders. Preserve effort and custom CLI argument protection; expand reviewed Starter regression coverage and bilingual guidance.

## v0.0.131 - 2026-12-08 · 迁移已有 Leader 的 astra 模型 / Migrate existing Leader astra models

### Changed / 变更

- 重新设置 Codex Provider 时自动将已有 Leader 的原生 `gpt-6.2-astra` 改为 `gpt-6.2-sol`，保留非空推理强度，缺省补 `high`；runtime 不变也迁移，保留自定义 CLI 模型参数保护。同步双语说明并验证只读预览、回读、无关 Agent 保留和重复设置幂等。/ Reapplying the Codex provider migrates existing Leaders' native `gpt-6.2-astra` to `gpt-6.2-sol`, retaining nonempty effort or defaulting to `high`, even without a runtime change. Preserve custom CLI model argument protection; update bilingual guidance and cover read-only preview, read-back, unrelated Agents and idempotency.

## v0.0.130 - 2026-12-08 · Codex 默认模型移除 astra / Remove astra from Codex defaults

### Changed / 变更

- Codex 的 Leader、Architect 与 Reviewer 默认模型改为 `gpt-6.2-sol`，保留 `high` 推理强度；同步双语快速开始、模型表及切换回归，已有显式模型配置仍保留。/ Default Codex Leader, Architect and Reviewer roles to `gpt-6.2-sol` with `high` effort; update bilingual quick starts, the model table and switching regression while preserving existing explicit model settings.

## v0.0.129 - 2026-12-08 · 接单正文隐藏内部诊断 / Hide internal diagnostics in intake descriptions

### Changed / 变更

- 镜像任务派发前将绑定、执行协议与完整预检 JSON 转义保存到隐藏注释并读回验证，正文直接呈现需求，移除格式化机器分隔符；活动旧映射在正常轮询时迁移，保留源快照、身份、证据校验与失败恢复。同步双语接入模板、技能及说明，补充迁移、篡改、失败重试与幂等回归。/ Save and verify mirror bindings, execution protocol and full preflight JSON in escaped hidden comments before dispatch. Show requirements directly, remove the machine formatting separator, and migrate active legacy mappings during normal polling while preserving source snapshots, identity, evidence checks and recovery. Update bilingual intake templates, skill and guidance with migration, tampering, retry and idempotency regressions.

## v0.0.128 - 2026-12-08 · 接单后同步共享源状态 / Advance shared status after intake

### Changed / 变更

- 桥接确认个人区派发成功后，将共享源从 `todo` 更新为 `in_progress` 并读回，再发接单回执；使用 `--no-start` 避免额外运行，后续轮询补齐历史活动映射，保留完成/取消与交付门禁。同步双语说明并增加失败、重试与回读回归。/ After validated private dispatch, advance the shared source from `todo` to `in_progress` and verify read-back before the intake receipt. Use `--no-start`, reconcile historical active mappings, and preserve terminal states and delivery gates; update bilingual guidance and failure/retry/read-back regressions.

## v0.0.127 - 2026-12-08 · 限制诊断往返与上下文消耗 / Bound diagnostic handoffs and context cost

### Changed / 变更

- 默认开发/修复队前置最小验收环境检查，指定单一诊断 Owner，初诊后最多一轮针对性补采；派发与阻塞后结束运行，仅增量读取上下文并以短摘要引用证据。实现者承担能力范围内的交付准备，减少纯 Git 交接；保留独立验证、授权边界及 reviewed 必需门禁。同步双语角色、Starter 与流程说明；耗时/Token 减半尚待真实对照。/ Default development/fix flows check acceptance feasibility first, use one diagnostic Owner and at most one targeted follow-up sampling round, end runs after dispatch/blocks, and use incremental context with short evidence summaries. Implementers prepare delivery when capable, avoiding Git-only handoffs. Preserve independent verification, authorization and Required reviewed gates; update bilingual roles, Starters and flow guidance. Halved time/token cost remains unverified.

## v0.0.126 - 2026-12-08 · 隔离历史不再阻断新审批 / Restore approvals after quarantined history

### Changed / 变更

- 编号审批仅依据回复之前最近的可见问题判断；旧的格式错误或隔离评论不再阻断后续安全问题的 G0/G4，回复之后的更新不影响已有选择。最近问题无效时仍禁止回退旧选项；补充私有回复、共享回复及完整交付回归。/ Resolve numbered approvals against the latest visible question preceding the reply. Older malformed or quarantined comments no longer block G0/G4 for a later safe question, and subsequent updates do not invalidate earlier choices. Invalid latest questions still prevent fallback to older options; cover private/shared replies and full delivery regressions.

## v0.0.125 - 2026-12-08 · 心跳时间使用本地时区 / Display heartbeat in local time

### Changed / 变更

- 统一入口状态输出的“最近心跳”按当前系统时区显示并保留时区偏移，原始健康记录不变；无法解析或不带时区的旧值保留原样。/ Display the latest heartbeat in the current system timezone with its UTC offset, without changing stored health data; preserve invalid or timezone-less legacy values.

## v0.0.124 - 2026-12-08 · 清理已移除模式的文档 / Remove retired-mode documentation

### Removed / 移除

- 清理中英文文档中的旧执行模式标签、历史 metadata 说明与重复接入提示，移除两份旧协议参考附件及镜像技能打包引用；仅在操作指南保留共享工作区人工流转的必要说明。历史变更日志与运行记录保留。/ Remove retired execution-label and metadata documentation, duplicate intake notices, both protocol reference attachments and their mirror-skill package entries. Keep only necessary manual shared-workspace guidance; preserve historical changelog entries and runtime records.

## v0.0.123 - 2026-12-08 · 减少桥接启动重复检查 / Reduce duplicate bridge startup checks

### Changed / 变更

- 后台启动移除父进程重复远端预检与任务预扫描，由实际子进程完成完整预检后通过本次握手和进程锁确认启动成功；任务留在后台首轮处理。统一入口增加启动等待提示，补充握手、预检失败与子进程退出回归，并同步双语说明。/ Remove duplicate parent-side remote preflight and task scanning during background startup. The actual worker completes full preflight before startup is confirmed through the matching handshake and process lock; tasks run in the first background cycle. Add a startup progress message, handshake/failure regressions and bilingual guidance.

## v0.0.122 - 2026-12-08 · 外部任务留在共享区人工流转 / Keep external work in the shared workspace

### Changed / 变更

- 移除 `external` 自动执行、免建单整理及跳过验证门禁分支；所有接入任务统一经个人区接入 Agent 整理后派发固定小队。外部任务由人复制给外部 coding agent，并在共享区手工流转关闭，标签仅作分类。保留历史外部映射/回执并停止自动推进，删除标签或重启不恢复内部执行；同步双语入口、Starter、技能与流程图并增加离线回归。/ Remove external execution, intake bypass and verification exemptions. All enrolled work uses private template intake before fixed-Squad dispatch. External work is copied out and managed manually in the shared workspace; labels are classification only. Preserve retired mappings/receipts without replay or automatic internal resumption after label removal/restart. Update bilingual entry points, Starters, skills and diagrams with offline regressions.

## v0.0.121 - 2026-12-08 · 隔离无效公开更新 / Quarantine invalid public updates

### Changed / 变更

- 格式错误或含私有标识的进度/问题/阻塞评论保留在私有区，在本地记录拒绝回执后继续处理后续反馈与成员回复，避免一条评论反复中断整个桥接；不放宽公开信息保护或最终验收门禁。新增隔离、幂等、成员回复与分支名内私有编号回归，并同步双语说明。/ Keep malformed or unsafe progress/question/blocked comments private, record local rejection receipts and continue later feedback/member replies without weakening privacy or final acceptance gates. Add quarantine, idempotency, reply-forwarding and private-identifier-in-branch regressions with bilingual guidance.

## v0.0.120 - 2026-12-07 · 公开评论隐藏控制指令 / Hide control instructions in public feedback

### Changed / 变更

- 接单回执、进度/问题/阻塞反馈和最终摘要改用评论 API 的 `suppress_agent_ids`，新增正文不再显示 `/note`，保留防唤醒、消息身份与幂等重试。门禁按投递回执排除机器评论，旧版已落盘意图保持原正文与键恢复，不自动编辑历史评论。同步双语说明并新增传输、各类反馈和旧记录恢复回归；真实平台联调待验证。/ Use the comment API with `suppress_agent_ids` for receipts, progress/questions/blocks and final summaries without a visible `/note` prefix. Preserve wakeup suppression, identity and retries; exclude transport-authored feedback from human gate evidence by receipt IDs and recover exact legacy intents without editing historical comments. Update bilingual guidance and add transport, feedback and recovery regressions; live platform validation remains pending.

## v0.0.119 - 2026-12-07 · 保留旧桥接身份并支持 runtime 切换 / Preserve legacy bridge identity across runtime switches

### Changed / 变更

- 旧桥接在精确匹配原配置后保存独立的稳定配置指纹，设置流程在切换 runtime 前落盘；保留原任务身份、远端绑定与回传去重键，继续拒绝固定路线等身份变化。补充只读加载、切换恢复与路线漂移回归。/ Pin a stable configuration fingerprint after an exact legacy match and persist it before runtime switching; preserve task identities, remote bindings and event keys while rejecting fixed-route drift. Cover read-only loading, runtime recovery and routing rejection.

## v0.0.118 - 2026-12-07 · 接单 Agent 名称加入机器名 / Machine-qualified shared intake names

### Changed / 变更

- 共享接单 Agent 改用 `用户名[机器名]接单`（如 `alice[pc-work]接单`），机器名读取设置宿主的 hostname，避免同一成员多机器入口重名。已有桥接停止后可按保存的 Agent ID 原地迁移旧名称，保留映射并同步归属回执；预览只读、冲突或其他机器名称阻塞，全新设置不接管未关联旧入口。同步中英文文档、模板与离线回归。/ Name shared intake Agents `username[hostname]接单` using the setup host hostname. Existing stopped bridges rename the saved legacy Agent in place, preserving IDs, mappings and ownership receipts; previews remain read-only, conflicts and other-machine names block changes, and fresh setups leave unlinked legacy entries alone. Sync bilingual docs, templates and offline regressions.

## v0.0.117 - 2026-12-07 · 快速上手补充 skill 与命令行设置/切换 Provider 说明 / Document skill and CLI provider setup/switching in QUICK-START

### Added / 新增

- 在 `QUICK-START.md` 与 `QUICK-START.en.md` 中新增「设置或切换 Provider（skill 与命令行）」小节及按需操作速查条目，提供通过 `multica-setup` skill 提示词和 `multica-setup.py` 命令行（首次设置、独立模式切换、已启用单任务桥接原地切换及单独切换共享接单 runtime）直接可复制的示例。/ Add a dedicated "Set or switch provider (skill and CLI)" subsection and quick-reference row to `QUICK-START.md` and `QUICK-START.en.md`, with copy-pasteable examples for both `multica-setup` skill prompts and `multica-setup.py` commands (initial setup, independent switch, in-place bridged switch, and shared intake runtime-only switch).

## v0.0.116 - 2026-12-07 · 接单 Agent 补齐 Provider 模型 / Reconcile intake Agent provider models

### Changed / 变更

- 重跑桥接设置时，修复接单 Agent 在 runtime 已切换后遗留的旧 Provider 受管模型，回读后输出模型与推理强度。覆盖五种 Provider 的共享接单和 PrivateIntake 新建、预览、补齐及幂等回归，并同步双语快速上手说明。/ Repair stale managed provider models on intake Agents after runtime-only switches, report verified models and effort, cover both intake roles across all five providers, and update both quick-start guides.

## v0.0.115 - 2026-12-07 · 快速上手补充角色模型配置表 / Quick-start table for role model defaults

### Added / 新增

- 在中英文 QUICK-START 中列出五种 Provider 的各角色默认模型和推理强度。/ List the default models and reasoning effort by role for all five providers in both QUICK-START guides.

## v0.0.114 - 2026-12-07 · status 查询失败仍先显示桥接运行态 / Report bridge process state before status-query errors

### Changed / 变更

- `--mode status` 在配置或任务运行记录查询失败时，独立检查进程锁，先输出运行中、已停止或未知及可用健康信息，再输出查询错误；异常进程状态明确标注，任务计数不可用时不显示伪造的零值。只读失败不再输出已完成阶段、回滚与未确认写入提示，保留非零退出码。同步中英文上手说明并新增回归测试。/ On configuration or journal query failure, `--mode status` independently probes the process lock and prints running/stopped/unknown plus available health details before the query error, labels unhealthy states and leaves unavailable counts unknown. Read-only failures omit completed-stage/rollback/uncertain-write guidance while retaining a nonzero exit code, with bilingual guide updates and regression tests.

## v0.0.113 - 2026-12-07 · 按 Provider 与角色配置模型和推理强度 / Provider and role defaults for models and reasoning effort

### Added / 新增

- 为 Codex、Antigravity、Claude、Grok 和 OMP 的小队及接单 Agent 设置角色模型和推理强度，支持预览、回读、旧配置补齐及跨 Provider 迁移受管默认值。/ Assign role-based model and effort defaults for Squad and intake Agents on Codex, Antigravity, Claude, Grok, and OMP, with previews, read-back, backfill, and managed provider transitions.

## v0.0.112 - 2026-12-07 · 桥接识别明确选项回复 / Contextual approval choices

### Changed / 变更

- 统一 Leader、三个 Squad Starter 与单任务桥接的选项批准规则：授权成员可回复唯一编号或编号加原选项摘录，校验最近一道固定 Leader 问题及对应 G0 实施范围/G4 验收语义；共享转发和私有直接回复均保留真实引用、作者、证据与时间门禁，歧义、条件、引用及无效选项不放行。同步中英文文档并补齐离线回归。/ Align Leader, three Squad Starters and bridge validation for numbered approvals bound to the latest fixed-Leader question and explicit G0 implementation scope/G4 acceptance semantics; retain actual references, authorship, evidence and ordering for public forwards and private replies, rejecting ambiguous, conditional, quoted or invalid choices, with bilingual docs and offline regressions.
- 兼容与当前配置精确匹配的旧 runtime 身份哈希，保留运行记录、镜像与评论幂等键，不改写历史身份。/ Accept legacy runtime-inclusive identities only when matching the current configuration exactly, preserving journals, mirrors and comment idempotency keys without rewriting historical identity.

## v0.0.111 - 2026-12-07 · 已启用单任务桥接支持原地切换 provider/runtime，不再先归档活动接单 Agent / In-place provider/runtime switching for bridged setups without archiving active intake Agents

### Changed / 变更

- 在 `scripts/multica-bridge/single_task.py`、`intake_agent.py`、`private_intake.py`、`single_setup.py` 及 `scripts/multica-sync/setup_wizard.py` 中支持已配置单任务桥接下的**原地 provider/runtime 切换**：将 `runtime_id` 与 `intake_runtime_id` 移出桥接路由/状态身份哈希（保留既有映射与 Agent ID）；停止桥接后重跑 `--mode run --bridge --provider <provider>`（或 `--mode bridge-config --intake-runtime <runtime> --apply`）时，原地更新 `PrivateIntake`（含受管 `custom_args` 切换）与活动中的共享区 `<用户名>接单Agent` 的 `--runtime-id`；新建桥接遇到已存在的活动受管 `<用户名>接单Agent` 时亦直接原地更新复用，仅对已归档同名 Agent 改名释放名称；继续拒绝运行中切换、意外外部漂移与非受管 `custom_args`。/ Support **in-place provider/runtime switching** for existing single-task bridges across `scripts/multica-bridge/single_task.py`, `intake_agent.py`, `private_intake.py`, `single_setup.py`, and `scripts/multica-sync/setup_wizard.py`: exclude `runtime_id` and `intake_runtime_id` from bridge routing/state identity so existing mappings and Agent IDs are preserved; after stopping the bridge, rerunning `--mode run --bridge --provider <provider>` (or `--mode bridge-config --intake-runtime <runtime> --apply`) updates `PrivateIntake` (with managed `custom_args` transitions) and the active shared `<username>接单Agent` (`--runtime-id`) in-place; fresh setups likewise update an existing active owned `<username>接单Agent` in-place instead of archiving/recreating it, reserving rename-and-recreate for already-archived Agents while continuing to block running switches, unexpected external drift, and unmanaged `custom_args`.
- 更新 `scripts/multica-bridge/tests/test_agent_intake.py`（新增已有桥接双向原地切换及活动接单 Agent 原地更新测试）并同步双语 `QUICK-START`、`GET-STARTED` 与 `.agents/skills/multica-setup/` 文档。/ Update `scripts/multica-bridge/tests/test_agent_intake.py` (covering in-place provider/runtime switching on existing bridges and in-place updates for active owned intake Agents) and sync bilingual `QUICK-START`, `GET-STARTED`, and `.agents/skills/multica-setup/` docs.

## v0.0.110 - 2026-12-07 · G0/G4 客观达标自动放行，仅高风险或无法确定时请人类确认 / Auto-pass G0/G4 when objectively confirmed; human confirmation only for high risk or uncertainty

### Changed / 变更

- 将全局交付与单任务桥接流程的 **G0 与 G4** 统一调整为「能客观确认则自动放行，仅遇到真实高风险改动或无法确定需要人类介入时才暂停请人类确认」：G0 默认放行，仅高风险（安全/权限、资金/计费/退款规则、数据迁移/删除、破坏兼容、生产发布/保护分支）、范围冲突或关键信息缺失时暂停请人类确认；G4 在独立验证 PASS 且全部 AC 客观达标、无真实高风险时自动放行完成（代码任务仍须推非保护分支并创建 PR，不未经授权自动合入保护分支），仅真实高风险或无法确定验收（及 `external` 外部实施分支）时暂停请人类确认 G4。/ Unify **G0 and G4** across Squad templates and single-task bridging under "auto-pass when objectively confirmed; pause for human confirmation only for real high-risk changes or uncertainty": G0 auto-passes unless high risk (security/permissions, money/billing/refund rules, data migration/deletion, breaking compatibility, production release/protected branches), scope conflict, or missing essential input; G4 auto-passes after independent verification PASS when all ACs are objectively verified with no real high risk (code tasks still push a non-protected branch and open a PR without unauthorized auto-merge), pausing for human G4 only for real high risk, acceptance uncertainty, or `external` handoff.
- 在 `scripts/multica-bridge/single_task.py` 中：允许 `g0_ref` 引用共享源 UUID（默认放行）或实际人类 G0 批准；允许内部任务在具备非 Leader 产出者证据与 Leader `BRIDGE_VERIFIED: PASS` 后省略 `ready_ref`/`g4_ref` 自动完成（仍拦截缺少独立核验、伪造引用或过时摘要，`external` 分支与升级人类 G4 校验不变），并在 `scripts/multica-bridge/tests/test_single_task.py` 补齐离线回归测试。/ In `scripts/multica-bridge/single_task.py`: allow `g0_ref` to reference the source UUID (default G0) or an actual human G0 approval; allow internal tasks with non-Leader producer evidence and Leader `BRIDGE_VERIFIED: PASS` to omit `ready_ref`/`g4_ref` for auto-G4 completion (still blocking missing independent verification, fabricated references, or stale summaries, while keeping `external` and escalated human G4 checks intact), with new offline regression tests in `scripts/multica-bridge/tests/test_single_task.py`.
- 同步更新 `scripts/multica-bridge/single-task-protocol.md`、`task_preflight.py`、`scripts/multica-sync/runtime_preflight.py`、`.agents/skills/multica-create-issue/`、`.agents/skills/multica-setup/`、中英文 Leader / Squad / Issue 模板、`multica-verification` 技能、核心文档（`FLOW.md`、`gates-and-evidence.md`、`single-task-bridge.md`）与 `AGENTS.md`。/ Sync `scripts/multica-bridge/single-task-protocol.md`, `task_preflight.py`, `scripts/multica-sync/runtime_preflight.py`, `.agents/skills/multica-create-issue/`, `.agents/skills/multica-setup/`, bilingual Leader / Squad / Issue templates, `multica-verification`, core docs (`FLOW.md`, `gates-and-evidence.md`, `single-task-bridge.md`), and `AGENTS.md`.

## v0.0.109 - 2026-12-07 · 桥接健康快照 `health.json`、后台桌面通知与 `--foreground` 前台心跳 / Bridge `health.json`, desktop alerts, and `--foreground` live heartbeats

### Added / 新增

- 在 `scripts/multica-bridge/bridge.py` 中新增脱敏健康快照 `.cache/bridge.local.runtime/health.json`（记录 `mode`、`last_heartbeat_at`、`last_ok_at`、`status`、`consecutive_failures`、`last_error`、`stopped_at`）、前台 `run` 模式实时时间戳心跳（`OK` / `RECOVERED` / `ERROR` / `STOPPED` / `CRASHED`）以及后台 `_worker` 模式的去重系统桌面通知（连续失败 ≥ 2 次、恢复或异常崩溃时提醒，可通过 `MULTICA_BRIDGE_NO_NOTIFY=1` 关闭），同时严格保持 `bridge.py status --output json` 原有五字段契约不变。/ Add redacted `.cache/bridge.local.runtime/health.json` tracking (`mode`, `last_heartbeat_at`, `last_ok_at`, `status`, `consecutive_failures`, `last_error`, `stopped_at`), foreground `run` live timestamped heartbeats (`OK` / `RECOVERED` / `ERROR` / `STOPPED` / `CRASHED`), and deduplicated background `_worker` desktop notifications (alerting on ≥ 2 consecutive failures, recovery, or crashes; disable via `MULTICA_BRIDGE_NO_NOTIFY=1`) in `scripts/multica-bridge/bridge.py`, while preserving the exact 5-key `bridge.py status --output json` contract.
- 在 `scripts/multica-sync/setup_wizard.py` 中新增 `--foreground` 选项（保留 `--mode start --start-bridge` 默认后台启动，附加 `--foreground` 时前台持续输出心跳），并增强 `--mode status` 展示任务计数、健康状态、最近心跳、连续失败次数与最近一次脱敏错误。/ Add `--foreground` to `scripts/multica-sync/setup_wizard.py` (keeping `--mode start --start-bridge` background by default while allowing live foreground heartbeats) and enhance `--mode status` to display task counts, health state, last heartbeat, consecutive failures, and the latest redacted error.
- 新增离线回归测试 `scripts/multica-bridge/tests/test_health_heartbeat.py` 与 `scripts/multica-sync/tests/test_foreground_status.py`，并同步更新双语 `GET-STARTED` 与 `QUICK-START`。/ Add offline regression tests (`scripts/multica-bridge/tests/test_health_heartbeat.py` and `scripts/multica-sync/tests/test_foreground_status.py`) and sync bilingual `GET-STARTED` and `QUICK-START`.

## v0.0.108 - 2026-12-07 · 扩展 `--provider` 支持 `claude`、`grok` 与 `omp` / Expand `--provider` support to `claude`, `grok`, and `omp`

### Changed / 变更

- 在 `scripts/multica-sync/agent_args.py`、`launch.py` 与 `setup_wizard.py` 中将 `--provider` 允许值扩展为 `codex` / `antigravity` / `claude` / `grok` / `omp`；Codex 继续写入受管默认 `custom_args`，其余 provider（`antigravity` / `claude` / `grok` / `omp`）默认保持空 `custom_args`，切换 runtime 时仍清理受管 Codex 默认参数并保护非受管自定义参数。/ Expand `--provider` choices in `scripts/multica-sync/agent_args.py`, `launch.py`, and `setup_wizard.py` to `codex`, `antigravity`, `claude`, `grok`, and `omp`; Codex keeps its managed default `custom_args` while other supported providers default to empty `custom_args`, still clearing managed Codex defaults on runtime transitions and blocking on unmanaged custom arguments.
- 同步更新 `multica-setup` skill（中英文）、`AGENTS.md`、双语 `README` / `GET-STARTED` / `QUICK-START`、`scripts/multica-sync/README.md` 及 `test_launch.py` / `test_setup_wizard.py` 离线回归测试。/ Sync bilingual `multica-setup` skill, `AGENTS.md`, `README`, `GET-STARTED`, `QUICK-START`, `scripts/multica-sync/README.md`, and offline unit tests (`test_launch.py`, `test_setup_wizard.py`).

## v0.0.107 - 2026-12-07 · 在 multica-setup skill、CLI 帮助与上手文档中显式补齐 `--repo-url` 指引 / Surface `--repo-url` guidance across multica-setup skill, CLI help and onboarding docs

### Changed / 变更

- 更新 `.agents/skills/multica-setup/SKILL.md` 及英文镜像 `references/workflow.en.md`：在仓库调查阶段补充检查 `git remote get-url origin` 并在缺失或非 GitHub 时提前向用户收集 GitHub 仓库地址的指引，并在 `--mode run --non-interactive` 命令示例与参数说明中显式补齐 `--repo-url`（本地 Git `origin` 或缓存已有匹配无凭据 GitHub URL 时可省略）。/ Update `.agents/skills/multica-setup/SKILL.md` and `references/workflow.en.md` to inspect `git remote get-url origin` during repo discovery, collect missing/non-GitHub repository URLs upfront, and include `--repo-url` in `--mode run --non-interactive` command examples and argument guidance (omittable when local Git `origin` or cache already provides a matching credential-free GitHub URL).
- 更新 `scripts/multica-sync/setup_wizard.py`（`--help` 示例）、`scripts/multica-sync/README.md`（参数表补齐 `--repo-url` 与 `--project`）及中英文 `GET-STARTED` / `QUICK-START`：在提供 `<PRODUCT_REPO>` / `--repo` 的提示词、命令示例和交互提示顺序中同步说明 GitHub 仓库地址（`<REPO_URL>` / `--repo-url`）。/ Update `scripts/multica-sync/setup_wizard.py` (`--help` examples), `scripts/multica-sync/README.md` (add `--repo-url` and `--project` rows to the options table), and bilingual `GET-STARTED` / `QUICK-START` docs to surface `<REPO_URL>` / `--repo-url` alongside `<PRODUCT_REPO>` / `--repo`.

## v0.0.106 - 2026-12-07 · 补齐 PR 驱动的代码交付闭环，禁止仅本地提交即 Done / Enforce PR-driven delivery landing before Done

### Changed / 变更

- 更新中英文 Leader 模板、三个 Squad Starter（`bug-fix` / `software-development` / `software-development-reviewed`）、`docs/{zh_CN,en_US}/FLOW.md`、`docs/{zh_CN,en_US}/single-task-bridge.md` 与 `scripts/multica-bridge/single-task-protocol.md`：明确有代码变更的内部任务在独立验证 PASS 后须先将已验证提交推送到非保护分支（`feature/*` / `fix/*` / `deploy branch`）并创建 PR / MR（禁止直接 push 保护分支或未经授权自动 merge），再携 PR 链接发起人类 G4 验收（回复口令明确区分「验收通过，同意合入」与「验收通过，由我自行合入」）；获得合入授权后先完成 PR 合入并核对远端结果，或确认人类接管自行合入，方可发 `BRIDGE_RESULT:` 并标为 `Done`，杜绝“仅本地提交未推远端即关单”的假闭环。/ Update bilingual Leader and three Squad Starter templates (`bug-fix`, `software-development`, `software-development-reviewed`), `docs/{zh_CN,en_US}/FLOW.md`, `docs/{zh_CN,en_US}/single-task-bridge.md`, and `scripts/multica-bridge/single-task-protocol.md`: require code-changing internal tasks to push verified commits to a non-protected branch (`feature/*` / `fix/*` / `deploy branch`) and open a PR/MR after independent verification PASS (never pushing directly to a protected branch or auto-merging without authorization), include the PR link in the human G4 acceptance request (distinguishing `"Acceptance approved, merge PR"` vs `"Acceptance approved, I will merge"`), and complete/verify the remote merge (or confirm human merge handoff) before publishing `BRIDGE_RESULT:` and marking `Done`, preventing local-only commits from closing Issues prematurely.

## v0.0.105 - 2026-12-07 · 移除桥接 V1/V2/V3 版本概念与旧版向后兼容逻辑 / Remove V1/V2/V3 versioning and legacy backward-compatibility code

### Removed / 移除

- 从 `scripts/multica-bridge/bridge.py` 中移除旧版 `LegacyBridge`、旧 `setup` 子命令、`--agent`/`--squad`/`--starter`/`--interactive` 旧参数及 `config.legacy.example.json`，仅保留单任务桥接实现。/ Remove `LegacyBridge`, the old `setup` subcommand, legacy `--agent`/`--squad`/`--starter`/`--interactive` flags and `config.legacy.example.json` from `scripts/multica-bridge/`, retaining only the single-task bridge implementation.
- 移除桥接配置/状态、`bridge_delivery`、`external_execution` 中的 `version=1/2/3` 及旧 `external_pr` 兼容规则，去掉所有内部协议标记的 `_V1`/`_V3` 后缀（`MULTICA_BRIDGE_SINGLE`、`MULTICA_PRIVATE_INTAKE`、`MULTICA_BRIDGE_INTAKE`、`MULTICA_CREATE_ISSUE_MIRROR`、`EXTERNAL_IMPLEMENTATION`、`INTAKE_INFERENCE`、`CONTROL_PLANE_READONLY`）以及 HTML 标记中的 `:v1:`/`:v3:`。/ Remove `version=1/2/3` fields from bridge config/state, `bridge_delivery`, and `external_execution`, drop legacy `external_pr` compatibility, strip `_V1`/`_V3` suffixes from internal protocol markers and `:v1:`/`:v3:` from HTML markers.

### Changed / 变更

- 同步重写 `docs/{zh_CN,en_US}/workspace-bridge.md` 并清理所有模板、技能、文档、`AGENTS.md`、`ROADMAP.md` 与离线回归测试中的 V1/V2/V3 说法与旧兼容分支。/ Rewrite `docs/{zh_CN,en_US}/workspace-bridge.md` and clean V1/V2/V3 wording and legacy branches across templates, skills, docs, `AGENTS.md`, `ROADMAP.md`, and offline regression tests.
- **不兼容升级说明 / Breaking change**: 已有本地桥接配置（`.cache/bridge.local.json` / `state.json` 含 `version: 3`）、旧标记镜像（`<!-- multica-bridge:v3:... -->`）或旧接单 Agent（`MULTICA_PRIVATE_INTAKE_V1` / `MULTICA_BRIDGE_INTAKE_V1`）不再兼容，需在活跃任务结束后停止桥接、执行 `--cleancache` 并重新配置。/ Existing local bridge configs/state containing `version: 3`, legacy `:v3:` mirror markers, or `_V1` intake Agent instructions are no longer accepted; after active tasks finish, stop the bridge, run `--cleancache`, and reconfigure fresh.

## v0.0.104 - 2026-12-07 · 优化面向人类确认的消息格式与信息密度 / Improve human confirmation formatting and signal-to-noise ratio

### Changed / 变更

- `scripts/multica-bridge/single_task.py` 支持多行 Markdown 格式的 `BRIDGE_UPDATE:`（首行 `BRIDGE_UPDATE: question|progress|blocked`，换行后直接写标准 Markdown 正文），同时保持对旧单行 JSON 格式的向后兼容，避免在任务评论中出现大段带 `\n` 转义符的原始 JSON。/ Support multi-line Markdown `BRIDGE_UPDATE:` (`BRIDGE_UPDATE: question|progress|blocked` on line 1 followed by native Markdown) in `scripts/multica-bridge/single_task.py` while keeping legacy single-line JSON backward-compatible, eliminating raw `\n`-escaped JSON walls in Issue comments.
- 更新 `single-task-protocol.md`、中英文 Leader / PrivateIntake / 三个 Squad Starter 模板、`mirror-intake` 参考文档与 `scripts/multica-bridge/README.md`：明确面向人类确认（G0 / G4 / 澄清升级）采用“结论与动作置顶 + 明确回复口令 + 精简决策要点”的多行 Markdown 写法，把常规仓库纪律、具体测试命令、代码路径、函数名、commit hash 与单测条数留在私有记录或 `BRIDGE_VERIFIED: PASS` 中。/ Update `single-task-protocol.md`, bilingual Leader / PrivateIntake / three Squad Starter templates, `mirror-intake` references, and `scripts/multica-bridge/README.md` to require decision-first multi-line Markdown for human confirmations (G0 / G4 / escalations) with concrete action items and reply phrases at the top, keeping routine repo boilerplate, CLI commands, file paths, function names, commit hashes, and test counts in private execution/verification records.

## v0.0.103 - 2026-12-06 · 移除小队 `multica-*` 技能白名单隔离规则 / Remove Squad `multica-*`-only skill isolation rule

### Removed / 移除

- 移除所有中英文 Agent / Squad / `MULTICA.md` 模板中的「仅允许使用 `multica-*` 技能」及高优先级外部技能冲突阻塞规则，不再限制小队任务使用仓库或宿主中的非 `multica-*` 技能。/ Remove the `multica-*`-only skill restriction and external-skill conflict blocking rule from all Chinese and English Agent, Squad, and `MULTICA.md` templates; Squad tasks are no longer restricted from using repository or host non-`multica-*` skills.
- 移除 `runtime_preflight.py` 与 `task_preflight.py` 中对非 `multica-*` 技能计数（`non_multica_count`）、`boundary` / `declared_conflict` 声明校验、`allowed_task_skills` 与 `isolation` 字段的检查，仅保留角色身份与必需 `multica-*` 技能缺失检查。/ Remove `non_multica_count`, `boundary` / `declared_conflict` instruction checks, `allowed_task_skills`, and `isolation` fields from `runtime_preflight.py` and `task_preflight.py`, retaining role-identity and missing required `multica-*` skill checks.

### Changed / 变更

- 同步更新 `AGENTS.md`、双语 `README`、`QUICK-START`、`role-skills-architecture.md`、`workspace-bridge.md`、`single-task-protocol.md`、`scripts/multica-sync/README.md`、`project_setup.py`、`setup_wizard.py` 及离线回归测试。/ Align `AGENTS.md`, bilingual `README`, `QUICK-START`, `role-skills-architecture.md`, `workspace-bridge.md`, `single-task-protocol.md`, `scripts/multica-sync/README.md`, `project_setup.py`, `setup_wizard.py`, and offline regression tests.

## v0.0.102 - 2026-12-06 · 支持 Antigravity runtime 设置与已有 Agent 受控切换 / Add Antigravity runtime support and safe runtime switching

### Added / 新增

- `multica-setup.py` / `setup_wizard.py` 新增 `--provider` 参数替代旧 `--agent`（支持 `codex` / `antigravity`，缓存字段同步改为 `provider`）：按 `provider` 筛选或校验所选 runtime，Antigravity Agent 默认保持空 `custom_args`（Multica daemon 的 `antigravity` 后端已内置 `--dangerously-skip-permissions`）并保留已有非空自定义参数。/ Replace `--agent` with `--provider` (`codex` / `antigravity`, with setup cache field renamed to `provider`) in `multica-setup.py` / `setup_wizard.py`: filter or verify runtimes by `provider`, keep Antigravity default `custom_args` empty (Multica daemon's `antigravity` backend already hardcodes `--dangerously-skip-permissions`), and preserve existing nonempty custom arguments.
- `agent_args.py`、`multica_client.py` 与 `bootstrap_squad.py` 支持在显式切换目标 runtime 时更新已有目标 Agent 的 `runtime_id` 并回读验证：从 Codex 切到 Antigravity 时自动清理受管的 `CODEX_ARGS`，切回 Codex 时补齐默认参数，遇到非受管自定义参数时拒绝覆盖并阻断。/ Support switching existing target Agents' `runtime_id` with read-back verification in `agent_args.py`, `multica_client.py` and `bootstrap_squad.py` when a different runtime is explicitly selected: clear managed `CODEX_ARGS` when moving from Codex to Antigravity, fill Codex defaults when moving back, and block on unmanaged custom arguments.

### Changed / 变更

- 强化 `.agents/skills/multica-setup/SKILL.md` 与 `references/workflow.en.md`：发现工作区同时存在多个 provider（如 `codex` 与 `antigravity`）且用户未明确指定时，主动在对话中展示名称与 `provider` 让用户选择；同步更新 `references/lifecycle.md`、双语文档与离线回归测试。/ Strengthen `.agents/skills/multica-setup/SKILL.md` and `references/workflow.en.md` to proactively ask the user to choose between available providers (such as `codex` vs `antigravity`) with candidate names and providers when unspecified; align `references/lifecycle.md`, bilingual guides and offline regression tests.

## v0.0.101 - 2026-12-06 · 清理平台技能凭据回退死代码 / Remove duplicate credential fallbacks in platform skills

### Changed / 变更

- 清理 Jenkins `credentials.py` 以及 Jira / Confluence / PRD 发布技能 `credentials.sh` 中重复的环境变量回退和误导性优先级注释，解析行为不变。/ Remove duplicated env-var fallbacks and misleading priority comments in Jenkins `credentials.py` and the Jira / Confluence / PRD-publish `credentials.sh`; resolution behavior is unchanged.

## v0.0.100 - 2026-12-06 · 清理子任务分流与 v3 个人区镜像接入 / Remove child-task intake and route non-external v3 mirrors through multica-create-issue

### Removed / 移除

- 彻底移除 v2 `BridgeInterface` 接口父镜像、创建执行子任务分支（`interface-child` / `MULTICA_CREATE_ISSUE_INTERFACE_V1`）、`interface-setup`、`bridge_configure.py`、`config_transition.py` 及对应模板与旧测试，仅保留 v3 单任务模型。/ Remove v2 `BridgeInterface` parent mirrors, the `interface-child` (`MULTICA_CREATE_ISSUE_INTERFACE_V1`) branch, `interface-setup`, `bridge_configure.py`, `config_transition.py`, their templates and v2 interface tests, retaining only the v3 single-task model.

### Changed / 变更

- 在 v3 单任务桥接中新增个人区镜像接入 Agent（`PrivateIntake` / `MULTICA_PRIVATE_INTAKE_V1`）与 `multica-create-issue` 镜像接入分支（`MULTICA_CREATE_ISSUE_MIRROR_V1`）：非 `external` 共享 Issue 同步到个人区后先交给 `PrivateIntake` 原位整理模板正文（完整保留头部标记、绑定 JSON 与只读预检）并精确派发固定开发/修复 Squad，不新建子任务或第二张 Issue；`external` 任务免除模板整理直通固定小队 Leader，中途加 `external` 亦立即跳过模板整理转交小队。/ Add private mirror intake (`PrivateIntake` / `MULTICA_PRIVATE_INTAKE_V1`) and the portable `multica-create-issue` mirror-intake branch (`MULTICA_CREATE_ISSUE_MIRROR_V1`) to v3 single-task bridging: non-`external` mirrors pass through `PrivateIntake` to format the template in place (preserving the header marker, binding JSON and read-only preflight) and assign that SAME mirror Issue to the fixed Squad without child tasks, while `external` tasks bypass template intake directly to the fixed Squad Leader (including mid-flight opt-in).
- 同步更新 `single_task.py`、`single_setup.py`、`task_preflight.py`、`setup_cleanup.py`、`runtime_preflight.py`、`single_configure.py`、双语文档与离线回归测试。/ Align `single_task.py`, `single_setup.py`, `task_preflight.py`, `setup_cleanup.py`, `runtime_preflight.py`, `single_configure.py`, bilingual guides and offline regression tests.

## v0.0.99 - 2026-12-06 · 单任务桥接与真实门禁引用 / Single-task bridging with real gate references

### Changed / 变更

- 共享源直接对应一张带源编号前缀的个人区执行任务，后台负责唯一映射、预检、固定小队分配及幂等回传；移除当前接入中的接口父镜像、执行子任务、接口模型转述及便携子任务 skill 安装。新配置 version=3，不做旧协议兼容迁移，旧已完成任务/证据保留历史。/ One source-prefixed private execution Issue per shared source, with background mapping/preflight/fixed-Squad assignment/idempotent return. Remove interface-parent/child tasks, model relay and portable child-intake provisioning from current intake. Fresh version=3 configuration without compatibility migration; retain completed historical tasks/evidence.
- 保留实际非 Leader 产出、Leader 独立核验、人类 G0/G4；bridge_delivery 只引用既有真实证据/批准，后台验证作者、小队成员身份与先后关系，缺证/旧验收/取消/变更均不能完成源。允许在共享源或同一个人任务明确批准，避免额外跨区确认。external 显式分支仍由人类完成确认替代已跳过的内部证明，不要求 PR/hash 或第二次验收。/ Preserve actual non-Leader production, independent Leader verification and human G0/G4. bridge_delivery references existing evidence/approval; validate authors/membership/ordering and reject missing proof, stale acceptance, cancellation or changes. Accept human approval on the source or same private Issue. Explicit external completion replaces only skipped internal evidence without required PR/hash or another acceptance.
- 日常使用指派人服务端过滤和源索引精确查询，保留完整分页、创建未决阻断、唯一性及归属/Project/预检校验；公开机器消息统一 /note。同步当前短流程指令、双语指南/流程图及失败恢复/自批/伪验收/去重回归。新版真实单任务联调进行中，尚未代签人类 G4。/ Use server-side assignee and source-index queries while retaining complete pagination, uncertain-create holds, uniqueness and ownership/Project/preflight checks. All public machine messages use /note. Align short-flow instructions, bilingual guides/diagrams and recovery/self-approval/false-acceptance/deduplication regressions. Live single-task validation remains in progress without signing human G4.

## v0.0.98 - 2026-12-06 · 私有任务显示共享源编号 / Shared source references in private task titles

### Changed / 变更

- 新父镜像与执行子任务标题统一为 `[共享源编号] 任务标题`；bridge 将源编号传给接口，缺失时回退源 UUID，不重复添加前缀。标题不参与身份、去重或恢复，既有任务不自动改名/重建；显式改名保留状态、归属和关联且不启动模型。同步双语协议与命名回归。/ Prefix new parent/child titles with the shared source identifier, passing it through the bridge brief, falling back to the source UUID and avoiding duplicate prefixes. Titles never determine identity/deduplication/recovery. Do not automatically rename/recreate existing tasks; explicit renames preserve status/ownership/links without model startup. Align bilingual protocols and regressions.

## v0.0.97 - 2026-12-06 · 接单降噪、自动预检与独立迁移 / Quiet intake, automatic preflight and narrow migration

### Changed / 变更

- 桥接公开回写采用平台 /note 备注，不唤醒共享接单 Agent；人类 /note 明确只记事不转入私有执行。接单回执改由桥接确定性投递并使用跨运行幂等键，共享身份无工具静默，普通人类评论仍可能产生一次模型运行，不宣称零调用。新写入持久化实际投递正文，旧未确认写入保留原字节重试。/ Use platform /note for public bridge feedback to avoid receipt-Agent wakeups; respect human-only notes. One deterministic bridge-owned cross-run idempotent receipt with a tool-free silent shared identity, without promising zero calls for ordinary human comments. Persist rendered write intents and preserve pre-upgrade retry bytes.
- V2 首次私有指派前自动采集并嵌入任务绑定只读宿主预检，完整转入执行任务；核验来源/配置/时刻与摘要防篡改，不把清单、角色声明或未知项当实际隔离通过，不自动批准 G0/G4。仅检查真实所选能力池，不误算未选可选 Reviewer。/ Automatically embed task-bound read-only preflight before v2 private dispatch and preserve it in the child, checking source/config/time/digest without equating inventory/declarations/unknowns to invocation isolation or human approval. Exclude unselected optional Reviewers.
- 新增 multica-setup --mode bridge-config：默认预览，--apply 才迁移现有 v2 接单配置，不运行产品/Project 初始化；保留旧空 Project、历史映射与路线，相同配置只读复用，变更需无未完成映射并恢复原桥接运行状态。配置/状态中断可按保存回执恢复，冲突保留不覆盖。/ Add preview-by-default bridge-config with explicit --apply for existing v2 intake, without product/Project setup. Preserve legacy null Projects/history/routes, reuse identical config read-only and restore original service state; changes require no pending maps. Recover interrupted config/state pairs from saved receipts and block conflicting edits.
- V2 最终摘要统一使用接口回传的中性来源说明，不再在已验收后错误写“独立核验仍待完成”；独立核验与人类 G4 门禁不变。更新双语说明、流程图与针对性回归，真实新版联调另记结果。/ Use a neutral interface-reported v2 summary instead of incorrectly saying independent verification is still pending after acceptance; preserve verification/human G4 gates. Align bilingual docs/diagrams/regressions and record the new live test separately.
- 新版真实原生 CLI/API 联调已完成独立核验、人类 G4 与原链回传：源/父/子均 done、映射 synced、待处理为 0；自动预检无需手工补交、回执及中性最终摘要各一次，最终 /note 无额外接单运行，重复观测无重复回传。普通人类评论仍可能零工具静默运行；旧空 Project、路线与历史保留，桥接持续运行。初次 Windows helper 取消失败未改写为成功，未扩大共享身份权限，不代表业务/部署或完整隔离通过。/ Optimized live native CLI/API validation completed independent verification, human G4 and original-chain return: done source/parent/child, synced mapping and zero pending; no manual preflight uploads, one receipt and neutral final summary, no extra intake run from the final /note or duplicate return on repeated observation. Ordinary human comments may still trigger zero-tool silent runs. Preserve legacy null Project/routes/history and running bridging. Retain the initial Windows helper cancellation without expanded privileges or claims of business/deployment/full-isolation acceptance.

## v0.0.96 - 2026-12-06 · Agent 接单真实控制面联调 / Live Agent-intake control-plane validation

### Added / 新增

- 记录既有 v2 Agent 接单的真实原生 CLI/API 无代码联调：共享入口创建/回读、运行中相同配置复用、无标签指派、唯一父子任务、单次回包转交、实际执行与独立复核、人类 G4 后完成回传与最终摘要去重；保留原路线、历史映射和旧空 Project。/ Record live native-CLI/API no-code Agent intake: entry creation/read-back, identical running-setup reuse, label-free assignment, unique parent/child, one probe relay, actual execution/independent review, human G4 completion return and final-summary deduplication, preserving routes/history/legacy null Project.
- 明确缺少任务宿主预检时 blocked、补证核对后恢复的真实门禁行为，以及未覆盖 UI、业务、external、故障恢复和完整隔离的边界。原始证据与真实身份只保存在 Git 忽略的本地记录。/ Document actual blocking for missing task-scoped host preflight and recovery after evidence assessment, with UI/business/external/fault-recovery/full-isolation limitations. Raw evidence and real identities remain in ignored local records.

## v0.0.95 - 2026-12-06 · Agent 接单默认开启 / Agent intake enabled by default

### Changed / 变更

- multica-setup 新桥接默认启用 Agent 接单，不必额外传 --agent-intake；--no-agent-intake 可关闭。保留已有缓存值及缺少新字段的旧桥接模式，不自动开启桥接或启动服务。独立 interface-setup 的兼容默认值保持不变。/ New unified bridges enable Agent intake by default without --agent-intake; --no-agent-intake opts out. Preserve cached preferences and legacy bridge modes, without enabling bridging or starting services automatically. Standalone interface-setup retains its compatibility default.
- 同步双语说明、流程图、宿主 skill 与默认值回归；成员/标签回放明确选择 --no-agent-intake，保留两条路径的覆盖。/ Align bilingual guidance, diagrams, host skill and default regressions; member/label replays explicitly select --no-agent-intake to retain both workflows' coverage.

## v0.0.94 - 2026-12-06 · 可选共享区 Agent 接单 / Optional shared Agent intake

### Added / 新增

- multica-setup 新增缓存式 `--agent-intake` / `--no-agent-intake` 开关，新设置默认关闭，须配合桥接。开启后按当前用户 username（缺失回退 name）创建或复用“用户名 + 接单Agent”，如 `alice接单Agent`；共享区活动任务直接指派即接入，无需 hand-off。external 仍在指派前添加。/ Add cached optional Agent intake, off for new setups, requiring bridging. Create/reuse `<username>接单Agent` (profile name fallback); active shared Issues enroll by assignment without hand-off. Add external before assignment when needed.
- 固定并回读共享接单 Agent 的工作区、所有权、调用权限、runtime 和受管绑定；默认按同 daemon/provider 查共享 runtime，歧义用 --intake-runtime；共享角色不持私有凭据、不实现、不代签 G0/G4。提供双语可复制角色及配置样例，仍为实验性。/ Pin and read back intake identity, ownership, access, runtime and managed binding. Match the shared runtime by daemon/provider or exact --intake-runtime. The shared role holds no private credentials, implements nothing and cannot approve human gates; bilingual role/examples remain experimental.

### Changed / 变更

- Skill 正文及附件、Agent Instructions、Squad 配置均先回读比较；相同内容跳过更新，成员与技能绑定仅补缺口，预检仍重新读取。/ Read back and compare Skill bodies/attachments, Agent Instructions and Squad configuration; skip identical resource updates, fill only membership/binding gaps and refresh read-only preflight evidence.
- 重复设置复用原身份和相同配置；已运行桥接可只读核验相同接口配置，创建响应丢失后回读受管 Agent 并补齐归属记录。接入方式切换要求桥接停止且无未完成映射，保留已完成映射与转换备份；清理仅纳入关联本执行区的受管共享接单资源，不扫描删除其他团队资源。/ Reuse identities and unchanged config on repeats, verify identical running interface setup without writes, and recover managed Agents/ownership receipts after lost creation responses. Intake transitions require stopped bridging and no pending mappings, preserving completed maps and transition backups. Cleanup includes only specifically owned shared intake resources associated with this execution workspace.
- 同步双语快速上手、流程图、宿主 skill 与方法文档，并补充默认关闭、重复设置、恢复、来源筛选、标签保留及边界回归；离线回归不代表真实共享区模型接单已验收。/ Align bilingual guides, diagrams, host skill and methodology, with default-off/repeat/recovery/source-filter/label-preservation/boundary regressions. Offline checks do not establish live shared-workspace model acceptance.

## v0.0.93 - 2026-12-06 · 接入标签 hand-off / hand-off enrollment label

### Changed / 变更

- 默认桥接接入标签由 `private-agent` 改为 `hand-off`，同步配置样例、双语说明、Starter 与回归夹具；`external` 仍单独选择外部实施，指定成员与活动状态筛选不变。/ Rename the default bridge enrollment label from `private-agent` to `hand-off` across examples, bilingual guidance, Starters and regression fixtures. `external` still selects external implementation separately; member and active-status filters remain unchanged.
- 补齐双语快速上手、桥接及 FLOW 流程图：直接在 Multica 给配置成员的活动 Issue 添加 `hand-off` 接入；首次外部实施先加 `external` 再加 `hand-off`，CLI 接入为可选入口，图中区分内部验收与外部人类完成确认。/ Complete bilingual quick-start, bridge and FLOW diagrams with native Multica enrollment, `external` before `hand-off` for initial external work, optional CLI enrollment and separate internal acceptance/external human-completion branches.
- 已有配置不会自动改写标签或身份指纹；迁移须先停止桥接、备份并核对原映射，再显式同步远端标签、本地配置与状态，保留原父子任务及恢复记录。/ Existing configurations keep their explicit label and identity fingerprint. Migration requires stopping the bridge, backing up and checking mappings, then explicitly aligning the remote label, local configuration and state while preserving parent/child tasks and recovery records.

## v0.0.92 - 2026-12-06 · 外部流程人工完成确认 / Human-confirmed external completion

### Changed / 变更

- 外部模式改为“复制需求给外部 → 内部等待 → 人类明确确认已完成即 G4 → 完成回传”。不再要求 PR、commit hash、产物链接、远端核验或第二次验收；可选 commit 仅作备注，实现/测试/提交/合并/部署全部交外部负责。默认内部流程不变。/ External mode now uses copied requirements, internal waiting and one explicit human completion confirmation as G4 before return. PR, commit hash, links, remote verification and a second acceptance round are not required; optional commits are notes and all implementation/test/commit/merge/deploy activities stay external. Internal defaults remain unchanged.
- 同步双语 Leader/Starter/接口/建单协议、说明与流程图；external_execution 使用 version=2、mode=external、awaiting_external/accepted 与人类 completion_ref，保留旧 external_pr 记录为历史、原任务/桥接身份与父子 done/有效摘要门槛。真实模型人工交接联调继续列入 ROADMAP。/ Align bilingual prompts, intake, guides and diagrams with version=2 external receipts, awaiting_external/accepted phases and human completion_ref. Preserve legacy receipts/history, task/bridge identities and both-done/valid-summary return gates. Track live manual handoff validation on ROADMAP.

## v0.0.91 - 2026-12-05 · 简化外部实施操作 / Simplify external implementation interaction

### Changed / 变更

- 外部模式首次直接贴 PR 链接，后续用普通“请修改 / PR 已更新 / 验收通过”评论；不强制命令前缀、重复链接或 SHA，旧 EXTERNAL_PR / EXTERNAL_REWORK / EXTERNAL_ACCEPT 兼容。已有有效 G0 直接引用；版本变化由 Leader 展示新版本并重新请求验收，不再要求重复回贴。/ Accept a direct first PR URL and ordinary change/update/acceptance replies without required prefixes, repeated URLs or SHA. Keep legacy formats compatible, reuse valid G0 and refresh changed revisions for new acceptance without another return URL.
- 精简双语 Leader/三个 Starter 指令，将恢复细节集中到交接协议；删除 FLOW 重复的默认流程段落，压缩用户指南与流程图。修正接口完成段落无条件索取内部独立证据与外部分支冲突的问题；保留作者授权、唯一 PR、版本绑定、人类 G4、默认内部流程及真实联调待验证的边界。/ Compact bilingual Leader/Starter prompts around one recovery protocol, remove duplicate default-flow prose and simplify guides/diagrams. Make interface evidence requirements explicitly mode-dependent while preserving authorization, fixed PR/revision, human G4, internal defaults and pending live validation.

## v0.0.90 - 2026-12-05 · 外部实施全过程与流程图 / External workflow walkthrough and diagrams

### Changed / 变更

- 补齐中英文共享 Issue → 接口父镜像 → 唯一 Squad 子任务 → 外部多轮实施 → 手动 PR 回交 → 直接人类 G4 → 父子完成与源任务回传的全过程、Mermaid 流程图、阶段/职责表和同一 PR 两轮交接示例；FLOW 增加默认/外部模式分支对照图，README 增加完整说明入口。/ Add bilingual end-to-end bridge/external implementation walkthroughs, Mermaid diagrams, phase/responsibility tables and a two-round same-PR example; add internal/external branch comparisons to FLOW and full-guide links to README.
- 明确状态表描述个人区执行子任务，源任务不逐阶段同步；用户无需填 SHA，版本更新使旧验收失效，默认内部门禁与线上尚未更新/真实联调待验证的范围不变。/ Clarify child-only waiting states, unchanged source status until completion, automatically read SHA and stale acceptance invalidation without changing default internal gates or online/live-validation boundaries.

## v0.0.89 - 2026-12-05 · 外部实施手动 PR 回交 / Manual external PR handoff

### Added / 新增

- 显式 `external` label 请求整项外部实施；G0 → blocked 等 PR → 直接人类 G4，跳过内部实现/设计/测试/独立验证/评审/部署为 SKIPPED_EXTERNAL。手动 EXTERNAL_PR / EXTERNAL_REWORK / EXTERNAL_ACCEPT 仅需 PR 链接，Leader 自动读取 SHA；返工固定同一 PR，持久化版本/评论/验收历史，更新使旧验收失效。/ Add per-Issue external implementation opt-in with human G0, blocked PR wait and direct human G4, marking internal stages SKIPPED_EXTERNAL. Manual return/rework/acceptance need only PR URLs; Leaders read SHA, preserve same-PR history and invalidate stale acceptance.
- v2 对已有映射新增 external 持久化一次模式通知，恢复/重试去重，通知或新回复后要求新最终摘要；接口包携带双语交接协议。/ V2 persists one mode notification for newly labeled mappings, deduplicates retries/restarts and requires fresh final summaries after delivery/new replies; bundle the bilingual handoff protocol.

### Changed / 变更

- 同步 Leader、三个 Starter、Issue 模板、接口/宿主建单与流程文档，保留默认 internal、固定路由/唯一子任务/Project、人工 G0/G4；reviewed 仅在明确批准的外部分支跳过内部两层。没有自动 PR 监听、在线配置迁移或真实模型验证声明，后续联调记录于 ROADMAP。/ Align Leaders, all Starters, Issue templates, intake and docs; preserve internal defaults, fixed linkage/Project and human gates. Reviewed layers are skipped only in an explicitly approved external branch. No automatic PR watcher, online migration or live-model validation claim; track validation on ROADMAP.

## v0.0.88 - 2026-12-05 · 实现技能职责与输入澄清 / Clarify implementation ownership and inputs

### Changed / 变更

- 前后端实现技能按本次范围读取上游：自包含 Issue 直接读取，外部需求及已提供的相关引用按条件取回；缺少新 PRD / 设计文档不单独构成 BLOCKED，保留必需输入与 reviewed 工作包要求。/ Read implementation inputs by task scope: use self-contained Issues directly and retrieve linked requirements and supplied relevant references conditionally. Missing new PRD / design documents alone do not block work; essential inputs and enabled reviewed work-package requirements remain mandatory.
- 明确 API 契约仅由 BackendDev 更新 / 发布，FrontendDev 读取稳定引用；同步中英文技能，移除后端技能中的前端说明发布职责，并让前端简短对接说明可留当前 Issue。/ Make BackendDev the sole contract update/publication owner and FrontendDev a reader of stable references. Align bilingual skills, remove frontend-note publication from backend duties and permit short frontend integration notes in the current Issue.

## v0.0.87 - 2026-12-05 · 默认短流程 / Short flow by default

### Changed / 变更

- 开发 / 修复队默认 G0 → 最少实现者一次完成方案、实现、自测 → Leader 独立验证 → G4；按真实依赖及高风险增加设计、契约、Tester、独立 Reviewer 和部署，保留人类确认、in_review、必需检查与 reviewed 已启用产物两层门禁。/ Default development/fix to human G0, one plan/implementation/self-test delivery by minimum implementers, Leader independent verification and human G4; add design, contracts, testing, independent review and deployment by dependencies/risk, retaining required checks, in_review and reviewed artifact gates.
- 同步中英文 Squad、共享角色、实现 / 测试编排 / 验证技能、README 与方法文档；核查同版本 / 范围 / 环境的可信独立证据后复用，缺口复跑，修改只重验受影响部分。短说明留当前 Issue，完整日志用稳定引用；不强制普通任务新建 PRD、未变化契约或 T1/T2/T3 全套。真实 token / 时间 / 返工对照仍待 ROADMAP 验证，不改变建队人数或自动迁移线上配置。/ Align bilingual Squads, shared roles, implementation/testing/verification skills, README and methodology. Inspect and reuse trustworthy same-revision/scope/environment independent evidence, rerun gaps and affected checks, and reference full logs from short Issue notes. Ordinary tasks need no new PRD, unchanged contracts or full T1/T2/T3. Live token/time/rework comparisons remain pending; no roster changes or automatic live migration.

## v0.0.86 - 2026-12-05 · 先推断再澄清 / Infer before clarifying

### Fixed / 修复

- 执行子任务从 blocked 恢复为 in_progress 时，持久化一次恢复通知并唤醒接口，避免父任务继续显示旧阻塞；不自动完成源任务。控制面只读任务可用当前 Issue 的完整版本化附件交付 T1 与独立评审，不强制开通 Confluence / JIRA / XMind；保留业务测试的部署、独立验证与人类门禁。/ Persist one resume notification when a child returns from blocked to in_progress without completing the source. Permit full versioned Issue attachments for explicitly bounded control-plane T1/review without extra external platforms, retaining business-test deployment, independent verification and human gates.

### Changed / 变更

- 宿主建单与接口子任务共用 INTAKE_INFERENCE_V1：先从标题、标签、上下文和已有回复补齐最小目标、范围和验收，区分事实 / 推断 / 待确认项；明确目标可先派发只读调查，只对影响范围、路由、授权或验收的关键歧义问一个问题。补充“测试桥接”“修复登录 500”“增加导出”的有界解释，保留 G0/G4、恢复身份与独立验证。/ Share evidence-based inference across host/interface intake, derive minimal scope/acceptance, distinguish facts/inferences/unknowns, allow bounded read-only investigation and ask one consequential question only. Include short-input examples while retaining human gates, recovery identity and independent verification.
- 接口专用包同时携带三份 Issue 模板与推断规则附件，更新双语 Agent Instructions、父任务 brief、使用说明与安装 / 复用回归。规则声明与安装回读不等于短标题真实模型推断已验收，继续在 ROADMAP 跟踪。/ Bundle inference rules alongside the three Issue templates; align bilingual Instructions, parent briefs, docs and provisioning/reuse regressions. Declarations and read-back do not establish live short-title inference acceptance; track it in ROADMAP.

## v0.0.85 - 2026-12-05 · 产品 Project 关联 / Product Project binding

### Added / 新增

- setup 创建或精确复用执行区 Project，同时关联仓库 URL 与同机本地目录；支持 `--project`、按顺序配对的 `--repo` / `--repo-url`、多仓单产品、只读预览、身份回读、并发锁与未知写入恢复。/ Provision or exactly reuse an execution Project, attach both repository URLs and verified same-device directories, with --project, ordered --repo/--repo-url pairs, multi-repo products, read-only plans, read-back, locking and uncertain-write recovery.

### Changed / 变更

- v2 镜像显式指定固定 Project，接口 skill 创建 / 恢复子任务时继承并核验父 Project；归属不符阻塞，旧版指纹兼容，空旧映射可显式升级，非空映射不自动迁移。保留用户已有资源与模式，cleanup 不删除 Project / 资源，cleancache 保留 Project 恢复记录。同步中英文文档、接口模板与隔离回归；真实工作区配置及模型接单验收仍待验证。/ Pin v2 mirrors to the execution Project, inherit/verify it for interface children and hold mismatches. Preserve legacy fingerprints and allow explicit empty-map upgrades only. Preserve existing resources/modes and Project recovery through cleanup/reset. Align bilingual docs, interface templates and offline regressions; live provisioning/model acceptance remains pending.

## v0.0.84 - 2026-12-05 · 认证与对话设置分离 / Separate authentication from chat-guided setup

### Added / 新增

- 统一入口增加 `--mode auth`，只隐藏输入、验证并保存 API Token 后退出；`--mode discover` 只读返回脱敏的工作区 / runtime 候选 JSON，`--non-interactive` 禁止设置流程全部终端提问。/ Add auth-only masked Token validation/persistence, read-only sanitized workspace/runtime JSON discovery and a noninteractive setup flag disabling all terminal prompts.

### Changed / 变更

- 中英文 `multica-setup` skill 将工作区、runtime、项目事实与桥接选择留在 coding agent 对话内，由宿主查询候选并传入 selector 执行；补认证只交付 auth 命令，保留直接 CLI 完整设置用法。同步使用指南与离线回归，真实 skill 引导仍待验证。/ Keep workspace/runtime/context/bridge decisions in coding-agent chat, with host discovery and selector-based execution; hand off only auth for missing credentials while retaining direct CLI onboarding. Align guides and offline regressions; live skill guidance remains pending.

## v0.0.83 - 2026-12-05 · 全部本地配置与恢复数据集中 / Centralize local configuration and recovery

### Changed / 变更

- 本机连接 / 环境、桥接配置、创建记录、自定义建队、建单恢复与桥接运行目录 / 日志 / 重置备份统一默认位于根目录 `.cache/`，同步统一入口、API 客户端、launcher、bootstrap、桥接与建单脚本。源码样例继续保留在 scripts，显式配置 / 输出路径保持调用者语义。/ Default connection/environment, bridge configuration, creation receipts, custom bootstrap, intake recovery, bridge runtime/logs and reset backups to root .cache across the unified entry, API client, launcher, bootstrap, bridge and intake helper. Keep source examples in scripts and honor explicit caller-selected paths.
- 旧位置只读兼容，写入时迁移配置及映射 / 日志 / 任务进度；拒绝链接、配置冲突、双状态目录、并发改动及活动旧桥接 / 建单，不通过重建任务重置恢复身份。cleancache 覆盖新旧配置，保留创建记录和恢复备份。同步中英文说明、技能、配置样例与隔离回归；真实迁移验收仍列入 ROADMAP。/ Read legacy locations without writes and migrate configuration, mappings/logs and task progress during explicit writes. Refuse links, configuration/dual-directory conflicts, races and active legacy operations rather than resetting recovery identity. Cleancache covers both configuration locations while retaining receipts/backups. Align bilingual docs/skills, source examples and isolated regressions; track live migration separately.

## v0.0.82 - 2026-12-05 · 缓存集中到 .cache / Centralize caches under .cache

### Changed / 变更

- 选择缓存与预检报告统一写入模板库根目录 `.cache/setup.local.json` / `.cache/preflight.local.json`，加入目录级 Git 忽略，与调用目录无关。旧同步目录缓存继续只读兼容，run 在安全写入新文件并核对并发修改后移除旧副本；选择冲突停止，预览不创建目录或迁移文件。`cleancache` 同时清理新旧路径，连接配置、资源创建记录和桥接恢复位置保持独立。/ Write selections/preflight reports to repository-root .cache/setup.local.json and .cache/preflight.local.json with directory-level Git ignore, independent of caller cwd. Read legacy sync-directory caches without writes; run safely saves replacements and checks concurrency before retiring old copies. Conflicting selections stop and preview creates/migrates nothing. Cleancache covers both locations while connection settings, creation receipts and bridge recovery remain separate.
- 同步中英文指南、结构图、宿主 skill、验证快照与迁移 / 重置回归；真实旧环境迁移仍在 ROADMAP 跟踪。/ Align bilingual guides, structure diagrams, host skill, validation snapshots and migration/reset regressions; track real older-environment migration separately in ROADMAP.

## v0.0.81 - 2026-12-05 · 本地配置重置 / Local configuration reset

### Changed / 变更

- `cleancache` 现在一并删除已保存 API 地址 / Token 的连接配置、选择缓存、预检报告与活动桥接配置，让下次初始化从头配置。旧桥接映射与配置在启动 / 进程锁保护下转存到忽略的备份目录，避免孤立映射阻挡重新设置；桥接运行时拒绝重置，损坏 JSON 仍可离线处理。保留资源创建记录、日志、Issue 恢复、产品 / 宿主文件和原生 CLI 登录；父终端环境变量不变且仍会生效。/ Extend cleancache to delete saved API URL/Token connection settings, selections, preflight reports and active bridge config for fresh setup next time. Archive old bridge mappings/config under startup/process locks to avoid orphaned-state setup blocks; refuse reset while bridging runs and support corrupt JSON offline. Preserve creation receipts, logs, Issue recovery, product/host files and native CLI login; unchanged parent-terminal variables still apply.
- 同步中英文 skill、入口帮助与使用说明，增加离线重置、桥接备份 / 锁、并发新增配置保护和首次配置重入回归；本次未清理真实本地配置或远端资源。/ Align bilingual skills, entry help and guides; add offline reset, bridge archival/locking, concurrently created configuration protection and fresh-setup reentry regressions, without resetting real local settings or remote resources.

## v0.0.80 - 2026-12-05 · 宿主技能清单请求 ID 兼容 / Host inventory request ID compatibility

### Changed / 变更

- 修复真实 API 返回 32 位无连字符 UUID 时被宿主清单预检误判 INVALID_DATA，以及轮询客户端将请求键改写为 36 位形式的问题。请求 ID 仅接受 32 / 36 位非零 UUID，校验后保留原值；workspace/runtime 等实体身份规则不变。/ Fix INVALID_DATA for compact 32-hex inventory UUIDs and polling-client rewrites into hyphenated keys. Accept only compact/canonical nonzero request UUIDs and preserve the returned representation; entity identity rules remain unchanged.
- 隔离 API 改为模拟 pending → completed、32 位请求键并拒绝错误轮询路径；补充原值传递、格式兼容、恶意输入和轮询身份变化回归，同步双语文档。真实服务已直接读回 COMPLETED 与 8 项清单；完整初始化复验及回归按实际结果记录。/ Model pending-to-completed compact-key polling in the isolated API, reject rewritten paths and cover representations, malicious input and changed identities. Align bilingual docs. Direct live observation returned COMPLETED with eight skills; record full-entry revalidation/regression separately from those facts.

### Validation / 验证

- Python 完整回归 455 项通过（初始化 / 同步 256、桥接 173、辅助与原生 CLI 双语回放 26），文档一致性、diff 空白和修改实现的 Python 3.9 语法检查通过。真实统一入口退出 0，持久化 inventory=COMPLETED、count=8；11 名 Codex Agent 参数、产品上下文和本机 Codex 配置未变，未运行模型任务、提交或推送。/ All 455 Python regressions passed (256 onboarding/sync, 173 bridge, 26 helpers/native bilingual CLI replay), plus documentation/whitespace/Python 3.9 grammar checks. The live unified entry exited 0 with persisted inventory COMPLETED/count 8; eleven Agent argument arrays, product context and local Codex settings stayed unchanged. No model task, commit or push.

## v0.0.79 - 2026-12-05 · 无创建记录的旧资源清理 / Cleanup for pre-receipt installations

### Changed / 变更

- `cleanup` 不再因旧设置缺少创建记录而拒绝：自动结合配置名称、模板正文、技能绑定、小队成员 / Leader 与桥接受管标记恢复旧资源候选，兼容旧名称后缀、有依据的旧版正文、孤立技能与新旧混合清单。预览区分 `[legacy]` 及历史创建 / 复用的不确定性，正常确认或 `--yes` 即可清理，无需手工登记；确认后先保存恢复 ID 和正文 / 成员指纹，保留写前核验、共享引用保护、逐项回读及失败恢复。/ Recover legacy cleanup candidates without creation receipts through configured names, templates, skill bindings, Squad membership/Leader links and bridge markers, including old suffixes/prompts, orphan skills and mixed journals. Preview marks [legacy] and historical creation/reuse uncertainty; normal confirmation or --yes authorizes those IDs without manual enrollment. Persist recovered IDs/content/membership fingerprints before deletion and retain reference protection, read-back and resumable progress.
- 同步中英文 skill、入口帮助与使用说明，补充无记录清理的原生 CLI 隔离 API 回归；真实工作区验收继续在 ROADMAP 跟踪。/ Align bilingual skills, entry help and guides; add native-CLI loopback API regression for pre-receipt cleanup, with live-workspace acceptance still tracked in ROADMAP.

## v0.0.78 - 2026-12-05 · 设置资源与缓存清理 / Setup resource and cache cleanup

### Added / 新增

- `multica-setup` 增加 `cleanup` / `cleancache` 分支及统一入口 `--cleanup` / `--cleancache`，默认预览、显式 run 与确认后执行，支持组合；资源清理按 API / 工作区 / 创建返回 ID 清单进行，Squad / Agent 原生归档、Skill 删除，复用资源与无关引用受保护，逐项回读并保留失败进度。/ Add cleanup/cleancache skill branches and root flags with preview defaults, explicit run/confirmation and combination support. Scope resource cleanup by API/workspace/returned creation IDs, archive Squads/Agents and delete Skills, protect reused/shared resources and retain per-item verified progress on failure.
- 缓存清理仅移除选择和预检 JSON，支持损坏缓存离线清除；保留凭据、创建清单、桥接配置 / 映射、Issue 恢复和产品 / 宿主文件。同步中英文 skill 与指南、离线回归和 CI；真实清理验收列入 ROADMAP。旧设置没有创建记录时不按同名推断归属。/ Clear only selection/preflight JSON offline even when corrupt, preserving credentials, ownership receipts, bridge configuration/maps, Issue recovery and product/host files. Align bilingual skills/guides, regressions and CI; track live acceptance in ROADMAP without inferring legacy ownership from names.

## v0.0.77 - 2026-12-05 · Codex Agent 参数闭环与审查修复 / Verified Codex Agent arguments and review fixes

### Changed / 变更

- 建队直接设置目标 Codex Agent 的 `custom_args`，新建请求携带默认执行参数，空参数补齐后回读身份、runtime 与完整参数数组；保留已有非空自定义参数，取消 launcher 的工作区批量覆盖。桥接 Codex 接口使用相同默认参数并固定 runtime；预览和宿主预检保持只读。/ Bootstrap writes target Codex custom_args directly, includes execution defaults at creation and verifies identity/runtime/full argument read-back after filling empty values. Preserve nonempty custom arguments and remove the launcher workspace sweep. Codex interfaces use the same defaults and pin runtime; preview and host preflight remain read-only.
- 真实本地凭据、runtime 数据与依赖目录不进入技能上传包；补齐 config.local.env 的 Git 忽略。必需技能缺失保持 BLOCKED；显式 --token 在认证校验前生效。桥接每轮和写前核验接口受管标记、权限、参数、固定 runtime 与受管建单技能正文。同步双语指南与隔离回归。/ Exclude real local credentials, runtime data and dependencies from packages; ignore config.local.env. Block missing required skills and apply explicit --token before auth validation. Recheck interface ownership/permissions/arguments/pinned runtime and owned intake content each cycle and before writes, with bilingual guides and isolated regressions.

### Validation / 验证

- 完整离线回归通过：Python 初始化 / 同步 238 项、桥接 173 项、辅助与原生 CLI 双语回放 26 项；中英文 Node 回归 36 项；文档一致性、diff 空白检查及修改实现的 Python 3.9 语法检查通过。未执行真实服务写入、模型任务、提交或推送。/ Full offline regression passed: 238 onboarding/sync, 173 bridge and 26 helper/native bilingual CLI Python checks; 36 bilingual Node checks; documentation consistency, diff whitespace and Python 3.9 grammar checks passed. No live-service writes, model tasks, commits or pushes.

## v0.0.76 - 2026-12-05 · 设置到日常的完整流程 / Complete setup-to-daily flows

### Changed / 变更

- 中英文 QUICK-START 各收敛为两张完整流程图，独立 / 关联模式分别串联首次设置、日常与重启入口、runtime 准备、任务交付和按需维护；工作区关系并入图内分区，命令直接标注到对应步骤。移除分散的设置 / 关系 / 日常图，保留命令速查并同步 README 章节链接。/ Consolidate each quick start into two complete independent/linked flows covering initial setup, daily/reboot entry, runtime preparation, task delivery and on-demand maintenance. Merge workspace relationships into subgraphs and label commands on their steps, retaining command references and updating README anchors.

## v0.0.75 - 2026-12-05 · 日常使用流程图 / Daily usage flowcharts

### Added / 新增

- 在中英文 QUICK-START 的日常使用部分分别加入独立 / 关联模式流程图，标明 runtime 准备、可选原生登录与 daemon、桥接状态 / 按需启动 / 逐任务 opt-in / 暂停，以及只读检查和按需更新命令；首次设置图也使用完整入口命令，避免误当日常步骤。/ Add independent/linked daily flowcharts with runtime preparation, optional native login/daemon, bridge status/start/enrollment/stop and on-demand inspection/update commands. Use full entry commands in initial-setup diagrams to distinguish setup from daily use.

## v0.0.74 - 2026-12-05 · 设置后的日常使用说明 / Post-setup daily usage

### Changed / 变更

- 设置成功提示按独立 / 关联模式给出日常步骤、实际小队名与可复制命令，明确无需每日重跑初始化；关联模式优先仅启动桥接，任务逐条接入，并说明重启、状态、停止与按需检查 / 更新。原生 daemon 登录和启动单独标为可选，使用已发现 CLI 与安全 API 地址且不输出 Token；不自动执行提示中的命令。/ Print mode-specific daily steps, actual Squad names and copyable commands after setup, without daily initialization. Prefer bridge-only startup, per-task enrollment, reboot recovery, status/stop and on-demand inspection/updates. Separate optional native-daemon login/startup uses the discovered CLI and safe API origin without Tokens or automatic execution.
- 同步中英文 QUICK-START、GET-STARTED、宿主引导与生命周期参考，更新隔离输出检查及原生命令回放。/ Align bilingual quick-start/getting-started, host/lifecycle guidance and isolated output/native-command replay checks.

## v0.0.73 - 2026-12-05 · 本地回归边界与正文传递 / Local regression and description transport

### Changed / 变更

- 明确纯库 / CLI 本地回归与部署型 T3 的区别：范围已批准为无部署时可独立执行本地回归，G2.5 / 部署型 T3 记录有理由的 N/A；需要真实部署的范围仍保留门禁。同步 Tester、Squad 与中英文指南，并要求核对实际任务可写根。/ Distinguish library/CLI local regression from deployed T3, retaining real deployment gates when required and reasoned N/A for approved non-deployment scope. Align Tester, Squad and bilingual guides with actual writable-root checks.
- 接口建单协议明确 Windows 优先使用工作目录内的 UTF-8 description file，stdin 仅用于字节编码可靠的调用。/ Prefer a UTF-8 description file inside the current run directory on Windows; use stdin only with reliable byte encoding.

### Validation status / 验证状态

- 本次真实联调由用户要求停止，未完成两路端到端验收，也未将 ROADMAP 的待验证项标为通过。保留已有改动与本地证据；Windows helper 1223、运行工具边界与后续闭环仍不能宣称已全部解除。/ The user stopped live validation before both end-to-end routes completed. Keep changes and local evidence without marking roadmap validation passed; Windows helper 1223, tool-environment boundaries and the remaining round trip are not established as resolved.

## v0.0.72 - 2026-12-05 · 接口子任务统一建单 / Interface child intake

### Changed / 变更

- 受管接口必须调用 `multica-create-issue` 的 task-scoped 专用分支恢复 / 创建唯一执行子任务、按模板填写完整契约、精确分配并回读；保留固定父子映射、桥接执行派发与人工 G0/G4。桥接配置安装受管 skill 及三份模板、增量绑定并更新受管接口 Instructions；缺技能、同名非受管包或回读失败保持 BLOCKED。同步双语流程图、指南与隔离测试，真实模型两路调用继续在 ROADMAP 跟踪。/ Require the interface's task-scoped intake branch for templated unique-child recovery/creation, exact assignment and read-back, retaining fixed mappings, bridge dispatch and human gates. Setup provisions the owned skill/templates, adds its binding and updates owned Instructions; missing skill, unowned collisions or failed verification block. Align bilingual diagrams/guides and isolated regressions; track live model invocation separately.

## v0.0.71 - 2026-12-05 · 快速上手文件名大写 / Uppercase quick-start filenames

### Changed / 变更

- 将 `quick-start.md` / `quick-start.en.md` 改为 `QUICK-START.md` / `QUICK-START.en.md`，同步 README、Starter、宿主 skill、方法文档、ROADMAP 与一致性检查引用；保留历史更新日志中的旧名。/ Rename both quick-start files to uppercase and align current repository references/checks while retaining historical names in dated changelog entries.

## v0.0.70 - 2026-12-05 · 工作区模式图解 / Workspace mode diagrams

### Added / 新增

- 在中英文 quick-start 增加独立工作区与关联工作区的模式对照、设置 / 任务流程图及关系图，说明双队路由、runtime 与产品仓库、接口父子任务、显式启动 / 接入、人工 G0/G4 与完成回传条件。/ Add independent/linked workspace comparisons, setup/task flows and relationship diagrams to both quick starts, covering Squad routing, runtime/repository context, interface parent/child tasks, explicit startup/enrollment, human G0/G4 and completion-return conditions.

## v0.0.69 - 2026-12-05 · 文档与配置一致性刷新 / Documentation and configuration refresh

### Changed / 变更

- 按当前模板、名册和建队实现刷新双语入口、Starter、技能索引、挂载矩阵与 ROADMAP：统一 29 个共享技能、9 / 15 / 5 角色、Leader Agent 要求和 G2.5 流程；明确英文附件缺口、辅助脚本配置默认与统一入口默认的区别。/ Refresh bilingual entry points, Starters, skill inventories, binding matrices and roadmap against current templates/rosters/bootstrap: align 29 shared skills, 9/15/5 roles, Leader Agent requirements and G2.5; disclose English attachment gaps and distinguish helper configuration from unified-entry defaults.
- 修复失效章节锚点、重复更新日志版本号及平台凭据说明，历史迁移与验收记录明确保留其时间和范围。/ Fix a broken section anchor, duplicate changelog version and platform credential guidance; retain the dated scope of historical migration and acceptance records.

- 修复技能脚本中被误译的模块 / shell 路径与缺失共享解析器依赖；解析器随各技能打包，支持平铺安装和按角色分组目录，明确根目录与歧义时报错。修正文档中的 Jira 子命令、Confluence 参数及环境变量示例。/ Repair mistranslated Python/shell imports and missing shared-resolver dependencies. Package resolvers with each calling skill, support flat/grouped layouts and fail on ambiguous names or invalid explicit roots. Correct Jira subcommands, Confluence arguments and environment examples.

### Added / 新增

- 增加离线文档一致性检查与 CI，核对本地链接和章节、双语入口、技能索引、配置绑定、Starter 名册与更新日志版本；仅检查仓库文件，不读取本地凭据或调用真实平台。/ Add offline documentation consistency checks and CI for local links/anchors, bilingual entry points, skill inventories, configured bindings, Starter rosters and changelog versions; inspect repository files without reading local credentials or contacting live platforms.

### Pending / 待完成

- 英文 skill 附件仍有历史差异（详见 ROADMAP），本次明确其可用范围，未将接口示例宣称为已随包提供的实现。实验性宿主 skills 与真实业务交付验证继续按 ROADMAP 跟踪。/ English skill attachments retain historical gaps tracked in ROADMAP. This change clarifies their scope rather than presenting interface examples as shipped implementations. Experimental host skills and live business-delivery validation remain tracked separately.

## v0.0.68 - 2026-12-05 · 清理 BMAD 遗留 / Remove BMAD remnants

### Removed / 移除

- 移除版本控制中不再使用的 `_bmad/` 运行时、配置与桥接初始化的旧技能禁用参数兼容逻辑；受管接口仅接受空 runtime args，并同步中英文说明与回归。保留历史产物，本地旧渲染缓存加入忽略规则。/ Remove the unused tracked `_bmad/` runtime, configuration and legacy skill-disabling argument compatibility in interface setup. Owned interfaces now require empty runtime args; align bilingual docs and regressions, preserve historical output and ignore local legacy render caches.

### Changed / 变更

- 宿主预检与引导测试使用通用外部技能示例，保留所有现有技能和用户配置的只读保护。/ Use generic external-skill fixtures in host-preflight and onboarding tests while preserving read-only protection for existing skills and user configuration.

## v0.0.67 - 2026-12-05 · 入门指南按语言拆分 / Separate getting-started guides

### Changed / 变更

- 将混排的入门指南拆为中文版 `GET-STARTED.md` 和英文版 `GET-STARTED.en.md`，保留设置与需求建单说明，增加文件间语言切换，并同步 README、Starter、快速上手、文档与路线图引用。/ Split the mixed-language guide into Chinese `GET-STARTED.md` and English `GET-STARTED.en.md`, preserving setup and Issue-intake instructions, adding language switchers and aligning README, Starter, quick-start, documentation and roadmap references.

## v0.0.66 - 2026-12-05 · 自然语言需求建单 / Natural-language Issue intake

### Added / 新增

- 新增实验性宿主 skill `multica-create-issue`：从自然语言需求选择功能 / 评审 / Bug 模板，依据仓库事实整理范围与验收条件，仅询问关键未决事项，并创建 Issue、精确分配小队；同步英文、入门和文档入口。/ Add experimental host skill `multica-create-issue` for template-based natural-language feature/reviewed/Bug intake, evidenced scope/acceptance, minimal essential questions, Issue creation and exact Squad assignment, with English and documentation entry points.
- 配套标准库脚本默认只读，复用初始化凭据，使用 UTF-8 正文、请求标记、忽略的恢复记录和写前回读；同区分配使用 `--no-start`，团队模式复用 v2 桥接 opt-in 并区分源任务接入与子任务分配。附隔离回归，真实建单列入 ROADMAP，不自动代签门禁、启动服务或执行模型。/ Add a read-only-by-default stdlib helper reusing setup credentials, UTF-8 bodies, request markers, ignored recovery state and fresh read-back. Direct assignment uses `--no-start`; team mode reuses v2 opt-in and distinguishes source enrollment from child assignment. Include isolated regressions and track live validation in ROADMAP without approving gates, starting services or executing models automatically.
- Ubuntu / macOS 引导工作流覆盖宿主 skill 路径变更并执行需求建单隔离回归，不访问真实账号。/ Cover host-skill path changes and run isolated Issue-intake regressions in the Ubuntu/macOS guidance workflow without live accounts.

## v0.0.65 - 2026-12-05 · 精简小队名称 / Shorter Squad names

### Changed / 变更

- 默认小队名简化为 `DevSquad`、`DevReviewSquad`、`BugfixSquad`，不再自动追加 Starter 方括号后缀；自定义名称保持原样。同步安装、桥接查找、双语文档与测试；已有小队仍仅按当前名称精确匹配，不自动改名或迁移。/ Simplify default Squad names to `DevSquad`, `DevReviewSquad` and `BugfixSquad` without automatic bracketed Starter suffixes; preserve custom names. Align setup, bridge lookup, bilingual docs and tests; existing Squads still match current names exactly without automatic renaming or migration.

## v0.0.64 - 2026-12-05 · 初始化后询问工作区关联 / Offer workspace association after setup

### Changed / 变更

- `multica-setup` 初始化完成后主动询问是否配置团队区到个人执行区的桥接；确认后发现目标并复用已有选择，暂不关联或已有经核验关联时避免重复询问。实际开工阻塞继续报告，关联不隐式启动服务或接入任务；同步英文、生命周期参考与用户入门说明。/ Have `multica-setup` offer team-to-private workspace association after initialization, discovering targets and reusing selections on confirmation, without repeated prompts after deferral or verified association. Retain execution blockers and separate service/task authorization; align English, lifecycle and user guides.

## v0.0.63 - 2026-12-05 · 最简用法前置 / Simplest usage first

### Changed / 变更

- 在 `GET-STARTED.md` 开头前置中英文最简调用说明与一条可复制提示词，后续章节保留为详细说明。/ Lead `GET-STARTED.md` with bilingual minimal usage and a copyable prompt, leaving detailed instructions in the following sections.

## v0.0.62 - 2026-12-05 · Skill 使用入门 / Skill getting-started guide

### Added / 新增

- 新增中英同页 `GET-STARTED.md`，提供 `multica-setup` 的打开仓库、复制提示词、必要授权、结果解读及只读 / 多仓 / 恢复 / 桥接 / 任务接入示例；同步文档入口，保留实验性与人工门禁说明。/ Add bilingual `GET-STARTED.md` with repository setup, copyable prompts, required authorization, outcome interpretation and preview/multi-repo/resume/bridge/enrollment examples; align documentation entry points while retaining experimental status and human gates.

## v0.0.61 - 2026-12-05 · 引导 skill 对齐启动与接入流程 / Onboarding skill aligned with startup and enrollment

### Changed / 变更

- 同步 `multica-setup` 中英文指令与按需生命周期参考：区分初始化 API Token、原生 CLI profile 登录和模型授权；优先复用已有 runtime 仅启动桥接，另启 daemon 前完成对应原生隐藏登录，明确 opt-in 不改任务状态且不直接启动模型。补充工具前提、显示 / 模板语言独立及保留参数的预览恢复；上下文适配脚本行为不变。/ Align bilingual `multica-setup` instructions and an on-demand lifecycle reference with separate setup API credentials, saved native CLI-profile login and model authorization. Prefer bridge-only startup with an existing runtime, require matching masked native login before a separate daemon, and explain status-preserving enrollment without direct model startup. Clarify tool prerequisites, independent display/template languages and argument-preserving preview recovery; preserve context-adapter behavior.

## v0.0.60 - 2026-12-05 · 快速上手实跑与 daemon 登录前提 / Quick-start replay and daemon login prerequisite

### Changed / 变更

- 实跑发现原生 daemon 需要已保存的 CLI profile 登录，初始化 API Token 不替代该前提；同步中英文快速上手与终端提示，区分复用现有 runtime 时仅启动桥接，以及另启本机 daemon 的操作。明确 opt-in 只分配和打标签，不直接启动模型。/ Document the saved native CLI-profile login required by daemon startup, separately from setup API credentials. Align both quick starts and terminal hints, distinguish bridge-only startup with an existing runtime, and clarify that opt-in enrolls rather than directly starting a model.
- 使用临时仓库、隔离 API 和真实原生 CLI 回放首次初始化、缓存 / 桥接重跑、任务接入和 Squad 派发；在独立测试 profile 实启停 daemon 与桥接，验证重复启动复用和未登录失败。模型业务执行、真实宿主授权及人工 G0/G4 不在隔离回放结论内。/ Replay initialization, cached/bridge setup, task enrollment and Squad dispatch with native CLI and isolated API; exercise actual daemon/bridge processes in a disposable profile, including reuse and missing-login failure. Real model execution, production host authentication and human G0/G4 remain outside this evidence.

## v0.0.59 - 2026-12-05 · 仓库自适应引导 skill / Adaptive repository onboarding skill

### Added / 新增

- 配套离线上下文适配器默认只读，接收带证据的非密答案并复用既有校验；保护已有声明、路径、并发 revision 与重复运行，逐仓原子写入并报告部分完成，附隔离单元测试。/ Add a read-only-by-default offline context adapter for evidenced non-secret answers, reusing validation and protecting declarations, paths, concurrent revisions and repeats, with per-repo atomic writes, partial-progress reporting and isolated unit tests.

- 新增项目级实验性 `multica-setup` skill 及英文镜像：代读目标仓库配置、依据证据补齐上下文、精简必需决策，并复用统一入口完成设置；覆盖非终端与隐藏凭据输入、保留声明 / 缓存、失败恢复和分层证据，不绑定产品小队。同步快速上手、入口与方法说明，真实接入验证列入 ROADMAP。/ Add an experimental project-local `multica-setup` skill and English mirror for evidence-based repository adaptation, minimal required decisions and unified setup, including nonterminal/secret input, preservation, recovery and distinct evidence states outside product Squad bindings. Align onboarding, entry and methodology docs; track live validation in ROADMAP.

- 将中英各 14 段原生 CLI 引导回放纳入正式 runner 与 unittest；从真实提示提取命令，验证首次双队安装、缓存 / 桥接选择、只读服务预检、任务显式接入及重复零写入，并覆盖提示删除、桥接意图丢失和未知服务启动拒绝。/ Add a formal native-CLI runner and unittest replay with 14 stages per output language, extracting actual hints and checking two-Squad setup, cache / bridge selection, read-only service preflight, explicit task opt-in and write-free repeats, including removed-hint, lost-bridge and unknown-service fault cases.
- 增加 PR / push 自动触发的 Ubuntu / macOS 引导回归，校验固定官方 CLI 资产并上传脱敏阶段证据。/ Add PR / push Ubuntu / macOS guidance regression with checksum-pinned official CLI assets and sanitized stage evidence.

### Changed / 变更

- 同步双语验证指南，说明本地 CLI 前提、缺失 skip 与显式无效失败、CI 触发及 14 段隔离边界；保留原有手动 macOS 真实终端验收。/ Align bilingual validation docs on local CLI prerequisites, missing-discovery skips versus explicit failures, CI triggers and fourteen-stage isolation boundaries, preserving existing manual macOS terminal acceptance.

## v0.0.58 - 2026-12-05 · 快速上手对齐默认流程 / Quick start aligned with default setup

### Changed / 变更

- 同步中英文快速上手，集中说明自动事实补齐、失败后的缓存复用与宿主只读预检；补充结果状态解读和首次任务的人工 G0/G4 流程，统一保留所有现有技能的表述。/ Align both quick starts with default context completion, cached failure recovery and read-only host preflight; explain report states and first-task human G0/G4, using generic skill-preservation wording.

## v0.0.57 - 2026-12-05 · 统一技能保留表述 / Generic skill-preservation wording

### Changed / 变更

- 文档、复制模板与宿主报告统一表述为保留所有现有技能，不单独点名或统计某个外部技能；只读预检行为保持不变。/ Use generic preservation wording in docs, copyable templates and host reports without naming or separately counting an external skill; preserve read-only preflight behavior.

## v0.0.56 - 2026-12-05 · 安装提示命令可回放 / Replayable onboarding guidance

### Changed / 变更

- 修复首次预览及缺少目标选择时输出不可复制的可选参数标记；恢复命令保留桥接开关、输出语言、自建 API、仓库及显式目标参数，并按系统 shell 引用。避免桥接预览恢复时丢失 `--bridge` 而仅重复普通安装。/ Replace optional-argument notation in recovery hints with executable commands preserving bridge choice, output language, self-hosted API, repos and explicit targets with shell quoting; retain bridge setup intent after missing-selection previews.
- 验证默认上下文补齐调用兼容，并通过原生 CLI 与隔离 API 回放首次安装、后续共享工作区配置、服务启动预检、任务预览/接入及桥接预览；真实工作区与个人服务保持不变。/ Verify default context-call compatibility and replay cold setup, shared workspace configuration, service preflight, task preview/enrollment and bridge preview through the native CLI and an isolated API, preserving real workspaces and personal services.

## v0.0.55 - 2026-12-05 · 默认补齐与宿主只读预检 / Default completion and read-only host preflight

### Added / 新增

- 初始化集成宿主只读预检，分别报告准确 runtime/daemon 归属、所选角色的必需技能和流程边界、用户级技能清单及实际任务证据缺口；保留全部现有 Codex 技能、日常配置和 Agent 参数，G0/G4 仍人工确认。/ Integrate read-only host preflight with separate identity, selected-role skills/boundaries, user inventory and actual-task evidence gaps; preserve all Codex skills, daily configuration and Agent arguments, with human G0/G4.

### Changed / 变更

- 默认初始化按项目标识与配置发现根目录和子项目，不限 frontend/backend 名称；补齐可靠事实，仅在必需项缺少依据或有歧义时提问，保留已有有效声明、字节与安全写入边界。/ Discover root/nested projects by manifests and configuration rather than directory names; fill reliable facts and ask only unresolved or ambiguous required fields, preserving declarations and safe persistence.
- 同步中英文模板与指令，区分宿主技能可用、小队实际调用与实际运行证据；不再要求为预检禁用个人技能，也不把 online 或清单读取成功当成开工验证通过。/ Align bilingual templates/instructions around availability, invocation and execution evidence without disabling personal skills or treating online/inventory as readiness.
- Windows 完整回归通过 170 项初始化、164 项桥接和 4 项验收辅助测试；Windows / Linux 原生 CLI 隔离验收通过首次、重跑、失败恢复及宿主报告检查。覆盖动态配置、逐项目候选范围、链接路径与逐队名册边界，日常 Codex 配置保持不变；这些结果不替代实际任务证据或人工门禁。/ Pass 170 setup, 164 bridge and 4 helper regressions on Windows, plus Windows/Linux native-CLI isolated cold/repeat/recovery and host-report acceptance. Cover dynamic configuration, per-project scope, links and per-Squad rosters without changing daily Codex configuration; actual-task evidence and human gates remain separate.

### Removed / 移除

- 移除 `--configure-context` 参数，补齐直接进入默认流程，无需额外开关。/ Remove the configure-context option; completion is part of the default flow.

## v0.0.54 - 2026-12-04 · 默认双队与同步引导 / Default Squads and sync guidance

### Changed / 变更

- 统一入口默认同时安装 DevSquad 和 BugfixSquad，不再依赖 `--bridge`；reviewed 开发队及缓存重跑也始终包含修复队，预览对两队保持只读预检。共享区桥接仍按需显式配置。/ Always install the selected development Squad and BugfixSquad through unified setup, including reviewed and cached runs, with read-only previews for both. Shared workspace bridging remains opt-in.
- 安装成功后显示实际小队名称与下一步命令，引导配置共享工作区桥接、启动 daemon/桥接、显式接入指定任务和查看状态；按本次配置跳过已配置/已显式启动步骤，命令不因终端宽度被拆行。同步双语帮助与指南、隔离回归及原生终端验收期望。/ Print installed Squad names and state-aware commands for shared workspace bridge setup, daemon/bridge startup, explicit task opt-in and status. Skip configured/explicitly started steps and keep commands on one line, with bilingual guidance, isolated regressions and native terminal acceptance expectations aligned.

## v0.0.53 - 2026-12-04 · 失败重试保留选择 / Retain selections across failed setup retries

### Changed / 变更

- 将已验证的仓库、工作区、runtime 与初始化选项缓存提前到 Starter 建队前保存；后续建队或桥接接口失败后重跑无需重复选择。保留缓存格式、目标重新验证、显式覆盖与预览不写入约束，缓存不表示初始化成功。/ Persist validated repo/workspace/runtime/options before Starter bootstrap so later bootstrap or interface failures can retry without repeated selection; preserve schema, target revalidation, explicit overrides and read-only preview semantics. Cached selections do not establish setup success.
- 新增失败后终端零提问重试、待确认上下文保留、失效 runtime 拒绝回退与桥接接口失败恢复回归，同步中英文说明。/ Cover prompt-free terminal retry, preserved pending context, stale-runtime rejection and bridge-interface failure recovery, with synchronized Chinese/English guidance.

## v0.0.52 - 2026-12-04 · 建队工作区路由修复 / Bootstrap workspace routing fix

### Changed / 变更

- 修复 Python 同步客户端将工作区 UUID 误放入 `X-Workspace-Slug` 导致 Starter 建队返回 404 的问题：UUID 改用 `X-Workspace-ID`，保留 slug 支持，不更换目标工作区或凭据。/ Fix Starter bootstrap HTTP404 caused by sending workspace UUIDs as slugs; use `X-Workspace-ID` for UUIDs while preserving slug support, workspace identity and credentials.
- 本地验收服务严格区分 UUID 与 slug 请求头，增加真实 HTTP 读写路由及请求间隔离回归，防止宽松测试掩盖同类故障。/ Enforce distinct UUID/slug headers in the loopback acceptance service and cover HTTP read/write scoping and per-request isolation.

## v0.0.51 - 2026-12-04 · 终端显示与认证恢复 / Terminal display and authentication recovery

### Changed / 变更

- 统一入口使用 `--output-lang chs/en` 选择本次终端和帮助语言，默认中文，与模板 `--language zh_CN/en_US` 独立；按阶段及单项展示，限制行宽并处理中文显示宽度，减少重复摘要与中英混排。/ Select per-run terminal/help language with output-lang, defaulting to Chinese independently of template language; use phases, separate items, bounded display width and fewer duplicate summaries.
- 原生 CLI 失败按操作和类别显示安全原因与下一步，区分认证 / 权限（退出码 3）、网络、目标不存在和输入校验。终端 run 可在只读认证阶段隐藏重输 Token 后继续，验证成功后再安全保存明确替换的凭据，保留其他设置；取消、失败或只读运行不重置文件、登录 profile 或远端身份。原始子进程记录和凭据继续不输出。/ Show safe operation/category/remedy diagnostics for native failures; support masked token replacement during read-only authentication and persist explicit validated replacements at the normal safe stage, preserving cancellation/readonly/profile/identity and secret protections.
- 统一入口与桥接改为检查 `Multica CLI >=0.14.0` 最低版本，不再锁定发布版或补丁白名单；保留实际身份 / 数据校验。初始工作区发现阶段可恢复认证，选择身份后失败须重新验证；新地址 / Token 成对保存。/ Apply a numeric CLI >=0.14.0 minimum without release/patch whitelists while retaining identity/data validation. Recover initial discovery authentication, require fresh validation after identity selection, and persist new URL/Token pairs together.
- Windows / Linux 各 135 项初始化测试、164 项桥接测试通过；原生 CLI 0.14.0 与 0.14.1 分别通过首次 / 重跑及三种 Token 来源的拒绝、取消、恢复验收。支持真实多行版本信息，并验证中文窄屏输出、模板 / 输出语言独立和凭据脱敏。/ Pass 135 setup tests on each of Windows/Linux and 164 bridge tests, plus native0.14.0/0.14.1 cold/repeat and three-origin auth rejection/cancel/recovery acceptance. Cover actual multiline version output, narrow CJK formatting, independent languages and credential redaction.

## v0.0.50 - 2026-12-04 · 忽略本地产物 / Ignore local artifacts

### Removed / 移除

- 将 `_bmad-output/` 中已跟踪的文件移出 Git 版本控制，保留本地文件及现有忽略规则。/ Stop tracking files under `_bmad-output/` in Git while preserving local files and the existing ignore rule.

## v0.0.49 - 2026-12-04 · 推荐式项目初始化 / Recommended project onboarding

### Changed / 变更

- 项目上下文默认改为自动扫描、简短建议与一次回车确认，保留已有有效声明，提供项目标识 / 分支约定建议，未知测试与平台事实保留 `PENDING`，不再阻塞账号、环境和小队初始化。已初始化仓库即使仍有待确认项也不反复提问；没有新证据时内容不变。新增 `--configure-context` 编号业务引导，未知可延后，仅自定义项需要具体输入；明确选择不适用后才记录 N/A，不猜测测试命令或把缺少目录当成通过。实际开工仍要求必要事实及独立验证，保留 G0/G4、宿主隔离和 BLOCKED。同步双语普通流程与高级说明。/ Replace the default context quiz with scan, recommendations and one Enter confirmation. Preserve declarations, suggest IDs/conventions and defer unknowns as PENDING without blocking setup. Cached pending repeats stay question-free and stable without new evidence. Add numbered configure-context completion; defer unknowns, ask raw text only for custom choices and record N/A only after explicit responsibility decisions. Actual execution still requires necessary facts and independent gates/host isolation, with bilingual guidance aligned.
- Windows / Linux 各 117 项初始化测试通过；官方 CLI 与隔离 API 的普通 / 桥接、已知 / 待确认项目四组真实终端首次与重跑通过。待确认草稿仍为 BLOCKED，重复零提问，文件、身份和绑定保持；补充新草稿自定义分支落盘与声明优先回归。/ All 117 setup tests pass on Windows and Linux. Four native-CLI isolated terminal combinations pass cold/repeat acceptance, retaining BLOCKED pending drafts, zero repeat prompts and stable files/identities/bindings, with new-draft custom branch persistence and declaration precedence regressions.

## v0.0.48 - 2026-12-04 · 初始化输入说明 / Setup input guidance

### Changed / 变更

- 统一入口在提问前解释项目字段、产品路径、Token 与工作区 / runtime 选择的用途，并给出合法示例和缺省 / 回车 / N/A 规则；明确服务标识及不部署时必须说明原因。`--help` 补齐全部参数的含义、实际缺省与缓存回退、完整命令示例及交互字段参考，保持只读且不读取凭据；保留原校验、输入顺序及完整配置的零提问重跑。同步中英文快速上手和详细参考。/ Explain setup questions with valid examples and default/Enter/N/A rules, including service identity and reasoned non-deployment declarations. Expand root help with every option's meaning, effective defaults/cache fallbacks, commands and field reference without reading credentials, preserving validation, input order and prompt-free repeats, with bilingual guidance updated.
- 补齐双语上下文模板的服务名示例，空白产品目录明确重试；Windows / Linux 各 105 项初始化测试通过，官方 CLI 与隔离 API 的真实终端首次 / 重跑验收通过，完整配置仍零提问且文件与身份 / 绑定保持不变。/ Clarify bilingual context-template examples and retry blank product paths. All 105 setup tests pass on Windows and Linux, with native-CLI isolated terminal cold/repeat acceptance preserving prompt-free reuse, bytes, identities and bindings.

## v0.0.47 - 2026-12-04 · macOS 初始化验收 / macOS onboarding acceptance

### Added / 新增

- 增加可手动触发的 macOS GitHub Actions 验证任务及 POSIX 终端验收程序；下载并校验官方 CLI 0.14.0，在临时仓库与隔离 API 中验证普通和桥接首次设置、无输入重跑、本地文件与身份/绑定保持、预览零写入；不使用真实账号或启动模型。/ Add a manually dispatched macOS workflow and POSIX terminal acceptance harness with checksum-verified native CLI 0.14.0, fresh temporary repos and an isolated API. Cover regular/bridge cold setup, prompt-free repeats, stable files/identities/bindings and write-free previews without live accounts or model runs.
- macOS 26.7.2 ARM64、Python 3.13.17 实测通过 100 项初始化与 164 项桥接测试，无跳过；真实终端的普通 / 桥接首次与重复运行均通过，重复零提问且文件字节、身份与绑定保持。保留[任务与脱敏证据](https://github.com/raptoravis/multica-best-practices/actions/runs/47343224882)，补充双语验证说明；Intel Mac 与真实模型执行不在本轮范围内。/ Actual macOS ARM64 testing passed all 100 setup and 164 bridge tests with no skips, plus native-CLI terminal cold/repeat acceptance for both modes. Repeats needed no prompts and preserved bytes, identities and bindings. Retain the linked run/sanitized evidence and bilingual validation docs; Intel Macs and live model execution remain outside this run.

### Changed / 变更

- macOS 实测发现部分上下文辅助调用将 `/var` 别名与 `/private/var` 的规范路径误判为越界；扫描前统一规范化仓库根目录，继续拒绝仓库自身或子路径的符号链接 / reparse point 及 `..`，增加别名路径下探测、补齐、检查和重复运行的回归。/ Actual macOS testing exposed false containment failures when helpers compared `/var` aliases with canonical `/private/var` paths. Canonicalize the repository root before scanning, retaining root/descendant link and traversal rejection, with detection/completion/inspection/repeat coverage through ancestor aliases.

## v0.0.46 - 2026-12-04 · 跨平台 Python 入口 / Cross-platform Python entry

### Changed / 变更

- 统一入口改为 `python multica-setup.py --mode run`，建队与独立登录辅助迁至 Python；项目初始化与桥接直接调用现有 Python 实现，移除引导调用链中的 PowerShell 依赖。Windows、macOS 和 Linux 使用相同参数，默认复用当前解释器，保留首次终端补齐、缓存重跑、Codex 参数备份与校验以及原有本地配置和桥接状态路径。同步双语快速上手、入口、Starter 和高级参考；可选平台模板中的独立脚本不属于初始化调用链。/ Replace onboarding with a shared Python entry, port bootstrap/login helpers and call existing project/bridge implementations directly. Remove the onboarding PowerShell dependency, reuse the current interpreter and preserve terminal completion, cached repeats, argument safeguards and config/state paths, with bilingual usage updated. Optional platform-template scripts remain separate.
- Windows 与 Ubuntu（WSL）分别通过 100 项初始化和 164 项桥接测试；使用真实 CLI 与隔离 API 验证普通/桥接首次配置、零输入重跑、文件与身份/绑定保持及预览零写入。修复相对 CLI 路径、Windows NUL 终端判断、必需上下文预览退出码，并保留独立 launcher 的脱敏成功输出。macOS 未实机运行，Python 3.9 仅做语法检查。/ Both Windows and Ubuntu passed 100 setup and 164 bridge tests. Native CLI/isolated API checks covered cold and prompt-free repeat setup, stable files/identities/bindings and write-free preview. Fix relative executable resolution, Windows NUL detection and required-context preview exit codes, while preserving redacted successful launcher output. macOS was not run; Python 3.9 received syntax checks only.

## v0.0.45 - 2026-12-04 · 交互补齐产品上下文 / Interactive project-context completion

### Added / 新增

- 统一入口在首次终端运行中询问 `MULTICA.md` 无法可靠识别的项目事实，校验后自动生成或补齐标准字段；可选项集中选择配置或记录不适用原因。有效已有值和用户说明保留，完整填写后复用文件、不再提问。全部仓库答案先收集后写入，增加并发/路径/内容保护及冷启动、重复运行、取消、无人值守和双语回归；独立辅助默认仍仅创建缺失文件。同步双语入口、上下文模板和方法论，不要求手工编辑上下文，也不替代命令执行、真实宿主隔离或验收。/ Add validated terminal collection and safe completion of unknown standard context fields, grouped optional choices and repeat reuse, with existing-value preservation, write guards and cold/repeat/cancel/unattended/bilingual coverage. Preserve standalone create-only defaults and independent execution gates, with bilingual guidance updated.

## v0.0.44 - 2026-12-04 · 重定向输入边界修复 / Redirected-input boundary fix

### Changed / 变更

- 修复 Windows PowerShell 的输入已重定向、Python 子进程却仍看到控制台的情况：统一入口通过内部标记保留父进程的重定向状态，无人值守缺参时不提问并按配置错误退出，终端运行继续自动交互，不增加公开参数。新增真实 PowerShell 重定向回归；使用临时干净仓库、真实终端与原生 CLI 0.14.0、实际建队代码及本机隔离 API 验证普通开发和桥接首次配置、无输入重跑、身份/绑定/本地文件保持及只读模式。此验证不替代线上账号权限、模型执行和宿主隔离核验。/ Preserve the parent's redirected-input state internally when PowerShell attaches a console to Python, keeping unattended failures prompt-free and terminal run interactive without a new public option. Add a real PowerShell regression and validate cold/repeat regular and bridge setup with clean temporary repos, native CLI and production bootstrap against an isolated loopback API; this does not establish live account, model execution or host-isolation readiness.

## v0.0.43 - 2026-12-04 · 精简统一入口指南 / Focused unified-entry guide

### Removed / 移除

- 删除中英文快速上手中的原步骤对照表、旧分步说明及相关比较措辞，只保留当前统一入口、交互提示、配置结果、日常命令和排障；独立辅助脚本细节链接到已有专门文档，并同步引用入口、Starter、方法论文档与 ROADMAP，避免失效锚点。/ Remove original-step comparisons, standalone step walkthroughs and related historical wording from both quick starts. Retain current usage, prompts, results, daily commands and troubleshooting; link to existing detailed guides and update incoming references to prevent broken anchors.

## v0.0.42 - 2026-12-04 · 自动终端交互 / Automatic terminal prompts

### Changed / 变更

- 统一入口删除 `-Interactive` / `--interactive` 参数，`-Mode run` 在终端中自动询问缺失信息并复用已有配置；非终端运行缺少信息时退出，预览始终不提问。同步中英文推荐命令、提示与参数说明，增加终端、无人值守、预览及已移除参数拒绝的回归。旧独立桥接辅助的参数保持原行为。/ Remove the unified entry's interaction switch and prompt automatically for missing run settings in a terminal. Preserve unattended failure, prompt-free previews and existing-value reuse, with bilingual guidance and regressions. Standalone bridge helper behavior is unchanged.

## v0.0.41 - 2026-12-04 · 根目录单入口 / Single root entry point

### Changed / 变更

- 根目录仅保留 `multica-setup.ps1`：`launch.ps1` 与项目初始化辅助移至 `scripts/multica-sync/`；接口配置、旧版配置与桥接启停辅助移至 `scripts/multica-bridge/`；独立 CLI 登录移至 `scripts/multica-login.ps1`。同步脚本定位、测试夹具、双语 README / 快速上手 / Starter / 方法论及 ROADMAP；旧独立命令须改用子目录路径，统一入口命令不变。配置、凭据、桥接状态与身份指纹不迁移。/ Keep only the unified PowerShell entry at root; move sync/project helpers, bridge helpers and standalone login under scripts, updating invocations, fixtures and bilingual references. Standalone commands use new paths; unified commands, local configuration, credentials, bridge state and identity fingerprints remain unchanged.

## v0.0.40 - 2026-12-04 · 统一入口快速上手说明 / Unified-entry quick-start guidance

### Changed / 变更

- 同步中英文快速上手，以一条首次交互命令为主流程，补齐实际提示顺序、本地配置位置、执行结果与退出码、补开桥接和任务接入预览；常见问题优先通过统一入口处理，旧分步明确为折叠的高级参考。/ Align both quick starts around one initial interactive command, document actual prompt order, local files, results and exit codes, later bridge setup and task previews; prioritize unified-entry troubleshooting and retain standalone steps as collapsed advanced reference.

## v0.0.39 - 2026-12-04 · 接口双路线真实验收 / Real interface dual-route acceptance

### Added / 新增

- 开发与修复两条 v2 真实链路通过：接口固定持有父任务并分诊到正确小队，分别交付 pretty JSON 与参数大小写修复；不同身份完成实现、独立测试/评审与 Leader 复跑，发起方从共享源任务回复本场景 G4，再由接口汇总、自动回传并关闭源任务。两次均核验唯一父子任务及最终回传、全部成员回复送达且无回声、重复单轮不重派发及专用后台停止。主仓桥接套件 197 项通过；真实身份与运行证据仅存 Git 忽略目录，同步双语指南、脚本说明和 ROADMAP。范围限本地 CLI，UI/API/部署 N/A，Python 3.9 仅语法检查。/ Validate both real v2 routes through correct Squad execution, distinct implementation/test/review roles, Leader reruns, source-side acceptance and interface aggregation/automatic return. Confirm unique parents/children/final returns, complete reply delivery without echoes, repeat deduplication and worker stop; pass 197 bridge tests in main and keep private evidence ignored. Update bilingual guidance; local CLI scope, UI/API/deployment N/A and Python 3.9 syntax only.

### Changed / 变更

- setup 逐字保留受管接口已有的规范禁用技能参数，拒绝任意其他自定义参数、启用规则或禁用 multica-* 的规则；增加兼容/拒绝回归。对齐实现角色必需的 multica-verification 示例绑定，并保留已有绑定；联调先处理技能隔离与缺失绑定阻塞，再恢复原任务。隔离仍须检查实际会话清单，不由参数形状推断。离线测试改用环境映射替换，避免 Windows 环境变量恢复移除空 Git 配置值而污染后续子进程。/ Preserve canonical disabling-only interface arguments verbatim and reject arbitrary args, enabling rules or disabling multica-*; add regressions. Bind required implementation verification in examples without replacing existing bindings; resolve observed isolation/binding blocks before resuming the same tasks. Verify actual session catalogs independently. Replace the test environment mapping rather than round-tripping native Windows variables, preserving empty Git config values for subsequent children.

## v0.0.38 - 2026-12-04 · PowerShell 固定选项大小写兼容 / PowerShell option casing compatibility

### Changed / 变更

- 两个 PowerShell 包装入口将已接受的 Mode 规范为小写，接口配置入口将 Language 映射为 `zh_CN`/`en_US`，修复大小写已通过 PowerShell 校验却被 Python 拒绝的问题；保留无效选项拒绝、Pretty 和 Python 直接 CLI 的大小写策略，同步双语指南。/ Normalize accepted Mode values to lowercase in both PowerShell wrappers and map interface Language to `zh_CN`/`en_US`, fixing Python rejection after PowerShell validation; preserve invalid-option rejection, Pretty and direct Python CLI casing, with bilingual guidance.

## v0.0.37 - 2026-12-04 · 统一快速上手自动化 / Unified onboarding automation

### Added / 新增

- 新增 `multica-setup.ps1` 与 `setup_wizard.py`，只读预览、自动发现 Python / CLI、隐藏输入并复用单一 API Token、缓存和校验工作区 / runtime / 产品路径，串联现有建队、项目上下文和可选双队接口配置。提供明确的 daemon / bridge 启停与任务接入，保留文件、身份、状态、G0/G4 及独立核验边界。同步双语快速上手的推荐入口与逐步自动化清单、README、Starter、脚本和桥接指南、ROADMAP，加入离线与真实 PowerShell 入口测试。/ Add read-only-by-default unified onboarding with executable discovery, masked shared authentication, validated cached selectors, existing setup composition, explicit service controls and guarded task opt-in; preserve data and gates, with bilingual guidance and offline/native-entry tests.

### Changed / 变更

- `launch.ps1` 增加可选 `PythonPath` 与 `Runtime` 透传，Codex 参数预检查跳过受管接口标记的 Agent，避免重复配置破坏接口参数；保留默认 Starter 和其余自定义参数保护，不写空备份。/ Add optional launcher PythonPath and Runtime forwarding; skip marked interfaces during Codex argument setup so repeat onboarding preserves interface args, with unchanged Starter defaults, other custom-argument guards and no empty backups.

- 统一入口规范 PowerShell 已接受的 Mode / Starter / Agent / Language 大小写后传给 Python，保留目标名称与路径大小写；预览不产生应用字节码，并在写入前拒绝配置别名及远端目标重名。/ Normalize accepted fixed PowerShell options before Python forwarding, preserving selector/path casing; keep previews free of application bytecode and reject configured aliases or duplicate remote targets before writes.

- 默认小队名统一为 `DevSquad [software-development]`、`DevReviewSquad [software-development-reviewed]`、`BugfixSquad [bug-fix]`；同步建队与桥接共用命名、示例配置、双语文档和测试。保留自定义名称与 Starter 后缀，已有小队不自动改名。/ Use English default Squad names across shared bootstrap/bridge naming, example config, bilingual docs and tests. Preserve custom names and Starter suffixes without automatically renaming existing Squads.

## v0.0.36 - 2026-12-04 · 项目初始化与开工检查 / Project setup and readiness

### Added / 新增

- 新增 `multica-project-setup.ps1` 与标准库 Python 入口：默认只读探测项目配置、建议构建 / 测试命令和已有测试路径；run 仅新建缺失的双语 `MULTICA.md` 草稿，保留已有内容，未知项显式待补。显式平台选择只做适配与变量存在性检查，不读取真实凭据、不执行仓库代码或联网；实际宿主隔离与连通性保持待核验，check 用非零退出码报告 BLOCKED。增加离线行为及 PowerShell 入口测试，同步双语快速上手、README、Starter、方法论、脚本说明及 ROADMAP。/ Add a PowerShell entry point and stdlib Python implementation for read-only project inspection, command/path suggestions and create-only context drafts. Preserve existing files and unknown fields; inspect explicitly selected platform adapters and variable presence without reading secrets, executing project code or networking. Keep host isolation/connectivity unverified and report blocked checks through exit codes, with offline behavior and wrapper tests plus bilingual guidance.

## v0.0.35 - 2026-12-04 · 统一默认推荐 Starter / Align the default recommended Starter

### Changed / 变更

- 明确 `software-development` 同时为默认值和推荐 Starter；同步中英文 README、快速上手的命令、Issue 模板链接及桥接小队选择，专职评审版改为按需显式选择。`launch.ps1` 已使用此默认值，无需修改运行逻辑。/ Make `software-development` both the default and recommended Starter; align bilingual README and quick-start commands, Issue links and bridge Squad selection. Dedicated review remains an explicit option; the launcher already uses this default, so runtime logic is unchanged.

## v0.0.34 - 2026-12-04 · 脚本快速上手 / Script quick start

### Added / 新增

- 新增 `quick-start.md` 与英文镜像 `quick-start.en.md`，按步骤说明环境检查、CLI 登录与工作区选择、一次性 API 配置、Starter 预览与同步、可选 Codex 执行参数、产品仓库准备及 v2 交互配置与后台桥接；说明自动化边界、成功检查、日常启停和常见失败。同步双语 README、同步脚本入口与 ROADMAP。/ Add bilingual step-by-step script setup covering prerequisites, CLI login and workspace selection, one-time API configuration, Starter preview / sync, optional Codex arguments, repository readiness, interactive v2 setup and background bridging, with automation limits, checks, daily operation and troubleshooting; link from both READMEs, sync guidance and ROADMAP.

## v0.0.33 - 2026-12-04 · 可选状态 JSON 格式化 / Optional pretty status JSON

### Added / 新增

- Python `status --output json --pretty` 与 PowerShell `-Mode status -Output json -Pretty` 支持两空格缩进的多行 JSON，保持键、类型、计数、默认单行 JSON、文本状态及 v1/v2 配置兼容。pretty 仅允许 status JSON，无效组合在读取配置或执行模式前向 stderr 报错并非零退出；沿用本地只读、无 CLI/网络及脱敏查询，同步双语指南。/ Add optional two-space multiline JSON through Python and PowerShell, preserving keys, types, counts, default single-line JSON, text status and v1/v2 configs. Reject pretty outside status JSON on stderr with a nonzero exit before reading config or executing the mode; retain local read-only, CLI/network-free, redacted queries and update both guides.

## v0.0.32 - 2026-12-04 · 小队技能边界 / Squad skill boundaries

### Changed / 变更

- 以技能名称的 `multica-` 前缀作为统一准入规则，适用于当前及未来安装的所有技能集；模板、指南与配置示例采用通用表述。/ Use the `multica-` skill-name prefix as the uniform eligibility rule for all current and future skill collections, with generic wording throughout templates, guidance and configuration examples.
- 三种 Starter、全部共享角色（含专职 Reviewer 与可选接口 Agent）及产品仓库 MULTICA 上下文仅允许使用名称以 `multica-` 开头的 skills（`multica-*`）；缺失技能或更高优先级宿主冲突时 BLOCKED，不自行安装或切换框架。Leader 派发携带同一边界，运行时隔离未核验前不派发实现。/ Limit all three Starters, every shared role and product-repo context to skills whose names start with `multica-`, prevent automatic framework setup, and carry the boundary into assignments with execution held until runtime isolation is verified.
- 同步中英入口、Starter 与技能架构说明，区分模板约束、平台绑定及宿主技能隔离；明确默认增量绑定、Codex 启动参数与关闭隐式调用均不能证明现有小队已隔离。本次不修改已部署小队或个人全局配置。/ Align bilingual guidance, distinguish instruction boundaries from platform bindings and host isolation, and document that additive bindings, launcher arguments and implicit-only restrictions do not establish isolation. This change does not modify deployed Squads or personal global configuration.

## v0.0.31 - 2026-12-04 · 接口 Agent 分诊桥接 / Interface-agent routing bridge

### Added / 新增

- 推荐 `multica-interface-setup.ps1` 与 Python `interface-setup`：默认只读预览，run 创建或复用受管私有接口 Agent、校验开发/修复两条固定路线后原子保存 v2 配置；提供双语可选接口角色模板，9 / 15 / 5 人 Starter 名单不变。/ Add read-only-by-default interface provisioning, owned private-agent reuse/creation and validated v2 routes, with a bilingual optional interface role and unchanged Starter rosters.
- 接口 Agent 保持父镜像所有权，按明确类型/标签优先分诊，恢复或创建唯一执行子任务；桥接校验元数据、父子链接、工作区、Squad 与固定 Leader。显式公开进度/问题和指定成员回复采用持久事件、服务端幂等键与防回声处理；最终回传要求有效 done 子任务、done 父任务及接口作者摘要。/ Keep interface parent ownership, triage and recover one execution child, validate fixed routing/links, transport explicit public feedback and member replies durably without echoes, and require completed child plus parent plus interface result for completion.

### Changed / 变更

- 最终回传重试先恢复评论身份，再转入晚到的成员回复并要求更新摘要；保留历史回传 ID 防回声。公开文本过滤包含每次校验取得的私有工作区名称和 slug。/ Recover uncertain final identities before forwarding late replies, require a fresh summary and retain returned history against echoes; filter authoritative private workspace names and slugs on each validation.
- 同步中英指南、README、全部 Starter、脚本说明、AGENTS 和 ROADMAP；保留 v1 固定 Squad / 直接 Agent 配置及旧指纹，不静默迁移。保留 G0/G4、独立评审和 in_review；旧真实测试明确标为 v1，新模式两条真实路线仍待 ROOT 联调记录，不能以离线检查代替。/ Align bilingual guidance, retain legacy routing/fingerprints without migration and preserve gates; label earlier live evidence as v1, with both new live routes still pending ROOT validation.

## v0.0.30 - 2026-12-04 · 本地状态 JSON / Local status JSON

### Added / 新增

- Python `status --output json` 与 PowerShell `-Mode status -Output json` 返回固定布尔值、总量、待完成量、完成量和五阶段计数；复用 state 校验及单实例锁，不创建 CLI 客户端、不联网、不修改 state，不输出身份、路径或正文。损坏 state / identity 不一致时报错，其他模式拒绝 JSON；保留默认文本与旧配置。同步中英文操作指南。/ Add machine-readable local status counts through Python and PowerShell, reusing state validation and the process lock without constructing CLI clients, network access, state writes or identity/path/body output. Reject corrupt or mismatched state and JSON on other modes; preserve default text and legacy configs, with bilingual guides.

### Changed / 变更

- 真实开发联调通过：团队需求经桥接指派个人区 Squad，由不同身份的实现者、Tester、Reviewer 与 Leader 协作交付；独立测试、评审、Leader复验及主仓集成后125项均通过，G4前不回传，发起方验收后由 Leader 发布最终摘要并完成，后台自动回传。隔离副本改动以最小补丁应用回本仓，保留既有未提交工作。/ Validate a real feature through distinct implementation, test, review and coordination runs, with 125 tests passing through independent checks and main-workspace integration; hold return until independent acceptance, then let the Leader publish the final summary and complete for automatic return. Apply the isolated feature patch without overwriting existing uncommitted work.

## v0.0.29 - 2026-12-04 · 双工作区真实联调与 Windows 换行修复 / Live bridge smoke test and Windows newline fix

### Changed / 变更

- CLI 正文通过 UTF-8 字节传输，避免 Windows 文本模式将 LF 改为 CRLF 或产生重复 CR；来源标记和创建回读兼容旧 CRLF / CRCRLF 镜像，支持原镜像恢复而非重复创建。新增原生 stdin 和恢复回归。/ Send CLI bodies as UTF-8 bytes to preserve newlines on Windows; accept legacy CRLF / doubled-CR descriptions for origin recovery and creation read-back without duplicate mirrors. Add native stdin and recovery regressions.
- 真实双工作区隔离冒烟通过：团队任务 → 个人区 Squad 的真实 Leader 执行 → in_review 保持 → 独立观察者核验 → 后台自动回传 done。重复单轮未增加镜像、执行或团队评论；专用后台已停止。只验证只读回复任务，不代表完整软件交付流程或多人小队分工已验证；真实身份与证据仅保存在 Git 忽略的本地记录。/ Validate a real isolated round trip through Squad Leader execution, review hold, independent observer acceptance and automatic completion return; repeating a cycle adds no mirrors, runs or team comments, and the dedicated worker is stopped. This reply-only smoke test does not establish full software-delivery or multi-member fan-out coverage; real identities and evidence remain git-ignored locally.

## v0.0.28 - 2026-12-04 · 桥接交互配置 / Interactive bridge setup

### Added / 新增

- 配置脚本内置工作区查询与编号选择：终端无参数运行或传 `-Interactive`，依次选择团队区、个人区及 Squad，默认当前登录成员；支持取消、错误编号重试和参数方式无人值守。仅工作区发现不指定 UUID，其余查询固定已选工作区；CLI 查询隔离菜单 stdin。/ Add numbered workspace and Squad selection when setup runs without workspace arguments in a terminal or with `-Interactive`; use the current member, support cancellation, invalid-input retries and unattended parameters. Only workspace discovery is unscoped; CLI queries cannot consume menu input.

## v0.0.27 - 2026-12-04 · 桥接默认身份识别 / Default bridge identities

### Changed / 变更

- 桥接 setup 只需团队区和个人区 UUID：只读识别当前成员与本仓库 Squad，实际指派 Squad，由平台路由其 Leader 并注入 Squad Instructions；建队与桥接共用命名函数，优先普通开发、唯一匹配可回退，支持可选 `-Member` / `-Squad` / `-Starter`，常规无需手查 Agent/Squad UUID。/ Bridge setup needs only two workspace UUIDs: resolve the current member and repository Squad, assign that Squad for platform Leader routing with Squad Instructions, share bootstrap naming, prefer regular development then a unique fallback, and support optional selectors without routine Agent/Squad UUID lookup.
- 保存固定 Squad 与 Leader 作者 UUID；轮询只校验、不重新选择，Leader 变化或小队失效暂停写入。保留 G0/G4 与 in_review，仅父 Issue done 且固定 Leader 有公开摘要才回传；成员执行结束不算小队完成。旧显式 `-Agent`、无 squad_id 的 v1 配置及其 state identity 保持兼容。同步中英入口、Squad 闭环/隐私/恢复与原生 PowerShell 测试。/ Persist fixed Squad and Leader-author IDs; validate without reselection and hold writes on changed Leaders or invalid Squads. Preserve normal gates and in_review, returning only after parent done and the fixed Leader's public summary. Retain legacy explicit direct-agent mode, v1 configs without squad_id and unchanged legacy state identities; align bilingual entries and Squad round-trip/privacy/recovery/native PowerShell tests.

## v0.0.26 - 2026-12-04 · 跨工作区自动流转 / Workspace execution bridge

### Added / 新增

- 独立 `multica-bridge-setup.ps1` / `multica-bridge.ps1` 与 Python 3.9+ 标准库桥接器：只读身份配置、默认预览、单次/持续/隐藏后台、状态与安全停止；复用登录且每次调用固定工作区 UUID。/ Add separate PowerShell entry points and a stdlib Python bridge with read-only identity setup, default preview, once/polling/hidden background modes, status and safe stop, reusing login with explicit workspace UUIDs.
- 仅镜像指定成员、标签和活动状态的团队任务；分阶段持久化、来源标记恢复和幂等评论，仅回传指定 Agent 的显式 `BRIDGE_RESULT:`；完成不等于独立验证。/ Mirror opted-in active member tasks, persist phases, recover origin markers and post idempotent comments; return only the selected agent's explicit public result, without claiming independent verification.
- 中英操作指南与离线 fake CLI / PowerShell / 进程测试；真实双工作区验证仍待试点。/ Add bilingual guides and offline fake CLI, PowerShell and process tests; real dual-workspace validation remains pending.

### Changed / 变更

- README、Starter、脚本说明、AGENTS 结构和 ROADMAP 同步入口；本地桥接配置、状态与日志被 Git 忽略。/ Link the bridge from READMEs, Starters, script docs, AGENTS and ROADMAP; ignore local bridge config, state and logs.

## v0.0.25 - 2026-12-04 · 小队名称区分用途 / Distinguish squad names by workflow

### Changed / 变更

- 默认 Starter 小队名分别使用「软件开发小队」「软件开发评审小队」「修复小队」，保留 Starter 后缀与自定义名称。/ Give default Starters distinct display names while retaining Starter suffixes and custom names.
- 只按当前完整名称创建或复用，不做旧名兼容或迁移。/ Create or reuse by current full names only, without legacy-name matching or migration.

## v0.0.24 - 2026-12-04 · 启动复用 CLI 工作区 / Reuse the CLI workspace when launching

### Changed / 变更

- `launch.ps1` 在建队前读取 CLI 当前工作区并校验 UUID，统一传给 Python 与后续 Codex CLI 调用；普通启动也复用此行为，不再要求重复配置 workspace。无有效默认工作区时提前失败，保留普通启动的 PowerShell 5.1 支持。/ Read and validate the current CLI workspace before bootstrap, then use the same UUID for Python and Codex CLI calls. Apply this to regular launches too, removing duplicate workspace configuration; fail early when no valid workspace is available and preserve PowerShell 5.1 support for regular launches.

## v0.0.23 - 2026-12-04 · 启动入口合并 Codex 参数设置 / Configure Codex arguments from the launcher

### Added / 新增

- `launch.ps1 -agent codex` 在建队成功后使用同一工作区和 API 配置，为 Codex runtime 的 Agent 设置原有执行参数；默认预检查，`-Mode run` 才备份、写入和验证。保留已有参数冲突检测与并发检查；支持 `-CliPath`，Codex 分支要求 PowerShell 7.3+。/ Configure Codex agent arguments after bootstrap using the same workspace and API settings. Default to preflight; run mode backs up, writes and verifies, preserving conflict and concurrency checks. Support explicit CLI paths; require PowerShell 7.3+ for this branch.

### Changed / 变更

- 建队过程中发生技能、Agent、小队、成员或技能绑定 API 错误时返回非零退出码，启动脚本停止后续 Codex 设置；备份写入失败也会中止更新。/ Return a nonzero bootstrap exit code on skill, agent, squad, membership or binding API errors so Codex setup stops; abort updates if backup writing fails.

### Removed / 移除

- 删除已合并的 `set-agent-codex-args.ps1`，不再硬编码工作区与 Agent ID；`multica-login.ps1` 保持仅登录和 slug 切换。/ Remove the standalone Codex argument script and its hardcoded workspace/agent IDs; keep the login script focused on authentication and slug switching.

## v0.0.22 - 2026-12-04 · 登录脚本支持工作区 slug 参数 / Parameterize the login workspace slug

### Added / 新增

- `multica-login.ps1` 增加必填 `-wks-slug` 参数，登录成功后通过 `multica workspace switch` 选择工作区；登录或切换失败时停止后续命令。/ Add the required `-wks-slug` parameter, select the workspace after login, and stop subsequent commands if login or switching fails.

## v0.0.21 - 2026-12-03 · 启动配置本地化 / Keep launch settings local

### Changed / 变更

- `launch.ps1` 的 API Token、服务地址和 workspace 改从环境变量或被 Git 忽略的 `config.local.json` 提供；启动脚本读取本地 `api_token`，已有环境 Token 优先，避免在可共享脚本中硬编码凭据和真实 workspace。/ Supply launch credentials, base URL and workspace through environment variables or the git-ignored local config. The launcher reads local `api_token` with environment-token precedence, keeping credentials and real workspace values out of shared code.

## v0.0.20 - 2026-12-03 · 默认小队指令与名单对齐 / Align default squad instructions and members

### Changed / 变更

- 默认 `squad-bootstrap.example.json` 保留现有 15 人名单，指令改用 `software-development-reviewed/squad.md`，消除普通开发指令搭配专职 Reviewer 名单的错配。同步现有本地配置的指令路径；`launch.ps1` 默认的 9 人普通开发选择不变。/ Keep the example's 15-agent roster and pair it with reviewed instructions, correcting the mismatch. Align the existing local config's instructions as well; preserve the launcher's regular development default of 9 agents.
- 同步中英文入口说明及现有验证用例，明确 Python 按配置运行与 PowerShell 显式选择 Starter 的区别。/ Update bilingual instructions and existing checks to clarify config-based Python runs and explicit Starter selection in PowerShell.

## v0.0.19 - 2026-12-03 · 启动脚本选择 Starter / Select a Starter from the launcher

### Added / 新增

- `launch.ps1` 新增 `-Starter software-development|software-development-reviewed|bug-fix`，默认普通开发；保留默认 `dry-run` 与显式 `-Mode run`。/ Add Starter selection, defaulting to regular development; preserve preview by default and explicit execution.
- `bootstrap_squad.py --starter` 同时选择小队指令及成员组合（9 / 15 / 5 人），保留成员的配置与技能绑定；小队名附加 Starter 后缀，避免不同组合互相覆盖，不自动移除旧小队或成员。不传该参数时保持原配置行为。/ Select matching instructions and 9 / 15 / 5 members while preserving their configured settings and skills. Suffix squad names by Starter to separate workflows, without removing old squads or members. Omit the option to keep existing config behavior.
- 初始化 BMad 7.1.0 项目运行时和配置，规划产物存放在 `_bmad-output/`，个人设置由生成的 ignore 规则排除。/ Initialize the BMad 7.1.0 project runtime and config, with planning output under `_bmad-output/` and generated ignore rules for personal settings.

## v0.0.18 - 2026-12-03 · 启动脚本恢复工作目录 / Restore launch script working directory

### Changed / 变更

- `launch.ps1` 按脚本位置定位同步目录，并在执行结束或发生异常后恢复调用时的工作目录。/ Resolve the sync directory relative to the script and restore the caller's working directory on completion or error.
- `launch.ps1` 新增 `-Mode dry-run|run` 参数，默认预览，指定 `-Mode run` 执行实际同步。/ Add `-Mode dry-run|run`, defaulting to preview; use `-Mode run` for actual synchronization.

## v0.0.17 - 2026-09-10 · 命名对齐内网 + 删除 gate-setup + 公开 knowledge-base / Rename to internal names, drop gate-setup, publish knowledge-base

### Changed / 变更

- **5 个 skill 改名对齐内网当前命名**（内网在回流前已主动改名，公开版此前停留在旧名）：
  `multica-requirement-analysis` → `multica-pm-requirement-spec`；`multica-artifact-req-sync` → `multica-pm-artifact-publish`；`multica-artifact-design-sync` → `multica-artifact-architect`；`multica-artifact-api-sync` → `multica-artifact-backend`；`multica-artifact-ui-sync` → `multica-design-ui-impl`（内网 v0.0.47）。两语言树同步，`name:` 与全库引用（docs / README / squad / agents / 配置）一并更新。
- **删除 `multica-gate-setup`**（内网从无此 skill，CI 硬门禁概念由 `multica-artifact-cicd-sync` + `multica-verification` 承载）。G2「CI 硬门禁」叙事在 `squad.md`、`gates-and-evidence.md`、`adapt-and-scale.md`、`README`、`AGENTS.md`、技能索引、配置中全部改挂 `multica-artifact-cicd-sync`；squad-bootstrap 的 DevOps 技能组移除该条目。删除后全仓断链 **0**。
- **公开 `multica-platform-knowledge-base`**（从内网迁移并脱敏）：`<internal-kb-url>` → `http://kb-bridge.example.com:3910`；`<INTERNAL_KB_PREFIX>_*` → `KB_*`；内部 Bridge / 知识库等内网表述全部泛化。已加入 `platform/` 层表格（技能索引 + 中英架构文档）。脱敏后校验：**0 处内网地址与内部前缀**。
- **补 en_US 缺失的 5 个测试类 skill**（`tester/` 组，从 zh_CN 复制）：`multica-test-orchestration` / `multica-test-t1-design` / `multica-test-t2-coverage` / `multica-test-t3-api-automation` / `multica-test-t3-ui-automation`。至此 en_US 由 18 → **22** 个，原 3 处断链消除。

### 对照内网（收敛后）/ Compared with internal after convergence

| 类别 | 说明 |
| --- | --- |
| 命名已对齐 | 5 个改名后的 skill 名称现已与内网一致 |
| 删除 | `multica-gate-setup`（内网本无，公开版自有 → 移除） |
| 新增（脱敏公开） | `multica-platform-knowledge-base`（内网红线 skill，已泛化 Bridge 地址与变量后公开） |
| 仍不迁移（红线） | `multica-design-ui-impl`（绑定内部设计系统）——公开版以内容层 `multica-frontend-impl` 承载，未引入该实现 |
| 净数量 | zh_CN **29**（删 1 增 1，持平）、en_US **22**；全仓相对链接 **0 断链** |

## v0.0.16 - 2026-09-10 · skills 按角色分组（对齐内网目录）/ Group skills by role (align with internal layout)

### Changed / 变更

- **`templates/{zh_CN,en_US}/skills/` 由平铺改为按角色分组**，与内网目录一致：
  `architect/`(2) · `backend/`(2) · `designer/`(1) · `devops/`(2) · `frontend/`(2) · `leader/`(1) · `platform/`(5) · `product-manager/`(2) · `reviewer/`(6) · `shared/`(1) · `tester/`(5) —— zh_CN 共 **29** 个，en_US **18** 个。
- **全量路径引用同步**（14 个文件）：Starter README（中英 × 2 个 Starter）、根 README（中英）、`docs/` 中英 6 篇、技能索引。用 `git mv` 移动以保留历史；残留扁平路径引用 **0**。
- 分组**仅为仓库内收纳方式**，与能力分层无关：挂载仍只认 `SKILL.md` 里的 `name`，同一分组可横跨四层（如 `tester/` 同时含内容层与编排层）。

### 对照内网：多了什么 / 少了什么 / Compared with internal

| 类别 | Skill | 说明 |
| --- | --- | --- |
| 公开版**多出** | `multica-gate-setup` | 内网无（CI 硬门禁模板，公开版自有） |
| 公开版**多出** | `multica-design-ui-impl` | 内网无对应（内网 designer 组只有 `multica-design-ui-impl`） |
| 内网有、**公开无** | `multica-design-ui-impl` | 红线：绑定内部设计系统，明确不迁移 |
| 内网有、**公开无** | `multica-platform-knowledge-base` | 红线：绑定内网 Bridge，明确不迁移 |
| **命名差异**（4 组） | `multica-artifact-backend` ← `multica-artifact-api-sync`；`multica-artifact-architect` ← `multica-artifact-design-sync`；`multica-pm-artifact-publish` ← `multica-artifact-req-sync`；`multica-pm-requirement-spec` ← `multica-requirement-analysis` | 公开版采用 v0.0.12 的旧命名 |

其余 **23 个同名一致**（含 `multica-review-test`，内网版同样无 frontmatter）。/ the other 23 match by name.

## v0.0.15 - 2026-09-10 · 移除已被拆分取代的 multica-implementation（对齐内网）/ Remove multica-implementation (split & superseded; align with internal)

### Removed / 移除

- **`multica-implementation`**（`templates/zh_CN/skills/` 与 `templates/en_US/skills/`）：内网已将其**拆分取代**为 `multica-frontend-impl`（前端重体验 / 状态）与 `multica-backend-impl`（后端重 TDD / 契约先行）。公开版仍保留该目录，属内部版回流时**漏删的孤儿**；移除后 zh_CN 实际为 **29 个** skill。/ it was split into the two end-specific impl skills; the leftover directory was an orphan from the back-migration.
- **通用规则未丢失**：原「先读再改」→ `开工前：读上游（必做）`、「添加合适的测试」→ `G2 前：单元测试（硬门禁）`、「运行验证 / 报告实际证据」→ `完成证据`，均已在两个 impl skill 中完整覆盖。

### Changed / 变更

- **引用同步（中英）**：agent 模板（frontend / backend，「方法细节遵循 …」改指各自的 impl skill）、Starter README Step 2（中文版拆为 backend / frontend 两行）、根 README 流程图、技能索引、`scripts/multica-sync/squad-bootstrap.example.json`
- **架构文档**：`docs/{zh_CN,en_US}/role-skills-architecture.md` 清单计数保持 **29** —— 原先的 29 是对的，多出的 1 个才是问题根因
- **根 README（中英）** skill 计数 30 → **29**

### 说明 / Note

- 本条目替代此前「把文档改成 30」的临时处理：issue #4 的根因是**该删的没删**，而非文档漏写。

## v0.0.14 - 2026-09-10 · 修复 apifox skill 内容污染 + 补齐 review-test frontmatter / Fix corrupted apifox skill & missing frontmatter

### Fixed / 修复

- **问题 A（严重）`multica-platform-apifox` 内容被全局 `a→p` 替换污染**：v0.0.12 的脱敏批量替换规则出错，该目录 25/28 个文件损坏 —— `name:` → `npme:`、`apifox` → `ppifox`、`install` → `instpll`、`api_base_url` → `ppi_bpse_url`、`sync_openapi.js` → `sync_openppi.js` 等，frontmatter、脚本引用、命令示例、config 字段名均不可用，与 README「复制粘贴就能用」的承诺冲突。
  已**从干净源头整体重导该目录**（28 个文件，文件清单与污染版一致），并对内网域名做**定向**替换（`apifox.<内部域名>` → `apifox.example.com`，10 个文件）；**未再做任何全局字符替换**。/ the whole directory was re-exported from a clean source; only the internal host was replaced, no global character substitution.
- **问题 B（轻微）`multica-review-test/SKILL.md` 缺失 frontmatter**：zh_CN 30 个 skill 中唯一缺少 `name:` / `description:` 的一个，导入工具读不到 name（靠目录名兜底）与 description（直接丢失）。已参照 en_US 版补齐，description 按中文正文改写。

### Security / 安全

- 复核：全仓 `templates/` 已无公司内网域名残留；30 个 SKILL.md 均有完整 frontmatter；apifox 目录污染特征归零，JS（12 个）与 Python 语法校验通过
- 后续改进：脱敏必须**定向替换具体值**，禁止对整目录做无约束的字符级全局替换

## v0.0.13 - 2026-09-09 · 新增自动化同步脚本：一键建队 / Automation scripts: one-shot squad bootstrap

### Added / 新增

- **`scripts/multica-sync/`**：可选的模板推送自动化（Python 3.9+，仅标准库），把 `templates/zh_CN` 推送到 Multica workspace
- **`bootstrap_squad.py`**：一键建队主脚本，5 步幂等流水线 —— 导入 skills → 创建/更新 agents → 创建小队 → 加成员 → 绑定 skills；支持 `--dry-run` / `--sync-skills` / `--bind-mode` / `--only` / `--runtime` / `--write-mapping`
- **`repo_paths.py`**：模板路径解析（`templates/zh_CN` 优先，兼容平铺布局；`MULTICA_TEMPLATES_DIR` / `MULTICA_TEMPLATE_LANG` 可覆盖）
- **`squad-bootstrap.example.json`**：15 个角色的完整引导配置（角色 → skills 挂载），使用本仓库当前 skill 命名
- **配置缺省即用**：`bootstrap_squad.py` 不传 `--config` 时自动回退到内置的 `squad-bootstrap.example.json`，最快两条命令即可建队

### Changed / 变更

- **`multica_client.py` 扩展**：新增 `create_squad` / `update_squad` / `add_squad_member` / `list_squads` / `create_agent` / `add_agent_skills` / `set_agent_skills` / `list_runtimes`
- **AGENTS.md / README（中英）** 仓库结构补充 `scripts/` 说明，并在核心约定中加入「自动化配置驱动且不含机密」
- **5 分钟快速开始拆为两种模式**：**方式 A 自动**（脚本，一条命令建好整套）/ **方式 B 手工**（复制粘贴 Step 1–3）；Step 4–6（建 Issue → 分配 → 运行）两种模式共用
- **主流程表述修正（中英）**：`需求收敛(G0) → 设计 → 实现 → 单测 → 部署 → 自动化测试` —— 原「测试」明确为**单测**（实现阶段内完成），**自动化测试**（T3）明确置于**部署之后**（对应 G2.5 部署 → T3 跑自动化）
- **标语微调（中英 + AGENTS）**：`Copy. Paste. Run.` 后补「复制即用；或者一条命令自动建好整套」，覆盖脚本自动模式

### Security / 安全

- **脱敏**：脚本内不内置任何 host / token / workspace / ID；地址解析顺序为 `--url` > `MULTICA_API_URL` > `config.local.json`（git-ignored）
- 以**名称**为对齐键（agent / skill / squad 名），无需提交任何 UUID；`agent-mapping.example.json` 示例值已全部改为占位

## v0.0.12 - 2026-09-05 · 内部版回流迁移批次 2–4：Skills 全量回流 + 脱敏闭环 / Internal back-migration batches 2–4: full skill back-migration + desensitization closed-loop

### Added / 新增（回流自内部版，已脱敏）

- **新增 10 个 skill（zh_CN）**：`multica-backend-impl`、`multica-frontend-impl`、`multica-artifact-frontend`、`multica-test-orchestration`、`multica-test-t1-design`、`multica-test-t2-coverage`、`multica-test-t3-ui-automation`、`multica-test-t3-api-automation`、`multica-platform-apifox`、`multica-platform-figma`
- **升级 15 个现有 skill（zh_CN，就地覆盖为内部版更成熟内容）**：`multica-review-*`（×6）、`multica-technical-design`、`multica-verification`、`multica-artifact-cicd-sync`、`multica-platform-jira`、`multica-platform-confluence`，以及内部版已重命名的 4 个：`multica-pm-requirement-spec`→`multica-requirement-analysis`、`multica-pm-artifact-publish`→`multica-artifact-req-sync`、`multica-artifact-architect`→`multica-artifact-design-sync`、`multica-artifact-backend`→`multica-artifact-api-sync`
- **`MULTICA.md` 机制落地**：产品仓库根目录上下文模板（layout / 测试自动化路径 / 构建验证命令 / 分支约定），分仓各一份，缺失即 BLOCKED

### Changed / 变更

- **移除被取代的 3 个 skill（zh + en）**：`multica-test-design`、`multica-test-automation`、`multica-artifact-test-sync`，统一由 `multica-test-orchestration` + `multica-test-t1/t2/t3-*` 取代
- **全局引用更新**：agents / squad（zh+en）/ docs（zh+en）/ README（zh+en）/ skills 索引 全部改指向新 skill 名；`multica-design-ui-impl`、`multica-platform-knowledge-base` 等未随附能力标记为「可选、本仓库未随附」
- **脱敏闭环**：内部域名 / IP / 域账号变量 / 业务系统名 / 项目 Key / 内网 Bridge 全部替换为占位或通用示例；凭据与平台基址一律走环境变量 / `.env`（如 `JIRA_USERNAME`、`ATLASSIAN_PASS`、`APIFOX_API_BASE_URL`、`TEAM_KB_URL`）
- **`templates/zh_CN/skills/README.md`** 重写为四层（内容 / 编排 / 平台 / 评审）索引
- **ROADMAP 红线更新**：明确 `multica-implementation` 保留（未被取代）

### Migration notes / 迁移说明

- **未迁移**（绑定公司内部系统，已在 ROADMAP 红线记录）：`multica-design-ui-impl`（内部设计系统与母版）、`multica-platform-knowledge-base`（内网 Bridge）、`import_to_jira.py`（内部测试管理工具，改为团队自备脚本 + `references/import-contract.md` 约定）
- **Skill 英文版滞后**：本次 zh_CN 全量回流；`en_US/skills` 仍为旧版（仅移除被取代项、修正失效引用），新增 / 升级内容待 B2–B3 完成后补齐，状态在 CHANGELOG 跟踪 / skill `en_US` lags behind `zh_CN` and is tracked here
- 后续：完善 `en_US/skills` 双语、补齐 `software-development-reviewed` squad 与 agents 的细化挂载 / finish `en_US/skills` i18n and the reviewed-Starter wiring

## v0.0.11 - 2026-09-05 · 内部版回流迁移批次 1：方法论文档 + MULTICA.md / Internal back-migration batch 1: methodology docs + MULTICA.md

### Added / 新增

- `docs/zh_CN/FLOW.md` + `docs/en_US/FLOW.md` — 交付物驱动的完整流程：纠正「产出角色必须依次出场」的误解，改为「工作包 Required 才入场」；单交付物两层闭环（Reviewer 驳回后**必须重跑验证**再复审）、动态主流程、验证/评审子循环、时序图、工作包表、三种典型裁剪、Leader 检查清单 / Deliverable-driven flow: work packages enter only when Required; after a Reviewer rejects, verification must be re-run before re-review
- `docs/zh_CN/role-skills-architecture.md` + `docs/en_US/role-skills-architecture.md` — Skill **四层模型**（内容 / 编排 / 平台 / 评审）与分层判定法「换个公司会不会改写」；含角色 → skill 挂载矩阵与常见错误 / four-layer skill model and the "would this change if we changed company" test
- `docs/zh_CN/test-automation-in-repo.md` + `docs/en_US/test-automation-in-repo.md` — 自动化资产入仓约定：正文在团队平台、可执行脚本入 Git，**路径只读产品仓根目录 `MULTICA.md`**，缺文件即 BLOCKED / automation assets: prose on the team platform, scripts in Git, paths owned by `MULTICA.md`
- `docs/zh_CN/multi-repo-and-issue-links.md` + `docs/en_US/multi-repo-and-issue-links.md` — 多仓矩阵是唯一事实源（Multica 不会自动识别）；关联 Issue 上游必读清单与角色读法 / the repo matrix is the single source of truth; mandatory upstream reads for linked Issues
- `docs/zh_CN/platform-collaboration.md` + `docs/en_US/platform-collaboration.md` — 平台能力只写一份：URL / 凭据 / REST 细节只存在于 `multica-platform-*`，角色 skill 只声明「读什么、写什么、调谁」/ platform capability written exactly once
- `templates/zh_CN/MULTICA.md` + `templates/en_US/MULTICA.md` — 产品仓库根目录上下文模板：layout、测试自动化路径（分仓各一份）、构建与验证命令、分支约定、凭据**只写变量名** / repo-root context template: layout, automation paths, build commands, branches, credential variable names only

### Changed / 变更

- `docs/zh_CN/where-to-put-things.md` + `docs/en_US/where-to-put-things.md`：速查表新增 5 行（能力该放哪层 / 平台细节放哪 / 流程怎么裁剪 / 多仓怎么路由 / 自动化脚本放哪）/ cheat sheet gains 5 rows
- `README.md` + `README.en.md`：文档表新增 `FLOW`、`role-skills-architecture`、`platform-collaboration`、`test-automation-in-repo`、`multi-repo-and-issue-links` 五个条目 / docs table gains five entries
- `ROADMAP.md`：新增「内部版回流迁移 / Internal-edition back-migration」四批次计划与四条迁移红线 / adds the four-batch back-migration plan and four red lines
- `AGENTS.md`：结构图补 `MULTICA.md` 与新增方法论文档；三层模型扩展为**四层**（内容 / 编排 / 平台 / 评审）并说明 `MULTICA.md` 机制 / structure diagram and the three-layer model extended to four layers

### Migration notes / 迁移说明

- 回流自内部分叉版本，**已脱敏**：移除内部域名 / IP / 域账号变量（`<INTERNAL_DOMAIN>_*` → `ATLASSIAN_USER` / `ATLASSIAN_PASS`）、内部系统名（内部设计系统 / 测试管理工具 / 内网 Bridge）、公司项目名示例（`<internal-prefix>-*` → `acme-*`）/ desensitized: internal hosts, account env vars, internal system names and project examples replaced with placeholders
- **未迁移**（绑定公司内部系统，记录在 ROADMAP 红线）：`multica-design-ui-impl`（内部设计系统与母版规范）、`multica-platform-knowledge-base`（内网 Bridge）、`import_to_jira.py`（内部测试管理工具）/ skipped as company-coupled
- **Skill 英文版滞后**：本批次只落地 `docs/` 与根目录文档的双语；新增 / 升级的 skill 先保证 `zh_CN`，`en_US` 在 B2–B3 完成后补齐并在此文件追踪 / skill `en_US` lags behind `zh_CN` and is tracked here as pending
- 后续批次：B2 新增 9 个 skill、B3 升级现有 skill、B4 agents / squad 同步与收尾 / upcoming: B2 adds 9 skills, B3 upgrades existing ones, B4 syncs agents/squads

## v0.0.10 - 2026-08-22 · 全量 Review 修复：一致性/双语文档同步 / Full-review fixes: consistency & bilingual sync

### Changed / 变更

- `bug-fix/squad.md`（中英）：【团队】段移除 `@Architect` / `@Designer`，与「Bug 修复不经过 Architect」的核心设计一致；影响端只有前端 / 后端，不再误列设计端 / Bug squad removes Architect & Designer from the team list to match the "no Architect" design
- `bug-fix/squad.md`（中英）+ `software-development/squad.md`（中英）：第一步/需求就绪补充「链接型 Issue 按 `<ISSUE-KEY>` 或链接去外部系统取回需求/范围/验收标准」的取数指引，与 issue.md 的「来源二选一」对齐 / Squad instructions now pull requirements for linked Issues from the external system
- `README.md` / `README.en.md`：Issue 模板描述由「含 Git 分支」改为「来源支持链接型 / 全量自包含二选一」（issue.md 已在 v0.0.9 删除 Git 分支章）/ Root READMEs drop the stale "Git branch" claim
- `en_US/squad/software-development/README.md`：目录表「Shared Skills」数量由遗留的 6 修正为 16，与正文一致 / en starter README fixes the stale "6 Skills" count
- `software-development/issue.md`（中英）+ `bug-fix/issue.md`（中英）：「为什么这么写」字段列举与模板实际章节（参考资料 / 备注、References / Notes）对齐；bug-fix 补「常见失败」段，与 software-development 体例一致 / Issue "why" sections list the real sections; bug-fix adds a "common failure modes" section
- `agents/devops.md`（中英）+ `skills/platform/multica-platform-jenkins/SKILL.md`（中英）：移除对已删除的 Issue「Git 分支」区块的引用，deploy branch 改为「由 Issue 来源与涉及端确定，链接型以外部系统分支为准」/ DevOps & Jenkins skill drop the stale reference to the removed Issue "Git Branch" block
- `agents/backend-developer.md`（中英）：「为什么有效」补「契约由后端 owner、架构师只给方案与步骤」的分工说明；并将「自证」改为「自查证据」，明确用 `multica-verification` 跑的是自查、判门权只在 Leader / Backend Dev doc clarifies the contract-owner split and that self-check ≠ Leader gate

### Why / 背景

- 全量 Review 发现上述文档在多次演进后留下数字遗漏、与已删除章节不符的声称、以及 Squad 指令未接入轻量链接型用法等问题；本次集中修正，保证「复制即运行」不踩坑 / Full-review sweep fixed leftover counts, stale claims, and Squad instructions lagging behind the lightweight Issue mode

## v0.0.9 - 2026-08-22 · Issue 模板支持双形态（Jira/Tapd 链接型轻量填写）/ Issue template dual-form: lightweight Jira/Tapd link mode

### Changed / 变更

- `software-development/issue.md`（中英）新增「Issue 来源（必填，二选一）」块：支持「外部系统链接（轻量）」只填链接 + 涉及端 + 一句话摘要，或「全量自包含」完整填写；底部「为什么这么写」补充来源分流说明 / Issue template adds "Issue source (pick one)" — lightweight external-link mode vs fully self-contained
- `bug-fix/issue.md`（中英）同步新增「Issue 来源（必填，二选一）」块 / Bug issue template gets the same "Issue source (pick one)" block
- `software-development/README.md`（中英）文件清单与 Step 4、根 `README.md` / `README.en.md` Step 4 描述更新，反映链接型轻量用法 / Starter READMEs + root READMEs updated to mention link-style filling
- `software-development/issue.md`（中英）修正角色错配：需求追踪矩阵改标「提 Issue 留空、由 Tester 回填」；技术上下文改选填（Architect 在 G1 补全）；约束拆「业务约束（PM 填）/ 工程约束（Architect 补）」；验证方式降为「期望验证维度（示意，Leader/Tester 定）」；根 README 流程补「需求收敛(G0)」阶段 / Issue template fixes role mismatch: matrix is Tester-backfilled, context is optional, constraints split, verification is indicative; root README flow adds G0
- `software-development/issue.md`（中英）进一步精简：删除「需求追踪矩阵 / 技术上下文 / 约束 / 验证方式 / Git 分支」五章，仅保留背景/目标/范围(含涉及端)/非目标/验收标准/来源/参考资料/备注，模板回到纯需求契约 / Issue template trimmed: drop matrix/context/constraints/verification/Git-branch; keep requirement-contract sections only

### Why / 背景

- Issue 真实形态有两种：Jira/Tapd 链接（全量需求在外部系统）与全量自包含 Markdown。原模板默认全量、对链接型过重；新增来源分流后，链接型只需「链接 + 涉及端 + 摘要」即可驱动 G0 路由与 multica-verification 门禁，两种形态共用同一 `<ISSUE-KEY>` / Issues come in two real forms; the source selector lightens link-type Issues while keeping gates intact
- 提 Issue 者通常是 PM（一个 Issue 即一个需求），而追踪矩阵/技术上下文/工程约束/验证方式属下游角色产物。前置成 PM 必填会凭空编 ID 或写入过期信息；Issue 应只作需求契约（为什么做 / 做什么 / 验收 / 非目标），其余由 Squad 运行中回填 / The filer is usually a PM; matrix/context/constraints/verification are downstream artifacts, not requirement inputs

## v0.0.8 - 2026-08-20 · CI/CD gate + Tester three-phase + DevOps role + platform shells / CI/CD 门禁、Tester 三阶段、DevOps 角色与平台层占位壳

### Added / 新增

- 新增 `DevOps` 角色（`templates/zh_CN/agents/devops.md`）：G2 PASS 且代码已 push 后触发 CI/CD、回传部署环境 URL，不写业务代码 / New `DevOps` agent: triggers CI/CD after G2, returns deploy URL, no business code
- 新增 5 个平台层占位壳 skill（不带内网地址/凭据，仅占位）：`multica-platform-confluence`、`multica-platform-jira`、`multica-platform-jenkins`、`multica-artifact-cicd-sync`、`multica-test-automation` / Added 5 platform-layer shell skills (no internal URLs/credentials, placeholder only)
- 新增 `docs/zh_CN/cicd-and-test-pipeline.md`：G2.5 与 Tester T1/T2/T3 方法论、deploy branch 模型 / New `docs/zh_CN/cicd-and-test-pipeline.md` methodology
- `artifact-conventions.md`（中英）新增「三层架构：内容/编排/平台」与 PM/Architect 双 skill 标准用法 / `artifact-conventions.md` (zh/en) adds three-layer architecture + dual-skill usage
- 角色计数 8 → 9（新增 DevOps）；Skill 11 → 16（新增 5 平台层壳）/ Roles 8 → 9 (DevOps); Skills 11 → 16 (5 platform shells)

### Changed / 变更

- `gates-and-evidence.md`（中英）门禁表新增 **G2.5（CI/CD 部署）** 行 + 走查示例 / `gates-and-evidence.md` (zh/en) adds **G2.5** row + walkthrough
- `tester.md`（中英）升级为 **T1/T2/T3 三阶段**（T1 用例、T2 覆盖率、T3 部署后自动化），移除具体平台绑定 / `tester.md` (zh/en) upgraded to T1/T2/T3 three-phase
- `leader.md`（中英）路由新增 PM 首派、Tester 三阶段路由、DevOps/G2.5 路由 / `leader.md` (zh/en) routing adds PM-first, Tester three-phase, DevOps/G2.5
- `product-manager.md`（中英）增加「先 `multica-pm-requirement-spec` 结构化，再 `multica-pm-artifact-publish` 落地」双 skill 句式 / `product-manager.md` (zh/en) gains dual-skill pattern
- `software-development/squad.md` 与 `issue.md`（中英）阶段表加入 G2.5 与 deploy branch 声明；issue 模板新增「Git 分支」区块 / Squad & issue add G2.5 + deploy branch
- AGENTS.md 结构图更新为 9 角色 + 平台层占位壳 + 三层模型说明 / AGENTS.md structure updated to 9 roles + platform shells + three-layer model

### Removed / 移除

- 无真实内网地址/凭据进入公开仓库：所有 platform skill 仅占位壳，接入时由团队填 `config.yaml` / No real internal URLs/credentials enter the public repo; platform skills are placeholder shells only

## v0.0.7 - 2026-08-17 · Artifact platform decoupled into skills / 产物平台对接下沉到 skill

### Added / 新增

- 新增 5 个产物对接 skill（中英，每个默认平台可替换）：`multica-pm-artifact-publish`（PRD→Confluence）、`multica-design-ui-impl`（UI→Figma）、`multica-artifact-architect`（技术设计→Git/Confluence）、`multica-artifact-backend`（API 契约→Apifox）、`multica-artifact-test-sync`（用例→本地 XMind 转 Jira）/ Added 5 artifact-sync skills (zh/en, swappable default platform each)
- 新增 `artifact-conventions.md`（中英）重写为「产物内容规范 + 对接 skill」：内容归角色、平台归 skill，角色提示词不写平台名；换公司只换 skill / Rewrote `artifact-conventions.md` (zh/en) into "content spec + sync skill": content belongs to role, platform to skill; no platform name in prompts
- `README.md` / `README.en.md` Skill 表加 5 个 `multica-artifact-*-sync` 条目，计数 6→11 / README skill tables add the 5 artifact-sync skills, count 6→11

### Changed / 变更

- 全部 8 个角色指令（中英）：「我产出什么 / WHAT I PRODUCE/OWN/DELIVER」改为"用 `multica-artifact-*-sync` skill 落地并回传稳定链接"，去掉写死的 `artifacts/<issue-id>/xxx.md` 与本地产平台名（如 Designer 的 Figma）/ All 8 agent instructions (zh/en): outputs now "land via multica-artifact-*-sync and return a stable link", dropping hard-coded local paths and platform names
- `templates/zh_CN|en_US/squad/software-development/squad.md`：阶段表与产物流水线改为"角色经 skill 回传链接"，【产物落盘】段改为【产物落盘与取回】，不再写死本地路径 / Squad stage map & pipeline now say "role returns link via skill"; 【ARTIFACT LANDING】 becomes landing+retrieval, no hard-coded local paths

## v0.0.6 - 2026-08-17 · Artifact landing conventions / 协作产物落盘约定

### Added / 新增

- 新增 `artifact-conventions.md`（中英）：规定所有阶段产物统一落 `artifacts/<issue-id>/`，文件名固定（PRD=`prd.md`、技术设计=`design-tech.md`、UI 设计=`design-ui.md`、API 契约=`api-contract.md`、功能用例=`cases-feature.md`、接口用例=`cases-api.md`、测试报告=`test-report.md`、验收=`acceptance.md`）；下游用相对路径定位，绝不写绝对路径 / 不泄露 workspace / 不靠搜索 / 引用必须显式传路径 / 冲突以哪份为准 / 产物变更路径不变内容更新 / 门禁据此重判 / 文档表与常见错误同步 / Added `artifact-conventions.md` (zh/en): all stage artifacts land under `artifacts/<issue-id>/` with fixed filenames; downstream locates by relative path
- `where-to-put-things.md`（中英）加一行：协作产物放哪 → `artifacts/<issue-id>/`（见 artifact-conventions）/ where-to-put-things gains an artifact-landing row
- `README.md` / `README.en.md` 文档表加 `artifact-conventions` 条目 / README doc tables add the artifact-conventions entry

### Changed / 变更

- `templates/zh_CN|en_US/squad/software-development/squad.md`：阶段表与产物流水线每个产物标注落盘路径；新增【产物落盘】段，要求 Leader 派活时显式给出产物路径 / Squad stage map & artifact pipeline now annotate each artifact's landing path; added 【ARTIFACT LANDING】 rule requiring explicit path in dispatch
- 全部 8 个角色指令（中英）的「我产出什么 / WHAT I PRODUCE/OWN/DELIVER」补落盘路径与"读取上游 `artifacts/<issue-id>/...`"的硬指示，下游据此定位上游产物 / Every agent instruction (zh/en) now states its artifact landing path and reads upstream via `artifacts/<issue-id>/...`

## v0.0.5 - 2026-08-17 · Add ProductManager role + AI-readable requirement discipline / 新增产品经理角色与需求 AI 可读纪律

### Added / 新增

- 新增 `ProductManager` 角色指令（`templates/zh_CN|en_US/agents/product-manager.md`）：把想法 / 诉求 / 会议结论整理成可评审、可设计、可开发、可测试的 PRD（含 G-/FR-/BR-/AC-/KPI-/RISK-/OP- 编号、六类读者对准、需求类型→产物形态、AI 可读纪律、协作偏好）/ New `ProductManager` agent instructions: turns ideas / asks / meeting notes into reviewable PRDs
- 角色词表加入 `ProductManager`，`naming-conventions.md`（中英）第 2 条同步 / Role vocabulary now includes `ProductManager` in `naming-conventions.md` (zh/en)
- 软件开发展望 Starter 接入 PM：团队段加 @ProductManager，阶段表加 S0 需求产出 @ProductManager → G0 范围确定（基于 PRD），产物流水线加第 0 步；无 PM 时 Issue 直接视为就绪范围、跳过 S0 / software-development Squad wires in PM: S0 requirement @ProductManager → G0 scope; without PM, Issue is the ready scope
- `gates-and-evidence.md`（中英）新增「需求 / 设计类产物的 AI 可读纪律」：稳定标题、稳定表格字段、规则编号、待确认集中（OP- 未关闭不进开发）、文档互链、冲突指明准绳、禁用模糊词、规则文字化；违反任一条 G0/G1 判 REJECTED / Added "AI-readable discipline for requirement / design artifacts" to `gates-and-evidence.md` (zh/en)
- Starter 角色计数 7 → 8（`templates/zh_CN|en_US/squad/software-development/README.md`）/ Starter role count 7 → 8

### Changed / 变更

- @Designer / @Architect（中英）的「产品需求」来源改为以 @ProductManager 的 PRD 为主（无 PM 退化到 Issue / @Architect 说明），并明确产品范围 / 业务规则 / 字段口径归 PM、无 PM 归 Leader 收敛 / Designer & Architect now take PRD from @ProductManager as the primary source; product scope / business rules / field definitions belong to PM (or Leader without PM)

## v0.0.4 - 2026-08-17 · Three-segment naming (role + project + member-id) / 命名升级为三段式

### Changed / 变更

- 命名规范从「角色 + 实例」升级为「角色 + 项目 + 成员标识」`<角色>-<项目>-<成员标识>`，解决「真实姓名 vs 角色名」冲突：同项目同角色多人时靠成员标识（工号/花名，不用真实姓名全称）唯一区分 / Upgraded naming from `role + instance` to `role + project + member-id` `<role>-<project>-<member-id>` to resolve the "real name vs role name" collision: same project + same role + multiple people are disambiguated by the member-id (employee number / nickname, never a full real name)
- 角色前缀通配解析同步扩为三段：`@角色` → 指挥按 `@角色-<本小队 suffix>-<本小队 member>` 精确 @mention（suffix 对应 `<项目>` 段，member 对应 `<成员标识>` 段）/ Role-prefix wildcard resolution extended to three segments: `@role` → orchestrator dispatches `@role-<squad suffix>-<squad member>`
- 同步更新 `docs/zh_CN|en_US/naming-conventions.md`、`templates/zh_CN|en_US/squad/{software-development,bug-fix}/squad.md` 与 `templates/zh_CN|en_US/agents/leader.md` 的前缀解析段/精确派活描述，以及 README（中英文）、AGENTS.md、adapt-and-scale.md（中英文）、各 squad README 的命名标题引用 / Synced all references in README (zh/en), AGENTS.md, adapt-and-scale.md (zh/en), and each squad README

### Removed / 移除

- 未采纳「私有小队 Profile」机制（用户判定过于复杂，不引入）/ Did not adopt the "private squad Profile" mechanism (deemed too complex by the user)

## v0.0.3 - 2026-08-17 · Squad instructions re-leveled to Squad scope / Squad 指令重构为 Squad 级

### Changed / 变更

- Squad 指令（`templates/zh_CN/squad/software-development/squad.md` 与 `templates/en_US/...`，以及 `templates/zh_CN/squad/bug-fix/squad.md` 与 `templates/en_US/...`）改为真正的「Squad 级」：开场定义 Squad 目标 / 事实来源与待确认项 / 编号规范（G-/U-/FR-/BR-/AC-/KPI-/OP-/RISK-，software-development）/ 沟通风格 / 禁止事项（software-development），对所有角色成立；原「你是 Leader」内容下移为独立的 `【Leader 角色】` 段，明确 Leader 仅编排、推进权与判门权在 Leader。借鉴了通用写法但去掉了任何具体项目、工具链与智能体人名的绑定，保持可复制 / Re-leveled the Squad instructions to true squad scope (both `software-development` and `bug-fix`, in zh_CN and en_US): the opening now defines the Squad goal, fact-source & TBD policy, numbering convention (software-development), communication style, and prohibited list (software-development), valid for every role; the former "you are the Leader" content moved into a standalone `【Leader Role】` section stating the Leader only orchestrates and holds advancing/gating authority. Borrowed generic patterns but dropped any binding to specific projects, toolchains, or agent names to stay copy-paste-ready

### Added（追加 · 门禁纪律增强 / Gate discipline enhancements）

- 在 Squad 级规则中补充三条判门纪律（中英文 squad.md 均落地）：(1) 范围内某产物判定为「不适用（N/A）」必须显式标注 + 理由 + Leader 确认，禁止静默跳过；(2) 任一产物被修改后下游门禁立即失效必须重判，不得沿用旧 PASS（不仅实现变更，设计 / API 契约 / 用例变更同样失效）；(3) 同一产物判门连续 3 次 FAIL 强制升级人类，而非无限返工 / Added three gate disciplines to the Squad-level rules (both zh_CN and en_US squad.md): (1) an in-scope artifact judged N/A must be marked explicitly with reason + Leader confirmation — never silently skipped; (2) once any artifact is modified its downstream gates are invalidated and must be re-judged, never carry over an old PASS (not just implementation — design / API contract / case changes also invalidate downstream); (3) the same artifact failing the gate 3 times in a row escalates to Human instead of endless rework
- 同步 `docs/zh_CN` 与 `docs/en_US` 的 `gates-and-evidence.md`（扩展门禁失效原则，覆盖上游产物修改与 N/A 不静默跳过）和 `common-mistakes.md`（新增第 9 条「静默把范围内产物当 N/A 跳过」错误示范，并扩展诊断清单）/ Synced `gates-and-evidence.md` (extended gate-invalidation principle to upstream changes and non-silent N/A) and `common-mistakes.md` (new pitfall #9 on silently skipping in-scope artifacts as N/A, plus expanded diagnostic checklist) in both `docs/zh_CN` and `docs/en_US`

### Added（追加 · 借鉴邻方案的四项增强 / Borrowed enhancements）

- **角色前缀通配解析**（解决「workspace 内多个同角色实例如何锁定本小队」）：新增 `docs/zh_CN|en_US/naming-conventions.md` 的「小队实例后缀与前缀通配」规则——Squad 指令只写角色前缀（@FrontendDev 等），小队启动时声明实例后缀 suffix，指挥按 `@角色-<本小队 suffix>` 精确 @mention；并在两个 `squad.md`（中英文）+ `agents/leader.md`（中英文）补「角色前缀解析」段与精确派活规则 / **Role-prefix wildcard resolution** (solves "how to pin this squad's agent among multiple same-role instances in a workspace"): added "Squad instance suffix & prefix wildcard" to `docs/zh_CN|en_US/naming-conventions.md` — Squad instructions write only the role prefix, the squad declares a suffix at startup, and the orchestrator dispatches `@role-<squad suffix>`; also added a "role prefix resolution" section and precise-dispatch rule to both `squad.md` (zh_CN/en_US) and `agents/leader.md` (zh_CN/en_US)
- **门禁结论四值与汇合门禁 + 判门不改产物**（落到 `docs/zh_CN|en_US/gates-and-evidence.md`）：新增 APPROVED / APPROVED_NA / REJECTED / BLOCKED 四值（APPROVED_NA 区别于普通 PASS 的下游差异由 Leader 写明）；明确汇合门禁「并行分支须全 PASS 才开放下游」；判门者只给结论与修改清单、不代替作者改产物 / **Four verdict values, join gates, gatekeeper-doesn't-edit** added to `docs/zh_CN|en_US/gates-and-evidence.md`: APPROVED / APPROVED_NA / REJECTED / BLOCKED (APPROVED_NA's different downstream is stated by the Leader); join gates require every parallel branch PASS; the gatekeeper only gives a verdict + fix list and never edits the artifact
- **阶段-门禁对照表**（落到 `templates/zh_CN|en_US/squad/software-development/squad.md` 顶部）：以 `@角色` 占位、不写死人数/人名的 S0–G4 流水线一览，缺层即跳过对应行 / **Stage-gate map** added atop `templates/zh_CN|en_US/squad/software-development/squad.md`: a S0–G4 pipeline overview using `@role` placeholders (no hardcoded counts/names), skipping the line for any missing layer
- **需求追踪矩阵**（落到 `templates/zh_CN|en_US/squad/software-development/issue.md`）：建议 REQ → DESIGN → API → CODE → CASE → TEST 映射，保证验收标准无断链 / **Requirements traceability matrix** added to `templates/zh_CN|en_US/squad/software-development/issue.md`: suggested REQ → DESIGN → API → CODE → CASE → TEST mapping to prevent broken links
- **判门不改产物**同步进 squad.md 推进规则与 bug-fix 规则（中英文）及 leader.md 第 9 条 / **Gatekeeper-doesn't-edit** also synced into the advance rules of both squad.md (zh_CN/en_US, software-development + bug-fix) and leader.md rule #9 (zh_CN/en_US)

### Added（追加 · 新增 Designer 角色 / New Designer role）

- 新增 `Designer` 角色，专做 UI / 交互设计、对接 Figma 出视觉与标注，与 `Architect`（技术架构设计）明确分离；新建 `templates/zh_CN|en_US/agents/designer.md` / Added a **Designer** role for UI / interaction design working with Figma, separated from `Architect` (technical design); new `templates/zh_CN|en_US/agents/designer.md`
- `docs/zh_CN|en_US/naming-conventions.md` 角色词表加入 `Designer`，并注明 Architect ≠ Designer / `docs/zh_CN|en_US/naming-conventions.md` role vocabulary now includes `Designer`, noting Architect ≠ Designer
- 两个 `squad.md`（中英文）的【团队】段加入 `@Designer`；software-development 的阶段-门禁对照表拆分为 S1a 技术设计(@Architect) / S1b UI 设计(@Designer) 双线，并明确 @FrontendDev 同时依赖二者；bug-fix 团队段也加入 @Designer（UI bug 场景）/ Both `squad.md` (zh_CN/en_US) gained `@Designer` in the team section; software-development's stage-gate map splits into S1a technical design (@Architect) / S1b UI design (@Designer) with @FrontendDev depending on both; bug-fix team section also lists @Designer
- `frontend-developer.md`（中英文）明确 UI 来源为 @Designer 的 Figma 产出，缺位时回退设计文档或 mock / `frontend-developer.md` (zh_CN/en_US) now names @Designer's Figma output as the UI source, falling back to a design doc or mock when absent
- 同步角色计数：README / README.en / ROADMAP / AGENTS.md / software-development README 由 6 角色更新为 7 或 5→6 Agent / Synced role counts in README / README.en / ROADMAP / AGENTS.md / software-development README (6→7 roles, or 5→6 agents)

## v0.0.2 - 2026-08-16 · Template correctness fixes / 模板正确性修复

### Changed / 变更

- 修复 CI 门禁模板：结构化结论现在会输出实际 PASS / FAIL；分支保护脚本不再生成残缺请求体 / Fixed the CI gate templates so the structured verdict emits the actual PASS / FAIL value and the branch-protection script no longer produces a truncated request body
- 修复 Squad 路由：Bug Fix 会派发 Tester；软件开发中的接口测试用例与实现并行推进 / Fixed Squad routing so Bug Fix dispatches the Tester and API test cases advance in parallel with implementation
- 同步路线图中的 Skill 数量，并说明团队级审批应使用 CODEOWNERS 或 GitHub Rulesets / Synchronized the Skill count in the roadmap and clarified that team-level approval requires CODEOWNERS or GitHub Rulesets
- 调整项目定位表述，使真实任务验证状态与 ROADMAP 保持一致 / Aligned the project-positioning language with the real-task validation status in the ROADMAP

## v0.0.1 - 2026-08-15 · Initial release / 初始版本

历史演进（0.1.0–0.14.0）已压缩合并为本版本：一套可直接复制运行的 Multica 模板库。
Historical iterations (0.1.0–0.14.0) are condensed into this release: a copy-paste-ready Multica template library.

### Added / 新增

- **Agent 模板 / Agent templates**：6 个共享角色（Leader / Architect / FrontendDev / BackendDev / Tester / Reviewer），位于 `templates/zh_CN/agents/` 与 `templates/en_US/agents/`
- **Skill 模板 / Skill templates**：6 个共享 Skill（`multica-verification` 判门 / `multica-gate-setup` CI 硬门禁 / `multica-test-design` / `multica-pm-requirement-spec` / `multica-technical-design` / `multica-implementation`），统一 `multica-` 前缀，按名称挂载
- **Squad Starter / Squad starters**：`software-development`（推荐）与 `bug-fix`（实验性），各含 README / squad / issue 三件套
- **方法论 / Methodology**：`docs/` 5 篇（指令归属 / 门禁与证据 / 常见错误 / 裁剪扩展 / 命名规范）
- **CI 硬门禁 / CI hard gates**：`delivery-gate.yml` / `branch-protection.json` / `apply-branch-protection.sh` 随 `multica-gate-setup` skill 自包含
- **国际化 / i18n**：`README.md` ↔ `README.en.md` 顶部互挂切换链接；`templates/` 与 `docs/` 按 `zh_CN/` / `en_US/` 双目录存放；根文档（AGENTS / CHANGELOG / ROADMAP / SECURITY / CONTRIBUTING）单文件化并采用中英结合写法

### Changed / 变更

- 无（本版本为压缩合并后的初始版本）。No changes — this is the initial condensed release.
