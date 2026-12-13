# Multica 模板同步 / Multica template sync

**自包含监督 / Self-contained supervision**：默认使用 Multica 原生事件及一次性超时，由小队内独立角色接管，不依赖外部程序；见[中文](../../docs/zh_CN/native-supervision.md) / [English](../../docs/en_US/native-supervision.md)。仅维护此原生方案，验收证据独立保留。/ Native events and one-time timeouts are the sole supported supervision approach; acceptance evidence is retained separately.

Intake 派发分别核验归属和 `run_outcome`；只有明确启动被拒绝且无交接运行时，使用当前运行来源发送一次幂等 `@Squad` 兼容交接，核验 `trigger_outcomes`，正常入队不追加评论。保留私有小队；其他成员能调用 Intake 不代表能调用其 Leader。统一入口会更新已有 Intake 指令，不需重建。详见 [中文 Intake](../../templates/zh_CN/agents/intake.md) / [English Intake](../../templates/en_US/agents/intake.md)。/ Intake verifies assignment and run outcomes separately. Only an explicit invocation denial with no handoff run permits one idempotent Squad mention carrying current-run lineage, with comment trigger outcome verification. Normal enqueue produces no extra comment. Keep Squads private; Intake access does not grant Leader access. Unified setup updates existing Intake instructions without recreating it.

首次使用推荐先读[脚本快速上手](../../QUICK-START.md)：通过统一入口在目标工作区完成配置，自动以 `<登录用户>[<机器名>]-` 前缀创建本人的小队与 bots。/ Start with the [quick start](../../QUICK-START.en.md) to configure directly in the target workspace with `<user>[<host>]-` prefixed Squads and bots.

可选自动化：把本仓库 `templates/zh_CN` 下的 **skills / agents / squad** 推送到你的 Multica workspace。
Python 3.9+，**仅标准库**，全部操作**幂等**。
Optional automation that pushes this repo's templates to your Multica workspace — Python 3.9+, stdlib only, fully idempotent.

统一 setup 仍会实时读取远端，不能凭选择缓存跳过核验。技能包与角色预检的独立读取最多并发 4 项；写入保持串行，技能内容有变化时写前重读并阻断并发编辑。Agent 参数与模型已相同时复用本次新鲜回读，实际写入后仍再次回读。`run` 已包含预检，宿主不必在证据完整时追加全套 `dry-run`。/ Unified setup still reads live remote state rather than trusting selection caches. Independent skill-package and role-preflight reads use at most four workers. Writes remain sequential, with changed skill packages rechecked before writes to detect concurrent edits. Matching Agent arguments/models reuse the current fresh read; actual writes still require post-write read-back. Run mode includes preflight, so hosts need not append another full dry-run when current evidence is complete.

**语言资源范围 / Language asset scope**：两种语言各有 29 个完整技能包，附件路径全部对应，英文 Markdown 已翻译，脚本/配置保持一致。同步仅打包所选目录，不跨语言合并；平台落点仍需配置并验证。/ Both trees contain 29 complete skill packages, with matching file paths, translated English Markdown and identical scripts/configuration. Import uses only the selected tree. Configure and validate each actual platform separately; see [ROADMAP](../../ROADMAP.md).

维护者验证首次配置、缓存重跑和 macOS 行为时，使用[统一入口验证](../../docs/zh_CN/onboarding-validation.md)中的手动工作流与隔离终端验收程序；普通使用者仍只运行根目录入口。/ Maintainers can use the manual workflow and isolated terminal harness in [unified-entry validation](../../docs/en_US/onboarding-validation.md); normal onboarding still uses only the root entry.

> 只想手动复制粘贴？直接用 [`templates/zh_CN/squad/software-development`](../../templates/zh_CN/squad/software-development) 即可，不必用脚本。
> Prefer copy-paste? Skip this folder — the starters work on their own.

**成员隔离命名与权限分层 / Per-member prefixed naming & permissions**：默认把双队、小队 bots 和一个轻量个人接单 bot 直接创建在目标工作区内，不再区分共享区/个人区或启用跨工作区桥接。名称自动带 `<登录用户>[<机器名>]-` 前缀（如 `alice[pc-work]-Intake`、`alice[pc-work]-DevSquad`、`alice[pc-work]-Leader`），来源于已登录 Multica 用户资料（优先 `username`，回退 `name`）和本机 `hostname`，也支持通过 `--name-prefix` 自定义。**权限分层**：`<前缀>-Intake` 接单 bot 设为工作区可见/可用（`permission_mode: "public_to"` + workspace target，回读核验），供团队成员或本人指派原始需求并原位整理分流；小队内全部 bots 默认设为 Only for me（`permission_mode: "private"`、`visibility: "private"`，回读核验），防止被其他成员看到或调用。/ Squads, Squad member bots and one lightweight personal Intake bot are created directly in the target workspace with no workspace bridging. Names default to `<user>[<host>]-` (derived from the logged-in Multica profile and local hostname, e.g. `alice[pc-work]-Intake`, `alice[pc-work]-DevSquad`, `alice[pc-work]-Leader`) and can be overridden with `--name-prefix`. `<prefix>-Intake` is workspace-visible/usable (`permission_mode: "public_to"` + workspace target, read-back verified) for in-place triage and dispatch, while all Squad member bots default to Only for me (`permission_mode: "private"`, `visibility: "private"`, read-back verified) so other workspace members cannot see or invoke them.

**宿主预检与必需技能 / Host preflight and required skills**：默认宿主预检只读，核对所选 Squad 与成员的必需 `multica-*` 技能绑定，保留所有现有技能、Codex / Antigravity 配置和 Agent 参数，不限制任务使用其他技能；缺少必需 `multica-*` 技能时仍 BLOCKED。建队写入目标 Agent 的 `custom_args` 与只读宿主预检分开：新建 / 空参数 Codex Agent 自动设置并回读，Antigravity 默认保持空参数，非空参数保留。见[中文说明](../../docs/zh_CN/role-skills-architecture.md#宿主预检与必需技能) / [English guide](../../docs/en_US/role-skills-architecture.md#host-preflight-and-required-skills)。/ Default host preflight is read-only: it checks required multica-* skill bindings while preserving all skills, Codex/Antigravity configuration and Agent arguments without restricting other skills. Missing required multica-* skills remain BLOCKED. Bootstrap writes target custom_args separately from read-only preflight: initialize new/empty Codex arguments with read-back, keep Antigravity defaults empty, and preserve nonempty values.

统一 setup 会在目标工作区创建或复用一个 Multica Project，并关联产品仓库；多个 `--repo` 归入同一产品 Project。`--project` 接受精确名称或 UUID，省略时优先缓存，否则使用首个产品目录名（去掉末尾 `.git`）。同名歧义、归档或失效 ID 会阻塞，不自动创建替代项目。 / Unified setup creates or reuses one Multica Project in the target workspace and attaches product repositories. Repeated `--repo` belongs to that product Project. `--project` accepts an exact title or UUID; otherwise reuse cache or the first product directory name without a trailing `.git`. Ambiguous titles, archived or stale IDs block rather than create replacement Projects.

每个产品仓库必须同时提供仓库 URL 和实际本地目录：`--repo` 指定目录，`--repo-url` 指定无凭据 GitHub URL，重复参数按顺序逐仓对应。URL 默认复用缓存或读取 Git origin，缺失时需补齐；与有效 origin 不符时停止。setup 同时关联并回读 `github_repo` 与 `local_directory` 两种资源；目录只绑定经同机核验的 runtime daemon，Git 工作区使用 `worktree`，非 Git 目录使用 `in_place`，已有资源和执行模式保留。 / Each repository requires both its URL and actual local directory: `--repo` supplies the directory and `--repo-url` supplies a credential-free GitHub URL, paired in order when repeated. Reuse cached URLs or Git origin by default; missing URLs must be supplied and mismatches with a valid origin block setup. Attach and read back both github_repo and local_directory resources. Bind directories only to a verified same-device runtime daemon, using worktree for Git working trees and in_place otherwise; preserve existing resources/modes.

`dry-run` 不创建 Project / 资源或保存绑定。创建与关联逐步回读，未知写入结果保存在 `.cache/project-bindings.local.json`，锁位于 `.cache/project-bindings.runtime/`；只恢复原操作，不盲目重试。`cleancache` 保留此恢复记录，`cleanup` 不删除 Project 或仓库资源。初始化成功不代表实际模型执行通过。 / Dry-run creates no Projects/resources or saved bindings. Each write is read back; uncertain outcomes remain in `.cache/project-bindings.local.json`, guarded by `.cache/project-bindings.runtime/`. Recover the original operation without blind retries. Cleancache retains this recovery record; cleanup does not delete Projects/resources. Setup success does not establish actual model execution.

## 统一初始化 / Unified setup

推荐从仓库根目录使用 [`multica-setup.py`](../../multica-setup.py)，把环境发现、认证、目标选择、带前缀建队与产品初始化串起来。/ Use the root entry point to combine discovery, authentication, target selection, prefixed bootstrap and project context.

由 coding agent 的 `multica-setup` skill 引导时，仅将 `python multica-setup.py --mode auth` 交给用户在终端隐藏输入 Token，验证并保存后退出；旧配置按既有保护规则迁移。宿主自行执行 `--mode discover` 获取工作区 JSON，再用 `--mode discover --workspace '<selector>'` 核验目标工作区并获取 runtime 候选，不读选择缓存、不写设置。非密选择在对话中确定，随后由宿主用 `--mode run --non-interactive` 携带 repo / workspace / runtime 等参数执行；即使有 TTY 也不询问。各步骤保留同一 API / CLI 参数，不输出或传参 Token；auth / discover 不建队、不写产品上下文、不启动服务。/ For coding-agent skill guidance, hand the user only auth mode for masked terminal Token validation/saving followed by exit; existing guards handle legacy migration. The host queries workspace JSON with discover and verifies a selected workspace plus its runtime candidates with discover --workspace, without selection caches or writes. Resolve non-secret choices in chat and execute run --non-interactive with repo/workspace/runtime arguments, even on a TTY. Retain matching API/CLI parameters without exposing Tokens. Auth/discover do not bootstrap, write product context or start services.

运行 `python multica-setup.py --help`（或 `uv run multica-setup.py --help`）可查看每个参数的含义、有效缺省行为、完整命令示例及交互字段参考。缺省值按实际生效方式解释：例如 `--mode` 固定默认 `dry-run`，而 Starter / 语言 / 前缀选择优先复用缓存，首次分别使用 `software-development` / `zh_CN` / `<登录用户>[<机器名>]`；不会将解析器内部的 `None` 当作用户缺省值。帮助不读取凭据或本地选择。/ Help explains every option, effective defaults, full commands and interactive fields without reading credentials or saved selections. Fixed mode defaults differ from cached Starter/language/prefix fallbacks; internal parser None values are not presented as user defaults.

```sh
python multica-setup.py                                      # 只读 / read-only
python multica-setup.py --mode run                           # 首次配置 / first setup
python multica-setup.py --mode run --name-prefix 'alice[pc]' # 自定义前缀 / custom prefix
python multica-setup.py --mode run                           # 复用选择 / reuse selections
python multica-setup.py --mode start --start-daemon          # 启动本机 daemon / start local daemon
```

| 参数 / Parameter | 行为 / Behavior |
| --- | --- |
| `--mode` | 默认 `dry-run` 只读；`run` 初始化；`auth` 仅终端隐藏输入并保存 Token；`discover` 只读查询候选；`start` 配合 `--start-daemon` 启动本机 daemon / default read-only preview; setup; auth-only; read-only discovery; daemon start |
| `--output-lang` | `chs` 默认中文，`en` 英文；仅控制当次终端及帮助，不从模板缓存推断，不保存为下次默认值 / default Chinese chs or English en; per-run output/help, independent of template cache |
| 终端交互 / Terminal input | `run` 自动扫描并补齐可靠事实，只问仍无法确定的必需项和缺少的账号 / 目标选择；完整上下文重跑零提问，Token 隐藏输入 / run fills reliable facts and asks only unresolved required facts or missing account/target selections; complete context repeats without questions, with masked Token input |
| `--repo` | 每个仓库重复传一次 `--repo`，省略时复用缓存或终端输入 / repeat once per product path; reuse cache or prompt when omitted |
| `--repo-url` | 无凭据 GitHub 仓库 URL，可重复并与 `--repo` 按顺序一一对应；省略时优先复用缓存或读取本地 Git `origin`，缺失时终端 `run` 询问、`dry-run`/`--non-interactive` 阻塞 / repeatable credential-free GitHub repository URL paired with `--repo` in order; defaults to cache or local Git `origin`, prompts in terminal `run` and blocks in `dry-run`/`--non-interactive` when missing |
| `--project` | 目标工作区 Multica Project 的精确名称或 UUID；省略时优先缓存，否则取首个产品目录名（去掉末尾 `.git`） / exact target Project title or UUID; defaults to cache or first product directory name without trailing `.git` |
| `--workspace` | 准确名称、slug 或完整 UUID；只选择一次，后续固定 UUID / exact selector; validated and pinned ID thereafter |
| `--runtime` | 准确名称或 UUID；不唯一时用交互菜单选择，之后复用 / exact runtime selector, numbered choice for ambiguity, cached reuse |
| `--starter` | `software-development` 默认且推荐，或显式 `software-development-reviewed` / default regular development or explicit dedicated review |
| `--name-prefix` | 小队与全部 bots 的名称前缀；省略时优先缓存，首次自动生成 `<登录用户>[<机器名>]`（如 `alice[pc-work]`），最终名称为 `<前缀>-<角色/小队名>` / name prefix for Squads and bots; defaults to cache or auto-derived `<user>[<host>]`, producing `<prefix>-<role/squad>` |
| `--api-url` | 显式 API 地址优先于环境与本地配置；自建无需改 JSON / explicit API URL overrides environment/local config |
| `--cli-path` / `--python-path` | 覆盖 CLI 路径或 Python 解释器；默认复用当前解释器，不使用旧缓存中的解释器路径 / explicit CLI/interpreter overrides; current interpreter by default, not a cached executable |
| `--language` | 省略时复用缓存，首次 `zh_CN`；仅用于模板与上下文，终端语言另用 output-lang / reuse cached template/context language, fresh default zh_CN; output language is separate |
| `--provider` | 筛选或校验 runtime，按角色配置模型及推理强度并回读 / filter or verify the runtime and apply role model and effort defaults with read-back |
| `--start-daemon` | 仅显式启动本机 daemon；不注册开机任务 / start local daemon only on request, no boot registration |

默认项目初始化为“发现项目与配置 → 补齐可靠事实 → 只问剩余必需项”。有界扫描不限定 frontend/backend 名称，跳过依赖、构建产物和链接；保留有效声明，只填占位项。候选有歧义时不擅自选择一个子项目或测试范围。完整上下文重跑不问，无新事实时字节不变。无终端记录真实缺口，认证 / 目标仍须具备；预览不写入、不提问。/ Default setup discovers projects/configuration, fills reliable facts and asks only unresolved required fields. Bounded discovery is not limited to frontend/backend names and excludes dependencies, build artifacts and links. Preserve declarations and fill placeholders only; do not silently choose one component/test scope when ambiguous. Complete context repeats without questions and stays byte-identical without new facts. Headless runs report real gaps; preview never writes or prompts.

补齐已直接接入 `python multica-setup.py --mode run`，无需额外开关。编号问题使用项目用途与测试责任等业务语言；明确暂缓才保留待确认，自定义项才要求具体输入。仅在用户确认不适用时写带原因的 `N/A`；缺少文件不自动 N/A，单测命令不伪造、不在初始化执行。高级可选字段不加入默认问答。/ Completion is integrated into normal run mode without an extra switch. Ask numbered business questions about purpose/test responsibility; explicit deferral preserves unknowns and only custom choices need exact input. Record reasoned N/A only after confirmation; never infer it from missing files or invent/execute tests during setup. Advanced optional fields stay outside default questions.

认证以实际只读 API 查询为准：原生 `auth status` 即使凭据过期也可能返回 0，不能把退出码当作有效登录证据。原生 CLI 3 对应认证 / 权限拒绝；入口会显示失败操作、类别及下一步，初始工作区发现阶段可隐藏重输 Token；身份和选择建立后认证失败会停止以重新验证。其他错误分别分类，原始 HTTP、Agent / MCP 记录保持隐藏。新凭据仅在验证和正常 preflight 完成后安全保存；只读 / 无终端 / 取消路径不改原配置，也不重置 CLI profile。/ Validate authentication with a real read-only API query: auth status can exit0 for expired credentials. Native exit3 indicates auth/permission rejection. Initial workspace discovery supports masked replacement; auth failures after identity/selection stop for fresh validation with operation/category/remedy diagnostics; other failure types stay distinct and raw HTTP/Agent/MCP records remain hidden. Persist explicit validated replacements only after preflight; preview/headless/cancel paths preserve settings and CLI profiles.

初始化可完成而执行仍因待确认项目事实 `BLOCKED`；`STATIC_OK` 只描述必要元信息齐全，不代表命令已运行、CI 已接通或角色宿主已通过验证。建议项目标识和分支约定也不证明既有 CI / 部署映射。所有仓库方案在写入前收集，取消、并发修改、冲突及不安全路径继续保留原数据并停止。/ Initialization may finish while pending project facts keep execution BLOCKED. STATIC_OK concerns required metadata only, not executed commands, connected CI or verified hosts. Suggested IDs/conventions are not verified deployment mappings. Gather choices before writes and preserve cancellation/race/conflict/path guards.

同一个 API Token 通过子进程环境同时提供给 CLI 与 Python，无需重复浏览器登录或把 Token 传入 argv。`run` 检测到终端时自动隐藏输入缺失的 Token，保存前验证本地文件未被跟踪且被 Git 忽略；地址与已有字段保留，环境变量优先。非终端环境缺少配置时退出，不等待输入。API 设置在 `.cache/config.local.json`，非凭据选择在 `.cache/setup.local.json`，均只留本机。损坏配置不自动清空，身份失效不自动换目标，默认不修改调用者环境、PATH 或 CLI 默认区。/ Share one Token through child environments, without repeated browser login or credential argv. Terminal run automatically prompts for a missing Token; unattended runs exit instead of waiting. Verify ignore/tracking before persistence. Keep API settings and nonsecret selections in the two local files; preserve corrupt data and stale identities rather than resetting or retargeting. Caller environment, PATH and CLI default remain unchanged.

选择缓存会在连接与目标预检完成、项目上下文和连接设置保存后、Starter 建队前写入；之后建队接口失败，重跑仍复用仓库、工作区、runtime、前缀和选项，不重复选择。尚未解决的必需项目事实仍按默认流程询问，完整上下文则零提问。每次重新核验目标，失效时停止而非换目标；缓存不代表初始化成功。旧版失败时未写入的选择须再选一次。/ Save validated selections after connection/target preflight and context/connection persistence, before Starter bootstrap. Later failures retain repos, workspace, runtime, prefix and options without repeated selection. Unresolved required project facts still prompt; complete context does not. Revalidate targets without retargeting; cache does not prove setup success. Choices never saved by an older failed run must be selected once again.

统一入口始终在目标工作区安装所选开发队（默认 `<前缀>-DevSquad`；reviewed 为 `<前缀>-DevReviewSquad`）与 `<前缀>-BugfixSquad`；独立 `launch.py` 仍每次选择一个 Starter（同样自动加 `<登录用户>[<机器名>]-` 前缀）。成功后给出同工作区日常使用说明：直接在工作区内创建 Issue 并分配给自己带前缀的小队，不需要任何桥接配置；原生 daemon 的登录与启动单独标为可选，检查与更新按需执行；不需每天重跑初始化，也不自动启动服务。窄终端中的命令也保持单行。/ The unified entry always installs the selected development Squad (`<prefix>-DevSquad` by default, `<prefix>-DevReviewSquad` for reviewed) and `<prefix>-BugfixSquad` directly in the target workspace; standalone launch still selects one Starter per invocation (also prefixed with `<user>[<host>]-`). Success prints daily instructions for creating and assigning Issues directly to your prefixed Squad in the same workspace. Separate native-daemon login/startup is optional; inspection/updates are on demand without daily setup or automatic services. Commands stay on one line even in narrow terminals. See [daily use](../../QUICK-START.en.md#after-setup-daily-use).

初始化成功不代表开工核验通过：项目草稿仍可能有必需待补项；平台连通性、daemon 是否监视目标区、模型授权与实际运行核验仍为待核验。`StartDaemon` 只说明启动进程，不能由 running/online 推断真实执行能力；保留 G0/G4 和独立评审。完整过程与自动化边界见[中文快速上手](../../QUICK-START.md) / [English quick start](../../QUICK-START.en.md)。/ Initialization does not establish readiness. Context gaps, platform connectivity, daemon workspace monitoring, model authentication and actual runtime execution need verification. Starting a process or seeing online does not prove execution capability; preserve normal gates.

宿主预检自动核对所选工作区 / runtime / daemon 的准确身份与所选小队角色的必需 `multica-*` 技能绑定，并请求 runtime 用户级技能清单。区分清单完成、不支持、失败与超时；其覆盖不含仓库、插件、内置技能或实际任务全量证据。预检保留全部技能、日常 Codex / Antigravity 配置和 Agent 参数，不调用开关、不启动或切换服务。G0 与 G4 均遵循「能客观确认则自动放行，仅高风险或无法确定时请人类确认」。/ Host preflight checks exact workspace/runtime/daemon identities, selected-role required multica-* skill bindings and runtime user-skill inventory. Distinguish completion, unsupported, failure and timeout; inventory excludes repository/plugin/bundled/actual-task coverage. Preserve every skill, daily Codex/Antigravity configuration and Agent arguments; send no toggles and start/switch no services. Both G0 and G4 auto-pass when objectively confirmed, pausing for human confirmation only for real high risk or uncertainty.

宿主技能清单的 `local-skills` 请求 ID 与 workspace/runtime 等实体 ID 分开校验：真实 API 返回 32 位无连字符 UUID，也兼容 36 位带连字符 UUID；轮询 URL 使用服务端返回的原始字符串，不能先格式化为另一种 UUID 表示。仅接受非零 UUID 的这两种形式；空值、URN、花括号、路径、query、fragment 和编码分隔符均拒绝。每次轮询仍须匹配原请求 ID 与目标 runtime，异常响应不得记为成功的空清单。 / Validate local-skills request IDs separately from workspace/runtime entity IDs. The live API returns compact 32-hex UUIDs; canonical 36-character UUIDs also remain supported. Preserve the exact server-returned string in the polling URL instead of formatting it into another UUID representation. Accept only these two nonzero UUID forms; reject empty values, URNs, braces, paths, queries, fragments and encoded separators. Every poll must still match the original request and target runtime; malformed responses must not become successful empty inventories.

结果保存到 Git 忽略的 `.cache/preflight.local.json`，仅含受控状态、计数和身份指纹，不保存原始 Agent、HTTP、宿主配置或凭据。预览不写报告，也不新建 inventory 请求；实际任务尚未观测时如实保留缺口。/ Save controlled statuses, counts and identity fingerprints in the git-ignored preflight.local.json, never raw Agent/HTTP/host configuration or credentials. Preview writes no report and creates no inventory request; unobserved actual tasks remain explicit evidence gaps.

为什么有效：统一入口只串联已经存在的脚本，固定一次选择并复用；常见失败是缺少工具或授权 runtime、过期 Token、歧义/失效身份与自定义参数冲突。预览不会为这些情况偷偷安装、登录或换目标。/ Why it works: compose existing scripts around one validated selection. Common failures are missing tools or authorized runtimes, expired Tokens, ambiguous/stale identities and custom argument conflicts; preview never installs, logs in or silently changes targets.

## 清理参数 / Cleanup flags

Skill 调用 `$multica-setup cleanup`，命令行沿用 `python multica-setup.py --cleanup` 预览；确认后执行 `python multica-setup.py --cleanup --mode run --yes`。bots = Agent，groups = Squad，automations = Autopilot。先删除有创建记录或由待清理 bot 创建且指派给同范围 bot / Squad 的自动化，再归档小队与 bots、删除 Skills；未登记且无创建依据的自动化不会仅因同名 / 同执行对象被删除，无关引用、共享访问或触发器变化会停止清理。初始化本身不创建 Autopilot；不清理 Issue wakeup 或其他宿主定时任务。/ Invoke `$multica-setup cleanup`; the CLI previews with `python multica-setup.py --cleanup` and executes the confirmed scope with `--mode run --yes`. Bots map to Agents, groups to Squads, automations to Autopilots. Delete recorded automations or those created by cleanup bots and assigned within the same scope before archiving Squads/bots and deleting Skills. Names or targets alone never establish ownership; unrelated references, shared access or changed triggers block cleanup. Setup itself creates no Autopilots; preserve Issue wakeups and other hosts' schedules.

根入口支持 `--cleanup`（清理目标工作区中本入口为当前用户/前缀创建的 Squad / Agent / Skill，绝不触碰同工作区内其他成员带不同前缀的资源）与 `--cleancache`（重置本地连接凭据、选择 / 预检及历史遗留桥接配置），默认只读；`--mode run` 执行，终端确认或非交互 `--yes`。可组合使用，远端失败保留连接配置与缓存。/ The root entry supports --cleanup for target-workspace resources created by this entry for the current user/prefix (never touching another member's differently prefixed resources) and --cleancache to reset saved connection credentials, selection/preflight and any legacy bridge configuration. Default read-only; execute with --mode run, terminal confirmation or unattended --yes. Combine flags; remote failure preserves local connection settings and caches.

统一入口 run 在创建前保存 pending 记录，成功响应后立即把 ID 写入 Git 忽略的 `setup-owned.local.json`（按 API 来源 / 工作区分组）；更新和复用不登记新建，独立脚本默认不记录。缺记录时自动结合当前前缀（及无前缀旧名称）、模板正文、绑定、成员 / Leader 和受管标记恢复旧资源候选，含旧名称后缀与混合配置；只同名无佐证不入选，且绝不纳入其他前缀的成员资源。历史创建 / 复用无法完全还原，预览标注 `[legacy]`，正常确认即授权这些候选 ID；确认后先保存恢复记录与指纹，再清理。未知创建结果、依据变化或无关引用仍阻塞；逐项回读并保存失败进度。/ Unified run journals pending creations and returned IDs immediately by API/workspace; updates/reuse are not creations and standalone helpers do not track by default. Missing receipts trigger legacy candidate recovery scoped to the current prefix (plus legacy unprefixed names) using templates, bindings, membership/Leader links and ownership markers, including old suffixes and mixed journals; names alone never qualify and other members' prefixes are excluded. Historical creation/reuse remains uncertain: preview marks [legacy], normal confirmation authorizes those IDs, then saves recovered records/fingerprints before deletion. Uncertain creations, changed evidence or unrelated references still block; read back and preserve per-item progress.

全部默认本地配置与状态统一在根目录 `.cache/`：连接 `config.local.json`、选择 `setup.local.json`、预检 `preflight.local.json`、创建记录 `setup-owned.local.json`、可选自定义 `squad-bootstrap.json`、`project-bindings.local.json` 与 `issue-intake/` 建单恢复。旧位置只读兼容，写入配置时迁移并核对冲突、并发和链接；活动旧建单操作阻止迁移，任务身份与进度保持不变。源码样例仍在 scripts；显式配置 / 输出路径按调用者指定。/ All default local config/state lives in root .cache/: connection config.local.json, selections setup.local.json, preflight preflight.local.json, ownership setup-owned.local.json, optional custom squad-bootstrap.json, project-bindings.local.json and intake recovery issue-intake/. Read legacy locations without writes and migrate during configuration with conflict/concurrency/link checks. Active legacy operations block migration, preserving task identity/progress. Source examples stay in scripts; explicit config/output paths follow caller choices.

本地重置删除 `.cache/` 的连接 / 环境、自定义建队、选择 / 预检及历史遗留桥接配置与旧位置残留，支持损坏 JSON；如有遗留旧桥接状态文件则转存到 `.cache/config.reset-<id>.runtime/`。保留创建记录、Issue 恢复、日志 / 历史备份、宿主 / 产品文件和原生 CLI 登录，不递归删除整个 `.cache`。父终端环境变量仍生效，下次 run 从头设置。见[中文快速上手](../../QUICK-START.md#清理设置资源与缓存) / [English quick start](../../QUICK-START.en.md#clean-setup-resources-and-caches)。/ Local reset removes .cache connection/environment, custom bootstrap, selection/preflight and any legacy bridge configuration plus legacy remnants, tolerating corrupt JSON, archiving any leftover legacy bridge state to .cache/config.reset-<id>.runtime/. Keep receipts, intake recovery, logs/backups, host/product files and native CLI login; never recursively erase .cache. Parent-terminal variables still apply and the next run starts fresh; see quick starts.

## 项目初始化与开工检查 / Project setup and readiness

独立检查时，在本仓库根目录运行 [`scripts/multica-sync/project_setup.py`](../../scripts/multica-sync/project_setup.py)，传入实际产品仓库路径（分仓各运行一次）。/ For standalone inspection, run project_setup.py with the actual product-repository path, once per repository when split.

```sh
python scripts/multica-sync/project_setup.py --repo '<PRODUCT_REPO>'                 # 只读预览 / read-only preview
python scripts/multica-sync/project_setup.py --repo '<PRODUCT_REPO>' --mode run       # 新建缺失上下文 / create missing context
python scripts/multica-sync/project_setup.py --repo '<PRODUCT_REPO>' --mode check --output json
```

| Python 参数 / Parameter | 说明 / Meaning |
| --- | --- |
| `--repo` | 必填产品仓库目录，不是本模板库 / Required product-repository directory |
| `--mode` | `dry-run` 默认只读；`run` 仅新建缺失 `MULTICA.md`；`check` 只读检查 / default preview; create missing context; read-only check |
| `--language` | `zh_CN` 默认 / `en_US`，选择生成语言 / language for generated content |
| `--output` | `text` 默认 / `json`，报告格式 / report format |
| `--layout` | 显式声明 `monorepo` / `frontend` / `backend` / `fullstack` / `other`；不凭 package.json 猜 / explicit layout; not guessed from package.json |
| `--unit-test-command` | 明确的单测命令；仅写入文本，不执行 / explicit unit-test command, recorded without execution |
| `--install-command` / `--lint-command` / `--build-command` / `--e2e-command` | 覆盖自动探测建议，仅用于新文件 / override detected suggestions for a new file |
| `--ui-test-path` / `--api-test-path` | 存在的 repo 相对目录，或 `N/A: 原因` / existing repo-relative directories or `N/A: reason` |
| `--platform` | 每个平台重复传一次，如 `--platform jira --platform confluence`；默认不选 / repeat per platform; none by default |

相对 `--repo` 按调用目录解析；模板与默认配置按脚本位置查找。/ Resolve relative repo paths from the caller; templates and default config resolve from the script location.

Python 3.11+ 使用内置 `tomllib` 校验 `pyproject.toml` 并读取真实 pytest table；旧 Python 无 TOML 解析器时保留待确认并提示显式单测命令，不根据字符串里的节标题猜测。`pytest.ini` / `setup.cfg` / `tox.ini` 的明确 pytest section 仍支持 Python 3.9+。/ Python 3.11+ validates pyproject.toml with built-in tomllib and reads the actual pytest table. Older Python leaves TOML-only detection pending and requests an explicit unit-test command, while INI pytest configuration remains supported on Python 3.9+.

**自动处理范围 / Automation:** 通过有界项目标识与配置扫描发现根目录和子项目，读取明确测试配置及真实目录；默认初始化补齐可靠事实，只问剩余必需项。保留有效声明和其他内容，未知不通过空目录、伪造命令或自动 N/A 来掩盖。独立辅助继续只读探测 / 默认独占创建，显式参数不覆盖已有文件。/ Bounded manifest/configuration discovery covers root and nested projects, explicit test configuration and real directories. Default initialization fills reliable facts and asks only remaining required fields, preserving declarations without empty-directory evidence, invented commands or inferred N/A. Standalone inspection/create-only defaults remain.

**报告与退出码 / Reports and exit codes:** 本地上下文、显式选择的平台和运行时核验分别报告；上下文区分必需缺口与 `optional_pending` 可选说明，不要求接通所有平台。`dry-run` / `run` 成功返回 0，仅代表预览或初始化成功；`check` 在未通过开工核验时返回 2；输入、读取或写入错误返回 1。实际 runtime 未在本工具中核验，总体保持 `BLOCKED`、`execution_ready=false`；不会把本地文件齐全等同于可开工。/ Context, selected platforms and runtime verification are reported separately, with required gaps and optional_pending notes distinguished; not all platforms need configuration. Successful preview / initialization exits 0; check exits 2 when readiness is unverified; invalid input or I/O errors exit 1. Actual runtimes remain unverified, with BLOCKED and execution_ready=false even if local context is complete.

平台只检查本库模板适配与 `.env.example` 中的变量名及进程变量存在性，不读取真实 `.env`，不打印值，也不联网；`UNVERIFIED` 仍需按平台文档核验。此工具不修改宿主全局技能或 Agent 参数；全部角色与接口须按[中文预检说明](../../docs/zh_CN/role-skills-architecture.md#宿主预检与必需技能) / [English preflight guide](../../docs/en_US/role-skills-architecture.md#host-preflight-and-required-skills)在实际新会话中核验。/ Platform inspection reads example variable names and checks process-variable presence only; it neither reads real .env files nor prints values or contacts servers. Connectivity remains UNVERIFIED. No global skills or Agent arguments are modified; verify every execution role and interface in actual new sessions.

**为什么有效 / Why it works:** 将项目扫描、未知事实收集与精确补齐放在同一入口，已有声明作为事实源，外部条件单独核验。**常见失败 / Common failures:** 在模板库而非产品仓库运行、输入不存在的目录或无原因的 N/A、重复/冲突字段、收集后文件被并发修改、将静态配置当成平台或隔离验证；这些情况须先完成终端校验或解决冲突，脚本不强制覆盖。/ Combine inspection, fact collection and precise completion around existing declarations, with external conditions independently verified. Invalid paths/N/A, ambiguous definitions and concurrent edits are not forced through; static metadata never proves platform or host readiness.

## 一键建队（推荐入口）/ One-shot bootstrap

子目录中的 [`launch.py`](./launch.py) 支持选择 Starter，默认并推荐 `software-development`，默认模式为 `dry-run`。以下 Python 命令从仓库根目录执行，适用于 Windows、macOS 和 Linux。/ This directory's launcher selects a Starter and defaults to the recommended `software-development` Starter with `dry-run`. Run the Python examples below from the repository root on Windows, macOS or Linux.

先运行 `python scripts/multica-login.py --workspace "your-workspace-slug"` 选择 CLI 默认工作区。`scripts/multica-sync/launch.py` 启动时通过 `multica workspace get --output json` 读取当前工作区，将同一 UUID 固定用于 Python 建队和 CLI 参数设置，不再从本地 `workspace` 或 `MULTICA_WORKSPACE` 选择目标。CLI 自身的 `MULTICA_WORKSPACE_ID` 环境变量仍按其规则优先于 profile 默认值。未配置有效工作区时会在建队前停止。/ Select the default CLI workspace with the login script first. The launcher reads the current CLI workspace once and passes the same UUID to bootstrap and argument setup, ignoring the old local workspace selector. The CLI's own workspace-ID environment override retains precedence over its profile default. An unavailable or invalid workspace stops the launcher before bootstrap.

API 认证仍通过 `MULTICA_API_TOKEN`、`MULTICA_API_URL`，或已被 Git 忽略的 `.cache/config.local.json` 提供。启动脚本可读取其中的 `api_token`，已有环境 Token 优先；Python 直接调用仍使用环境变量认证。/ Supply API connection settings through these environment variables or the git-ignored config below. The launcher reads `api_token` with environment-token precedence; direct Python calls still authenticate through environment variables.

Python 同步客户端按工作区参数选择请求头：UUID 使用 `X-Workspace-ID`，slug 使用 `X-Workspace-Slug`。将 UUID 放进 slug 请求头会导致工作区查询返回 404，即使原生 CLI 认证和工作区查询成功；修正后可重跑原命令，已有资源按名称复用。/ The Python sync client sends UUIDs in `X-Workspace-ID` and slugs in `X-Workspace-Slug`. A UUID in the slug header causes workspace lookup to return 404 even when native CLI authentication and discovery succeed; rerun the original command after the fix to reuse existing resources by name.

```json
{
  "api_token": "YOUR_API_TOKEN",
  "base_url": "https://multica.example.com"
}
```

```sh
python scripts/multica-sync/launch.py                                              # 普通开发预览 / preview regular development
python scripts/multica-sync/launch.py --starter software-development-reviewed       # 专职评审开发预览 / preview dedicated review
python scripts/multica-sync/launch.py --starter bug-fix                              # Bug 修复预览 / preview bug fixing
python scripts/multica-sync/launch.py --starter software-development-reviewed --mode run  # 实际同步 / synchronize
```

可通过 `--provider` 按 provider（`codex` / `antigravity` / `claude` / `grok` / `omp`）筛选或校验 runtime 并同步建队：/ Filter or verify the runtime by `--provider` (`codex` / `antigravity` / `claude` / `grok` / `omp`) during launcher bootstrap:

```sh
python scripts/multica-sync/launch.py --provider codex                 # 建队与参数预检查 / preview (Codex)
python scripts/multica-sync/launch.py --provider antigravity --mode run # 同步并使用 Antigravity / sync with Antigravity
```

### 各角色的模型与推理强度 / Role models and effort

Leader、Architect 和各类 Reviewer 负责技术判断及独立核验，使用较高推理强度。Designer、FrontendDev 和 BackendDev 负责设计与实现，Tester 负责独立测试，均使用高档。ProductManager、DevOps 和个人接单 Intake 使用中档。

Leader, Architect, and all Reviewers use high effort for technical decisions and independent verification. Designer, FrontendDev, BackendDev and Tester use high effort for design, implementation and independent testing. ProductManager, DevOps and personal Intake use medium effort.

| Provider | Leader / Architect / Reviewers | Designer / FrontendDev / BackendDev / Tester | ProductManager / DevOps / Intake |
| --- | --- | --- | --- |
| `codex` | `gpt-6.2-sol` · high | `gpt-6.2-sol` · high | `gpt-6.2-sol` · medium |
| `antigravity` | `gemini-4-neon-high` | `gemini-4-carbon-high` | `gemini-4-carbon-medium` |
| `claude` | `opus` · high | `sonnet` · high | `sonnet` · medium |
| `grok` | `grok-4.6` · high | `grok-4.6` · high | `grok-4.6` · medium |
| `omp` | `openai-codex/gpt-5.5` · high | `openai-codex/gpt-5.4` · high | `openai-codex/gpt-5.4` · medium |

建队通过原生 `model`、`thinking_level` 字段写入并回读。Antigravity 的模型 ID 自带推理档位，`thinking_level` 留空。OMP 预设使用 `openai-codex` 后端，运行账号需有相应模型权限。已有 Agent 在原 runtime 上保留显式模型、推理配置或自定义模型参数。跨 Provider 切换时迁移预设，遇到手工模型、推理设置或非受管参数时停止。Codex 小队沿用受管 `custom_args`；其他 Provider 默认空参数。

Bootstrap writes and verifies the native `model` and `thinking_level` fields. Antigravity carries effort in its model ID and leaves `thinking_level` empty. OMP defaults use the `openai-codex` backend and require model access through that backend. Existing Agents retain explicit model, effort, and legacy model arguments on the same runtime. Cross-provider switches replace preset values and stop on manual model, effort, or unmanaged arguments. Codex Squads retain the managed `custom_args` behavior; other providers default to empty arguments.

例外：所有 Provider 的 Tester 旧中档预设在重跑时升级为本 Provider 的高档；切换 Provider 时也识别旧预设。所有 Codex 受管角色的原生 astra 模型迁移到对应角色的 sol 预设，保留非空推理强度，空值采用角色默认值；切换到其他 Provider 则采用目标角色预设。CLI 参数若仍指定 astra 则阻塞，不静默保留或改写手工参数。预览不写入，正式执行回读验证，重复设置不重复写入；其他手工模型设置保留。

Exception: reruns upgrade legacy medium Tester presets to high effort for every provider, including provider switches. All managed Codex roles migrate native astra selections to the role-specific sol preset, retaining nonempty effort or using the role default. Switching to another provider uses its role preset. CLI arguments selecting astra block setup without silently retaining or rewriting manual arguments. Preview stays read-only, writes are verified, repeats are idempotent, and other manual model settings remain protected.

CLI 优先使用 `--cli-path` 或 `MULTICA_CLI_PATH`，否则查找 PATH；Windows 还查找 Desktop 附带 CLI。新流程不覆盖非空参数，因此不再生成参数覆盖备份；历史 `agent-args-backup-*.json` 保留并继续 Git 忽略。/ CLI lookup uses the explicit path/environment first, then PATH and the Windows Desktop bundle. Nonempty arguments are never replaced, so new overwrite backups are unnecessary; historical argument backups remain preserved and git-ignored.

`scripts/multica-sync/launch.py` 也支持 `--python-path`、`--runtime` 和 `--name-prefix`（省略时从已登录用户资料和本机 `hostname` 自动生成 `<登录用户>[<机器名>]`），统一入口会自动传递；`bootstrap_squad.py` 同样默认自动加 `<登录用户>[<机器名>]-` 前缀，并支持 `--name-prefix` 覆盖或 `--no-name-prefix` 保留配置原名。/ The launcher also accepts `--python-path`, `--runtime` and `--name-prefix` (auto-deriving `<user>[<host>]` from the logged-in profile and local hostname when omitted); unified setup forwards them. `bootstrap_squad.py` also defaults to `<user>[<host>]-` prefixing and supports `--name-prefix` or `--no-name-prefix`.

| Starter | 默认小队名 / Default squad name | 成员 / Members |
| --- | --- | --- |
| `software-development` | `DevSquad` | 9：常规角色 + 通用 Reviewer / regular roles + general Reviewer |
| `software-development-reviewed` | `DevReviewSquad` | 15：上述角色 + 6 位专职 Reviewer / above + 6 dedicated Reviewers |
| `bug-fix` | `BugfixSquad` | 5：Leader / FrontendDev / BackendDev / Tester / Reviewer |

选择 Starter 会同时切换小队指令、成员和对应技能。默认配置按上表区分小队用途；自定义的配置名称保持原样，不再自动追加 Starter 后缀。已有 Agent 按名称复用，不会因切换 Starter 重复创建。/ Selecting a Starter switches instructions, members and their skills together. Default names distinguish each workflow as above; custom names are preserved without an automatic Starter suffix. Existing agents are reused by name across Starters.

建队仅按当前完整名称创建或复用，不迁移或重命名旧小队；显式 `--cleanup` 可核验并清理旧名称后缀的资源。/ Bootstrap creates/reuses current names without migrating or renaming old Squads; explicit --cleanup may corroborate and clean resources with historical suffixes.

`scripts/multica-sync/launch.py` 使用示例配置；Python 入口也支持 `--starter`，可与自定义 `--config` 组合，配置须包含该 Starter 所需的成员定义。未传 `--starter` 时保留原配置及小队名称。/ The launcher uses the example config. Python also accepts `--starter` with a custom `--config` containing the required member definitions. Omitting `--starter` preserves the original config and squad name.

`bootstrap_squad.py` 按依赖顺序跑完 5 步，以**名称**为对齐键（已存在则更新、缺失才创建），
因此不必把任何 UUID 提交进仓库：

1. **skills** — `templates/zh_CN/skills/**/SKILL.md` → `POST /api/skills` / `PUT /api/skills/{id}`
2. **agents** — `templates/zh_CN/agents/<stem>.md` → `POST /api/agents`（需 `runtime_id`，自动探测）/ `PUT /api/agents/{id}`
3. **squad** — `POST /api/squads`（`leader_id` 必填）+ `PUT` 写入小队 instructions
4. **members** — `POST /api/squads/{id}/members`（`member_type=agent` + `role`）
5. **bindings** — `POST /api/agents/{id}/skills/add`（ensure，追加）或 `PUT /api/agents/{id}/skills`（replace，精确覆盖）

以下 Python 命令不传 `--starter` 时按配置运行：优先使用本地 `squad-bootstrap.json`，不存在时使用内置的 `squad-bootstrap.example.json`，后者已将 `software-development-reviewed` 指令与 15 人名单及对应技能配套。`scripts/multica-sync/launch.py` 默认显式选择 `software-development`，将指令与名单一起切为 9 人组合。/ Without `--starter`, Python uses the local config first, otherwise the bundled example, which pairs the reviewed workflow with 15 agents and their skills. The launcher explicitly selects regular development by default, switching both instructions and membership to 9 agents.

```powershell
cd scripts/multica-sync

$env:MULTICA_API_TOKEN = "mul_xxx"                           # 推荐；Cookie 方式见下
$env:MULTICA_API_URL   = "https://your-multica.example.com"  # 或写进 config.local.json

python bootstrap_squad.py --workspace <workspace-slug> --dry-run   # 先预览
python bootstrap_squad.py --workspace <workspace-slug>             # 再执行
```

想改角色或挂载时，复制一份配置再改：

```sh
mkdir -p ../../.cache
cp squad-bootstrap.example.json ../../.cache/squad-bootstrap.json
python bootstrap_squad.py --workspace <workspace-slug> --config ../../.cache/squad-bootstrap.json
```

常用变体 / variants：

```sh
python bootstrap_squad.py --workspace <workspace-slug> --config ../../.cache/squad-bootstrap.json --sync-skills all
python bootstrap_squad.py --workspace <workspace-slug> --starter bug-fix --dry-run
python bootstrap_squad.py --workspace <workspace-slug> --config ../../.cache/squad-bootstrap.json --bind-mode replace
python bootstrap_squad.py --workspace <workspace-slug> --config ../../.cache/squad-bootstrap.json --only tester
python bootstrap_squad.py --workspace <workspace-slug> --config ../../.cache/squad-bootstrap.json --write-mapping ../../.cache/agent-mapping.json
```

| 常用参数 | 说明 |
| --- | --- |
| `--workspace` | workspace slug 或 UUID（也可用 `MULTICA_WORKSPACE`） |
| `--config` | 引导配置，默认 `squad-bootstrap.json` |
| `--starter` | `software-development` / `software-development-reviewed` / `bug-fix`；同时选择指令和成员，不传则保持配置 / select instructions and members; omit to keep config |
| `--name-prefix` / `--no-name-prefix` | 自定义小队与全部 bots 的 `<前缀>-`；省略时从 `/api/me` 与本机 `hostname` 自动生成 `<登录用户>[<机器名>]`；`--no-name-prefix` 保留配置原名 / custom `<prefix>-` for Squad and bots; auto-derived from `/api/me` + hostname by default; `--no-name-prefix` keeps unprefixed config names |
| `--sync-skills` | `needed`（默认，仅配置引用到的）/ `all`（全部模板 skill）/ `none` |
| `--bind-mode` | `ensure`（默认，追加缺失绑定）/ `replace`（精确覆盖为该列表） |
| `--runtime` | 创建 agent 用的 runtime_id；不填则自动探测 |
| `--dry-run` | 只打印将要执行的操作，不写入 |

> 创建 agent 必须带 runtime：脚本默认取 `GET /api/runtimes?owner=me` 的第一个可用 runtime；
> 若 workspace 中无可见 runtime，用 `--runtime <runtime-id>` 显式指定。
> Creating an agent requires a runtime — pass `--runtime` when none is visible.

## 认证 / Authentication

以下环境变量示例使用 PowerShell；macOS / Linux 的 shell 可使用 `export MULTICA_API_TOKEN='YOUR_API_TOKEN'` 等对应语法。推荐的统一入口会询问并保存缺失配置，无需逐项执行这些独立配置命令。/ Environment examples below use PowerShell; POSIX shells can use `export MULTICA_API_TOKEN='YOUR_API_TOKEN'` and the corresponding syntax. Recommended unified setup collects and saves missing settings without these separate commands.

Multica CLI 登录并选择工作区：在仓库根目录运行 `python scripts/multica-login.py --workspace "your-workspace-slug"`。`--workspace` 为必填参数；登录成功后解析 slug 并切换默认工作区。/ To sign in to the Multica CLI and select a workspace, run this command from the repository root. `--workspace` is required; the workspace is switched by slug after login succeeds.

此脚本配置的是 Multica CLI；本目录的 Python 同步脚本仍按下文的环境变量或启动配置认证。/ This configures the Multica CLI; Python sync scripts authenticate using the environment variables or launcher settings described below.

**方式 A — API Token（推荐）**

```powershell
$env:MULTICA_API_TOKEN = "mul_xxx"
```

**方式 B — 浏览器 Cookie**（DevTools → 任意 Multica 请求的 Headers 复制）

```powershell
$env:MULTICA_COOKIE = "multica_auth=...; multica_logged_in=1; ..."
$env:MULTICA_CSRF   = "<x-csrf-token 或 multica_csrf cookie 的值>"
```

**地址 / Base URL** — 脚本内**不内置任何地址**，解析顺序：`--url` > `MULTICA_API_URL` > `config.local.json`

```powershell
$env:MULTICA_API_URL = "https://multica.example.com"
# 或在 config.local.json 中：{ "base_url": "https://multica.example.com", "workspace": "100" }
```

⚠️ 勿将 token / cookie / 内网地址提交 Git。`config.local.json`、`squad-bootstrap.json`、`agent-mapping.json` 已在 `.gitignore` 中。

## 跨 workspace 复制小队 / Clone a squad across workspaces

已有小队在某 workspace，想原样复制到另一个 workspace（agent / skill 不存在则创建，存在则复用并绑定）：

```sh
cd scripts/multica-sync

# 预览
python clone_squad.py --from-workspace 100 --from-squad <source-squad-uuid> --to-workspace 200 --dry-run

# 执行
python clone_squad.py --from-workspace 100 --from-squad <source-squad-uuid> --to-workspace 200

# 目标 workspace 无 runtime 时
python clone_squad.py ... --to-workspace 200 --runtime <runtime-id>

# 强制覆盖目标已有同名 skill / agent / squad 内容
python clone_squad.py ... --update-skills --update-agents --update-squad
```

| 参数 | 说明 |
| --- | --- |
| `--from-workspace` / `--from-squad` | 源 workspace slug/UUID + 源小队 UUID（小队页 URL 里 `/squads/<uuid>`） |
| `--to-workspace` | 目标 workspace slug/UUID |
| `--to-squad-name` | 目标小队名（默认与源同名） |
| `--runtime` | 目标新建 agent 用的 runtime_id；默认自动探测 |
| `--update-skills` / `--update-agents` / `--update-squad` | 同名已存在时覆盖内容（默认只复用不覆盖） |

> 复制按**名称**对齐（与 bootstrap 一致），因此重跑幂等；`--dry-run` 可先预览。
> Base URL 通过 `--url` / `MULTICA_API_URL` / `config.local.json` 提供，脚本不内置任何地址。

## 脚本说明 / Scripts

| 脚本 | 作用 |
| --- | --- |
| `bootstrap_squad.py` | **一键建队**：skills → agents → squad → members → bindings（幂等，按名称对齐） |
| `project_setup.py` | **项目初始化**：只读探测、独占创建缺失 `MULTICA.md`、报告平台 / runtime 待核验项 / inspect project, create missing context and report readiness gaps |
| `intake_setup.py` | **个人接单 bot 配置**：在目标工作区创建/更新工作区可见的 `<前缀>-Intake` 并回读权限、路由与模型参数 / provision workspace-visible `<prefix>-Intake` with read-back checks |
| `setup_wizard.py` | **统一入口**：工具 / 认证 / 目标复用、串联带前缀建队与项目初始化、本机 daemon 启动与清理；根入口 `multica-setup.py` / discovery, shared auth, prefixed bootstrap orchestration, daemon startup and cleanup |
| `setup_versions.py` | **设置版本号与快速跳过**：为 Skill、Agent、绑定、Squad、成员、Intake、Project、产品上下文与 Starter 计算确定性版本号（`v1-<hash>`），通过远端 `skill.config.multica_setup_version`、实时列表比对与 `.cache/setup-versions.local.json` 漂移检测实现幂等 early exit / deterministic per-setting versions and live early-exit comparison with drift detection |
| `clone_squad.py` | **跨 workspace 复制小队**：从源 API 拉取 agents/skills/bindings，在目标 workspace 创建/复用/绑定（幂等，按名称对齐） |
| `sync_skills.py` | `templates/zh_CN/skills/**/SKILL.md` → workspace 创建 / 覆盖 |
| `sync_agents.py` | `templates/zh_CN/agents/*.md` → `PUT /api/agents/{id}`；`--squad` 按 role 自动映射 |
| `list_squad_skills.py` | 列出小队 agent 及其已绑定 skills |
| `squad_mapping.py` | role → 模板 stem 的映射（被 `sync_agents.py` 使用） |
| `agent_args.py` | 目标 Agent 参数校验、默认值与回读 / scoped argument defaults, preservation and read-back |
| `multica_client.py` | 极简 REST 客户端（仅标准库） |
| `repo_paths.py` | 模板路径解析（`templates/zh_CN` 优先，兼容平铺布局） |

技能打包排除 `.env*`、真实 `*.local.*`、runtime 目录、依赖目录和链接文件；保留非隐藏的 `*.example` 占位模板。Git 忽略和上传过滤独立执行，不能以 Git 忽略代替上传保护。配置引用的必需技能必须可从本地模板或有效远端包解析，否则 BLOCKED 并非成功跳过。显式 `--token` 在认证校验前生效，仍推荐环境变量以避免凭据进入命令历史。/ Packaging excludes real local credentials, runtime/dependency directories and symlinks while retaining nonhidden example placeholders. Git ignore and upload filtering are separate controls. Required skills must resolve from templates or valid remote packages; missing ones block rather than succeed with SKIP. Explicit --token is applied before authentication validation; prefer environment variables to keep credentials out of shell history.

## 路径与多语言 / Paths & i18n

默认读 `templates/zh_CN`，可切换：

```powershell
$env:MULTICA_TEMPLATE_LANG = "en_US"            # 读 templates/en_US
$env:MULTICA_TEMPLATES_DIR = "templates/zh_CN"  # 或显式指定
```

配置里的 `instructions_file` 支持三种写法：绝对路径、`templates/...`、或相对模板根
（如 `squad/software-development/squad.md`）。
