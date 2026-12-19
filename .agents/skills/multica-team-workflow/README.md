# Multica 团队工作流

**QA 发现问题 → Dev 修复并暂存 → Review 审查 → Verify 独立验收、提交、推送并提 PR → CI → 自动或人工合并 → 快进直接关单，产生新提交则由 Verify 复验后关单**

QA、Dev、Review、Verify、Dispatch需要操作网页时都优先使用 `ego-browser`，先运行 `ego-browser skill` 读取当前指南。工具不可用或能力不足时，报告中记录改用的工具和原因。原生派单、GitHub 核对和项目测试命令保持不变。安装、更新或管理员接管前，本机必须已安装并可用 `ego-browser` 与 `cua-driver`；向导会自动校验这两项工具（也可单独运行 `python scripts/local_tools.py` 检查），缺失时会阻止继续并给出对应平台的官方安装指引（`cleanup` 与管理员交出/换权不受限制）。

除 Issuebot 外，Codex 节点的新建/空执行参数按 `best-practices` 分支补齐 `-c sandbox_mode="danger-full-access" -c approval_policy="never"`，仅作用于本套目标 Agent，使用完整访问、无交互批准；已有非空参数保留。安装会回读完整参数数组，不修改宿主日常 Codex 配置，模型和 effort 仍由原生字段单独管理。

再次运行选择原套件并使用 `--reuse --set <套件ID>`，沿用七类节点的引擎、Runtime、模型、effort、名字、空或自定义后缀及准确 ID。两条派单自动化固定命名为 `mtw:派发QAbot自动化`（30 分钟）和 `mtw:派发Devbot自动化`（每 10 分钟），均使用 Dispatch Agent。新建 Codex Dispatch 默认快速模型 **`gpt-6.2-sol` / `medium`**，先校验实时目录；已有节点沿用保存值，明确更改后更新同一套件。暂停状态仍按原规则保留。

套件还保存 `managed_task_environment` 和同一 Codex Runtime 的期望认证来源。已有非空任务环境不覆盖，期望账户不随当前安装会话切换。

如果本机已配置 Multica 专用启动入口和设备账户绑定，同一台设备上新增工作区的内置 Codex 可以沿用该账户。向导在新建或改绑 bot 时检查 daemon 的账户目录、账户指纹和当前可用额度，核对失败会停止注册。此项检查依赖 Python 的 `psutil` 和支持额度查询的 Codex CLI。直接在 Desktop 创建 bot 时只继承 daemon 的账户，不运行向导检查。详见[账户绑定和重启核对](SKILL.md#先区分当前选择的账户与-runtime-实际认证来源)。

团队用 Multica 的问题单（Issue）跟踪进度，用 GitHub 的合并请求（PR）交付代码。**一张 Bug 单能自动关闭，意味着修复已经合入目标分支，且验收结果仍适用于这个版本。** 生产发布由项目另行安排。

业务工单的自动开发/修复接单接受两类严格配对的本套 Agent 来源：本套 **QAbot** 新建、带 **`mtw:source:qabot`** 的 `mtw:type:bug` / `mtw:type:optimization`，或本套 **Issuebot** 新建、带 **`mtw:source:issuebot`** 的 `mtw:type:bug` / `mtw:type:feature` / `mtw:type:optimization`，并核对服务端创建者身份与仓库范围。QAbot 与 Issuebot 均在补齐描述、类型、尝试次数与范围后最后贴各自的来源标签；Dispatch 派发前和 Dev 开工前分别复核。普通人工单、其他流程单、仅手工贴标签或混贴来源标签的单不进入这条开发链。

四个角色可以分布在不同人的电脑上。每台电脑上负责一项具体工作的助手叫**节点**。原生 Dispatch Agent 负责找人接单、检查交接结果，由 Multica Autopilot 每 10 分钟唤醒。它不运行外部调度程序；遇到需要人判断的情况就请技术负责人处理。

[跟一张单走完全程](#一张问题单怎么走) · [查进度](#看懂任务看板) · [查失败次数](#失败怎么算) · [加入团队](#团队怎么接入) · [排查卡单](#卡住了怎么处理) · [更新与迁移](#更新和迁移)

单个 bot 需要暂时离开时，可让技能“暂停 Dev-某成员 的派发”或“恢复 QA-某成员 接单”。管理员管理入口 `scripts/bot_dispatch.py --state-dir <CACHE_DIR> --pause-bot <准确名字或UUID>` / `--resume-bot <准确名字或UUID>` 默认预览，`--apply` 执行；不带操作查看当前状态。标记保存在原生控制工单，重跑保留；在途或已排队的任务继续，后续新派单跳过该 bot。恢复不改变原模型、权限或工作目录。旧部署须先升级 Dispatch 指令才能使用，入口会核对能力标记，详见 [单 bot 暂停与恢复](SKILL.md#单个-bot-暂停派发和恢复接单)。

需要限定本次工作时长或指定到点暂停（避免一直运行耗尽 token 额度）时，管理员可使用原生工作窗口入口 `scripts/work_window.py --state-dir <CACHE_DIR>`：例如 `--run-for 3h --apply`（运行 3 小时后自动暂停）、`--pause-at "18:00" --apply`（到点自动暂停，默认上海时区）、`--pause-now --apply`（立即暂停）、`--clear --apply`（取消定时）或 `--run-for 4h --resume --apply`（解除上次定时暂停并再运行 4 小时）。**暂停只阻止后续新触发和新派单，绝不强杀或取消在途 Run**，在途任务自然收尾并在下次恢复时自动交接。详见 [工作时长与定时暂停](SKILL.md#工作时长与定时暂停)。

需要在工单转人工（`mtw:need-human`）、PR 等待人工合并、调度/系统阻塞（含额度保护暂停）或节点异常/全员额度冷却时自动在飞书群里 `@` 相关人员，管理员可直接复用本套创建的 **`mtw:Issue-*`** 飞书机器人（扫码绑定后仅将其拉入目标群，无需引入工作流外的额外机器人），运行 `scripts/feishu_notify.py --state-dir <CACHE_DIR> --setup-guide` 引导选择目标群聊并自动同步群成员 `open_id`（也支持 `--chat-name <群名> --sync-members --apply` 或飞书群自定义机器人 Webhook）。管理员首次安装、`cleanup` 后重装或管理员接管完成时，向导都会自动展示该群聊配置入口。配置仅存本机 `<CACHE_DIR>/feishu-notify.json`（不进 Git、不进 Multica metadata），默认预览、`--apply` 生效，内置防刷屏去重且发送失败不影响正常派单。详见 [飞书人工干预提醒与 @ 相关人员](SKILL.md#飞书人工干预提醒与--相关人员)。

健康检查可直接运行 `scripts/native_health.py --state-dir <CACHE_DIR>`，报告真实暂停状态、最近失败、心跳和积压；`--protect --apply` 在观察到额度失败或超过 6 个未终态派单巡检时暂停全部受管规则。优化期间用 `--hold --apply` 保存保持暂停标记，普通更新或额度恢复参数不会自动启用。恢复前先处理旧交接和人工停止单，并核对 Dev 的目录、分支以及 Verify 的提交/推送授权与测试条件。开工条件缺失时先报告阻塞，避免昂贵修复后才发现无法提 PR。平台启动前熔断和队列合并不由提示词保证，详见 [健康与恢复规则](SKILL.md#健康检查优化保持与恢复前检查)。

## 选择 CI 模式

管理员安装时分别选择 CI 模式和合并方式。交互向导回车选择默认项。非交互安装用 `--ci-mode`，首次未指定模式或旧安装缺少该配置时默认选 B。更新和管理员接管保留已保存的选择。

| 模式 | 合并前核对什么 | 适用情况 |
| --- | --- | --- |
| **B · `configured`（默认）** | 指定名称必须全部出现，PR 上的全部实际检查都须成功，包括未列出的任务 | 已配置 PR 检查，GitHub 没有强制必需检查也可用 |
| A · `strict` | 确认严格分支保护有效，GitHub 必需检查非空且全部成功 | 仓库由 GitHub 强制执行检查 |
| C · `verify-only` | 核对 Verify 本地验收和实际发布的 PR 版本，不额外要求远端 CI | 管理员明确选择只依赖本地验收 |

**方案 B 如何填写检查名**　打开目标分支上最近一次正常 PR 的 Checks，使用检查的完整名称。例如工作流 `PR validation` 里只有一个名为 `Skill validation` 的任务，安装时使用以下选项。

```text
--ci-mode configured --ci-check "Skill validation"
```

有多个预期任务时重复传入 `--ci-check`。更新时省略则沿用整份名单，传入则替换整份名单。没有名称时向导会提示补选。没有检查、漏项、检查被跳过或名称无法唯一识别都不会放行。排队或重跑中会等待，失败或取消时按修复流程处理。即使预期任务成功，额外任务失败也会阻止合并。

Verify 核对 PR 版本及本轮检查，合并前再查一次。Dispatch 在交接和关单时独立核实远端结果。三种模式都保留提交前验收、GitHub 已有的保护与审批、合并后的版本核实。未启用分支保护时，B 由工作流检查，最后一次读取结果与实际合并之间仍有时间差。建议有条件时启用服务端保护。

## 用聊天创建 Issue

管理员同步团队时会同时安装 Issuebot 和 Dispatchbot。旧项目由原管理员选原套件，使用 `--mode admin --reuse --set <套件ID>` 更新。普通成员只使用管理员建好的 Issuebot。它和 Dispatchbot 共用 Runtime、模型与 effort，各自有独立的 Agent ID 和权限。

Issuebot 默认最多并行处理 3 个任务。管理员可以用 `--issue-concurrency N` 独立配置 1–50 的整数，后续升级沿用。不同会话可并行，同一会话按平台顺序处理。飞书私聊按会话区分，群内话题结合 thread_id 路由。请求人、草稿确认和取消分别核对。建单前再次查重，建单后回查同期请求，若发生重复则报告编号供人工核对。跨会话查重无法保证原子性。

新建时默认仅所有者能调用。管理员按需选择以下一种范围，更新时不指定则保留服务器当前权限。

| 参数 | Issuebot 调用范围 |
| --- | --- |
| `--issue-workspace` | 当前 Multica 工作区的所有成员，包括以后加入的成员 |
| `--allow-issue-member "成员名或ID"` | 指定成员，多人时重复传入完整名单 |
| `--issue-private` | 恢复仅本人 |

例如 `--issue-concurrency 3 --issue-workspace` 仅调整 Issuebot。其他节点的调用权限不变。开放工作区不会自动绑定飞书账号，群成员身份本身不提供授权。自动化暂停期间，Issuebot 的直接聊天入口仍可接收有权限的请求。

- **Multica 私聊**　打开对应的 `mtw:Issue-成员名…` 智能体，描述问题后说“把刚才讨论的保存问题建成一张 Issue”。
- **飞书私聊**　管理员打开该智能体的 **消息渠道 → 添加消息渠道 → 飞书**，扫码授权。成员首次收到绑定链接时，关联自己的 Multica 工作区账号后重发消息。
- **飞书群聊**　将绑定的机器人加到群里，选中实际机器人并发送“@Issuebot 把刚才双击保存会产生两条记录的问题建单，预期只保存一次”。机器人只在被 @ 时响应，可参考平台传来的近期消息。较早的讨论请引用或补充。要让它整理上下文，请直接用自然语言，飞书内置的 `/issue` 会按输入原文建单。详见 [Multica 飞书接入说明](https://multica.ai/docs/lark-bot-integration)。

Issuebot 会按当前项目查重，信息不足时先追问，确认建单后回复编号与标题。新单进入 **Backlog**（不指定负责人），按性质标记为缺陷（`mtw:type:bug`）、需求（`mtw:type:feature`）或优化（`mtw:type:optimization`），写入范围与 `mtw:attempt:0` 并最后贴 `mtw:source:issuebot`，随后由 Dev 派发自动化核验来源并自动派发给 Devbot 处理。仅讨论或要求草稿不会建单。

## 切换管理员

对技能说“把管理员从当前电脑切到小李的办公电脑”，或使用 `wizard.py --switch-admin`。切换只涉及本项目工作流，不修改工作区的成员角色。接管账号须已是工作区 owner、admin 或项目负责人。新机器先按普通成员加入，至少一个节点已同步到团队队列。同账号换电脑也可以。

**交出后到接管完成前，派单和扫描会暂停。** 先检查新机器的引擎、模型、Git 权限和网络，等当前任务和交接结束。若已接入飞书，先在原 Issuebot 的消息渠道断开旧绑定。以下三步都使用操作人自己的仓库和套件，先预览，确认后给原命令追加 `--apply`。

1. **原管理员交出**。先在原套件完成 [`mtw:` 标签迁移](SKILL.md#工作流标签)。向导在暂停和删除旧规则前检查工作流标签及账本。指定接管成员和新机器上的一个执行节点。

   ```text
   python scripts/wizard.py --repo-dir "<仓库>" --state-dir "<本机缓存>" --switch-admin release --to-admin "<接管成员>" --to-node "<目标节点名>"
   ```

   向导移除原自动化，撤销管理员节点的权限并归档，只清理管理节点专属工作树。普通执行节点、各 Issue 的共享工作树和本地分支均保留。将返回的校验码通过可信渠道交给参与切换的成员，无需复制缓存或凭据。

2. **其他套件换权**。账号改变时，交出和接管的两个套件分别由 `release` 和 `accept` 换权。其余已入队的套件都要由各自所有者运行以下命令，包括新管理员在其他机器或套件上的节点。同账号换机器可跳过。

   ```text
   python scripts/wizard.py --repo-dir "<仓库>" --state-dir "<本机缓存>" --switch-admin grant --handoff "<校验码>"
   ```

3. **新机器接管**。示例中的 `deny` 只允许分析。明确授权新机器提交和推送清单时改为 `allow`。

   ```text
   python scripts/wizard.py --repo-dir "<仓库>" --state-dir "<本机缓存>" --switch-admin accept --handoff "<校验码>" --scan-publish deny
   ```

   接管会新建三个 Agent 和四条自动化，重新绑定本机 Runtime、目标仓库与原控制工单。Issuebot 沿用原并发设置和调用范围。接管时可用 `--issue-concurrency`、`--issue-workspace`、`--issue-private` 或 `--allow-issue-member` 显式调整。旧管理员的所有者身份不会自动转为调用权限。飞书绑定需要在新 Issuebot 上重新扫码并核实群内机器人。

**中断处理**　按原账号、设备、套件和参数重试当前步骤。切换中不要运行 cleanup 或重复初始化。缺少权限时按提示在相应成员机器执行 grant，再重试 accept。完成后核对新 Agent、规则负责人和自然触发记录。原先手动暂停、额度阻塞或维护暂停的规则不会因切换自行恢复。

每条启用的新规则都要有自己的 `completed` Run。健康检查显示 `awaiting_completed_run` 时，等待自然触发完成。原控制工单保留历史心跳，早于新规则首次成功运行开始时间的心跳不计入健康判断。只读 Scanbot 无需发布心跳。

## Scanbot 功能列表

管理员同步团队时，向导会创建独立的 Scanbot 和 `mtw:Scanbot功能扫描自动化`。四条原生自动化的名称都以 `mtw:` 开头。已有项目由原管理员沿用原套件预览并原地改名，保留原 ID、触发器、运行历史和暂停状态。Scanbot 与 Dispatch 共用 Runtime 和模型，只有所有者能调用它。按上海时间每小时 **20 分、50 分** 扫描一次，下一轮 QA 在每小时 **07 分、37 分** 派发。

`issue-test` 和 Multica 团队共用目标仓库 `.mtw/features/` 的功能列表。每项功能只维护一次，`focus` 记录测试步骤，可选的 `regression` 包含用例 `id`、`priority`（P0/P1）、`precondition`、`expected` 和 `evidence`。更新功能时合并已有变体并保留用例 ID。QA 按功能选例，同一条路径只执行和记录一次。

管理员明确授权提交并普通推送功能索引及分类文件时使用 `--scan-publish split`，仅分析使用 `--scan-publish deny`。授权限当前仓库、分支和指定 JSON，独立于 Verify 的交付授权。旧安装的 `allow` 仍只发布原 v1 文件，旧 `split` 沿用原路径。变更授权范围须重新确认。分支保护拒绝直推时保留现场，不强推。

当一个大功能包含多个可独立测试的子功能时，Scanbot 优先复用或创建一个稳定的功能目录。下面的例子里，登录仍保留在原位置，对话和战斗分别放到玩法目录下。

```text
.mtw/features/
├── index.json
├── part-login.json
└── gameplay/
    ├── part-dialogue.json
    └── part-combat.json
```

索引的 `parts` 可同时包含 `part-login`、`gameplay/part-dialogue` 和 `gameplay/part-combat`。QA 与健康检查按索引读取同一提交的完整清单，跨目录核对功能 ID。拆分时保留功能 ID，移除旧引用时保留原文件。无业务变化时不为整理目录单独提交。

优先读 `.mtw/features/index.json`，仅在确认不存在时读同一 SHA 的 `.mtw/features/<scope>.json` 及其引用的 `.mtw/features/<scope>/` 分文件。两种布局均核对 JSON 内的 scope、仓库和分支。首次从 Git 历史梳理功能，此后分析新增提交。清单按业务分类，记录功能名、最近相关提交、变化和具体测试重点。例如“订单 → 保存订单”发生防重复提交修复后，QA 优先验证双击保存、连续回车和超时重试是否只产生一笔订单。

Scanbot 在专用工作树中只提交变化的清单。执行 `multica-team-workflow` 管理员安装、更新或接管时，若目标仓库目标分支的 `.mtw/features` 不存在或无内容（缺失清单文件、空文件、空 JSON 或无任何功能项），且 Scanbot 已获发布授权、规则处于 active 且无 hold/配额阻塞和在途任务，向导会**首先**立即触发一次 `mtw:Scanbot功能扫描自动化` 将功能清单扫描刷新出来，无需等待下一个 `:20/:50` 定时触发。扫描排除 `.mtw/features/**`，不会因为上一次发布清单就再次提交。其他机器的 QA 通过 Git 对象或远端只读接口读取实际测试 SHA 对应的清单，无需手动同步工作区。清单缺失时仍会探索关键路径。清单中的建议需要 QA 实测，不能直接作为 Bug 证据。

## 目标分支 CI 失败修复

`mtw:CI失败修复自动化` 是第四条原生 run_only 自动化，由同一个单并发 Dispatch 执行。按上海时间每小时第 05、25、45 分钟检查一次。升级时保留原规则的暂停状态，首次补建时跟随开发派单入口。后续独立保留启停状态。启动修复需要 CI 和 Dev 两个入口均启用。

- 只检查目标分支（例如 `dev`）最新提交的 GitHub Actions `push` 事件。即使工作流名称包含 PR，也以实际事件、分支和 SHA 判定。忽略 PR 事件、旧版本、已重跑成功的任务和非代码故障。
- 同一 SHA 的多个失败归入一张 `mtw:type:ci-repair` 工单。Dispatch 核实失败步骤，创建并派给 Dev。来源是原生 Dispatch 及可复查的失败 Run，不能手工贴标签取得权限。
- Dev 从失败 SHA 开工，复现、修复并暂存。Review 审查完整变更，Verify 独立复跑原失败步骤、全量和专项测试。获授权后由 Verify 提交、普通推送到独立的 `fix/issue-UUID` 分支并向目标分支提 PR。只处理本单 PR，禁止直推目标分支或改动其他 PR。
- 等本单 PR 的新版本 CI 通过，按项目策略合并或等待人工合并。合并后核对真实版本和原失败工作流的目标分支结果，再按合并方式完成复验与关单。仍失败时转人工，避免重复建单。

Verify 的 `--verify-ci-branch` 独立于 QA Bug 的授权。默认 `deny` 不交付，`manual` 允许提交、普通推送并创建 PR，`auto` 还允许在项目自动模式、实际 CI 通过且审批和保护条件满足时合并。此授权只作用于当前成员、套件和目标范围。原管理员沿用当前套件同步新策略。检查 `native_health.py` 的 ci 入口及 CONTROL 的 `mtw_native_ci_health`、`mtw_native_ci_heartbeat` 以确认实际运行。

## 一张问题单怎么走

以一个常见的 Bug 为例。**用户快速点两次「保存」，列表里就多出两条相同记录。** 下面按工作流 v3 看看这张单会经过谁的手。

### 1. QA 先复现，再决定要不要开新单

每 30 分钟，`mtw:派发QAbot自动化` 自动化唤醒 Dispatch Agent，从 QA 池中挑选在线、有剩余名额和调用权限的节点，派它去 play、发现问题并提 Bug。**没有可用名额、测试目标或资源无法隔离，或未关闭的 Bug 与优化项合计达到 15 个，就跳过新探索。** 这只限制新一轮探索，已发现的问题仍可以登记。Dispatch 逐张创建或恢复独立的 QA Session，再按原生票据派给选中的 QA；不先唤醒固定 QA 来造单。

探索单进入队列后，调度器找有剩余名额的 QA 来做。QA 只读查询远端目标分支最新提交，核对测试站实际部署后试玩，在发布证据和结束探索前复查。版本不一致时停止，不拿旧版提单。截图与日志放在仓库外，QA 只提交 Issue、附件和交接记录。

QA 复现了重复保存的问题，提单前先分页查完本项目所有未关闭的 Issue。**同一问题只要还在排队、修复、审查、验收或阻塞中，就不再开单。** 即使原单由人工提交、标题不同或还没贴标签，QA 也会对照复现步骤、实际现象和报错，在探索报告中引用原单。只有新证据才追加评论。查重不完整时暂缓提单并说明原因。

如果没有找到同一问题，QA 才会创建下面这样的 Bug 单。

> **快速双击「保存」会新增两条记录**
>
> - **步骤**　打开新建页面，填完必填项，快速点两次「保存」，再刷新列表。
> - **预期**　只有一条新记录。
> - **实际**　出现两条内容相同、编号不同的记录。
> - **证据**　附测试版本号、执行节点、请求日志和截图链接。

**探索单和 Bug 单分开结单。** QA 总结覆盖范围、附上 Bug 链接后，调度器就可以关闭探索单。这时「重复保存」这张 Bug 单可能还在等 Dev 接手。

### 2. Dev 先证明问题存在，再证明修复有效

Dev 先在低成本开工检查通过后为本 Issue 创建/恢复独立 worktree，再读复现步骤和历史反馈，写一条能在旧代码上失败的回归测试，再做尽量小的修改。例如，保存请求还没结束时，阻止同一表单再次提交。随后同步最新目标分支，跑专项测试、全量测试和构建。

每次修复只做一次尝试。Dev 自测后只暂存明确的文件，用 `git write-tree` 记录暂存树。交给 Review 时不提交、不推送、不创建 PR。

**安装 Verify 时，成员分别决定三项权限。** 每项都可选择 `allow` 或 `deny`，只对本人当前套件和目标仓库、分支内的 QA Bug 及对应回归生效。

| 安装参数 | 授权范围 |
| --- | --- |
| `--verify-commit` | 将通过验收的暂存内容提交到本单本地分支 |
| `--verify-push` | 普通推送到同仓库修复分支，创建或更新 PR |
| `--verify-merge` | 仅在项目自动模式下，按 CI 策略核实后合并指定版本 |

提交和推送都允许时，Verify 才能自动交付 PR。拒绝合并不影响前两项。旧安装只补选缺少的权限，原来的提交和推送授权不会自动授予合并权限。更新时使用 `--reuse --set <套件ID> --verify-merge deny` 可单独撤销。向导不会替你修改 GitHub 账号权限。

### 3. Review 检查有没有漏掉的情况

假设 Dev 只禁用了保存按钮。Review 发现按回车仍能重复提交，就在单里写清代码位置、触发步骤、影响和验证方法，退回 Dev。Dev 修改后必须重新提交审查。Review 在同一工单目录核对已登记的暂存树，对照目标基线看完整差异，并检查异常处理、兼容性、安全和回归测试。没有可用的 Review 节点就等待。

### 4. Verify 独立验收后提交并提 PR

Verify 先核对 Review 批准的候选，在同一目录独立准备测试状态，执行构建、全量和专项验证。例子里要覆盖双击和回车两条路径。验收失败退给 Dev，修改后重新走 Review 和 Verify。任何人改动暂存区或留下未登记修改，交付都要停止。

**通过验收的 Verify 接着领取交付票据。** 它再次核对授权、暂存树和父提交，提交后确认实际文件树与验收一致。推送前检查最新目标和本单远程分支。若不能快进推送、远端变化或推送被拒绝为非快进，Dev 拉取并合入更新，在提交合并结果前重新走 Review 和 Verify。即使文件内容没变也须重审，禁止强推。

满足条件后，Verify 普通推送到同仓库的 `fix/issue-<问题单ID>`，创建或更新 PR，记录根因、关联单、审查、测试和版本。Verify 核实 PR Head 对应已验收的内容并按项目的 CI 模式核对结果。若人工已提前合并，仍须完成这一步。Dispatch 核实合入结果后决定是否需要第二阶段验收。

**管理员可选择 PR 合并方式。** 新安装默认 `--merge-policy auto`。只有获授权的 Verify 能在 CI 阶段合并通过独立验收且满足 CI 策略的同仓库 PR。没有获授权的同机 Verify 时等待人工合并。Dispatch 只读核实远端结果，不能代为合并。Verify 会在请求前重新核对提交和目标分支，遇到正常版本变化或冲突就退回 Dev 同步重审。选择 `--merge-policy manual` 时等待人工合并。普通成员不能修改这一设置。

更新或管理员接管时省略选项会保留原策略，旧版默认保留人工合并。原管理员可在向导中用 `--mode admin --reuse --set <套件ID> --merge-policy auto` 预览切换，确认目标仓库和分支后再应用。两种模式使用相同的复验规则。

### 5. 合并后，再看目标分支上实际有什么

Dispatch 先确认 PR 已合并，核对已批准的提交、验收记录、CI 策略和目标分支历史。**只有目标分支直接快进到已验收的原提交，才跳过第二次验收。**

| 实际合入结果 | 后续处理 |
| --- | --- |
| 快进（fast-forward），合入 SHA 就是 Verify 已验收并发布的 PR Head | Dispatch 记录快进证据并关单，不再派 Verify。目标分支随后又前进时，仍要确认该提交在分支历史中。 |
| 合入产生新 SHA，即使文件树相同 | Verify 实测新提交和目标分支最新提交。两者相同时只测一次。复验期间目标又前进则重新核验。 |
| PR Head 变动、缺少 CI 证据，或无法确认合入目标分支 | 保持工单未完成，等待核实或转人工。 |

当前自动合并使用 `gh pr merge --merge`，会创建合并提交，因此通常需要复验。事前可以快进和实际快进是两回事。Squash 或 Rebase 产生新 SHA 时也会复验。详见 [GitHub 的 PR 合并方式](https://docs.github.com/en/pull-requests/reference/pull-request-merges)。

## 更换 coding agent、model 或 effort

如果某次 Run 提示额度不足，先检查它实际用了哪个账户。你在 Orca 中选择的 Codex 账户，可能与 Multica 桌面 Runtime 沿用的登录状态不同；旧账户失败不能说明当前账户也没有额度。助手应先核对认证来源，再决定如何恢复，不直接把问题归结为 Codex 不可用。

首次创建 bot 时，助手会先让你选择名字后缀 postfix，并展示完整名字。可选择机器名加引擎、仅机器名、方括号、空后缀，或直接指定如 `-night` 的自定义后缀。未选择时不会创建 bot；已有 bot 更新时保留原名，需要改名时再明确指定 postfix。

向 AI 助手说明要修改的那套配置和范围，例如：

> Codex 额度不足，把这套 bot 全部切到 Antigravity，帮我选择它支持的模型和 effort，先保留调度暂停状态。

也可以只修改 Dev，或只更换某个 bot 的 model / effort。助手会先读取当前设置和本机在线引擎，提供预览，再更新原 bot；原 Agent ID、名字、工作目录和权限保留。切换 provider 时会重新选择模型并清除旧的推理设置。已暂停的调度不会因改配置自动恢复，确认目标引擎可用后再明确要求恢复并验证运行。

终端参数和示例见 [已有 bot 设置](SKILL.md#修改已有-bot-的-coding-agentmodel-和-effort)。

## 看懂任务看板

本工作流的标签统一以 `mtw:` 开头。外部流程的 `ai-fix` 保持原名。原管理员升级旧部署时，先查看[标签迁移说明](SKILL.md#工作流标签)，避免新旧节点使用不同标签。

业务工单分为探索单 `mtw:type:qa-session`、缺陷单 `mtw:type:bug`、需求单 `mtw:type:feature`、优化单 `mtw:type:optimization` 和目标分支 CI 修复单 `mtw:type:ci-repair`。类型冲突或缺失时跳过。**同样显示 In Review，要看标签才能分清是在审代码还是在跑验收。**

| 看板上看到什么 | 谁在做，或在等谁 |
| --- | --- |
| `Backlog`（普通人工／外部单） | 暂存，调度器看得到，暂不自动派发。 |
| `Backlog` + `mtw:source:issuebot` + `mtw:type:bug/feature/optimization` | 核实为本套 Issuebot 创建后，由 Dev 派发自动化直接领取并派给 Dev 处理。 |
| `Todo` + `mtw:type:qa-session` | 等 QA 做一轮探索。 |
| `Todo` + `mtw:type:bug/feature/optimization` + `mtw:source:qabot/issuebot` | 核实配对创建者后，等 Dev 接手新问题或返工；新单从 `mtw:attempt:0` 开始。 |
| `In Progress` | 通常是 QA 或 Dev 正在处理。带 `mtw:need-human` 时由技术负责人接手。 |
| `In Review` + `mtw:review:pending` | 等 Review 审查，或正在审查。 |
| `In Review` + `mtw:verify:stage-1` | Verify 验收未提交的暂存树。 |
| `In Review` + `mtw:verify:deliver` | Verify 核对验收记录，提交、推送并发布 PR。 |
| `In Review` + `mtw:verify:ci` | Verify 核实已发布版本及 CI 策略，获授权的 Verify 按项目策略合并或等待人工合并。 |
| `In Review` + `mtw:verify:stage-2` | Verify 检查实际合并结果和最新目标分支。 |
| `Blocked` 或存在未解除的依赖 | 暂停派单和交接，解除后继续核对原任务。 |
| `Done` / `Cancelled` | 已完成或已取消，退出派单队列。 |

**谁来改状态？** 节点在评论里写证据，最后上报一次结果，结束这次执行（Run）。调度器核对后更新标签、状态和负责人。交接时短暂显示「未分配」很正常，下一轮才会派给合适的人。节点不要自行拖动卡片、改次数或关单。

### 执行节点的并行数量

每个 Devbot 和 QAbot 默认各可同时处理 3 张不同工单。Review 和 Verify 默认跟随本套 Dev 的并行上限。四个执行角色都可指定 1–50 的整数。Issuebot 独立设置，默认 3。Dispatch 和 Scanbot 固定为 1。

| 更新参数 | 效果 |
| --- | --- |
| `--dev-concurrency 4 --qa-concurrency 2` | Dev 调到 4，跟随 Dev 的 Review 和 Verify 也变为 4，QA 独立设为 2 |
| `--review-concurrency 2 --verify-concurrency 1` | 分别固定为 2 和 1，后续改 Dev 不影响这两个值 |
| `--review-concurrency dev --verify-concurrency dev` | 恢复动态跟随 Dev |

首次安装和旧套件首次升级时使用默认值。后续用 `--reuse --set <套件ID>` 沿用已保存的值，只传需要调整的角色。管理员更新自己的套件时同步派单配置。普通成员更新节点后由原管理员同步团队队列。未同步前配置不匹配的节点暂停接新单。

Dispatch 按节点核对运行中、排队中和已预留的任务。每张工单仍只允许一个阶段执行。Dev 使用不同的工单工作树，QA 分配不同测试目标并隔离浏览器、临时文件和可变账号数据。实际并行量还取决于 Runtime 容量、测试资源和可派工单数。每轮开发巡检最多写入 20 次，支持并行的 QA 巡检最多写入 36 次，每张新探索单预留 12 次，未完成的派单由后续巡检继续。

**谁会先接单？** 调度器先看创建较早的单，再按团队名单顺序找合适的节点。节点要在线、有剩余名额、有权限、配置匹配且不在冷却期。已有负责人、有活动 Run、被阻塞或已转人工的单不会被重复派发。

**哪些步骤需要排队？** 不同工单可以同时审查、验收和复验。同一张单各阶段依次运行，交付由通过本单验收的 Verify 完成。等待 CI、人工合并或自动合并名额期间，确认原 Run 已结束且无排队任务后，其他工单可使用该 Verify。并发配置不增加调用权限。

**自动合并如何串行？** 单并发 Dispatch 在 CONTROL 的 `mtw_native_merge_slot` 只登记一张已满足合并条件的 CI 票据，QA Bug 和目标分支 CI 修复共用。Verify 合并前核对项目范围、工单、PR、提交、基准、票据和本人身份。上一请求结果不明时保留记录并阻止新的自动合并，其他工单仍能执行审查和验收。下一张单必须重读目标分支，基准已变化时退回同步、重审和复验。此机制仅约束本工作流的自动合并，人工和其他工具的操作仍受 GitHub 规则约束。

## 失败怎么算

**同一张 Bug 单累计失败三次就转人工。** Dev 修复失败、Review 驳回、Verify 驳回（包括版本未变时测试失败、模式要求的 CI 失败或取消）、合并后确认的回归，各记一次。换人、换机器或进入下一阶段都不会清零。

| 例子 | 结果 |
| --- | --- |
| 第一次，Dev 自测仍会重复保存 | `mtw:attempt:1`，写下已排查的原因，退回开发队列。 |
| 第二次，Review 发现回车路径遗漏 | `mtw:attempt:2`，Dev 修复后重新提审。 |
| 第三次，Verify 在版本没变的情况下复现缺陷 | `mtw:attempt:3`，加 `mtw:need-human`，转为 In Progress 并交给技术负责人。 |

**版本变化不计失败。** 比如验收期间别人推了新提交，旧测试就不能说明新版本有问题。未合并时按 `outdated` 退回更新和重审，已合并时重新核实实际结果。断网、限流和执行环境故障也不占这三次，另有重试规则。

**合并后发现回归怎么办？** 标记 `mtw:regression`，记录受影响的提交和范围，建议暂停发布。还能继续修复时，Dev 另开分支。例如原 PR 是 #42，新分支名就加上 `-after-42`，修好后重新审查和验收。需要回退时也要另提 PR、取得授权并通过 CI 和独立验收，禁止自动改写主干。

## 团队怎么接入

### 普通成员只配置自己的电脑

在当前项目里使用 `multica-team-workflow`，直接说出要操作的目标 Git 仓库和任务。向导提供普通成员、管理员／调度机和清理模式，并保存安装选择，不提供仅调度模式。管理员模式同时配置本机执行节点、Issuebot、Scanbot、团队队列和四条自动化；派单由同一个原生 Dispatch Agent 上的 QA（每 30 分钟）、开发（每 5 分钟）和 CI 失败修复（每 10 分钟）三个 Autopilot 执行；需要检查真实 Run 与状态工单 heartbeat，不能只看节点注册成功。旧的 `--mode dispatcher` / `--team-only` 参数会被拒绝；旧缓存保存的 dispatcher 模式需要重新选择普通成员或管理员，迁移保留原项目和资源 ID。

**项目已有管理员时，后来的人按普通成员加入。** 选定工作区和项目后，向导会检查已有原生派单入口（暂停中的也保留）；即使后来的人选了管理员模式，也会说明原因并转为普通成员，只安装本机节点，由原管理员同步队列。原管理员使用准确记录原资源 ID 的缓存仍可更新自己的安装。更换调度负责人需单独迁移，不能通过再次安装接管。应用前还会复查；两人同时首次初始化仍应错开，客户端检查无法替代服务端唯一约束。

> 帮我加入这个项目。这台电脑叫 office，用 Codex 修 Bug，用 Claude 做代码审查。先给我看会新增、修改或停用哪些节点。

1. **确认项目。** 向导读取工作区、未归档项目、当前账号和目标分支。技术负责人优先沿用原设置，其次选项目负责人。拿不准时才请你选，无需自己找 ID、贴 Token 或手写配置。
2. **选本机和角色。** 一个成员可以承担多个角色。比如 `Dev-alice-office-cd` 就是 Alice 办公电脑上的 Codex 开发节点。只绑定本人当前机器的运行环境（Runtime），设备同名时先核实。
3. **看预览，再应用。** 先核对项目、分支、负责人、角色和变更范围。获授权后再应用。每个 Issue 有独立的 Git worktree，Dev、Review、Verify 串行共享同一目录；节点引导目录另行保留。完成后再预览一次，预期已有节点显示 `Unchanged`。
4. **核对派发权限。** 普通成员首次加入时，只有 QA 和 Dev 两条规则指向同一可核实的 Dispatch，且其所有者兼规则创建者是项目负责人或工作区管理员，向导才自动授权。Dispatch 不可见或无法确认管理身份时，新节点保持私有。核实账号后可用 `--allow-dispatcher <调度账号>` 明确授权，多人需重复传入完整名单。`--private` 可拒绝或撤销授权。切换为管理员时撤销旧的自动授权，保留明确指定的名单。加入后由原管理员同步团队队列。

### 自定义名字，或再创建一套

新 bot 使用 `mtw:角色-成员[postfix]`，例如 `mtw:QA-raptoravis-pc-work-cd`、`mtw:QA-raptoravis-pc-work-team1`、`mtw:QA-raptoravis-night`，空 postfix 则为 `mtw:QA-raptoravis`。可以直接在对话里说“机器名加 Codex 缩写”“后缀用 -night”或“不要后缀”。方括号只是可选部分的写法；需要字面方括号也可以包含在后缀中。后缀不自动补横线。

再次运行时先选择沿用缓存中的一套，或创建新的一套。沿用会保留每个 bot 的名字、ID、角色、Runtime、model 和 effort。新建可用 `--new-set --set office`；已有套件可用 `--reuse --set default`。另一台机器新建自己的套件不会覆盖旧电脑的 bot，也不会重绑旧 Runtime。名称冲突时需要不同后缀，空后缀也必须保证名称唯一。

不同套件分别缓存；原目录兼容 default，新套在同级 `<CACHE_DIR>--office`。名字后缀与套件 ID 独立，可用模板 `"--postfix=-{machine}-{engine}"` 或 `--postfix=`。需要同角色多引擎时可分别设置 `--node-postfix dev.codex=-A`、`--node-postfix dev.claude=-B`。展示名不用于拼本地路径，改名保留原 ID 和节点引导目录；Issue worktree 与 bot 名字无关。

### 负责人让整个团队开始接单

成员注册好节点后，负责人还要做三件事。

- **配齐四个角色。** 在管理员／调度机上用 `--mode admin --reuse`（兼容 `--team`）同步团队和本机节点；原生 Dispatch 需要本人机器的在线 coding Runtime。向导保留已有优先顺序，发现新节点，核对调用权限。缺少某个角色时，已注册的节点会保留，等人员补齐再同步。
- **确认项目设置。** 向导检查并配置看板流程、标签和 QA 定时任务。已有自定义流程或冲突规则时先核实，避免覆盖。停掉旧的自动派单、超时回收、自动关单规则。验收机的测试环境需要单独准备。选严格模式时还要配置 GitHub 分支保护。
- **启用原生派单。** 向导注册一个单并发 Dispatch Agent、状态工单和三条指派给 Dispatch 的自动化：`mtw:派发QAbot自动化` 每 30 分钟选择 QA 去 play/提单；`mtw:派发Devbot自动化` 每 10 分钟处理 Bug 与 CI 修复单的修复、审查、验收、交付及复验；`mtw:CI失败修复自动化` 每 20 分钟检查目标分支最新 push 失败。三条都绑定 Dispatch，不绑定固定 QA。派单、交接、重试与关单通过原生命令完成；状态存在 Multica metadata，不启动 Windows 计划任务或外部常驻程序。配置变化时先暂停派单和扫描规则，更新 instructions 后分别保留原暂停状态，最后核验四个入口各自的实际 Run 与 heartbeat。旧 intake 按原 ID 原地迁移，不另建一套。

<details>
<summary>部署前要检查哪些工具、权限和测试环境？</summary>

- **每台电脑**都需要 Git、Python 3.10+ 和 Multica CLI（按 0.15.0 编写）。Dev、Review、Verify、Dispatch 还需 GitHub CLI（`gh`）。先分清 Cloud 和自托管环境，需要时选择对应的 Profile。登录授权在浏览器完成，凭据由 CLI 保管。网络故障先查连接。
- **调度机**要能以调度账号调用团队节点、读取远端仓库 `origin` 和目标分支，并通过原生状态工单和 Issue metadata 持久保存状态。所有节点与团队清单的工作区、项目、仓库、分支和工作流版本要一致。配置不符、停用或不属于当前项目的节点不能接单。
- **GitHub 合并权限。** 严格模式要求启用分支保护，通过 PR 合并、必需 CI 全部通过、合并前分支保持最新。限制合并身份，禁止直接推送、强推和绕过保护，允许合并提交。自动模式仅给需要合并的 Verify 所用 GitHub 身份授予合并权限。Dispatch 只需读取 GitHub。Verify 在核对通过后直接合并指定 SHA，无需启用 GitHub Auto-merge。必须人工审批或强制使用合并队列时转人工。`gh` 和 `origin` 必须指向同一仓库。
- **验收机**默认在本机直接验收，无需 Docker。用当前项目缓存目录中的 `checks.json` 指定真实检查命令，覆盖构建、全量测试和本单专项验证；原生 Verify 不使用 Docker 或外部门禁脚本。脚本和配置放在可信位置，不能随 PR 切换。检查不足时转人工。
- **独立验收**在 Dev/Review 使用的同一 Issue worktree 中直接运行，不另建源码副本，不需要 Docker。可信检查配置负责准备依赖、构建和测试，每条检查最多一小时，并核验实测暂存树或合并提交与测试后的工作区。开发与验收分开使用账号和凭据，普通 worktree 仍共享 Git 对象与配置。

具体命令见[安装向导](SKILL.md)和[运行手册的部署前检查](references/automations-checklist.md#部署前检查)。向导默认预览，`--apply` 才应用配置。浏览器授权与 coding Runtime 的准备是独立操作；不安装额外派单服务。

</details>

## 卡住了怎么处理

先看单上的负责人、标签和最近一次 Run，再看原生派单 Autopilot Run 与状态工单的 heartbeat/health。**不要为了催进度直接清空负责人或删除调度状态文件。** 旧任务可能还在执行。

| 看到的现象 | 先查什么 |
| --- | --- |
| 到点了却没有探索单 | QA dispatch 按上海时间每 30 分钟唤醒 Dispatch，从池中选可用 QA。检查 Dispatch 是否在线、QA 池是否有剩余名额、探索目标是否重复、测试资源是否独立，或未关闭 Bug 是否已达 15 个。 |
| Todo 很久没人接 | 查调度器、类型标签、负责人、阻塞依赖和可用节点。如果 QA 开单时报错但已拿到单号，先查原单、补齐缺失的标签，避免重复开单。 |
| 一直停在 In Review | 看阶段标签。可能在等 Review、等 CI、等空闲验收节点或自动合并名额，或等上一轮 Run 结束。 |
| PR 已合并，单还开着 | 查看合入 SHA、快进证据或第二阶段测试，确认调度机能读取远端。不要手改阶段标签来跳过复验。 |
| 出现 `mtw:quota-retry` | 节点触发额度限制。调度器会在本项目内暂停给该节点派单，直到调度机本地时间下一个 00:05。其他可用节点可以接替。 |
| 出现 `mtw:need-human` | 自动处理暂停。除了三次失败，权限不足、目录有未保存工作、同角色节点全部因额度冷却或证据不可靠，也可能需要人接手。 |

<details>
<summary>断网、超时、漏报和额度不足分别怎么重试？</summary>

| 情况 | 调度器怎么做 |
| --- | --- |
| 明确拒绝派单 | 暂停给失败节点派单，下一轮优先找后续节点。连续失败时等待时间从 60 秒逐次翻倍，最长 30 分钟。 |
| 派单请求超时，不知道有没有成功 | 先预留节点。发起后至少等 120 秒，至少三次成功回读仍未确认派单，且没有活动 Run，才允许重试。原请求迟到时核对新旧记录，负责人和票据冲突就等 Run 结束后转人工。 |
| 看起来很久没动 | 正在运行的任务不会因长时间没更新而被抢走。排队或等待工作目录超过 45 分钟，且单子也超过 45 分钟没更新，才请求取消，确认结束后再释放。 |
| Run 已结束却没有上报结果 | 正常完成后再等 60 秒。完全找不到本次执行和结果、单子也一直无更新时，等满 45 分钟再回收。 |
| 执行失败、超时、取消或漏报需重试 | 原节点冷却 45 分钟。连续三次这类执行重试转人工，和代码失败次数分开记。 |
| 额度不足或遇到 429 | 保留当前工作阶段，在同角色中找替补。额度冷却按节点计算，共用账号的其他节点也可能遇到同样限制。 |

</details>

<details>
<summary>怎么判断调度器在等什么，重启后会不会重复操作？</summary>

每次派单都有一张绑定角色和负责节点的电子票据。调度器记下派单前已有的 Run，避免误用旧结果。节点上报后，调度器再次核对负责人、票据、阻塞状态和验收记录，已处理过的结果不会因人工重开而再次生效。普通网关 404 也不会被当作单子已删除。

日志里的 `queue` 是本轮队列概况。`health` 可以按问题单 ID 查原因。

| 字段 | 读法 |
| --- | --- |
| `pending` / `uncertain` | 哪些交接在等待、等了多久，哪些派单还没确认成功。 |
| `blocked` / `verification_holders` | 哪些单被阻塞，哪张单占着验收名额。 |
| `unconsumed_seconds` | 哪些票据已等了至少 45 分钟还没处理完。 |
| `attention` | 哪些单需要人核实。关单响应丢失后看到 `completion_unknown`，先查是否已被人工重开。看到 `invalid_metadata`，先查派单票据或结果处理记录是否损坏。两种情况都要保留现场。 |

</details>

### 人工接手后如何恢复

1. 暂停相关派单，确认旧 Run 已结束，保留评论、日志、PR、提交版本和本地改动。目录里有未保存的工作或分支已经分叉时，不强制重置、不强推、不批量清理。
2. 技术负责人查清原因，决定是否继续自动处理。**已经到 `mtw:attempt:3` 的单，保留原计数重新排队仍会转人工。** 要继续尝试，先由负责人决定是否重置计数，并记下原因。
3. 解决阻塞后，按下表选一个恢复位置。下表只说明阶段，须与已消费票据、`mtw_next` 和证据匹配。不要手工补造批准或验收记录。移除 `mtw:need-human`、清空负责人，再恢复调度，核对新负责人和新票据。

| 接下来需要做什么 | 恢复位置 |
| --- | --- |
| Dev 继续修复 | `Todo`，保留 `mtw:type:bug`，清除旧阶段标签，保留工作区与原始证据。 |
| Review 重新审查登记的候选 | `In Review` + `mtw:review:pending`。 |
| 已有本轮批准，继续验收暂存树 | `In Review` + `mtw:verify:stage-1`。 |
| 本轮验收通过，恢复 Verify 交付 | `In Review` + `mtw:verify:deliver`，先核对交付记录及远端，禁止重复提交。 |
| 已发布 PR，核对 CI | `In Review` + `mtw:verify:ci`。 |
| PR 已合并，已有完整审查、实测、发布和 CI 记录 | Dispatch 重新核实实际合入 SHA。快进则恢复关单流程，产生新提交才进入 `mtw:verify:stage-2`。 |

## 更新和迁移

迁移合并职责时先暂停派单，处理已发出的旧票据。逐台更新 Verify 并单独选择合并授权，再由原管理员同步 Dispatch 和控制工单，确认旧 Dispatch 已不再执行合并。

升级提交前审查流程时，先处理旧在途票据和已开 PR，再统一更新 Dev、Review、Verify、Dispatch 及阶段标签。各节点须有 `MTW_NATIVE_PRECOMMIT 2`。缺少新证据的旧单保留现场，不能靠换标签跳过审查或验收。

- **增减角色。** 更新可用 `--reuse` 沿用配置。不指定角色时保留原选择。一旦指定 `--roles`，就要列出更新后想保留的全部角色。比如想在 Dev 之外增加 Review，要同时保留 Dev，否则原 Dev 会停用。
- **改名、停用或换设备。** 先暂停相关派单，等 Run 和交接都结束。向导会核对原节点 ID，不能用同名节点顶替。停用后收回跨账号调用权，保留工作目录和本地分支。重新启用时沿用原记录并应用当前授权。安装中断就保留原清单和 `.json.new`，用同一账号和参数重试。
- **调整团队或升级 v3。** 先完成旧交接，逐台更新成员节点，再同步团队和 Dispatch instructions，恢复原生 Autopilot。管理员用 `--mode admin --reuse` 沿用原登录环境和项目。v3 会记录验收阶段和实测提交，旧版记录缺少这些信息，不能直接用来关单。
- **停机或迁移。** 暂停原生派单 Autopilot，单独核查仍在运行的任务。迁移时保留精确 Agent/Autopilot/控制工单 ID 与服务器 metadata，同一项目只保留一套 QA/Dev 原生派单；不得另建同名规则绕过身份核对。

### 需要查原始配置时

配置缓存保存在调用技能的当前项目 `.multica/cache/<目标仓库代号>/`，不写入目标代码仓库。向导通过 `--repo-dir` 指定目标代码仓库，通过 `--state-dir` 指定这个缓存目录。缓存中的 `local-node-<成员>.json` 记录目标仓库路径、本机角色和绑定，`team.json` 记录团队名单和顺序，`checks.json` 定义验收内容，`native.json` 保存原生派单安装关系；实时派单进度存在 Multica metadata。安装、更新和重试使用同一个缓存目录；请保留这些文件并检查 Git 忽略规则，避免提交本机配置和运行记录。代码 worktree 仍在目标仓库旁。

需要卸载时先选择要清理的 --set，再选择 `cleanup` 模式，或运行 `wizard.py --mode cleanup --state-dir "<缓存目录>" --non-interactive` 查看清理预览，追加 `--apply` 执行。该模式移除本安装创建的 派单和扫描自动化、状态工单、遗留服务、标签、专用 Workflow、worktree 和已合入的节点本地分支，最后删除缓存。卸载最后一套时，一并清除已识别的历史测试日志和空的 `.multica/cache`、`.multica` 目录，保留自定义文件。节点撤销调用授权并归档（当前 Multica 不支持永久删除 Agent）。创建记录保存在 `resources.json`，清理中断记录在 `cleanup-state.json`，可用原命令继续。原有资源、其他安装、业务 Issue／PR 和未提交或未合入的工作保留。归属不明或资源共享时停止并说明阻塞。详见 [Cleanup 清理模式](SKILL.md#cleanup-清理模式)。

- [安装与更新参数](SKILL.md) · [运行手册与上线检查清单](references/automations-checklist.md)
- 七类角色的操作说明 · [Scanbot](templates/skills/multica-scanbot-catalog/SKILL.md) · [Issuebot](templates/skills/multica-issuebot-intake/SKILL.md) · [Dispatch](templates/skills/multica-dispatchbot-coordinator/SKILL.md) · [QA](templates/skills/multica-qabot-runner/SKILL.md) · [Dev](templates/skills/multica-devbot-fixer/SKILL.md) · [Review](templates/skills/multica-reviewbot-reviewer/SKILL.md) · [Verify](templates/skills/multica-verifybot-gatekeeper/SKILL.md)
- 实现入口 · [向导](scripts/wizard.py) · [原生安装](scripts/native.py) · [原生协议](templates/native-worker.md) · [策略规范](scripts/native_contract.py) · [交接证据](scripts/evidence.py) · [回归测试](tests/)
