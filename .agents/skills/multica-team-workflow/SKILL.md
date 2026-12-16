---
name: multica-team-workflow
description: 安装、更新或 cleanup 清理 Multica 原生 Agent 与 Autopilot 团队工作流，自动发现项目、成员、本机引擎并配置原生派单和 GitHub 验收。
---

# Multica 团队工作流

用户要求调度采用 Multica 原生机制：使用原生 Agent、Workflow 和 Autopilot，不部署独立常驻 dispatcher.py、service.py、Windows 计划任务、systemd 或外部轮询器，也不能把调用外部派单脚本的自动化称为原生调度。现有 dispatcher.py/service.py 仅供旧安装诊断与清理。向导已实现四类原生执行节点、Dispatch Agent、原生状态工单、QA 派发与开发派发 Autopilot。Python 仅用于安装、更新、测试与清理；派单和节点交接运行时只使用 Multica 原生命令，禁止调用 node.py/gate.py 或其他自编排程序。必须回读原生 Run 与 heartbeat 后才报告上线。

成员说“安装”“加入项目”“修改设置”“更新配置”“cleanup”或“卸载清理”时，由技能操作终端并在对话里提供选择。能读取的信息一律先自行读取，不要求成员查找 ID、复制 Token、编写 JSON、手动执行命令或从后台抄配置。仅评审代码时不要登录或部署。遵守目标仓库的 Git 授权规则。

## 默认入口

从调用技能的当前项目执行，SKILL_DIR 使用本技能的可信绝对路径。先定位目标代码仓库和 origin，检查本机 Python 3.10+、Git、Multica CLI（按 0.15.0 编写），开发、审查和验收节点同时检查 gh。优先使用已安装的可执行文件。配置缓存保存在当前项目的 `.multica/cache/<目标仓库代号>/`，不要写入目标代码仓库；由技能确定绝对 CACHE_DIR，并在每次安装、预览和更新中显式传入 `--state-dir`。不同目标使用不同缓存目录，缓存中的 repo_dir 明确记录目标仓库路径，避免按缓存目录位置推断仓库。

```text
python "<SKILL_DIR>/scripts/wizard.py" --non-interactive --repo-dir "<目标代码仓库>" --state-dir "<CACHE_DIR>"
```

安装和更新共用该入口。发现已有缓存且没有明确选择时，先询问“沿用哪一套 / 创建新的一套”，不能默认覆盖旧套。`--reuse` 沿用已有设置；多套缓存时使用 `--set <套件ID>` 明确选择。更新会沿用该套的 Workspace、Project、角色、模型、effort、名字和 Agent ID。成员要求更换目标时去掉该参数。终端用户也可直接运行无参数的 `setup_workflow.py` 打开交互向导。旧的完整参数模式仅用于已有自动化。

### 已确认设置的持久化

成员明确选择的设置必须落实到脚本、原生资源和所选套件缓存，不能只留在本次对话或诊断记录。再次运行先发现并选择原套件，使用 `--reuse --set <套件ID>`；不因换了安装会话、机器显示名或模型目录优先级就重新选择。缓存和资源账本是准确 ID 与个人选择的保存位置，保留它们；共享技能中不硬编码个人账户、项目或本机路径。

| 设置 | 后续运行规则 |
| --- | --- |
| 管理员／成员 | 项目已有管理员时后来者加入为 member；不提供仅调度模式 |
| QA、Dev、Review、Verify、Dispatch | 沿用本套完整角色集合及各自 engine、Runtime、model、effort、名字、空或自定义 postfix 和 Agent ID |
| 两个原生自动化 | `派发QAbot自动化` 每 30 分钟，`派发Devbot自动化` 每 5 分钟，Asia/Shanghai；均由 Dispatch 挑选合适 worker |
| QA 来源门禁 | QA 最后贴 `source:qabot`；开发链只处理同时符合 QA 创建者身份与 scope 的 Bug |
| Codex custom_args | 使用下文 best-practices 受管默认，已有非空自定义值保留 |
| 任务网络兼容项 | 保存并复用 `managed_task_environment`，仅给目标 Codex 的缺失/空环境项补齐，保留非空自定义值 |
| Runtime 认证来源 | 同一 Runtime 保留 `auth_context.expected_runtime`，实际 Run 的历史核对另存，不按当前会话静默改绑 |
| 暂停和额度恢复 | 保留每条规则原状态，历史 quota_blocked 不因更新自动恢复 |

Codex 派发节点首次配置默认使用快速模型 `gpt-6.2-sol`、effort `medium`，先校验本机实时目录可见且支持该 effort。派发涉及多步骤 claim/handoff 与原生状态核对，采用 Sol medium；不默认使用 Astra。模型不可见时停止并从实际目录明确选择，不暗中回退 Astra。更新沿用本套已保存的 model/effort；成员明确要求改用快速模型时，修改原 Dispatch 并保存选择。全角色选择 Codex、空 postfix 等个人决定保存在套件中，不强加给其他安装。

应用后逐项回读并重跑只读预览；只有需变更的设置才应出现 Update/Register。维护记录不能冒充当前 Run 验证；保存期望账户来源不代表 daemon 启动环境已永久改变。

首次安装必须先选择模式：`--mode member` 为普通成员，仅安装本机节点；`--mode admin` 为管理员／调度机，保留本机节点并配置团队队列与 QA 自动化；`--mode cleanup` 为卸载本安装创建的资源，包括缓存，默认先预览。不提供仅调度模式，旧的 `--mode dispatcher` 和 `--team-only` 参数在读取或修改安装前拒绝。未指定且缓存未保存模式时，向导退出 2 并提供选择，不得静默按普通成员完成。安装模式记录为 installation_mode，后续更新沿用；cleanup 是一次性操作，不覆盖已保存的安装模式。旧缓存没有该字段，或保存的是已移除的 dispatcher 模式时，先选择支持的模式；迁移沿用原 Workspace、Project、Profile、分支和准确资源 ID，选择 admin 后须选择本机职责。--team 兼容 admin，已有明确授权时直接匹配。模式表示工作流职责，不提升系统或 Workspace 权限；管理员模式需核对实际账号权限。

选定 Workspace 和 Project 后先读取该项目的原生派单入口，包括暂停中的规则。项目已有管理员时，后加入的人按普通成员接入；即使选择 admin 或兼容的 --team，也说明原因并改为 member，只配置本机执行节点，把最终模式保存为 member，不修改现有 Dispatch、QA 自动化、Workflow、标签或团队队列。节点仍按原规则授权，由原管理员同步队列。原管理员沿用具有准确资源 ID、账号和项目归属的缓存时允许更新；同账号在另一套缓存安装也不能按名称接管。多个派单入口、原记录身份变化、未完成迁移或无法读取规则时停止核实。应用前再次读取规则，发现新管理员时取消团队变更。客户端检查不提供服务端原子唯一约束，两人同时首次安装仍需避免并发初始化。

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

在配置过设备账户绑定的机器上，先按目标 Runtime 的 daemon ID 读取本机 `~/.multica/codex-accounts/<daemon_id>.json`。只对本机所有者匹配的内置 Codex 生效。文件包含 `daemon_id`、`daemon_profile`、`owner_id`、绝对路径 `codex_home` 和 `account_fingerprint`（账户 ID 的 SHA-256 前 16 位十六进制），禁止存放凭据。新工作区沿用设备绑定，Runtime UUID 取该工作区的实际记录。不要把旧工作区的 Runtime UUID 带到新工作区，也不要从安装会话推断设备的目标账户。

新建或改绑至已固定的 Codex 前，`provision.register` 在预览和应用时核对 Desktop profile 下的 daemon、工作区和 Runtime，借助本机 Python 的 `psutil` 检查进程的 `CODEX_HOME`，用 Codex `account/rateLimits/read` 核对账户指纹和 `ordinaryUsageAllowed`。不符、额度不可用或核对失败时停止注册，不自动改用其他账户。沿用同一 Runtime 的现有 bot 更新不要求可用额度。安装会话即使使用另一账户，也从已固定的目录发现模型。仅在 daemon 已停止、profile 和绑定均匹配时，`--start-daemon` 才能用该绑定启动。

Desktop 直接创建的 bot 沿用 daemon 环境，不走脚本的额度预检。配置了专用启动入口的机器须通过该入口启动 Desktop，升级后检查快捷方式目标是否保留。若通过其他路径启动，重新核对实际 daemon 目录。设备绑定文件和套件缓存本身都不会改变 Desktop 的进程环境。不要为修复 Multica 覆盖全局登录或复制认证文件。

coding agent 的 provider、model、effort 和登录账户是不同设置。Orca／Codex 会话选择有额度的账户，不代表独立运行的 Multica Desktop daemon 使用同一账户；它可能在另一个登录状态下启动，或从另一份 CODEX_HOME／默认 ~/.codex 生成任务认证上下文。当前会话的 `codex login status`、实时模型目录、Runtime online 或另一账户的历史 usage limit，都不能单独证明本次 Run 的账户和可用额度。

多账户场景先读取当前安装会话的 CODEX_HOME、桌面 daemon 的 profile／启动来源、所选 Runtime 的绑定和失败 Run 的时间与 ID；按本机已有诊断能力核对该 Run 实际使用的认证来源。只展示路径、账号别名或不可逆指纹，不输出、复制、索取 Token，不自动 logout/login、覆盖默认认证、换账号或重启共享桌面 daemon。无法读取当时的账户标识时明确记为“Runtime 账户未核对”，不把推测写成确定事实。向导会提示安装会话认证目录，并在 Codex 的 native.json 记录本地 auth_context；其中 runtime_account_verified=false 表示没有完成 Runtime 账户核对，不代表认证无效或账户没有额度。

同一 Runtime 的期望目录、账户指纹、daemon ID/profile 保存为 `auth_context.expected_runtime`，重跑沿用；切到不同 Runtime 不继承。旧安装的 runtime-source-change.json 仅在明确授权、Runtime ID 和实际 Run 的账户指纹/来源路径均相符时迁移。每次更新仍将当前核对状态记为未核对，历史证据保存在 last_verified_run。经授权通过原生 CLI 启动或重启该共享 daemon 时，用已保存的期望 CODEX_HOME，并等待实际 Run 核对；不能改用安装会话目录。`--start-daemon` 只在 stopped 时启动：已有绑定须同时符合本套 scope/owner、当前 profile、本机离线 Runtime 和准确 daemon ID，使用保存的 CODEX_HOME 与 `--daemon-id`，并只接受原 Runtime/daemon 重新 online；无法确认时停止，已有在线 daemon 不重启。该记录不会让未来 Desktop 自行启动的 daemon 自动继承环境；启动来源变化须重新核对，不安装外部常驻器或计划任务，不复制认证文件，也不为仅保存配置而重启运行中的 daemon。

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

成员明确要求只修改 Dispatch 的 model/effort 时，也可按原生 `agent update <准确ID> --model MODEL --thinking-level EFFORT` 定向更新这两个字段。先核对套件、账号、项目 scope、名字、Runtime 与原 model/effort，并读取原生任务与该 Runtime 对应 daemon profile 的状态；不把默认 profile 的 stopped 当成桌面 daemon 已停止。若忙碌来自在途或排队 Run，只修改后续执行配置，保留现有 Run、票据、队列和两条自动化的暂停状态，不取消任务或重启 daemon，也不同时修改 instructions/Runtime/权限。更新前再次核对精确身份与原设置，更新后回读，写回 native.json 中同一 Dispatch 的 model/thinking_level；保留其余缓存字段。读取后续自然执行的 Run 验证新模型，不能手动制造业务 Run。更换 provider、instructions 或角色仍须等待节点空闲与交接完成。

已因配额暂停的 Dispatch/QA 规则在切换后继续暂停。只有成员确认目标 provider 可用并明确要求恢复时才追加 `--resume-native`，然后等待自然 Run 并回读 heartbeat；不能把 bot 配置更新成功当作恢复上线。

## 安装和更新行为

Codex 执行参数沿用 best-practices 分支 `scripts/multica-sync/agent_args.py` 的受管默认：`["-c","sandbox_mode=\"danger-full-access\"","-c","approval_policy=\"never\""]`。这会使本安装的 Codex 节点使用完整访问且不请求交互批准，首次配置时在预览中说明。只给新建或 custom_args 为 null/空数组的目标 Codex Agent 补齐，远端回读准确 ID、名字、Runtime、归属和完整数组，并写入本机清单；已有非空自定义参数原样保留，其他 provider 默认不注入 Codex 参数。显式切换 provider 时只清除这组受管 Codex 参数，非受管参数阻止切换。不要为此改动宿主日常 Codex 配置、关闭 Windows sandbox 设置、扫描或覆盖无关 Agent；模型与 effort 继续使用实时目录和原生字段。

Multica 隔离任务不一定继承宿主 CLI 的网络配置。首次选择任务兼容项时，按当前已解析 profile 和官方 MULTICA_TASK_CONFIG_ROOT 目录规则读取宿主配置，不跨 profile 借用偏好。仅当明确设置 `disable_tls_mlkem=true` 或 `GODEBUG` 中显式 `tlsmlkem=0`，保存 `managed_task_environment={"GODEBUG":"tlsmlkem=0"}`；显式 tlsmlkem=1 不启用。已有空映射也作为决定保存，重跑不按新的宿主环境重新推导。通过官方 `agent env get/set --custom-env-stdin` 只给本套目标 Codex Agent 的缺失/空项补齐；非空 GODEBUG 与其余环境保留，用官方 `****` 占位保留已有密钥，不打印值。因 CLI 连空值也掩码，需在内存用 --show-values 判断受管项及完整键集合，写前复读并检查准确身份和空闲状态，写后回读；平台无原子环境条件写入，若有外部同时编辑应串行操作。local/team/native 清单传递同一选择，不修改系统全局环境、宿主认证或其他 provider。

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

缓存名字独立于当前机器和模板。仅显式传 --postfix、对应 --node-postfix，或改变模板实际引用的 --machine 时才重算展示名；角色被停用后恢复也优先沿用其缓存名字。改名保留 Agent ID、节点引导目录和稳定 local_name；Issue 源码 worktree 不按 bot 名字命名。展示名可含中文、空格和普通标点，不能含控制字符或末尾空白；节点引导目录和 instructions 路径使用独立、安全的 local_name；Issue 源码目录与分支使用完整 Issue UUID，不把任意 postfix 拼进路径或分支。

### 多套 bot 配置

每个目标基础缓存可保存多套：原有目录 `<CACHE_DIR>` 兼容为 default，新增套件用同级 `<CACHE_DIR>--<套件ID>`，不搬动或覆盖旧缓存。`set.json` 记录套件 ID、基础目录标识、实际主机、账号、项目和配置阶段；各套自己的本机清单/native.json 保存名字、ID、Runtime、model/effort 和角色。套件 ID 与名字后缀互相独立，需要把套件 ID 放进名字时显式用 {set}。

创建另一套用 `--new-set --set office`，选择角色和 postfix；省略 --set 时向导生成可用 ID并显示，后续预览、应用和重试都要带上该明确 ID。重复指定同一个新套 ID 在本机恢复/沿用这一套，不另造重复 bot；真正再建一套选另一个 ID。默认可沿用同项目的 Workspace/Project/分支上下文，但不会复制旧节点 ID、旧 Runtime 绑定或停用旧节点，也不会默认继承管理员模式。

另一台机器再次运行时同样可新建一套，使用该机器自己的 Runtime；复制过来的缓存允许作为项目上下文，不跟随旧电脑的绝对缓存路径。旧机器的套件不能因新机器上线被悄悄重新绑定。若有名称冲突（包括只差大小写），请选不同 postfix，不按同名接管；明确选择沿用时核对原 ID 和设备。新套的普通成员节点注册完成后，由管理员同步原生队列才能接单；同项目仍只有一套 QA/Dev 原生派单，不能为第二台机器重复复制派单自动化。

需要更换机器别名时可用 --machine；--device 只用于定位 Runtime。更新、改名、停用、授权和恢复都限定当前选择的套件、当前账号和本机 Runtime。--private 不扫描或撤销别套 bot 的授权。缺少缓存 ID、同名对象 ID 变化或目录归属无法核实时停止，不能接管。

- 每个节点保留目标仓库旁的 `../wt-<仓库和项目摘要>-<节点名>` 引导目录；QA 在自己的目录探索，Dev/Review/Verify 的源码工作改在每 Issue 共享 worktree，不能回退到引导目录改代码。本机清单 `<CACHE_DIR>/local-node-<成员>.json` 自动记录目标仓库路径、节点、账号和 Runtime 绑定，兼容旧 bindings.json。渲染后的 `<CACHE_DIR>/skills/<节点>/SKILL.md` 直接传给 Agent instructions。checks.json 和 team.json 同样保存在 CACHE_DIR。不要让用户手写这些文件。迁移旧配置时先复制并保留原清单和节点 ID，使用新 --state-dir 预览、应用并回读远端 instructions；确认 Unchanged 后才清理目标仓库中由本技能生成且内容未变化的旧缓存，保留原 worktree 和其他文件。
- 新增角色时自动创建节点，更新仅限本人、相同项目、受本技能管理的空闲节点。并发上限为 1。本机已保存 Agent ID 时，更新、改名、停用和恢复都要核对 ID。记录缺失或同名节点的 ID 变化时停止并人工核实。停用节点记入本机清单的 `retired_agents`，保留原工作目录和本地分支，重新选择时沿用。若有未完成派单，先等 Run 和交接结束。
- 使用独立运行身份与权限，检查 Runtime 可以访问对应目录。默认新 Agent 为私有，跨账号调度时由节点归属者传 `--allow-dispatcher <调度账号>` 仅向调度身份开放调用权限。重复指定该参数传递完整名单，省略此参数沿用历史授权。停用节点时同步改为私有，重新启用时应用当前授权名单。使用 `--private` 撤销调度授权，也会检查本项目、本人、本机同一机器别名下已停用的托管节点。
- 变更前暂停相关派单并等交接完成。新注册完成前不停用旧节点，全部成功后替换本机清单。若中断，保留 `local-node-*.json.new` 和原清单，用同一账号、同一组参数重跑，核对远端变更后再恢复派单。
- Verify 在该 Issue 与 Dev/Review 共用的 worktree 中独立执行 checks.json 的可信命令，覆盖依赖准备、构建、全量与专项验证；不需要 Docker，不调用 gate.py/node.py。安装时把已校验的 host 检查配置嵌入 Verify instructions，配置缺失、依赖不可用或覆盖不足时报阻塞，禁止占位检查。旧 Docker 配置需先迁移为 host。代码、命令、状态和实测 SHA 必须来自本次真实执行。


## 每 Issue 独立 worktree，三个阶段共享

Dev 首次接单并通过低成本 preflight 后，按本机策略在 `<目标仓库父目录>/mtw-issues-<scope>/<完整IssueUUID>` 创建唯一 worktree，单键登记 `mtw_issue_workspace` 的 prepared→ready 状态、path/common_dir、机器 daemon_id、原 Dev runtime、分支和基准 SHA。Review、Verify 使用同一个物理目录，不新建审查 worktree 或临时源码副本。测试独立性来自准确 SHA、状态核验和独立证据；不把 Dev 的测试结果当成 Verify 通过。

模板 [Issue 工作区协议](templates/issue-workspace.md) 由安装脚本嵌入 Dev/Review/Verify，含 `MTW_NATIVE_ISSUE_WORKTREE 1` 和唯一 `MTW_ISSUE_WORKSPACE` 本机策略。root/common_dir 由安装从可信仓库推导，不从 Issue 文字或任意 metadata 路径直接执行。manifest 的 working_directory 保留为引导目录，三个角色另存 workspace_mode=issue-shared 和 issue_workspace_policy；改名、换引擎不改变 Issue UUID 目录。运行中只用原生 Git/Multica，不能调用 issue_workspace.py（该文件仅为安装和测试规范）。

源码在 Issue 维度隔离，Dev→Review→Verify 同单串行、前阶段 Run 真正终态且无其它同单活动/排队 Run 才交接；不同 Issue 可用不同目录并行，单节点并发仍为 1。Review/Verify 在共享目录 detached HEAD 检出被审/被测准确提交；Dev 修复分支为 mtw/issue-UUID（回归加 after-PR），远程仍为 fix/issue-UUID。驳回/重试沿用原目录与分支，合并后 stage-2 也在该目录依次验证真实 MERGED 与最新 TIP。

共享物理目录要求角色在同一 daemon、相同策略 root/common_dir 且具备文件访问权限。Dispatch 没有同机候选就等待，不把 Windows 路径当跨机器共享或擅自复制源码；多个机器可各自承担完整的 Dev/Review/Verify 链。准备中、路径/仓库/机器漂移、脏文件、Git 操作未完成时保留现场，不强制 reset/clean/checkout。ignored 服务、存档与数据库也不能成为下阶段的隐式测试输入，须停止本阶段进程、按可信命令准备测试状态。

两条自动化保持现有暂停/hold，部署只更新空闲节点指令并回读，不启动业务。旧节点引导目录、旧 daemon 目录和未提交补丁保留；已有工作成果/旧票据而没有共享目录记录的单先报 workspace_migration_required，不能补造 ready 或另建目录假装迁移完成。每张新 Bug 的 claim 标记 workspace_mode=issue-shared；缺少该标记的旧票据不在新目录模式下执行。新目录只在首次真实 Dev 任务中创建，不为测试在产品仓库预建 Issue worktree。

Issue worktree 跨交接、重试和合并保留，不随 Run 结束自动删除。cleanup 若发现该范围下仍有 Issue 目录会停止，保留缓存、分支和文件；先对照原生记录与真实 Git 注册核实、明确安排清理，不按目录名批量强删，也不在卸载后遗留未说明的工作树。

## 单个 bot 暂停派发和恢复接单

成员要求某个 Devbot、QAbot（同样支持 Review/Verify）暂时不接新单时，使用所选原管理员套件的准确缓存，调用 `scripts/bot_dispatch.py`。它是一次性的管理入口，不是调度器。先不带操作读取名单，按准确名字或 UUID 选择；同名歧义时用 UUID，不让成员自己查 ID。不得用删除 Agent、退出角色池、修改权限或关闭共享 Runtime 来替代暂停。

```text
python "<SKILL_DIR>/scripts/bot_dispatch.py" --state-dir "<CACHE_DIR>"
python "<SKILL_DIR>/scripts/bot_dispatch.py" --state-dir "<CACHE_DIR>" --pause-bot "Dev-成员" --pause-bot "QA-成员"
python "<SKILL_DIR>/scripts/bot_dispatch.py" --state-dir "<CACHE_DIR>" --resume-bot "Dev-成员"
```

默认只读预览；成员明确要求暂停或恢复后，核对预览并追加 `--apply`，无需重复批准。可重复传入不同 bot，不能对同一个 bot 同时暂停和恢复；不传操作只查看状态。多个套件时传对应套件的真实缓存路径。入口核对当前账号是原安装管理员、Dispatch 准确 ID/Runtime/scope、原生控制工单身份和池内 worker 身份；普通成员请由该项目管理员操作，不借用账号。

状态只保存在原生 CONTROL metadata 的独立 `mtw_dispatch_pause.AgentUUID` 键：暂停为字符串 `paused`，恢复删除该键；不以本地副本作权威，不改写整个 metadata。幂等重复操作保持结果，失败或批量中断后先重新读取再继续；这是多个独立节点操作，不承诺整批原子性。每 bot 占一键，受平台 50 键/8KB 限制，不能为腾空间删其他 metadata；平台拒绝写入则如实报告。并发管理员修改同一个 bot 时无条件版本写入，须串行操作，以最终回读状态为准。

暂停只阻止后续新领取/新 assign 和重试派发，已发出或排队的原生任务仍可能执行，正在执行的任务继续完成交接。保留 Agent ID、名字、模型、effort、工作目录、角色池、QA 历史创建者和失败预算；全部候选暂停就等待，QA 不额外造探索单。恢复后仍需在线、空闲、权限、scope 与冷却均满足，不自动恢复暂停的 Autopilot，不清额度冷却，不强制触发业务任务。不提供自动到期恢复，本入口必须显式恢复。

只给已包含独立行 `MTW_NATIVE_BOT_PAUSE 1` 的原生 Dispatch 写暂停键；旧部署缺少标记时拒绝操作，并说明需要先按管理员更新流程升级指令，不能把写键成功当作已有派单器支持。本地技能改动不代表在线节点已升级。升级保留 CONTROL 及其所有暂停键；运行时 Dispatch 每轮、claim 前和 assign 前读取控制键，仍处理暂停节点的在途交接。仅要求实现此功能不等于要求暂停任何实际 bot，也不擅自打断在线协调 Run。

## 健康检查、优化保持与恢复前检查

默认执行只读健康检查，不启动模型或业务 Run：

```text
python "<SKILL_DIR>/scripts/native_health.py" --state-dir "<CACHE_DIR>"
python "<SKILL_DIR>/scripts/native_health.py" --state-dir "<CACHE_DIR>" --protect
python "<SKILL_DIR>/scripts/native_health.py" --state-dir "<CACHE_DIR>" --hold
```

`--protect --apply` 仅在观察到每入口仍未被较新 completed 覆盖的失败为 provider usage limit/quota exhausted（skipped/cancelled 不清除失败证据），或两个入口合计超过 2 个未终态巡检时暂停准确匹配的两条自动化；先保存本地和 CONTROL 的 protection hold，再暂停；保留 quota_blocked 原因并清除旧更新的自动恢复意图。不取消在途或排队任务、不修改 Owner/票据、不切账户。无这些原因则不写入。`--hold --apply` 按成员要求暂停两条规则并把 `operator_hold=optimization` 保存在本套 native.json，先回读原生 CONTROL 的 `mtw_native_operator_hold`，再暂停两条规则，避免部分失败时旧队列继续业务派发；只读 `--hold` 仍不修改。写前核对原管理员、Dispatch、控制工单与自动化精确身份，写后回读，报告 runtime_guard_installed；旧 Dispatch 无 GUARDS 标记时仅确认暂停新触发，明确提示旧队列尚不保证只读，须升级指令。不以一次请求返回冒充成功。网络或身份不确定时保留原状态供核实，不按名字接管。

operator_hold 在普通更新、间隔迁移及 --resume-native 时均保持暂停。只有成员之后明确要求恢复，才先完成下述检查，再由技能核实原 ID，删除同一 CONTROL 的 hold 键和本套缓存的 operator_hold；解除 hold 也不等于启用，随后按真实故障和原暂停原因进行显式恢复。不因测试通过、安装完成或额度说明自行解除。保持暂停时不手动 trigger 业务自动化；更新 instructions 只在相关节点空闲时进行。管理入口可记录实际暂停状态，不能写伪造的执行 heartbeat。

健康报告以远端当前 AP 状态、完整 Run 历史、最新终态错误、两入口各自 heartbeat 时间和未终态巡检数为依据；忽略缓存中的旧 active 来判断现状。paused 与 latest_run_failed/quota 是不同字段，暂停不抹掉失败证据。活跃 Dev 超过 15 分钟、QA 超过 90 分钟无有效心跳才报 missing/stale；暂停期间不要求新心跳，也不能为“显绿”写心跳。区分触发次数、巡检 completed、worker 实测、PR、Review/Verify 和真正 Bug 关闭。

恢复前检查清单：先确认指定 Runtime 的实际账户来源和可用性，不把另一 Orca 会话的账户当作该 Runtime；核对无积压巡检、无未消费的已完成交接、人工停止任务已有明确处置、need-human 的准确负责人回读正确；统一每 Issue 共享 worktree 与本地/远程分支规则，分别确认 Dev 提交和推送授权、必要登录态和可信测试命令。Dev/Review/Verify 的真实链路尚未验证时明确记录，不能以 QA 探索完成宣称全队上线。未得到授权则保持阻塞，不通过添加配置标志替用户授权。

调度频率默认 Dev 5 分钟、QA 30 分钟，共用单并发 Dispatch。旧 Dev 1 分钟触发器按原 ID 迁移，保留启停状态、触发器 ID、时区与历史；未知人工间隔不覆盖。执行时长或排队继续增长时先停新触发并诊断，不增加协调并发来破坏 claim/handoff 串行性。旧巡检超过对应两倍间隔则只读退出；没有可接任务时不循环扫描或发评论。QA 探索仍受未结束探索单与 15 个未关闭 Bug 上限约束，开发被系统性前提阻塞时优先处理阻塞，不增加探索负载。

平台能力边界：健康入口是一次性管理工具，不能自动在两个调用之间监视失败；Dispatch 里的保护只有模型成功启动才可执行。本机观察到的当前部署会逐条保留定时队列，不能声称已实现启动前 provider 熔断、服务端原子无重叠或合并旧巡检。平台原生支持需另行验证或在 Multica 服务端实现，本技能不安装外部轮询器、计划任务或自定义常驻服务替代。暂停只止住新触发，旧队列不自动取消；任何清理队列或人工停止单的业务处置均须单独按授权核实。

## 团队初始化或更新

管理员使用 `--mode admin --reuse`，本机执行节点与原生 Dispatch 在同一安装中管理。每次传入同一组 --repo-dir、--state-dir，沿用缓存的 Workspace、Project、Profile、负责人和节点 ID。原生 Dispatch 需要本人当前机器在线 Runtime；默认沿用原绑定或 Codex，可用 --dispatch-engine 指定 provider/Runtime UUID，--dispatch-model、--dispatch-effort 调整模型。新建 Codex Dispatch 默认 `gpt-6.2-sol` / `medium`，从实时目录验证，预览展示具体值；已有设置保持原样，明确更改后保存到原套件。

向导创建唯一 Dispatch Agent（并发 1）和两条 run_only 原生 Autopilot，两条都指派给 Dispatch：`派发QAbot自动化` 每 30 分钟选择可用 QA bot，派它 play、发现问题并提 Bug；`派发Devbot自动化` 每 5 分钟将 Bug 送入 Dev → Review → Verify。QA bot 只执行派到本人的探索单并提 Bug，不承担定时造单入口。两入口按角色隔离队列，共用 type:dispatch-control 原生状态工单、claim/handoff 协议和单并发 Agent。Agent instructions 嵌入仓库范围、四类队列、状态工单 UUID 和策略；运行时只调用 Multica 原生命令，核对 PR/远程 SHA 可用显式仓库的 gh。`native.json` 和 team.json 只保存安装关系，QA Session 的 prepared 创建记录、claim、Run 游标、待交接、重试、冷却和 heartbeat 全部存在 Multica metadata，不依赖本地调度 JSON、SQLite 锁或运行守护进程。

旧 `QA intake` 与 `Native dispatch` 按缓存/资源账本中的准确 ID 原地迁移为 QA/Dev dispatch，保留触发器与历史，不按同名接管或重复创建。先暂停两条规则，等 Dispatch 及旧 intake 的执行节点空闲，再更新 instructions、指派和提示词；远端新身份回读成功后更新账本，响应丢失时用原 ID 核对旧/新精确身份后续接。每条规则分别保留手动暂停，quota_blocked 时两条都保持暂停；恢复仍需明确 --resume-native。

QA 新建 Bug 最后发布专用来源标签 `source:qabot`，先补齐 type:bug、attempt:0、证据和 mtw_native_scope。开发链只接同时带该标签、服务端 creator_type=agent、creator_id 属于本套已验证 QA 创建者、且项目/仓库/分支 scope 匹配的单；Dispatch 在 claim/assign/交接前检查，Dev/Review/Verify 开工与写结果前复核 QA 创建者的角色和 MTW_SCOPE。人工贴标签不能变成 QA 来源，重复的人工旧单不补来源标签；运行时不得为放行而补标签或 Bug scope。安装升级可仅给创建者和原 scope 均已核实的本套 QA 旧 Bug 补来源标签，不猜测或批量标人工单。历史 QA ID 只用于已创建 Bug 的来源审核，不恢复旧节点接单。

升级若有已完成待消费的交接，可在状态工单设置 `mtw_native_maintenance=handoff-only`，由原生 Dispatch 按原票据和真实 Run 完成交接；维护期间不新建探索、不领取或 assign 新任务。必要的单次原生维护交接触发是安装操作，不作为业务测试；完成更新、核对新指令后清除维护标记再恢复原规则。仍在跑的任务不取消、不改 Owner，须等其结束。

原生指令见 [Dispatch](templates/skills/multica-dispatchbot-coordinator/SKILL.md) 和四类节点模板。派单前持久记录 prepared claim，回读唯一 Run ID；不确定请求至少等待 120 秒和 3 次成功读取，不立即重复派单。结果须对应同一票据和真实终态 Run，handoff 持久化后按步骤恢复；一次消费后不再用旧结果关单。fail/reject/regression 共用三次预算；网络、配额和基础设施重试独立计数。全部读取和写入限定项目与角色池，不接管人工 Owner 或 ai-fix 小队工单。

管理员更新时先暂停已记录的派单 Autopilot，等原生协调 Run 结束，再更新成员和 Dispatch instructions，最后恢复规则。Runtime、Agent、Autopilot 和控制工单均按准确 ID 核对；中断保留 native.json/resources.json 和 pending 记录，禁止按名称接管未知对象。其他机器发现相同项目的 Native dispatch 自动化时按普通成员加入；更换管理员须另行明确迁移该唯一入口，不能重复创建。

已有无自动 handler 的兼容 Workflow 原样复用；不覆盖业务分诊和提醒。四类执行节点都必须有 MTW_NATIVE_WORKER 1，缺角色或旧指令未迁移时不启用原生派单。新派单跳过 excluded_labels（默认 ai-fix），原票据交接仍需完成。原生状态工单保持 blocked、未分配，仅存安装与协调状态，不加入业务队列。

合并策略为 manual：Verify stage-1 通过后上报 awaiting_merge，原生调度等待人工合并，随后投递新的 stage-2 票据检查真实 MERGED 和最新 TIP；只有凭据和远端 SHA 一致才关单。未获用户明确授权不能提交、推送或合并；GitHub 分支保护/必需 CI 不可用时报告限制，不伪造通过。

应用后回读五类 Agent 的 model/effort、MTW_SCOPE、原生命令和单并发；回读两个 Autopilot、时区、触发器与准确指派；等待派单自动化的自然触发，检查实际 Run 的状态和状态工单的开发 mtw_native_heartbeat/mtw_native_health 和 QA mtw_native_qa_heartbeat/mtw_native_qa_health。不能只看配置已创建就宣布运行完成，也不要为测试任意手动 trigger 业务自动化。若实际 Run 被 provider usage limit/quota 拒绝，暂停本安装的 Dispatch/QA 规则，记录原始失败原因与 quota_blocked，但不能写运行 heartbeat；不换引擎、账号或制造更多重试。正常 --reuse 更新必须保留该暂停状态。用户确认额度恢复后才用 --resume-native 明确恢复本安装因配额暂停的规则，再等自然 Run 验证。旧本机服务在迁移时注销并禁用 bootstrap，legacy service.py/dispatcher.py 的执行入口拒绝启动，不再部署任何外部常驻调度。


## Cleanup 清理模式

成员明确要求卸载当前安装时，使用同一 CACHE_DIR 执行：

```text
python "<SKILL_DIR>/scripts/wizard.py" --mode cleanup --state-dir "<CACHE_DIR>" --non-interactive
```

此入口从缓存读取仓库、账号和项目，不探测 coding 引擎或 Docker，也不重新生成节点。默认只读预览，列出准确 ID 和本机路径；执行时追加 `--apply`。用户已明确授权清理这一安装时，完成预览后继续应用，不重复索取授权。仅要求实现或评审 cleanup 功能，不等于要求当场卸载正在使用的配置。

清理先选择 --set，范围仅为这一套创建的部署资源，不删除兄弟套件缓存或节点。管理员套件的标签/Workflow 仍被其他套使用时阻止清理，先协调共享资源。清理范围是本安装创建的部署资源：原生 Dispatch/QA Autopilot 及其触发器、原生状态工单、旧安装遗留的本机计划任务和进程、安装创建的标签和专用 Workflow、当前账号本机托管的在用与停用节点、独立 worktree、已合入目标分支的节点本地分支，以及整个目标 CACHE_DIR（包括 instructions、checks、team、本机清单、日志、锁文件和部署脚本）。如果绑定的是本安装新建的 Workflow，先恢复原 Default，再删除专用 Workflow。原有自定义 Workflow、借用的资源、其他成员的节点、原项目业务 Issue／PR、共享 Runtime 和 CLI 登录态均保留。Multica 0.15 的 Agent API 只提供 archive，没有永久删除接口；撤销节点调用授权并归档，明确报告平台仍保留归档历史，不能将其描述为永久删除。

新建标签、Autopilot、原生状态工单和 Workflow 的确切 ID 自动写入缓存 resources.json，原有资源不记作新建。清理按账本和本机清单核验账号、项目、仓库、Runtime、托管标记与 ID，不按名称批量删除。旧安装缺少创建账本时先核实确切创建记录，无法证明归属则停止，不能猜测同名资源是本安装创建的。标签被其他项目使用、节点仍有运行或未完成交接、worktree 有未提交工作、本地分支未合入、服务身份或路径变化时阻止清理，保留缓存供处理与重试。禁止强制重置或强删未合入分支。

执行先暂停准确匹配的原生派单规则，存在旧服务时移除旧服务。删除 QA/Dev dispatch 和原生状态工单，重新检查在途工作，再处理远端资源、worktree 和分支。步骤记入 cleanup-state.json，失败保留记录，使用同一命令重试。清理期间阻止重新安装。全部资源回读确认后才删除缓存。若 Windows 文件锁导致套件缓存删除中断，恢复身份与步骤记录以便重试。资源创建请求响应不完整或缺乏永久删除能力时如实报告剩余内容。

卸载最后一套时，预览须列出将清理的测试日志和父目录。若 `.multica/cache/` 只剩 `scripts/cleanup.py` 中 `TEST_LOGS` 列出的普通文件，删除这些日志，再依次移除空的 `cache` 和 `.multica` 目录。仅可移除内容匹配的自动生成 `.gitignore`。遇到其他安装、链接或自定义文件时保留相应目录并报告原因，禁止递归强删父目录。套件已删除但父目录清理中断时，原命令可再次预览或清理本地残留，无需访问 Multica。新测试日志写入系统临时目录。

## 实现审查前置

开发或修复后的固定流程为 Devbot → Reviewbot → Verifybot。Devbot 上报 review 后进入 review:pending；Reviewbot 审查具体 PR 基准与 Head，驳回则交回 Devbot 修复并重新审查，通过才进入 verify:stage-1。审查驳回与开发失败、验收失败共享三次失败预算。Review 节点独立审查，但与 Dev/Verify 串行共享同一 Issue worktree，可用 --review-engines 或 --roles 配置；团队清单必须包含 review 池。缺少 Review 节点时任务等待，不绕过审查。部署迁移步骤见运行手册。
