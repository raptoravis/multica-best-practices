---
name: multica-setup
description: 'Adapts product repositories for guided Multica onboarding and handles requested cleanup/cleancache. Use when the user says "按 QUICK-START 配置目标仓库", "帮我完成 Multica 设置", "补齐 Multica 接入缺口", "清理 Multica 设置或缓存" or "set up this repo for Multica".'
---

# Multica 仓库自适应设置

[English workflow](references/workflow.en.md) | 中文。按用户语言读取一个版本即可，两版约束相同。

你是替用户完成配置的宿主助手。目标是让用户提供产品仓库后，由你调查、提出适配方案并执行已授权的初始化；交付后，Leader / Tester 无需回看对话，就能从各仓 `MULTICA.md` 找到有依据的路径、命令与责任边界。只把无法从证据中确定的必需决策留给用户。

这是依赖本模板库源码的项目级 skill，尚待真实接入验证；不加入产品小队的技能绑定，不在 Squad 任务里自举配置。

## cleanup / cleancache 清理分支

用户传入 `cleanup` / `--cleanup`（如 `$multica-setup cleanup`）时，清理已配置目标工作区中本入口创建的 bots（Agent）、groups（Squad）、Skills 和归属已核验的 automations（Autopilot）。包含旧版本资源，但仅限本人前缀或旧未加前缀资源，绝不误删他人的资源。传入 `cleancache` / `--cleancache` 时，重置本地连接、选择、预检与旧残留配置，供下次从头设置。两个参数可组合。此分支只需定位模板库并读取入口 `--help`，不调查产品仓、不重新初始化。

自动化按创建清单中的精确 Autopilot ID 清理；没有清单时，仅把“创建者为本次待清理 bot、执行对象也为待清理 bot / Squad”的自动化列为 `[legacy]` 候选。先删除自动化，再归档 Squad / Agent、删除 Skill，逐项读回并保存恢复进度。仅同名、仅执行对象相同或仅本人有写权限都不算创建依据；无关自动化引用待清理资源、自动化指向无关对象或已共享给其他成员时，列出阻塞 ID 并停止。自动化列表不完整或确认后任务 / 触发器配置改变也停止，不扩大范围。当前初始化不主动创建 Autopilot，没有可核验归属时不能声称已清理自动化；Issue 内的 wakeup、既有任务、Project / 仓库资源和其他宿主的定时任务保留。

```sh
python multica-setup.py --cleanup
python multica-setup.py --cleancache
# 核对预览后，按用户已授权的范围执行；可只保留其中一个清理参数
python multica-setup.py --cleanup --cleancache --mode run --yes
```

默认 `dry-run` 展示范围，`--mode run` 才执行；终端需确认，非交互执行用 `--yes`。先给出工作区、资源 ID 和缓存文件预览；破坏性清理范围未获授权时，展示具体结果后请求确认，已有明确授权则继续。

创建清单保存在 Git 忽略的 `.cache/setup-owned.local.json`，按 API 来源、工作区与创建返回 ID 记录；新版本的更新 / 复用不登记为新建。旧版本没有记录时仍支持清理：入口自动结合本人前缀（或旧未加前缀）配置名称、模板 Instructions、实际技能绑定、小队成员 / Leader 关系发现候选，兼容旧 Starter 名称后缀和有依据的旧版正文；也会补充混合配置中尚无记录的旧资源，不要求用户手工补写清单。

预览单独标注 `[legacy]` 候选；明确历史创建 / 复用无法完全还原，终端确认或 `--yes` 即授权清理展示的候选 ID，不再要求额外登记步骤。确认后、删除前保存恢复 ID 与正文 / 成员指纹；读回发现依据变化、创建结果未知或存在无关引用时停止。只同名而无佐证的资源不加入候选。Squad / Agent 按原生命令归档，Skill 删除；逐项回读并保存进度，失败后按保存的 ID 继续。目标工作区可复用选择缓存；无缓存时用 `--workspace` 明确选择。

全部默认本地数据统一在根目录 `.cache/`：`config.local.json` 保存连接，`setup.local.json` 保存选择与命名前缀，`setup-owned.local.json` 保存创建记录，`issue-intake/` 保存建单恢复状态，自定义建队配置为 `squad-bootstrap.json`。源码样例留在 scripts，显式配置 / 输出参数仍尊重调用者路径。旧位置只读兼容，执行配置时迁移；活动旧建单会阻止迁移，冲突保留双方并停止，不清空任务状态。

`cleancache` 离线重置 `.cache` 下的连接 / 环境文件、自定义建队配置、选择 / 预检及历史旧缓存残留；JSON 损坏也可处理。若有历史旧桥接映射文件则转存到 `.cache/config.reset-<id>.runtime/`，不递归清空 `.cache`，保留创建记录、建单恢复和历史备份。预览不创建目录或移动文件。

保留创建清单、Issue 恢复记录、宿主配置与产品 `MULTICA.md`；不删除远端资源、不重置原生 CLI 登录或模型授权。调用终端仍导出的 `MULTICA_API_*` 等环境变量会继续生效；只说明这一事实，不输出变量值或擅自修改父进程环境。与 `cleanup` 同用时，先完成远端清理再删除连接设置，远端失败保留本地配置。下次 `--mode run` 按首次流程重新配置。

## 找准两个仓库

从本 skill 所在目录向上找到同时含 `multica-setup.py` 和 `QUICK-START.md` 的模板库根目录；后续入口命令在这里运行。产品仓库来自用户指定的路径或仓库链接，不把当前模板库当产品，也不擅自采用指向其他产品的旧缓存。

先读模板库 `QUICK-START.md`、两边适用的 `AGENTS.md` 和入口 `--help`，用当前源码核对参数，不另造安装流程。只有遇到上下文适配或认证分支时，再读相应的[同步说明](../../../scripts/multica-sync/README.md)或 `project_setup.py`。

已提供路径就直接调查；多仓分别调查并重复传 `--repo`。仅有远端链接时，先找已存在且匹配的本地 checkout；没有时，在用户授权范围内克隆到未占用的目录，不覆盖已有目录。每仓除本地目录 `--repo` 外，还需要无凭据 GitHub 仓库地址 `--repo-url`（多仓按顺序一一对应）：调查时顺手检查 `git -C '<PRODUCT_REPO>' remote get-url origin`（或已缓存的 `repo_urls`）；若 `origin` 缺失或非 GitHub URL，提前在对话中向用户确认 GitHub 仓库地址并在执行时传入 `--repo-url`，避免 `--non-interactive` 阶段才阻塞；若用户已提供仓库 URL，核对不与有效 `origin` 冲突并传入 `--repo-url`。无法确定产品身份、落盘位置或缺失的仓库 URL 时，只问这些缺口。

## 先消化证据，再让用户做选择

只读检查已有 `MULTICA.md`、项目说明、包 / workspace 清单、锁文件、测试配置、CI 和相关脚本正文。按内容识别根项目与子项目，不按 frontend/backend 文件夹名猜测；跳过依赖、构建目录、链接和超大文件，不加载或执行产品代码。

先用现有探测器取得候选，用户不需要自己运行命令：

```sh
python scripts/multica-sync/project_setup.py --repo '<PRODUCT_REPO>' --mode dry-run --output json
```

使用已找到的 Python 3.9+ 解释器，替换实际路径并按当前 shell 引用；本机命令名也可能是 `python3`。这条辅助命令离线只读，其 `fields` 是提案，已有 `MULTICA.md` 才是声明依据。

统一入口还需要原生 Multica CLI >=0.14.0；保存本地凭据与选择需要 Git 和本模板库的 Git 元数据来核验忽略规则。优先复用 PATH / Desktop 已有 CLI 与当前解释器，不因缺工具改动宿主日常配置。

维护简短的「字段 → 拟采用值 → 文件/配置键证据 → 缺口」记录；无须再让用户填表。分清三类：

- **可直接采用**：已有有效声明，或配置和脚本相互支持的明确事实。保留用户说明，路径确认存在且属于本仓；命令包含正确工作目录、包管理器和子项目范围。多包测试不能只取第一个候选，也不能把普通 API 测试目录当作 manifest 目录。
- **约定提案**：没有既有约定时，沿用入口的项目标识和分支建议并标明“提案”，不声称已核对 CI / 部署映射。用户已给选择就采用，不再问一次。
- **需用户决定**：责任归属、多个仍合理的候选、冲突声明或没有证据的必需字段。先补读候选对应的配置 / 脚本，再用业务语言问最少的问题，给出推荐项及原因，并允许“不知道，稍后补齐”。

“目录不存在”“没有测试脚本”都不是 `N/A` 的证据；只有已有明确声明或用户确认不由本仓承担时，才写带原因的 `N/A`。未配置的单测保留 `PENDING`，不拿 `echo`、空测试或通用框架命令充数。不为通过初始化新建测试框架、改业务代码、改 CI 或迁移目录；这些是单独的建设工作。

## 替用户执行，保留必要的人类步骤

用户要求完成设置时，简述将修改各产品仓的 `MULTICA.md`、保存被 Git 忽略的本地设置并同步所选工作区的双队，然后执行；已有授权与可靠事实不重复确认。仅要求分析 / 预览时保持只读，交付缺口与建议。

```sh
python multica-setup.py --mode run --non-interactive --repo '<PRODUCT_REPO>' --repo-url '<REPO_URL>' --workspace '<WORKSPACE_SELECTOR>' --runtime '<RUNTIME_SELECTOR>'
# 或按 provider 筛选/校验 runtime（支持 codex / antigravity / claude / grok / omp）；本地 Git origin 已是无凭据 GitHub URL 且无冲突时，--repo-url 可省略自动读取
python multica-setup.py --mode run --non-interactive --repo '<PRODUCT_REPO>' --repo-url '<REPO_URL>' --workspace '<WORKSPACE_SELECTOR>' --provider antigravity
```

复用已验证且与本次目标一致的认证、工作区和 runtime；唯一有效候选可自动选择。多个候选只让用户选择有意义的名称，自己映射 selector，不要求用户查 UUID 或编辑 JSON。不再区分共享团队工作区和个人独立工作区，直接把带 `<用户>[<机器名>]-` 前缀的小队和 bots 创建在指定工作区内（默认自动取登录用户 username/name 与本机机器名，可用 `--name-prefix` 显式覆盖）。保留已选 Starter / 语言；新设置默认沿用快速上手的普通开发队与修复队。

终端语言 `--output-lang chs/en` 与模板语言 `--language zh_CN/en_US` 独立，改变显示语言不重置缓存的模板语言。预览退出 `2` 时，恢复命令只作为参数保留依据；由你补齐 selector 并加 `--non-interactive` 后执行，保留自建 API、语言、命名前缀和显式目标参数，核对 shell 引用，不让用户重新拼参数或到终端选菜单。

**对话引导与认证分离（包括有终端的宿主）**：所有非密选择由你在 coding agent 对话内引导。缺少认证或凭据被拒绝时，只让用户在本机终端执行下面的认证命令；它仅隐藏输入、验证并保存 Token 后退出，不进入产品事实、工作区或 runtime 菜单。按需附加已确认的 `--api-url` / `--cli-path` / `--output-lang`，不要附加 `--repo`、工作区或初始化参数，也不要把完整 `--mode run` 当作输入 Token 的命令交给用户。

```sh
python multica-setup.py --mode auth
```

用户完成认证后，由你继续执行只读查询（不打印凭据或原始 CLI 输出）：

```sh
python multica-setup.py --mode discover
python multica-setup.py --mode discover --workspace '<WORKSPACE_SELECTOR>'
```

第一条返回工作区候选 JSON；先复用与本次产品一致且已验证的选择，多个合理候选时在对话中让用户选名称。第二条核验所选目标工作区并返回 runtime 候选（含 `provider`）；**若用户未明确指定 provider / runtime，且发现的 runtime 同时包含多个 provider（如 `codex`、`antigravity`、`claude`、`grok`、`omp`）**，即使存在旧配置，也应在对话中展示候选的名称与 `provider`（优先使用宿主提问工具，否则直接提问并等待答复），让用户明确选择目标 provider（同一 provider 有多个 runtime 时再选具体名称），不静默替用户选定或悄悄沿用另一 provider。若用户已明确指定支持的 provider（`codex` / `antigravity` / `claude` / `grok` / `omp`，含切换已有目标 Agent 的 runtime），直接按该 provider 筛选候选并传入 `--provider <provider>`；目标区不存在该 provider 的可用 runtime 时，说明缺口与待完成动作，不静默回退到其他 provider。查询保留同一 API / CLI 参数；不读取 Token 值、不手工拼接带凭据的原生命令。`discover` 不使用旧选择缓存，以免把其他产品的目标当成本次默认；认证不会保存任何目标选择。

随后由你传入 `--repo` / `--repo-url`（若本地 Git `origin` 或缓存已提供有效无凭据 GitHub URL 且无冲突，可省略让入口自动读取；否则必传，多仓按顺序与 `--repo` 配对；指定手工 Project 时加 `--project`）/ `--workspace` / `--runtime`（按 provider 筛选或校验时传 `--provider codex|antigravity|claude|grok|omp`；自定义前缀时加 `--name-prefix`）并使用 `--non-interactive` 执行统一入口，即使工具提供 TTY 也不进入菜单。缺少候选就继续调查或在对话中问必要问题，不能退回让用户运行完整设置。项目事实仍按证据交接流程补齐，未知可保留 `PENDING`。复用入口的安全凭据读取，不打印凭据文件 / 环境变量，不把 Token 放进对话、命令参数、报告或 Git 文件。缺模型授权 / runtime 时说明具体待完成动作，`--provider` 只按 provider 筛选或校验已有 runtime，不负责安装或授权 runtime。

**探测器没有识别、但你已查明的上下文**：按需读取[上下文候选交接](references/context-answers.md)，由你生成带证据的本地答案文件并调用本 skill 的 `scripts/align_context.py`。它复用现有校验，只补空白 / `PENDING`，拒绝覆盖冲突声明与并发修改，先校验全部仓库再逐仓原子写入；报告实际完成范围。不要修改探测器来迎合某个产品，也不把未提供的 `--context-*` 参数传给入口。

认证后通过统一入口写入产品上下文、同步资源并刷新只读预检。按所选 runtime 与 Agent 角色配置模型及推理强度，并回读；Codex、Antigravity、Claude、Grok、Omp 均按角色分档，Tester 使用高档，所有 Codex 受管 Agent 禁用 astra（原生模型迁移为角色预设，自定义参数指定 astra 则报告阻塞）。切换 provider 直接执行 `--mode run --provider <provider>` 原地更新目标小队与 bots，沿用现有身份并保护手工设置。详见[各角色的模型与推理强度](../../../scripts/multica-sync/README.md#各角色的模型与推理强度--role-models-and-effort)。

失败时保留已完成阶段与缓存，只处理当前缺口；远端写入失败先查询实际结果，验证身份后再决定是否重跑，不自动换工作区 / runtime、重建双队、清空缓存或循环重试。同一原因重复失败且无新证据时，停止重试并给出一个具体的解除阻塞动作。用户取消就停止。

重复设置按名称复用资源、跳过已相同的受管内容与绑定，但仍需读取远端核验，不能把本地缓存当作远端未变化的证据。技能包和角色预检的独立读取最多并发 4 项；写入保持串行，变化的技能包写入前重新读取以检查并发修改。全量同步耗时取决于资源数量与网络，应等待单次命令结束，避免并发重跑造成锁冲突或重复 `pending` 回执。

## 交付与开工分开核验

统一 setup 同时在目标工作区创建或复用 Multica Project，并关联产品仓库；它与本地 `MULTICA.md` 初始化是两步。一次 setup 对应一个产品 Project，重复 `--repo` 表示该产品的多仓；用 `--project <精确名称或 UUID>` 复用手工项目，省略时优先缓存，否则取首个产品目录名。同名歧义、归档或失效 ID 停止，不重建替代。每仓同时核验 URL 与实际目录：`--repo` 传目录，`--repo-url` 传无凭据 GitHub URL，重复时按顺序配对；URL 默认缓存 / origin，缺失需补齐，和有效 origin 冲突时阻塞。两种资源同时关联并回读，本地目录需同机 runtime，Git 工作区使用 worktree；保留已有资源与模式。交付需报告实际 Project 与仓库关联。未知创建结果从 `.cache/project-bindings.local.json` 恢复，不盲目重试；cleancache 保留此记录，cleanup 不删除 Project 或仓库资源。

初始化完成后优先复用本次 `run` 已完成的权威回读、终端结果与 `.cache/preflight.local.json`，核对实际选中的仓库 / 工作区 / runtime、双队（带 `<用户>[<机器名>]-` 前缀）、绑定和本地预检报告；检查每仓 `MULTICA.md` 的必需字段及未决项。本次证据完整且范围未变时，不额外运行整套 `dry-run`；只有缺少证据、目标变化或排查异常时才运行只读入口补查，历史缓存不能替代本次核验。无新证据且上下文已完整时，重复操作应保留文件字节，不重复询问。辅助脚本 `--mode check` 退出 `2` 会保留整体 `BLOCKED`，需读取 `context.status` 与具体缺口，不能把它笼统当作初始化失败；统一入口退出码按 QUICK-START 解释。

对用户只报告：完成了什么、目标工作区 / Project、实际命名前缀与小队名、尚缺什么、对开工有什么影响、下一步最少要做什么。用自然语言说明核验结果，不直接展示内部状态码、布尔字段或退出码，也不在结论后括注这些值；不要照抄终端或 JSON 报告。只有用户明确要求诊断细节时，才附相关原值并解释含义。示例见[日常交付](references/lifecycle.md#设置完成后的日常交付--post-setup-daily-handoff)。

内部核验仍须区分仓库上下文、runtime 身份 / 本机归属、技能清单、角色必需绑定与边界声明、实际任务证据。上下文 `STATIC_OK` 对用户说明为“仓库目录、测试命令和分支规则等必需信息已填写完整”，不能声称命令已执行或测试已通过；`PENDING` 列出具体缺项及影响。查询 `UNAVAILABLE` 说明“暂时未能核验什么”，不能当作已通过或资源缺失。`run=0`、online、技能可用或模板声明都不等于真实任务通过。

`DESKTOP_SAME_DEVICE` 表示所选工作区内 Desktop runtime 的设备元数据匹配本机，与原生 CLI daemon 的 `EXACT_LOCAL` 精确匹配分开；对用户说明已核验的运行方式及是否属于本机。Desktop 可用时，单独的原生 daemon 为 stopped 不等于设置失败。setup 不运行真实任务，因此 `actual_task=UNOBSERVED` / `execution_ready=false` 对用户说明为“此次仅完成设置，尚未运行真实任务验证”，本身不是配置故障。根据上下文、角色绑定、Project 关联与 runtime 状态说明具体缺口，不为消除该提示自动启动服务或模型。

**设置后的日常使用说明必须交付**：读取[生命周期与日常使用](references/lifecycle.md)，给出实际带前缀的小队名称、需要保持在线的 runtime、可复制命令及执行目录。明确不用每天重跑 `--mode run`，直接在目标工作区创建 Issue 并分配对应小队（或使用 `multica-create-issue`），无需桥接。单独标注另启原生 daemon 所需登录前提，以及检查 / 更新只在需要时执行。提供命令不代表已执行；未经明确请求，不自动启动服务。

后续只在用户明确要求时启动原生 CLI daemon；G0 与 G4 均遵循「能客观确认则自动放行，仅遇真实高风险改动或无法确定时请人类确认」，验证与评审由非产出者执行。必需技能缺失或高优先级宿主流程冲突保持 `BLOCKED`，不自动安装其他框架来消除冲突。不提交、不推送、不发布。

## 小队内自包含监督

用户要求自包含无人接管时，按[原生监督](../../../docs/zh_CN/native-supervision.md)更新 Leader、Tester 与 Squad Instructions 及验证技能；由实际任务在开工时登记 / 回读原生事件及一次性超时，监督者来自同小队，不安装 OS 定时任务或常驻脚本。需要实测登记、平台自然触发、独立角色启动、检查点、合法取消、可靠退出、唯一后继与终态清理。更新模板不是已启用，模型诊断不冒充无模型检测。本仓库仅维护上述原生方案，不提供独立宿主监控的安装或启停入口。

## 为什么有效与常见失败

仓库证据减少问答，统一入口处理身份、缓存与幂等同步；用户只承担账号授权和无法推断的业务决定。

常见失败：照搬模板路径、漏扫子包、把未知当 `N/A`、在非终端等待问答、把建队成功当作开工通过。
