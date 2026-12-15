---
name: multica-team-workflow
description: 安装、更新或 cleanup 清理 Multica 原生 Agent 与 Autopilot 团队工作流，自动发现项目、成员、本机引擎并配置原生派单和 GitHub 验收。
---

# Multica 团队工作流

用户要求调度采用 Multica 原生机制：使用原生 Agent、Workflow 和 Autopilot，不部署独立常驻 dispatcher.py、service.py、Windows 计划任务、systemd 或外部轮询器，也不能把调用外部派单脚本的自动化称为原生调度。现有 dispatcher.py/service.py 仅供旧安装诊断与清理。向导已实现四类原生执行节点、Dispatch Agent、原生状态工单、QA intake 与派单 Autopilot。Python 仅用于安装、更新、测试与清理；派单和节点交接运行时只使用 Multica 原生命令，禁止调用 node.py/gate.py 或其他自编排程序。必须回读原生 Run 与 heartbeat 后才报告上线。

成员说“安装”“加入项目”“修改设置”“更新配置”“cleanup”或“卸载清理”时，由技能操作终端并在对话里提供选择。能读取的信息一律先自行读取，不要求成员查找 ID、复制 Token、编写 JSON、手动执行命令或从后台抄配置。仅评审代码时不要登录或部署。遵守目标仓库的 Git 授权规则。

## 默认入口

从调用技能的当前项目执行，SKILL_DIR 使用本技能的可信绝对路径。先定位目标代码仓库和 origin，检查本机 Python 3.10+、Git、Multica CLI（按 0.15.0 编写），开发、审查和验收节点同时检查 gh。优先使用已安装的可执行文件。配置缓存保存在当前项目的 `.multica/cache/<目标仓库代号>/`，不要写入目标代码仓库；由技能确定绝对 CACHE_DIR，并在每次安装、预览和更新中显式传入 `--state-dir`。不同目标使用不同缓存目录，缓存中的 repo_dir 明确记录目标仓库路径，避免按缓存目录位置推断仓库。

```text
python "<SKILL_DIR>/scripts/wizard.py" --non-interactive --repo-dir "<目标代码仓库>" --state-dir "<CACHE_DIR>"
```

安装和更新共用该入口。发现已有缓存且没有明确选择时，先询问“沿用哪一套 / 创建新的一套”，不能默认覆盖旧套。`--reuse` 沿用已有设置；多套缓存时使用 `--set <套件ID>` 明确选择。更新会沿用该套的 Workspace、Project、角色、模型、effort、名字和 Agent ID。成员要求更换目标时去掉该参数。终端用户也可直接运行无参数的 `setup_workflow.py` 打开交互向导。旧的完整参数模式仅用于已有自动化。

首次安装必须先选择模式：`--mode member` 为普通成员，仅安装本机节点；`--mode admin` 为管理员／调度机，保留本机节点并配置团队队列与 QA 自动化；`--mode dispatcher` 为只安装原生 Dispatch 节点，不安装本机四类执行节点（仍需本人本机在线 coding Runtime）；`--mode cleanup` 为卸载本安装创建的资源，包括缓存，默认先预览。未指定且缓存未保存模式时，向导退出 2 并提供选择，不得静默按普通成员完成。安装模式记录为 installation_mode，后续更新沿用；cleanup 是一次性操作，不覆盖已保存的安装模式。旧缓存没有该字段时补问一次。--team、--team-only 分别兼容 admin、dispatcher，已有明确授权时直接匹配。模式表示工作流职责，不提升系统或 Workspace 权限；管理员模式需核对实际账号权限。

1. 向导先尝试读取可访问的 Workspace。已有服务器配置但缺少登录态或凭据过期时自动执行 `multica login`。空白配置在非交互模式下不会静默连 Cloud，确认使用 Cloud 后传 `--setup-cloud`（或先运行 `multica setup`）完成登录和 daemon 初始化；自托管部署请先运行 `multica setup self-host`，不要误连 Cloud。多环境隔离可统一传 `--profile`。成员仅需完成浏览器授权，等待登录完成后继续。Token 由 CLI 自行保存使用，禁止打印、复制、索取或写入项目。不要把网络故障当成需要重新登录。
2. 退出码 2 代表需要选择。将返回的候选名称以编号或选择按钮展示给成员，保留 ID 映射，不展示整段 CLI 数据。每次带上已经选择的参数重跑。已有明确选择则直接匹配，无须重复询问。
   - `--workspace`、`--project` 接受名称或 UUID。先选 Workspace，再列出其可访问的非归档项目。只有一个选项时自动选中。同名时用 slug、项目状态、描述等辅助辨认，由技能传入准确 ID。不会切换全局默认 Workspace。
   - 当前账号、成员代号、默认分支、现有角色和 Runtime 绑定都自动获取。技术负责人优先沿用原设置，其次选项目的人类负责人。缺失或需要更改时从成员列表选择并传 `--tech-lead`。代号或分支有明确要求时可用 `--member`、`--branch`。
   - 只绑定本人当前机器的 Runtime。主机名匹配多个 daemon 或无法唯一匹配时展示本人的设备名和 daemon ID，由成员选当前设备并传 `--device`。没有在线 Runtime 时检查本机 daemon 和已安装的引擎，按授权用 `--start-daemon` 启动并重新探测。不得静默借用其他机器。
   - 首次安装展示已识别的引擎，询问成员希望承担哪些职责。用 `--roles "qa=claude dev=codex,claude review=claude verify=codex"` 传递选择。可省略不承担的角色。同一引擎有多个 Runtime 时由技能传入对应 UUID。更新未指定角色时自动复用。仅新增或调整一个角色时，先读取原配置，合并后传**完整角色集合**，省略已有节点会使其停止接单。
   - 选择 coding agent 后，读取该引擎的实时模型目录，按职责选择明确的 model 和 effort，不能只绑定 Runtime。Codex 向导自动读取本机 `codex debug models`：首次安装使用可见目录中 priority 最小的模型，QA、Verify 优先 high，Dev、Review 优先 xhigh；不支持时沿用该模型公布的默认 effort。这是基于目录优先级与职责的默认选择，不代表性能评测结论。更新保留已有设置并校验兼容性。其他引擎由技能发现其模型和推理选项后传入；可用 `--models "codex=MODEL review.codex=MODEL"`、`--efforts "qa=high dev=xhigh review=xhigh verify=high"` 覆盖，role.engine 优先于 role，再优先于 engine。无推理控制的引擎不填写 effort。预览展示选择，写入本机清单和远端 Agent 的 model、thinking_level，并在复查时核对。
3. 退出码 0 表示已生成预览或已执行。退出码 1 时先根据错误检查权限、网络、重名和设备状态并自行恢复。预览应说明目标项目、分支、负责人、角色和新增、更新、停用范围。确认用户已授权相应范围后使用相同参数追加 `--apply`。不额外要求成员重复确认已明确授权的操作。预览不创建 worktree 或修改项目。浏览器登录和显式启动 daemon 属于独立本机操作。
4. 完成后检查本机清单、worktree 和远端 Agent 配置，重跑预览确认 Unchanged。汇报变更、剩余阻塞与验证范围，不把节点注册等同于全队上线。

工作流版本 3 将验收阶段和实际测试的提交写入验收记录。所有节点与团队清单必须使用相同的仓库、目标分支和版本。升级时先完成在途交接，逐台更新节点，再同步团队清单并重启调度器。详见[版本升级步骤](references/automations-checklist.md#升级到工作流版本-3)。

## 修改已有 bot 的 coding agent、model 和 effort

### 先区分当前选择的账户与 Runtime 实际认证来源

coding agent 的 provider、model、effort 和登录账户是不同设置。Orca／Codex 会话选择有额度的账户，不代表独立运行的 Multica Desktop daemon 使用同一账户；它可能在另一个登录状态下启动，或从另一份 CODEX_HOME／默认 ~/.codex 生成任务认证上下文。当前会话的 `codex login status`、实时模型目录、Runtime online 或另一账户的历史 usage limit，都不能单独证明本次 Run 的账户和可用额度。

多账户场景先读取当前安装会话的 CODEX_HOME、桌面 daemon 的 profile／启动来源、所选 Runtime 的绑定和失败 Run 的时间与 ID；按本机已有诊断能力核对该 Run 实际使用的认证来源。只展示路径、账号别名或不可逆指纹，不输出、复制、索取 Token，不自动 logout/login、覆盖默认认证、换账号或重启共享桌面 daemon。无法读取当时的账户标识时明确记为“Runtime 账户未核对”，不把推测写成确定事实。向导会提示安装会话认证目录，并在 Codex 的 native.json 记录本地 auth_context；其中 runtime_account_verified=false 表示没有完成 Runtime 账户核对，不代表认证无效或账户没有额度。

实际 Run 返回 usage limit 时保留原始失败证据，并按配额规则暂停本安装的自动化；quota_blocked 只描述该失败 Run 引起的暂停，不代表当前所选账户没有额度。成员说明当前账户有额度时，应优先诊断是否沿用了旧账户的认证来源，不建议仅因此切换 coding agent。修正运行来源必须使用平台或 CLI 支持的账户选择机制；不得复制 auth.json 或自行将账户凭据注入项目。需要改变共享 daemon／系统默认登录状态时，先说明具体影响并取得成员对此操作的明确授权。确认 Runtime 已绑定成员指定的可用账户、且成员要求恢复后，才用 --resume-native 并等待自然 Run 验证。若来源还未核对，报告“失败 Run 曾报额度错误，Runtime 账户待核对”，不能报告“当前 Codex 账户已无额度”。

成员要求“切换 coding agent”“更换模型”“调整 effort”时，先读取所选套件的本机清单和 native.json，展示当前 bot、coding agent、model、effort 与暂停状态，再读取本人当前设备的在线 Runtime 和目标引擎模型目录。不因配额失败自动换引擎；成员明确要求的切换可按本节执行。不要求成员手写配置或提供 Runtime UUID。只有开发或评审这项功能时，不登录或修改正在使用的部署。

`--roles` 表示完整角色集合；更换已有 bot 的 coding agent 使用 `--reuse --switch-engine`，避免新增 bot、停用旧 bot。全套原 Codex 节点（包含已有 Dispatch）切换到 Antigravity 的预览示例：

```text
python "<SKILL_DIR>/scripts/wizard.py" --non-interactive --repo-dir "<目标代码仓库>" --state-dir "<CACHE_DIR>" --reuse --set default --switch-engine "codex=antigravity" --models "antigravity=MODEL" --efforts "antigravity=none" --dispatch-model MODEL --dispatch-effort none
```

MODEL 是由技能从目标引擎实时目录发现并与成员选择匹配的实际 model ID，不把示例占位符写入配置。不猜测 Antigravity 的模型名称或其推理控制能力；有 effort 控制时选择该模型支持的级别，无此控制时用 `none` 明确清除旧 provider 的 effort。`default` 同样表示清除非 Codex 引擎的显式 effort；Codex 则按模型目录重新选择受支持的职责默认值。切换 provider 必须选择新 provider 的明确模型，不继承 Codex 的 model/effort。

只切换一个角色可用 `--switch-engine "dev.codex=antigravity"`，目标也接受该设备的 Runtime UUID；多个切换以空格分隔，`role.provider` 优先于 `provider`。角色包括 qa、dev、review、verify、dispatch。保留未指定的节点和角色；同角色多 bot 切到同一 provider 会阻止操作，不能暗中覆盖。此参数必须带 `--reuse`，不能与 `--roles`、`--new-set` 或 cleanup 混用。只更新 Dispatch 也可沿用 `--dispatch-engine`、`--dispatch-model`、`--dispatch-effort`；不要同时为 Dispatch 指定两种切换入口。

切换保留 Agent ID、展示名、local_name、worktree、分支、调用授权和资源账本；名字中的旧引擎缩写不自动改写。需要改名时显式传 postfix。应用前核对节点归属和精确 ID、目标 Runtime 属于当前设备且在线、节点空闲且没有未完成交接。预览与重试使用相同参数，完成后回读 Runtime/model/effort 并再次预览确认 Unchanged。

只调整模型或 effort，无需 `--switch-engine`：使用 `--reuse --models "dev.codex=MODEL" --efforts "dev.codex=high"`，Dispatch 使用对应 `--dispatch-model` / `--dispatch-effort`。未指定的设置沿用，不能把缺少模型目录或依赖当成验证通过。

已因配额暂停的 Dispatch/QA 规则在切换后继续暂停。只有成员确认目标 provider 可用并明确要求恢复时才追加 `--resume-native`，然后等待自然 Run 并回读 heartbeat；不能把 bot 配置更新成功当作恢复上线。

## 安装和更新行为

新建名字统一为 `角色-成员[postfix]`；[postfix] 表示可选部分，默认不添加字面方括号，也不对成员代号做首字母大写。成员代号沿用缓存或规范化的小写值，已有缓存名字（包括旧格式与大小写）默认原样保留，不能因重新运行技能顺手改名。

首次安装、创建新套件或首次创建 Dispatch 时，必须先让成员选择或指定 postfix；不能因为已有推荐模板就直接生成截图中的 `角色-成员-机器-cd` 名字。先展示以下方案和实际成员、设备、引擎对应的完整名字，支持选择空后缀或输入任意自定义后缀。未提供 `--postfix` 且未为所有新节点显式指定 `--node-postfix` 时，非交互向导退出 2，即使带 `--apply` 也不创建节点或 worktree；交互向导回车不会接受默认值。已有节点更新沿用原名，不重复询问或顺手改名；单独开发此功能不会重命名现有 bot。

postfix 是按原样附加的字符串，不自动补横线。推荐模板为 `-{machine}-{engine}`，只有成员明确选中后才使用；{machine} 是本机别名，{engine} 是 coding agent 缩写，{provider} 是完整 provider，{set} 是缓存套件 ID。Claude=cc、Codex=cd、Antigravity=agy、Grok=gk，其余使用小写 provider。可使用以下形式：

| 选择 | 参数 | 示例 |
| --- | --- | --- |
| 机器名 + 引擎缩写 | `--postfix=-{machine}-{engine}` | QA-raptoravis-pc-work-cd |
| 仅机器名 | `--postfix=-{machine}` | QA-raptoravis-pc-work |
| 机器名 + 定制后缀 | `--postfix=-{machine}-team1` | QA-raptoravis-pc-work-team1 |
| 任意后缀 | `--postfix=-night` | QA-raptoravis-night |
| 实际需要方括号 | `--postfix=[{machine}-{engine}]` | QA-raptoravis[pc-work-cd] |
| 空后缀 | `--postfix=` | QA-raptoravis |

通过终端调用时把包含空格、方括号或模板的整个参数加引号，例如 `"--postfix=-{machine}-{engine}"`。每节点可用可重复的 `--node-postfix role.provider=SUFFIX` 覆盖，如 `--node-postfix dev.codex=-A --node-postfix dev.claude=-B`。同角色多引擎配固定/空后缀导致重名时必须请成员区别后缀，禁止暗中覆盖或改用大小写制造另一名字。

缓存名字独立于当前机器和模板。仅显式传 --postfix、对应 --node-postfix，或改变模板实际引用的 --machine 时才重算展示名；角色被停用后恢复也优先沿用其缓存名字。改名保留 Agent ID、独占 worktree 和稳定 local_name。展示名可含中文、空格和普通标点，不能含控制字符或末尾空白；worktree、instructions 路径和本地 Git 分支只使用独立、安全的 local_name，不把任意 postfix 拼进文件路径。

### 多套 bot 配置

每个目标基础缓存可保存多套：原有目录 `<CACHE_DIR>` 兼容为 default，新增套件用同级 `<CACHE_DIR>--<套件ID>`，不搬动或覆盖旧缓存。`set.json` 记录套件 ID、基础目录标识、实际主机、账号、项目和配置阶段；各套自己的本机清单/native.json 保存名字、ID、Runtime、model/effort 和角色。套件 ID 与名字后缀互相独立，需要把套件 ID 放进名字时显式用 {set}。

创建另一套用 `--new-set --set office`，选择角色和 postfix；省略 --set 时向导生成可用 ID并显示，后续预览、应用和重试都要带上该明确 ID。重复指定同一个新套 ID 在本机恢复/沿用这一套，不另造重复 bot；真正再建一套选另一个 ID。默认可沿用同项目的 Workspace/Project/分支上下文，但不会复制旧节点 ID、旧 Runtime 绑定或停用旧节点，也不会默认继承管理员模式。

另一台机器再次运行时同样可新建一套，使用该机器自己的 Runtime；复制过来的缓存允许作为项目上下文，不跟随旧电脑的绝对缓存路径。旧机器的套件不能因新机器上线被悄悄重新绑定。若有名称冲突（包括只差大小写），请选不同 postfix，不按同名接管；明确选择沿用时核对原 ID 和设备。新套的普通成员节点注册完成后，由管理员同步原生队列才能接单；同项目仍只有一个原生派单入口，不能为第二台机器重复复制派单自动化。

需要更换机器别名时可用 --machine；--device 只用于定位 Runtime。更新、改名、停用、授权和恢复都限定当前选择的套件、当前账号和本机 Runtime。--private 不扫描或撤销别套 bot 的授权。缺少缓存 ID、同名对象 ID 变化或目录归属无法核实时停止，不能接管。

- 每个节点使用目标代码仓库旁的独立 `../wt-<仓库和项目摘要>-<节点名>`。本机清单 `<CACHE_DIR>/local-node-<成员>.json` 自动记录目标仓库路径、节点、账号和 Runtime 绑定，兼容旧 bindings.json。渲染后的 `<CACHE_DIR>/skills/<节点>/SKILL.md` 直接传给 Agent instructions。checks.json 和 team.json 同样保存在 CACHE_DIR。不要让用户手写这些文件。迁移旧配置时先复制并保留原清单和节点 ID，使用新 --state-dir 预览、应用并回读远端 instructions；确认 Unchanged 后才清理目标仓库中由本技能生成且内容未变化的旧缓存，保留原 worktree 和其他文件。
- 新增角色时自动创建节点，更新仅限本人、相同项目、受本技能管理的空闲节点。并发上限为 1。本机已保存 Agent ID 时，更新、改名、停用和恢复都要核对 ID。记录缺失或同名节点的 ID 变化时停止并人工核实。停用节点记入本机清单的 `retired_agents`，保留原工作目录和本地分支，重新选择时沿用。若有未完成派单，先等 Run 和交接结束。
- 使用独立运行身份与权限，检查 Runtime 可以访问对应目录。默认新 Agent 为私有，跨账号调度时由节点归属者传 `--allow-dispatcher <调度账号>` 仅向调度身份开放调用权限。重复指定该参数传递完整名单，省略此参数沿用历史授权。停用节点时同步改为私有，重新启用时应用当前授权名单。使用 `--private` 撤销调度授权，也会检查本项目、本人、本机同一机器别名下已停用的托管节点。
- 变更前暂停相关派单并等交接完成。新注册完成前不停用旧节点，全部成功后替换本机清单。若中断，保留 `local-node-*.json.new` 和原清单，用同一账号、同一组参数重跑，核对远端变更后再恢复派单。
- Verify 直接在本机独立测试副本中执行 checks.json 的可信命令，覆盖依赖准备、构建、全量与专项验证；不需要 Docker，不调用 gate.py/node.py。安装时把已校验的 host 检查配置嵌入 Verify instructions，配置缺失、依赖不可用或覆盖不足时报阻塞，禁止占位检查。旧 Docker 配置需先迁移为 host。代码、命令、状态和实测 SHA 必须来自本次真实执行。


## 团队初始化或更新

管理员使用 `--mode admin --reuse`；仅安装原生派单节点使用 `--mode dispatcher --reuse`。每次传入同一组 --repo-dir、--state-dir，沿用缓存的 Workspace、Project、Profile、负责人和节点 ID。原生 Dispatch 需要本人当前机器在线 Runtime；默认沿用原绑定或 Codex，可用 --dispatch-engine 指定 provider/Runtime UUID，--dispatch-model、--dispatch-effort 调整模型。默认读取 Codex 实时目录并选择 high，预览展示具体值。

向导创建唯一 Dispatch Agent（并发 1）、每分钟的 run_only 原生 Autopilot，以及 type:dispatch-control 的原生状态工单。Agent instructions 嵌入仓库范围、四类队列、状态工单 UUID 和策略；运行时只调用 Multica 原生命令，核对 PR/远程 SHA 可用显式仓库的 gh。`native.json` 和 team.json 只保存安装关系，claim、Run 游标、待交接、重试、冷却和 heartbeat 全部存在 Multica metadata，不依赖本地调度 JSON、SQLite 锁或运行守护进程。

原生指令见 [Dispatch](templates/skills/multica-dispatchbot-coordinator/SKILL.md) 和四类节点模板。派单前持久记录 prepared claim，回读唯一 Run ID；不确定请求至少等待 120 秒和 3 次成功读取，不立即重复派单。结果须对应同一票据和真实终态 Run，handoff 持久化后按步骤恢复；一次消费后不再用旧结果关单。fail/reject/regression 共用三次预算；网络、配额和基础设施重试独立计数。全部读取和写入限定项目与角色池，不接管人工 Owner 或 ai-fix 小队工单。

管理员更新时先暂停已记录的派单 Autopilot，等原生协调 Run 结束，再更新成员和 Dispatch instructions，最后恢复规则。Runtime、Agent、Autopilot 和控制工单均按准确 ID 核对；中断保留 native.json/resources.json 和 pending 记录，禁止按名称接管未知对象。其他机器发现相同项目的 Native dispatch 自动化时必须复用或明确迁移该唯一入口，不能重复创建。

已有无自动 handler 的兼容 Workflow 原样复用；不覆盖业务分诊和提醒。四类执行节点都必须有 MTW_NATIVE_WORKER 1，缺角色或旧指令未迁移时不启用原生派单。新派单跳过 excluded_labels（默认 ai-fix），原票据交接仍需完成。原生状态工单保持 blocked、未分配，仅存安装与协调状态，不加入业务队列。

合并策略为 manual：Verify stage-1 通过后上报 awaiting_merge，原生调度等待人工合并，随后投递新的 stage-2 票据检查真实 MERGED 和最新 TIP；只有凭据和远端 SHA 一致才关单。未获用户明确授权不能提交、推送或合并；GitHub 分支保护/必需 CI 不可用时报告限制，不伪造通过。

应用后回读五类 Agent 的 model/effort、MTW_SCOPE、原生命令和单并发；回读两个 Autopilot、时区、触发器与准确指派；等待派单自动化的自然触发，检查实际 Run 的状态和状态工单的 mtw_native_heartbeat/mtw_native_health。不能只看配置已创建就宣布运行完成，也不要为测试任意手动 trigger 业务自动化。若实际 Run 被 provider usage limit/quota 拒绝，暂停本安装的 Dispatch/QA 规则，记录原始失败原因与 quota_blocked，但不能写运行 heartbeat；不换引擎、账号或制造更多重试。正常 --reuse 更新必须保留该暂停状态。用户确认额度恢复后才用 --resume-native 明确恢复本安装因配额暂停的规则，再等自然 Run 验证。旧本机服务在迁移时注销并禁用 bootstrap，legacy service.py/dispatcher.py 的执行入口拒绝启动，不再部署任何外部常驻调度。


## Cleanup 清理模式

成员明确要求卸载当前安装时，使用同一 CACHE_DIR 执行：

```text
python "<SKILL_DIR>/scripts/wizard.py" --mode cleanup --state-dir "<CACHE_DIR>" --non-interactive
```

此入口从缓存读取仓库、账号和项目，不探测 coding 引擎或 Docker，也不重新生成节点。默认只读预览，列出准确 ID 和本机路径；执行时追加 `--apply`。用户已明确授权清理这一安装时，完成预览后继续应用，不重复索取授权。仅要求实现或评审 cleanup 功能，不等于要求当场卸载正在使用的配置。

清理先选择 --set，范围仅为这一套创建的部署资源，不删除兄弟套件缓存或节点。管理员套件的标签/Workflow 仍被其他套使用时阻止清理，先协调共享资源。清理范围是本安装创建的部署资源：原生 Dispatch/QA Autopilot 及其触发器、原生状态工单、旧安装遗留的本机计划任务和进程、安装创建的标签和专用 Workflow、当前账号本机托管的在用与停用节点、独立 worktree、已合入目标分支的节点本地分支，以及整个目标 CACHE_DIR（包括 instructions、checks、team、本机清单、日志、锁文件和部署脚本）。如果绑定的是本安装新建的 Workflow，先恢复原 Default，再删除专用 Workflow。原有自定义 Workflow、借用的资源、其他成员的节点、原项目业务 Issue／PR、共享 Runtime 和 CLI 登录态均保留。Multica 0.15 的 Agent API 只提供 archive，没有永久删除接口；撤销节点调用授权并归档，明确报告平台仍保留归档历史，不能将其描述为永久删除。

新建标签、Autopilot、原生状态工单和 Workflow 的确切 ID 自动写入缓存 resources.json，原有资源不记作新建。清理按账本和本机清单核验账号、项目、仓库、Runtime、托管标记与 ID，不按名称批量删除。旧安装缺少创建账本时先核实确切创建记录，无法证明归属则停止，不能猜测同名资源是本安装创建的。标签被其他项目使用、节点仍有运行或未完成交接、worktree 有未提交工作、本地分支未合入、服务身份或路径变化时阻止清理，保留缓存供处理与重试。禁止强制重置或强删未合入分支。

执行先暂停准确匹配的原生派单规则；存在旧服务时移除旧服务。删除 Dispatch/QA intake 和原生状态工单，重新检查在途工作，再处理远端资源、worktree 和分支。步骤记入 cleanup-state.json，失败保留记录，使用同一命令重试；清理期间阻止重新安装。全部资源回读确认后才删除缓存，清理空的缓存父目录时保留其他安装和自定义文件。若 Windows 文件锁导致缓存删除中断，恢复身份与步骤记录以便重试。重复清理已删除的缓存返回已完成。资源创建请求响应不完整或缺乏永久删除能力时如实报告剩余内容。

## 实现审查前置

开发或修复后的固定流程为 Devbot → Reviewbot → Verifybot。Devbot 上报 review 后进入 review:pending；Reviewbot 审查具体 PR 基准与 Head，驳回则交回 Devbot 修复并重新审查，通过才进入 verify:stage-1。审查驳回与开发失败、验收失败共享三次失败预算。每个 Review 节点有独立 worktree，可用 --review-engines 或 --roles 配置；团队清单必须包含 review 池。缺少 Review 节点时任务等待，不绕过审查。部署迁移步骤见运行手册。
