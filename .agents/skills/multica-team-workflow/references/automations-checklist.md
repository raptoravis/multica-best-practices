# 原生工作流运行手册

管理员换人或换电脑按[切换管理员](../SKILL.md#切换管理员)操作，依次检查旧规则暂停和移除、旧管理节点归档、各机器的权限、新管理员节点和自动化创建者、CONTROL 及飞书绑定。

升级标签前按[工作流标签](../SKILL.md#工作流标签)核对套件和交接状态。预览只读。应用时，管理员向导核对旧标签 ID、包括已关闭工单在内的使用范围及数量。原 ID 改名后回读名称并更新资源账本。重跑时如已有部分标签成功改名，先核对原 ID 再继续。核实工单关联、`mtw:attempt:0` 至 `mtw:attempt:3` 的原有计数和当前阶段，确保没有重复的 `mtw:` 前缀。

[安装与清理参数](../SKILL.md) · [原生派单说明](../templates/skills/multica-dispatchbot-coordinator/SKILL.md) · [执行节点协议](../templates/native-worker.md)

## 部署前检查

运行时编排由 Multica 原生 Agent、Workflow 和 Autopilot 完成。禁止部署自编排常驻程序、Windows 计划任务、systemd、后台脚本，也不能用 Autopilot 包一层 Python 调度脚本冒充原生。安装向导用 Python 生成并验证配置，运行中的派单和节点交接不调用这些安装/legacy 程序。Git、gh 和项目测试命令仍用于真正的开发与验证。

- 当前项目保存 `.multica/cache/<目标仓库代号>/`，每次显式传入 --repo-dir、--state-dir。不要在目标代码仓库保存管理缓存。Token 由 CLI 保管，不复制进配置或日志。
- 首次选择 member、admin 或 cleanup。普通成员只注册本机执行节点。管理员还注册 Dispatch、Issuebot 和 Scanbot，使用本人当前机器的在线 coding Runtime。不提供仅调度模式，拒绝 --mode dispatcher / --team-only。旧 dispatcher 缓存先重新选模式，再沿用原安装身份迁移。
- [Issuebot](../SKILL.md#issuebot-聊天建单) 只接聊天，检查 native.json 中三个独立 Agent ID 和各自权限，两条派单自动化均指向 Dispatch。按需扫码绑定飞书，核对私聊和群聊 @ 的上下文、查重与回执，普通 Backlog 单不进入 QA 来源名单。
- 如需在工单转人工、PR 待人工合并、系统/调度阻塞或节点异常/全员额度冷却时于飞书群 `@` 相关人员，按[飞书人工干预提醒](../SKILL.md#飞书人工干预提醒与--相关人员)仅将本套 **`mtw:Issue-*`** 机器人拉入目标飞书群，并在调度机通过 `scripts/feishu_notify.py --state-dir <CACHE_DIR> --setup-guide`（或 `--chat-name <群名> --sync-members` / Webhook）配置本机 `<CACHE_DIR>/feishu-notify.json`；`cleanup` 重装或管理员接管后向导会自动给出该引导入口。凭据仅存本机且自动脱敏，不写入 `native.json`、CONTROL metadata 或 Git，飞书接口故障不阻断正常派单。
- 项目已有原生派单入口（含暂停规则）时，后加入者自动转为 member，预览说明原因，保存最终模式；不改已有团队资源。原管理员必须持有匹配账号、项目和准确 ID 的安装记录才可更新。应用前复查；重复入口或归属不明时停止，不按名字接管。客户端无法保证同时首次安装的原子唯一性，应避免并发初始化。
- 当前账号必须能访问目标项目和调用队列中的节点。普通成员首次加入时确认 QA 和 Dev 派发规则指向同一可见 Dispatch，规则创建者兼 Dispatch 所有者是项目负责人或工作区管理员。无法核实时保持私有，确认账号后可用 `--allow-dispatcher` 指定完整名单，拒绝或撤销用 `--private`。应用后回读执行节点的 `invocation_targets`。切换到管理员模式时检查旧自动授权已撤销。管理员随后同步团队队列。
- Bug 准入要求 mtw:type:bug + mtw:source:qabot、服务端 QA 创建者在已验证名单、且 scope 匹配；标签最后发布，人工旧单不补标冒充。Dispatch 与执行节点都复核来源。升级可用状态工单 handoff-only 维护标记，由原生协调完成真实终态交接，不启动新任务；已在跑的任务等结束，不取消。
- Dev/Review/Verify 必须有 MTW_NATIVE_PRECOMMIT 2、MTW_NATIVE_ISSUE_WORKTREE 1 和唯一 MTW_ISSUE_WORKSPACE 策略；同 Issue 三阶段同 daemon、同 root/common_dir，串行共享 Dev 创建的唯一目录。旧改动/票据无目录记录时保留并安排迁移，不能自动覆盖。
- 所有节点与队列必须具有一致的 Workspace、Project、repository、branch、workflow_version；四类节点含 MTW_NATIVE_WORKER 1，协调节点含 MTW_NATIVE_DISPATCHER 1。混合旧指令不启用原生派单。
- 复用兼容、没有自动 handler 的既有 Workflow，不替换业务流程。原有 Backlog 分诊/ai-fix 队伍保持独立，新派单跳过 excluded_labels，默认包括 ai-fix。其他业务提醒保持原样。
- 每个项目两条派发 Autopilot。mtw:派发QAbot自动化每 30 分钟挑选 QA 去 play/提 Bug，mtw:派发Devbot自动化每 5 分钟处理 Dev 暂存 → Review → Verify 验收 → Verify 交付 → CI 和按需复验。两条均 run_only、Asia/Shanghai，绑定同一个 max_concurrent_tasks=1 的 Dispatch Agent。旧 QA intake/Native dispatch 依准确 ID 原地迁移，保留触发器和暂停状态。
- 第四条 `mtw:CI失败修复自动化` 由 Dispatch 每 20 分钟（`5,25,45 * * * *`）检查目标分支最新 push。核实真实 Run、创建者、scope、代码失败、工单去重、Verify 独立授权和 CI 心跳；无待恢复创建记录且无失败 push 时走快速路径直接写心跳退出。禁止从 PR 事件建单，不能把部署或权限故障直接当成代码失败。
- 第三条 `mtw:Scanbot功能扫描自动化` 直接指向私有 [Scanbot](../SKILL.md#scanbot-功能扫描)，每小时 20、50 分运行。核对提交和普通推送授权、目标分支、真实 Run、scan 心跳及远端 `.mtw/features/index.json`。仅在新索引不存在时读同一 SHA 的 `.mtw/features/<scope>.json`。使用 split 时核实索引引用的平铺文件和大功能目录，并回读 Scanbot 与 QA 的 FEATURE_DIRS 标记。无功能变化不提交。核对 QA 按实测 SHA 读取功能项的 `focus` 与可选 `regression`，检查功能和用例均未重复。不要手动 trigger 业务规则来冒充无副作用测试。
- 安装含 Verify 的套件时分别确认 `--verify-commit`、`--verify-push` 与 `--verify-merge`，按成员选择填 `allow` 或 `deny`。核对本套本机清单和原生 Verify 指令中的授权范围。分支约束与共享工作区冲突时须另行处理。管理员核对 `--merge-policy auto|manual` 和远端 Dispatch 指令，新装默认 auto，更新或接管沿用旧策略。管理员单独选择 `--ci-mode configured|strict|verify-only`，预览核对预期名称并回读 Dispatch 的 ci_mode、ci_checks 和 Verify 的 MTW_NATIVE_CI_POLICY 1。默认 configured 需逐项传 --ci-check，预期任务齐全且全部实际任务成功。strict 要求分支保护和非空必需检查。verify-only 不额外要求远端 CI。所有模式都遵守服务端权限。

## 名字与多套缓存

已有 bot 切换 provider 使用 `--reuse --switch-engine "codex=antigravity"`，按角色切换使用 `dev.codex=antigravity`；同时从目标引擎目录选择新 model/effort。详见 [coding agent 设置](../SKILL.md#修改已有-bot-的-coding-agentmodel-和-effort)。切换保留 ID、展示名、worktree 和其他角色，不使用完整角色集合替换来冒充原节点更新。`none` 清除非 Codex 的显式 effort。配额暂停保持不变，明确恢复才使用 --resume-native。

新名字为角色-成员[postfix]，postfix 原样附加，可为空。默认 -{machine}-{engine}，也可机器名加自定义文本、任意文本或带字面方括号。--node-postfix role.provider=SUFFIX 可区分同角色多个引擎。沿用缓存时保留名字和 ID，显式命名变更才重新计算；引导目录和 instructions 使用稳定 local_name；Issue 源码目录和分支使用完整 Issue UUID，不受 bot 展示名或后缀影响。

--set 指定已缓存套件，--new-set --set office 创建独立新套。无明确选择时提示沿用或新建，不默认覆盖。原目录是 default，新增使用同级 CACHE_DIR--office；set.json 保存账号、项目和真实主机，新电脑可以沿用项目上下文，但不能悄悄把旧套 Runtime 绑定搬到新机。重名（含大小写差异）不接管，另选 postfix。普通成员新套加入原生队列需要管理员同步，同项目不增加第二个派单入口。

## 安装配置与服务器状态

缓存保存 local-node、team、checks、native、resources 和渲染后的 instructions。native.json 固定 Dispatch、Issuebot、Scanbot、Runtime、状态工单和 Autopilot ID；resources.json 记录实际创建的资源。未知或变化的 ID 不能按同名接管。创建请求先记 pending，再写返回的精确 ID；结果不明确时核实后恢复，不重建重复资源。

实时派单状态放在 Multica 的 Issue metadata，不在本地 JSON/SQLite：

| 字段 | 含义 |
| --- | --- |
| mtw_native_scope | 由工作区、项目、仓库和分支生成的范围摘要 |
| mtw_ticket / mtw_consumed | 当前派单票据及已消费票据 |
| mtw_native_claim | prepared/assigned、Agent、角色、开始时间、旧 Run 游标与固定 Run ID |
| mtw_native_superseded | 有界保留的未确认旧票据，防止迟到请求造成重复执行 |
| mtw_native_handoff | 可恢复的后继状态、标签、Owner、证据快照与提交阶段 |
| mtw_native_retries / mtw_native_retry_run / mtw_native_retry_until | 按真实 Run 去重的基础设施重试和退避 |
| mtw_result | 当前票据对应的执行结果 |
| mtw_candidate / mtw_next | Dev 票据、基准、父提交、远端和暂存树，以及下一阶段输入 |
| mtw_review_input / mtw_reviewed | Review 票据和完整候选，批准须与输入一致 |
| mtw_delivery / mtw_published | 交付进度，以及绑定实际提交、PR 和审验链的发布记录 |
| mtw_tested / mtw_merged / mtw_verified | 实测与实际合并的精确 SHA、阶段和列表 |
| mtw_fast_forward | 快进、同树或文件无重叠且内容完整的关单记录，绑定 CI 票据、PR、BASE、验收提交，非快进另附 MERGED，不填第二阶段实测记录 |
| 状态工单 mtw_cooldown.AgentUUID | 项目内节点的配额或基础设施冷却 |
| 状态工单 mtw_native_heartbeat / mtw_native_health | 原生巡检时间、队列计数、实际动作和等待原因 |

metadata 只允许单键写入原始类型值，JSON 存为紧凑 string。每 Issue 最多 50 键、8KB；不覆盖其他业务键。metadata 是协作记录，不能代替平台权限与真实 Run/PR 证据。

## 一次派单与交接

1. Dispatch 分页读取完整队列，只选本项目未分配、无阻塞、没有活动 Run 的 Todo 或待审查、验收、交付、CI 核对的单；不接管人工 Owner。按 created_at 和队列顺序选有余量的在线节点，扣除运行、排队与预留任务，同轮按工单去重；不同工单的审查、验收和复验可并行，等待 CI 和人工合并不占 Verify 执行名额。自动合并在本项目内串行。
2. 先持久写 prepared claim、票据和派单前 Run 游标，回读匹配。status 更新用 --no-start，然后一次 assign 启动 Run，回读并固定本次 Run ID。不把一次超时当成可以重派。
3. 未确认请求至少等待 120 秒、3 次成功回读且无活动 Run，才能有界重派；最多三代不确定请求，随后转人工。保留旧票据和游标，遇到迟到请求冲突不覆盖 Owner。
4. 结果必须绑定相同票据、Agent 和真实终态 Run。completed 没有报告先等 60 秒。运行仍活跃时不抢单或强制取消。
5. 先写可恢复 handoff，再在每次写入前回读身份/状态/证据。标签、consumed、status --no-start、unassign 分步执行；中断恢复原计划，不重复加失败次数或消费旧结果。完成请求响应不明确时记录 completion_unknown 并转人工，不能误关人类重开的单。
6. fail/reject/regression 共用三次预算。outdated、quota 和基础设施错误不增加代码失败次数。基础设施错误独立三次预算，并按 Run ID 去重；配额按明确 retry-after 或下一个 Asia/Shanghai 00:05 冷却，不猜余额、不重复唤醒。
7. 每轮最多 20 个业务写操作；开发入口在 Dev/Review/Verify 任一池有并发大于 1 的节点时改用最多 48 次（`dev_parallel_max_writes_per_pass`），QA 池有并发大于 1 的节点时 QA 巡检改用最多 36 次（`qa_parallel_max_writes_per_pass`），每张新探索单预留 12 次，结束 Run，由平台下一次唤醒。不能通过循环、子代理或额外规则延长成本或绕过单并发。

## 原生验收与合并

checks.json 使用 executor=host 和真实命令。向导把已验证的命令嵌入 Verify instructions；不需要 Docker、不执行 gate.py。测试在与 Dev/Review 串行共享的 Issue worktree 中对登记的暂存树或合并后精确 SHA 完成，依赖由可信命令准备，不复制主工作区 env，不覆盖其他工作。

Dev 复现、修复和自测后只暂存。Review 对照 BASE 审查全部代码，Verify stage-1 在同一目录独立测试，驳回均由 Dev 修改并重新提审。通过后写 mtw_tested 并报 tested，派 mtw:verify:deliver 交本轮同一 Verify 核实授权、相同暂存树及父提交，才允许提交。不能快进或任一远端前进时，退 Dev 拉取并合并，暂存结果重新审查、验收，不能强推或沿用批准。

Verify 普通推送并创建或更新 PR 后上报 published。即使此时 PR 已合并，Verify 仍在 mtw:verify:ci 核实发布链和对应 CI 策略。auto 模式只有持有对应来源授权、匹配本轮 merge_agent 且通过 CONTROL 的 mtw_native_merge_slot 七项核对的 Verify 可以合并。合并记录只由 Dispatch 写入和释放，结果未知不得覆盖。先核实 CONTROL 的 mtw_native_merge_policy、保护规则及批准 Head，记录 mtw_merge_request，再限 SHA 执行一次。manual 或无授权时等待人工合并。已合并和等待人工都上报 awaiting_merge，Dispatch 对 GitHub 只读。Dispatch 确认批准 Head 不变、CI 策略满足、BASE 为 COMMIT 的严格祖先且 mergeCommit 在目标分支历史中。实际 MERGED=COMMIT、两者树相同，或确认相对 BASE 本单与合并前目标改动文件无重叠且合入结果完整时走 fast_forward，回读 mtw_fast_forward、消费等待票据并关单，即使后续 TIP 已前进也不重复验收原提交。合入树有变化且两侧修改了同一文件，或合入内容、权限与两侧改动不符时走 new_commit，给 Verify 新的 stage-2 票据。文件证据不完整时保留 CI 阶段，后续巡检重查。stage-2 分别实测真实 MERGED 和最新 TIP，两者相同只测一次。期间 TIP 移动则 reverify，不计失败。稳定版本上的失败才报 regression。Dispatch 最后再次查询远端 PR/分支，证据一致后关单，第二阶段期间目标又前进则重派复验。

## 更新与原生迁移

管理员更新前暂停精确记录的派单 Autopilot，等当前协调 Run 结束。先更新四类节点，再更新 Dispatch instructions 和内嵌队列，回读配置后恢复规则。中断保留 .json.new、native.json 和资源账本，用同一账号、参数恢复。

从外部服务迁移时先停旧派单；向导注销原 Windows 任务并禁用旧 bootstrap，确认旧进程为 0 后才启用原生规则。legacy service.py 和 dispatcher.py 的执行入口拒绝启动。旧本地 dispatch 状态仅保留诊断，不作为新原生运行状态源。旧在途票据只有在真实 Run、Owner 和结果能唯一核实时才继承，否则保留原 Owner 转人工核实。

## 升级到工作流版本 3

v3 的验收证据包含阶段与实际测试的提交列表；v2 记录不足以关单。原生协议版本 1 使用 v3 票据和合并后复验格式，提交前证据另由 MTW_NATIVE_PRECOMMIT 2 区分，增加服务器 claim/handoff、Run 绑定和 native 标记。升级前完成旧在途工作和已有 PR 交接，保留无法核实的旧单，报告 delivery_migration_required，随后更新所有执行节点；不能仅更改版本号或为旧 PR 补造批准。

## 上线验证

- 重跑安装预览应显示节点 Unchanged，不重复创建控制工单或自动化。
- 回读所有受管 Agent 的 ID、Runtime、model、thinking_level、scope、协议标记和 max_concurrent_tasks。逐一核对四类执行节点的并行上限与 Dispatch 池一致，Review 和 Verify 默认跟随 Dev。确认 Dispatch 与 Verify 各有唯一 MTW_NATIVE_MERGE_SLOT 1，Dispatch 和 Scanbot 并发均为 1。核实 Issuebot 独立上限（默认 3）和实际调用范围。工作区授权只作用于 Issuebot。跨账号调用权限须由实际调用者验证。
- 回读全部受管 Autopilot 的准确 Agent、run_only、时区和单个启用触发器；不要只看 status=active，还要读 runs 的真实结果。
- 等待自然触发，检查 Dispatch 和 Scanbot 的 Run、控制工单 heartbeat/health、实际队列动作和清单发布结果。只读验证用派单节点的 MTW_NATIVE_AUDIT 指令，不写业务状态；不随意 trigger QA/业务规则。
- 检查没有旧 Windows/systemd 任务或外部 dispatch/service 进程。安装代码、单元测试通过，不等于实际 PR 开发/合并或全部实测通过。
- 本地测试：在 Skill 目录执行 `python -B -m unittest discover -s tests`。测试使用模拟 Multica。功能列表发布测试只在临时 Git 仓库及其本地裸仓库中提交和推送，不改项目历史或真实远端。实际 PR 合并须另获授权，不能为端到端测试伪造线上证据。

## 配额阻塞与恢复

先区分安装会话当前所选账户与独立 daemon 实际使用的账户。特别是 Orca 提供账户专用 CODEX_HOME 时，它不自动改变已运行的 Multica Desktop daemon 环境。记录失败 Run、认证来源与核对范围，保留原始错误；无法取得当时账户标识时明确标注未知。usage limit 只证明那个 Run 的请求被限额拒绝，不能据此断言当前已选账户没有额度。成员说明当前账户可用时优先排查旧认证来源；不擅自复制凭据、切换账户或重启共享 daemon。详情见[账户来源核对](../SKILL.md#先区分当前选择的账户与-runtime-实际认证来源)。

原生协调 Agent 自身被 provider usage limit 拒绝时不能继续调度。读取实际 Autopilot Run 的失败原因，暂停本安装的 QA dispatch 与 Dev dispatch，保存 quota_blocked 和诊断；不能写假 heartbeat、改用其他账号/引擎或让计划反复失败。普通更新保留暂停状态，人工确认额度恢复后显式传 --resume-native，验证原记录的 QA/Dev dispatch 规则身份再启用，等待自然 Run。用户手动暂停的规则也不应因普通配置更新被默默开启。

## Cleanup

`wizard.py --mode cleanup --state-dir "<CACHE_DIR>" --non-interactive` 默认只读预览，已获明确清理授权后追加 --apply。只处理 --set 选定的一套，保留兄弟缓存和 bot。共享资源仍被其他套使用时先阻止清理。先暂停原生派单并等协调 Run 结束，按准确 ID 删除 Dispatch/QA 自动化和原生控制工单。移除遗留服务、撤销调用授权并归档当前账号的节点，再处理安装创建的标签、Workflow、worktree 和已合入分支。缓存最后删除。卸载最后一套时，核对已识别的历史测试日志及空的 `.multica/cache`、`.multica` 目录已移除。若有其他安装、链接或自定义文件，核对保留原因。

资源共享、未提交/未合入工作、身份漂移、在途任务或未知缓存文件会阻止清理并保留恢复记录。cleanup-state.json 用于重试；Windows 文件锁导致部分缓存删除失败时恢复身份记录。清理过程中禁止重新安装。原有自定义 Workflow、其他成员、业务 Issue/PR 和共享 Runtime 不属于清理范围；Multica 当前只支持 Agent 归档，保留的历史不能称作永久删除。
