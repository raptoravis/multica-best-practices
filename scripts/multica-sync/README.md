# Multica 模板同步 / Multica template sync

首次使用推荐先读[脚本快速上手](../../quick-start.md)：通过统一入口完成配置，按需启用桥接。/ Start with the [quick start](../../quick-start.en.md) to configure through the unified entry point and optionally enable bridging.

可选自动化：把本仓库 `templates/zh_CN` 下的 **skills / agents / squad** 推送到你的 Multica workspace。
Python 3.9+，**仅标准库**，全部操作**幂等**。
Optional automation that pushes this repo's templates to your Multica workspace — Python 3.9+, stdlib only, fully idempotent.

维护者验证首次配置、缓存重跑和 macOS 行为时，使用[统一入口验证](../../docs/zh_CN/onboarding-validation.md)中的手动工作流与隔离终端验收程序；普通使用者仍只运行根目录入口。/ Maintainers can use the manual workflow and isolated terminal harness in [unified-entry validation](../../docs/en_US/onboarding-validation.md); normal onboarding still uses only the root entry.

> 只想手动复制粘贴？直接用 [`templates/zh_CN/squad/software-development`](../../templates/zh_CN/squad/software-development) 即可，不必用脚本。
> Prefer copy-paste? Skip this folder — the starters work on their own.

**技能与流程预检 / Skill and workflow preflight**：小队任务仅调用 `multica-*` skills，边界同步到 Squad 与全部成员。默认宿主预检只读，保留所有现有技能、Codex 配置和 Agent 参数；不因技能存在而失败。分别报告绑定、边界与实际任务证据，缺必需技能或有高优先级流程冲突时仍 BLOCKED。独立 launcher 的显式 `--agent codex` 是原有参数修改功能，不属于只读预检，也不会自动启用。见[中文检查](../../docs/zh_CN/role-skills-architecture.md#小队流程隔离) / [English checks](../../docs/en_US/role-skills-architecture.md#workflow-isolation)。/ Squad tasks invoke only multica-* skills, declared in Squad and every member Instructions. Default host preflight preserves all skills, Codex configuration and Agent arguments. Availability is not failure; required-skill gaps or higher-priority workflow conflicts remain BLOCKED. The launcher's explicit legacy argument option is separate and never enabled implicitly.

跨工作区执行推荐 [`scripts/multica-bridge/bridge.py interface-setup`](../../scripts/multica-bridge/bridge.py)（默认只读 `dry-run`，`--setup-mode run` 创建/复用受管接口 Agent 并保存 v2 配置），再用 [`scripts/multica-bridge/bridge.py`](../../scripts/multica-bridge/bridge.py) 预览或运行。先在个人区建立开发和修复 Squad；共用 [`starter_names.py`](./starter_names.py) 解析名称。接口 Agent 持有父镜像、分诊唯一子任务到允许的 Squad；选定子任务与父任务均 done 且接口 Agent 有公开摘要才回传完成，保留 G0/G4、独立评审和 in_review。旧 `scripts/multica-bridge/bridge.py setup` 保留 v1 固定 Squad / 显式 `--agent`，不自动迁移。参见[中文指南](../../docs/zh_CN/workspace-bridge.md)。/ Prefer interface setup (read-only by default; run creates/reuses an owned interface agent and saves v2 config), then preview/run the bridge. Bootstrap both Squads first and share naming logic. The fixed interface owns the parent and routes one child; completion requires both done and an explicit interface summary, with normal gates retained. Legacy setup retains v1 modes without migration. See the [English guide](../../docs/en_US/workspace-bridge.md).

## 统一初始化 / Unified setup

推荐从仓库根目录使用 [`multica-setup.py`](../../multica-setup.py)，把环境发现、认证、目标选择、建队、产品初始化与可选桥接串起来。/ Use the root entry point to combine discovery, authentication, target selection, bootstrap, project context and optional bridging.

运行 `python multica-setup.py --help`（或 `uv run multica-setup.py --help`）可查看每个参数的含义、有效缺省行为、完整命令示例及交互字段参考。缺省值按实际生效方式解释：例如 `--mode` 固定默认 `dry-run`，而 Starter / 语言 / 桥接选择优先复用缓存，首次分别使用 `software-development` / `zh_CN` / 关闭桥接；不会将解析器内部的 `None` 当作用户缺省值。帮助不读取凭据或本地选择。/ Help explains every option, effective defaults, full commands and interactive fields without reading credentials or saved selections. Fixed mode defaults differ from cached Starter/language/bridge fallbacks; internal parser None values are not presented as user defaults.

```sh
python multica-setup.py                                      # 只读 / read-only
python multica-setup.py --mode run                # 首次配置 / first setup
python multica-setup.py --mode run --bridge        # 双队 + 共享区接口 / both Squads + shared interface
python multica-setup.py --mode run                             # 复用选择 / reuse selections
python multica-setup.py --mode status
python multica-setup.py --mode start
python multica-setup.py --mode stop
python multica-setup.py --issue '<TEAM-ISSUE-ID>'               # 接入预览 / opt-in preview
python multica-setup.py --mode opt-in --issue '<TEAM-ISSUE-ID>'   # 明确接入 / explicit opt-in
```

| 参数 / Parameter | 行为 / Behavior |
| --- | --- |
| `--mode` | 默认 `dry-run` 只读；`run` 初始化；`status/start/stop` 仅生命周期；`opt-in` 仅接入指定团队任务 / default read-only preview; setup; lifecycle only; explicit task enrollment |
| `--output-lang` | `chs` 默认中文，`en` 英文；仅控制当次终端及帮助，不从模板缓存推断，不保存为下次默认值 / default Chinese chs or English en; per-run output/help, independent of template cache |
| 终端交互 / Terminal input | `run` 自动扫描并补齐可靠事实，只问仍无法确定的必需项和缺少的账号 / 目标选择；完整上下文重跑零提问，Token 隐藏输入 / run fills reliable facts and asks only unresolved required facts or missing account/target selections; complete context repeats without questions, with masked Token input |
| `--repo` | 每个仓库重复传一次 `--repo`，省略时复用缓存或终端输入 / repeat once per product path; reuse cache or prompt when omitted |
| `--workspace` / `--team-workspace` | 准确名称、slug 或完整 UUID；只选择一次，后续固定 UUID / exact selectors; validated and pinned IDs thereafter |
| `--runtime` | 准确名称或 UUID；不唯一时用交互菜单选择，之后复用 / exact runtime selector, numbered choice for ambiguity, cached reuse |
| `--starter` | `software-development` 默认且推荐，或显式 `software-development-reviewed` / default regular development or explicit dedicated review |
| `--bridge` | 配置共享区桥接接口；省略复用已保存选择；`--no-bridge` 明确关闭本次配置中的桥接。两队始终安装 / configure the shared workspace interface; reuse saved choice when omitted; explicit false opts out of bridging. Both Squads always install |
| `--api-url` | 显式 API 地址优先于环境与本地配置；自建无需改 JSON / explicit API URL overrides environment/local config |
| `--cli-path` / `--python-path` | 覆盖 CLI 路径或 Python 解释器；默认复用当前解释器，不使用旧缓存中的解释器路径 / explicit CLI/interpreter overrides; current interpreter by default, not a cached executable |
| `--language` | 省略时复用缓存，首次 `zh_CN`；仅用于模板与上下文，终端语言另用 output-lang / reuse cached template/context language, fresh default zh_CN; output language is separate |
| `--agent codex` | 显式请求原 launcher 的工作区 Codex 参数设置；接口创建前处理；不会自动启用 / explicit workspace-wide Codex argument option, processed before interface provisioning |
| `--start-daemon` / `--start-bridge` | 仅显式启动；不注册开机任务；`--mode start` 无服务开关时启动已有桥接 / start only on request, no boot registration; start mode defaults to existing bridge |
| `--issue` | 用已有桥接配置预览 / 接入指定活动任务 / preview or enroll an active task against fixed bridge config |

默认项目初始化为“发现项目与配置 → 补齐可靠事实 → 只问剩余必需项”。有界扫描不限定 frontend/backend 名称，跳过依赖、构建产物和链接；保留有效声明，只填占位项。候选有歧义时不擅自选择一个子项目或测试范围。完整上下文重跑不问，无新事实时字节不变。无终端记录真实缺口，认证 / 目标仍须具备；预览不写入、不提问。/ Default setup discovers projects/configuration, fills reliable facts and asks only unresolved required fields. Bounded discovery is not limited to frontend/backend names and excludes dependencies, build artifacts and links. Preserve declarations and fill placeholders only; do not silently choose one component/test scope when ambiguous. Complete context repeats without questions and stays byte-identical without new facts. Headless runs report real gaps; preview never writes or prompts.

补齐已直接接入 `python multica-setup.py --mode run`，无需额外开关。编号问题使用项目用途与测试责任等业务语言；明确暂缓才保留待确认，自定义项才要求具体输入。仅在用户确认不适用时写带原因的 `N/A`；缺少文件不自动 N/A，单测命令不伪造、不在初始化执行。高级可选字段不加入默认问答。/ Completion is integrated into normal run mode without an extra switch. Ask numbered business questions about purpose/test responsibility; explicit deferral preserves unknowns and only custom choices need exact input. Record reasoned N/A only after confirmation; never infer it from missing files or invent/execute tests during setup. Advanced optional fields stay outside default questions.

认证以实际只读 API 查询为准：原生 `auth status` 即使凭据过期也可能返回 0，不能把退出码当作有效登录证据。原生 CLI 3 对应认证 / 权限拒绝；入口会显示失败操作、类别及下一步，初始工作区发现阶段可隐藏重输 Token；身份和选择建立后认证失败会停止以重新验证。其他错误分别分类，原始 HTTP、Agent / MCP 记录保持隐藏。新凭据仅在验证和正常 preflight 完成后安全保存；只读 / 无终端 / 取消路径不改原配置，也不重置 CLI profile。/ Validate authentication with a real read-only API query: auth status can exit0 for expired credentials. Native exit3 indicates auth/permission rejection. Initial workspace discovery supports masked replacement; auth failures after identity/selection stop for fresh validation with operation/category/remedy diagnostics; other failure types stay distinct and raw HTTP/Agent/MCP records remain hidden. Persist explicit validated replacements only after preflight; preview/headless/cancel paths preserve settings and CLI profiles.

初始化可完成而执行仍因待确认项目事实 `BLOCKED`；`STATIC_OK` 只描述必要元信息齐全，不代表命令已运行、CI 已接通或角色宿主已通过验证。建议项目标识和分支约定也不证明既有 CI / 部署映射。所有仓库方案在写入前收集，取消、并发修改、冲突及不安全路径继续保留原数据并停止。/ Initialization may finish while pending project facts keep execution BLOCKED. STATIC_OK concerns required metadata only, not executed commands, connected CI or verified hosts. Suggested IDs/conventions are not verified deployment mappings. Gather choices before writes and preserve cancellation/race/conflict/path guards.

同一个 API Token 通过子进程环境同时提供给 CLI 与 Python，无需重复浏览器登录或把 Token 传入 argv。`run` 检测到终端时自动隐藏输入缺失的 Token，保存前验证本地文件未被跟踪且被 Git 忽略；地址与已有字段保留，环境变量优先。非终端环境缺少配置时退出，不等待输入。API 设置在 `scripts/multica-sync/config.local.json`，非凭据选择在 `scripts/multica-sync/setup.local.json`，均只留本机。损坏配置不自动清空，身份失效不自动换目标，默认不修改调用者环境、PATH 或 CLI 默认区。/ Share one Token through child environments, without repeated browser login or credential argv. Terminal run automatically prompts for a missing Token; unattended runs exit instead of waiting. Verify ignore/tracking before persistence. Keep API settings and nonsecret selections in the two local files; preserve corrupt data and stale identities rather than resetting or retargeting. Caller environment, PATH and CLI default remain unchanged.

选择缓存会在连接与目标预检完成、项目上下文和连接设置保存后、Starter 建队前写入；之后建队或桥接接口失败，重跑仍复用仓库、工作区、runtime 和选项，不重复选择。尚未解决的必需项目事实仍按默认流程询问，完整上下文则零提问。每次重新核验目标，失效时停止而非换目标；缓存不代表初始化成功。旧版失败时未写入的选择须再选一次。/ Save validated selections after connection/target preflight and context/connection persistence, before Starter bootstrap. Later failures retain repos, workspaces, runtime and options without repeated selection. Unresolved required project facts still prompt; complete context does not. Revalidate targets without retargeting; cache does not prove setup success. Choices never saved by an older failed run must be selected once again.

统一入口始终安装所选开发队（默认 DevSquad；reviewed 为 DevReviewSquad）与 BugfixSquad，与桥接开关无关；独立 `launch.py` 仍每次选择一个 Starter。成功后按当前桥接与显式服务启动选项，给出桥接配置、daemon/桥接启动、指定任务 opt-in 和状态命令；默认不启动服务、不接入任务。窄终端中的命令也保持单行。/ The unified entry always installs the selected development Squad (DevSquad by default, DevReviewSquad for reviewed) and BugfixSquad regardless of bridging; standalone launch still selects one Starter per invocation. Success prints bridge configuration, daemon/bridge startup, task opt-in and status commands according to current bridge and explicit startup choices. No service or task starts by default; commands stay on one line even in narrow terminals.

初始化成功不代表开工核验通过：项目草稿仍可能有必需待补项；平台连通性、daemon 是否监视目标区、模型授权与每个角色实际技能隔离仍为待核验。`StartDaemon` 只说明启动进程，不能由 running/online 推断真实执行能力；保留 G0/G4 和独立评审。完整过程与自动化边界见[中文快速上手](../../quick-start.md) / [English quick start](../../quick-start.en.md)。/ Initialization does not establish readiness. Context gaps, platform connectivity, daemon workspace monitoring, model authentication and per-role isolation need actual verification. Starting a process or seeing online does not prove execution capability; preserve normal gates.

宿主预检自动核对所选工作区 / runtime / daemon 的准确身份、所选小队角色的必需技能与边界，并请求 runtime 用户级技能清单。区分清单完成、不支持、失败与超时；其覆盖不含仓库、插件、内置技能或实际任务全量证据。预检保留全部技能、日常 Codex 配置和 Agent 参数，不调用开关、不启动或切换服务。G0 等待实现前人工确认范围；G4 在交付后人工验收。/ Host preflight checks exact workspace/runtime/daemon identities, selected-role skills/boundaries and runtime user-skill inventory. Distinguish completion, unsupported, failure and timeout; inventory excludes repository/plugin/bundled/actual-task coverage. Preserve every skill, daily Codex configuration and Agent arguments; send no toggles and start/switch no services. G0 is human scope approval before implementation; G4 is human acceptance after delivery.

结果保存到 Git 忽略的 `scripts/multica-sync/preflight.local.json`，仅含受控状态、计数和身份指纹，不保存原始 Agent、HTTP、宿主配置或凭据。预览不写报告，也不新建 inventory 请求；实际任务尚未观测时如实保留缺口。/ Save controlled statuses, counts and identity fingerprints in the git-ignored preflight.local.json, never raw Agent/HTTP/host configuration or credentials. Preview writes no report and creates no inventory request; unobserved actual tasks remain explicit evidence gaps.

`status/stop` 仅本地操作，不加载 API 凭据；`start` 复用已运行桥接。接入任务只接受未指派或已属于配置成员、处于 todo/in_progress 的团队任务；先核验配置成员和身份，再按需创建/复用标签、用 --no-start 指派，最后添加标签并回读，不改状态、不抢任务。远端调用无事务，失败报告已有完成阶段，不自动回滚或删状态。/ Status and stop stay local; start reuses a running bridge. Opt-in validates configured membership and active task ownership, ensures the label, assigns without starting, and labels last with read-back. No status changes or task stealing; completed stages remain on partial failure.

为什么有效：统一入口只串联已经存在的脚本，固定一次选择并复用；常见失败是缺少工具或授权 runtime、过期 Token、歧义/失效身份、自定义参数冲突与旧版路由配置。预览不会为这些情况偷偷安装、登录或换目标。/ Why it works: compose existing scripts around one validated selection. Common failures are missing tools or authorized runtimes, expired Tokens, ambiguous/stale identities, custom argument conflicts and legacy routes; preview never installs, logs in or silently changes targets.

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

**报告与退出码 / Reports and exit codes:** 本地上下文、显式选择的平台和宿主隔离分别报告；上下文区分必需缺口与 `optional_pending` 可选说明，不要求接通所有平台。`dry-run` / `run` 成功返回 0，仅代表预览或初始化成功；`check` 在未通过开工核验时返回 2；输入、读取或写入错误返回 1。实际 runtime 未在本工具中核验，总体保持 `BLOCKED`、`execution_ready=false`；不会把本地文件齐全等同于可开工。/ Context, selected platforms and host isolation are reported separately, with required gaps and optional_pending notes distinguished; not all platforms need configuration. Successful preview / initialization exits 0; check exits 2 when readiness is unverified; invalid input or I/O errors exit 1. Actual runtimes remain unverified, with BLOCKED and execution_ready=false even if local context is complete.

平台只检查本库模板适配与 `.env.example` 中的变量名及进程变量存在性，不读取真实 `.env`，不打印值，也不联网；`UNVERIFIED` 仍需按平台文档核验。此工具不修改宿主全局技能或 Agent 参数；全部角色与接口须按[中文隔离要求](../../docs/zh_CN/role-skills-architecture.md#小队流程隔离) / [English isolation requirements](../../docs/en_US/role-skills-architecture.md#workflow-isolation)在实际新会话中核验。/ Platform inspection reads example variable names and checks process-variable presence only; it neither reads real .env files nor prints values or contacts servers. Connectivity remains UNVERIFIED. No global skills or Agent arguments are modified; verify every execution role and interface in actual new sessions.

**为什么有效 / Why it works:** 将项目扫描、未知事实收集与精确补齐放在同一入口，已有声明作为事实源，外部条件单独核验。**常见失败 / Common failures:** 在模板库而非产品仓库运行、输入不存在的目录或无原因的 N/A、重复/冲突字段、收集后文件被并发修改、将静态配置当成平台或隔离验证；这些情况须先完成终端校验或解决冲突，脚本不强制覆盖。/ Combine inspection, fact collection and precise completion around existing declarations, with external conditions independently verified. Invalid paths/N/A, ambiguous definitions and concurrent edits are not forced through; static metadata never proves platform or host readiness.

## 一键建队（推荐入口）/ One-shot bootstrap

子目录中的 [`launch.py`](./launch.py) 支持选择 Starter，默认并推荐 `software-development`，默认模式为 `dry-run`。以下 Python 命令从仓库根目录执行，适用于 Windows、macOS 和 Linux。/ This directory's launcher selects a Starter and defaults to the recommended `software-development` Starter with `dry-run`. Run the Python examples below from the repository root on Windows, macOS or Linux.

先运行 `python scripts/multica-login.py --workspace "your-workspace-slug"` 选择 CLI 默认工作区。`scripts/multica-sync/launch.py` 启动时通过 `multica workspace get --output json` 读取当前工作区，将同一 UUID 固定用于 Python 建队和 CLI 参数设置，不再从本地 `workspace` 或 `MULTICA_WORKSPACE` 选择目标。CLI 自身的 `MULTICA_WORKSPACE_ID` 环境变量仍按其规则优先于 profile 默认值。未配置有效工作区时会在建队前停止。/ Select the default CLI workspace with the login script first. The launcher reads the current CLI workspace once and passes the same UUID to bootstrap and argument setup, ignoring the old local workspace selector. The CLI's own workspace-ID environment override retains precedence over its profile default. An unavailable or invalid workspace stops the launcher before bootstrap.

API 认证仍通过 `MULTICA_API_TOKEN`、`MULTICA_API_URL`，或已被 Git 忽略的 `scripts/multica-sync/config.local.json` 提供。启动脚本可读取其中的 `api_token`，已有环境 Token 优先；Python 直接调用仍使用环境变量认证。/ Supply API connection settings through these environment variables or the git-ignored config below. The launcher reads `api_token` with environment-token precedence; direct Python calls still authenticate through environment variables.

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

使用 Codex 时可增加 `--agent codex`：/ For Codex, add `--agent codex`:

```sh
python scripts/multica-sync/launch.py --agent codex           # 建队与参数预检查 / preview
python scripts/multica-sync/launch.py --agent codex --mode run # 同步后设置参数 / sync and configure
```

启动脚本使用相同的 API 地址、Token 和工作区配置，在建队成功后为该工作区中使用 Codex runtime 的 Agent 设置 `-c sandbox_mode="danger-full-access" -c approval_policy="never"`；Instructions 带 `MULTICA_BRIDGE_INTERFACE_V1` 标记的接口自动跳过并保留已有参数。其他 runtime 不修改；省略 `--agent` 时只建队。默认 `dry-run` 只预检查现有 Agent；`--mode run` 才备份、更新和回读验证，新建 Agent 在此时一起处理；全部被跳过时不写空备份。其他不同的非空参数会中止，避免覆盖。/ The launcher uses the same connection and workspace, then configures Codex-runtime agents while skipping marked owned interfaces and preserving their arguments. Other runtimes remain unchanged. Dry-run preflights; run backs up, updates and verifies eligible agents, without empty backups when all are skipped. Other conflicting nonempty arguments stop the update.

CLI 优先使用 `--cli-path` 或 `MULTICA_CLI_PATH`，否则查找 PATH；Windows 还查找 Desktop 附带 CLI。备份写入 `scripts/multica-sync/agent-args-backup-*.json`，已被 Git 忽略。/ CLI lookup uses the explicit path or environment setting first, then PATH and, on Windows, the Desktop bundle. Argument backups are git-ignored in the sync directory.

`scripts/multica-sync/launch.py` 也支持 `--python-path` 选择 Python 可执行文件和 `--runtime` 显式传递 runtime ID，统一入口会自动传递两者；省略时保留原有默认行为。/ The launcher also accepts PythonPath and Runtime overrides; unified setup forwards both, while omission preserves existing defaults.

| Starter | 默认小队名 / Default squad name | 成员 / Members |
| --- | --- | --- |
| `software-development` | `DevSquad [software-development]` | 9：常规角色 + 通用 Reviewer / regular roles + general Reviewer |
| `software-development-reviewed` | `DevReviewSquad [software-development-reviewed]` | 15：上述角色 + 6 位专职 Reviewer / above + 6 dedicated Reviewers |
| `bug-fix` | `BugfixSquad [bug-fix]` | 5：Leader / FrontendDev / BackendDev / Tester / Reviewer |

选择 Starter 会同时切换小队指令、成员和对应技能。默认配置按上表区分小队用途；自定义的配置名称仍使用 `<配置的小队名> [<starter>]`。已有 Agent 按名称复用，不会因切换 Starter 重复创建。/ Selecting a Starter switches instructions, members and their skills together. Default names distinguish each workflow as above; custom names retain the `<configured squad name> [<starter>]` format. Existing agents are reused by name across Starters.

仅按当前完整名称创建或复用小队；不识别、迁移、重命名或删除旧名称的小队。/ Create or reuse squads by their current full names only; legacy names are not matched, migrated, renamed or deleted.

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
cp squad-bootstrap.example.json squad-bootstrap.json
python bootstrap_squad.py --workspace <workspace-slug> --config squad-bootstrap.json
```

常用变体 / variants：

```sh
python bootstrap_squad.py --workspace <workspace-slug> --config squad-bootstrap.json --sync-skills all
python bootstrap_squad.py --workspace <workspace-slug> --starter bug-fix --dry-run
python bootstrap_squad.py --workspace <workspace-slug> --config squad-bootstrap.json --bind-mode replace
python bootstrap_squad.py --workspace <workspace-slug> --config squad-bootstrap.json --only tester
python bootstrap_squad.py --workspace <workspace-slug> --config squad-bootstrap.json --write-mapping agent-mapping.json
```

| 常用参数 | 说明 |
| --- | --- |
| `--workspace` | workspace slug 或 UUID（也可用 `MULTICA_WORKSPACE`） |
| `--config` | 引导配置，默认 `squad-bootstrap.json` |
| `--starter` | `software-development` / `software-development-reviewed` / `bug-fix`；同时选择指令和成员，不传则保持配置 / select instructions and members; omit to keep config |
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
| `setup_wizard.py` | **统一入口**：工具 / 认证 / 目标复用、串联初始化、生命周期与明确的任务接入；根入口 `multica-setup.py` / discovery, shared auth, orchestration, lifecycle and task opt-in |
| `clone_squad.py` | **跨 workspace 复制小队**：从源 API 拉取 agents/skills/bindings，在目标 workspace 创建/复用/绑定（幂等，按名称对齐） |
| `sync_skills.py` | `templates/zh_CN/skills/**/SKILL.md` → workspace 创建 / 覆盖 |
| `sync_agents.py` | `templates/zh_CN/agents/*.md` → `PUT /api/agents/{id}`；`--squad` 按 role 自动映射 |
| `list_squad_skills.py` | 列出小队 agent 及其已绑定 skills |
| `squad_mapping.py` | role → 模板 stem 的映射（被 `sync_agents.py` 使用） |
| `multica_client.py` | 极简 REST 客户端（仅标准库） |
| `repo_paths.py` | 模板路径解析（`templates/zh_CN` 优先，兼容平铺布局） |

## 路径与多语言 / Paths & i18n

默认读 `templates/zh_CN`，可切换：

```powershell
$env:MULTICA_TEMPLATE_LANG = "en_US"            # 读 templates/en_US
$env:MULTICA_TEMPLATES_DIR = "templates/zh_CN"  # 或显式指定
```

配置里的 `instructions_file` 支持三种写法：绝对路径、`templates/...`、或相对模板根
（如 `squad/software-development/squad.md`）。
