# Multica 模板同步 / Multica template sync

首次使用推荐先读[脚本快速上手](../../quick-start.md)：通过统一入口完成配置，按需启用桥接。/ Start with the [quick start](../../quick-start.en.md) to configure through the unified entry point and optionally enable bridging.

可选自动化：把本仓库 `templates/zh_CN` 下的 **skills / agents / squad** 推送到你的 Multica workspace。
Python 3.9+，**仅标准库**，全部操作**幂等**。
Optional automation that pushes this repo's templates to your Multica workspace — Python 3.9+, stdlib only, fully idempotent.

> 只想手动复制粘贴？直接用 [`templates/zh_CN/squad/software-development`](../../templates/zh_CN/squad/software-development) 即可，不必用脚本。
> Prefer copy-paste? Skip this folder — the starters work on their own.

**技能隔离 / Skill isolation**：小队任务仅使用 `multica-*` skills。须同步 Squad 及全部成员 Instructions，并核验实际宿主只启用所需 `multica-*` skills；未验证则 BLOCKED。默认 `ensure` 增量绑定不会清除已有其他 skills，`replace` 也只替换平台绑定，不隔离宿主全局技能。`scripts/multica-sync/launch.ps1 -agent codex` 当前只配置 sandbox / approval 参数，不会限制本地技能清单。见[中文隔离检查](../../docs/zh_CN/role-skills-architecture.md#小队流程隔离)。/ Squad tasks use only `multica-*` skills. Synchronize Squad and all member Instructions and verify host isolation before execution. Binding replacement affects platform bindings only, not host-level skills; the Codex launcher configures sandbox / approval arguments, not local skill isolation. Stay BLOCKED until verified; see the [English checks](../../docs/en_US/role-skills-architecture.md#workflow-isolation).

跨工作区执行推荐 [`scripts/multica-bridge/multica-interface-setup.ps1`](../../scripts/multica-bridge/multica-interface-setup.ps1)（默认只读 `dry-run`，`-Mode run` 创建/复用受管接口 Agent 并保存 v2 配置），再用 [`scripts/multica-bridge/multica-bridge.ps1`](../../scripts/multica-bridge/multica-bridge.ps1) 预览或运行。先在个人区建立开发和修复 Squad；共用 [`starter_names.py`](./starter_names.py) 解析名称。接口 Agent 持有父镜像、分诊唯一子任务到允许的 Squad；选定子任务与父任务均 done 且接口 Agent 有公开摘要才回传完成，保留 G0/G4、独立评审和 in_review。旧 `scripts/multica-bridge/multica-bridge-setup.ps1` 保留 v1 固定 Squad / 显式 `-Agent`，不自动迁移。参见[中文指南](../../docs/zh_CN/workspace-bridge.md)。/ Prefer interface setup (read-only by default; run creates/reuses an owned interface agent and saves v2 config), then preview/run the bridge. Bootstrap both Squads first and share naming logic. The fixed interface owns the parent and routes one child; completion requires both done and an explicit interface summary, with normal gates retained. Legacy setup retains v1 modes without migration. See the [English guide](../../docs/en_US/workspace-bridge.md).

## 统一初始化 / Unified setup

推荐从仓库根目录使用 [`multica-setup.ps1`](../../multica-setup.ps1)，把环境发现、认证、目标选择、建队、产品初始化与可选桥接串起来。/ Use the root entry point to combine discovery, authentication, target selection, bootstrap, project context and optional bridging.

```powershell
.\multica-setup.ps1                                      # 只读 / read-only
.\multica-setup.ps1 -Mode run                # 首次配置 / first setup
.\multica-setup.ps1 -Mode run -Bridge        # 含双队与接口 / both Squads + interface
.\multica-setup.ps1 -Mode run                             # 复用选择 / reuse selections
.\multica-setup.ps1 -Mode status
.\multica-setup.ps1 -Mode start
.\multica-setup.ps1 -Mode stop
.\multica-setup.ps1 -Issue '<TEAM-ISSUE-ID>'               # 接入预览 / opt-in preview
.\multica-setup.ps1 -Mode opt-in -Issue '<TEAM-ISSUE-ID>'   # 明确接入 / explicit opt-in
```

| 参数 / Parameter | 行为 / Behavior |
| --- | --- |
| `-Mode` | 默认 `dry-run` 只读；`run` 初始化；`status/start/stop` 仅生命周期；`opt-in` 仅接入指定团队任务 / default read-only preview; setup; lifecycle only; explicit task enrollment |
| 终端交互 / Terminal input | `run` 在终端中自动询问缺失信息，Token 隐藏输入；非终端环境与预览不提问，无需交互参数 / run automatically prompts in a terminal; unattended environments and previews never prompt; no interaction switch |
| `-Repo` | PowerShell 字符串数组，省略时复用缓存或交互输入 / product paths, reused from cache or prompted once |
| `-Workspace` / `-TeamWorkspace` | 准确名称、slug 或完整 UUID；只选择一次，后续固定 UUID / exact selectors; validated and pinned IDs thereafter |
| `-Runtime` | 准确名称或 UUID；不唯一时用交互菜单选择，之后复用 / exact runtime selector, numbered choice for ambiguity, cached reuse |
| `-Starter` | `software-development` 默认且推荐，或显式 `software-development-reviewed` / default regular development or explicit dedicated review |
| `-Bridge` | 自动建开发与修复两队并配置接口；省略复用已保存选择；`-Bridge:$false` 明确关闭本次配置中的桥接 / both Squads and interface; reuse saved choice when omitted; explicit false opts out |
| `-ApiUrl` | 显式 API 地址优先于环境与本地配置；自建无需改 JSON / explicit API URL overrides environment/local config |
| `-CliPath` / `-PythonPath` | 覆盖自动发现；支持已有 Desktop CLI 及 Python / python3 / py -3 / executable discovery overrides |
| `-Language` | `zh_CN` 默认或 `en_US`，用于本次模板同步与上下文 / template and context language |
| `-Agent codex` | 显式请求原 launcher 的工作区 Codex 参数设置；接口创建前处理；不会自动启用 / explicit workspace-wide Codex argument option, processed before interface provisioning |
| `-StartDaemon` / `-StartBridge` | 仅显式启动；不注册开机任务；`-Mode start` 无服务开关时启动已有桥接 / start only on request, no boot registration; start mode defaults to existing bridge |
| `-Issue` | 用已有桥接配置预览 / 接入指定活动任务 / preview or enroll an active task against fixed bridge config |

同一个 API Token 通过子进程环境同时提供给 CLI 与 Python，无需重复浏览器登录或把 Token 传入 argv。`run` 检测到终端时自动隐藏输入缺失的 Token，保存前验证本地文件未被跟踪且被 Git 忽略；地址与已有字段保留，环境变量优先。非终端环境缺少配置时退出，不等待输入。API 设置在 `scripts/multica-sync/config.local.json`，非凭据选择在 `scripts/multica-sync/setup.local.json`，均只留本机。损坏配置不自动清空，身份失效不自动换目标，默认不修改调用者环境、PATH 或 CLI 默认区。/ Share one Token through child environments, without repeated browser login or credential argv. Terminal run automatically prompts for a missing Token; unattended runs exit instead of waiting. Verify ignore/tracking before persistence. Keep API settings and nonsecret selections in the two local files; preserve corrupt data and stale identities rather than resetting or retargeting. Caller environment, PATH and CLI default remain unchanged.

初始化成功不代表开工核验通过：项目草稿仍可能有必需待补项；平台连通性、daemon 是否监视目标区、模型授权与每个角色实际技能隔离仍为待核验。`StartDaemon` 只说明启动进程，不能由 running/online 推断真实执行能力；保留 G0/G4 和独立评审。完整过程与自动化边界见[中文快速上手](../../quick-start.md) / [English quick start](../../quick-start.en.md)。/ Initialization does not establish readiness. Context gaps, platform connectivity, daemon workspace monitoring, model authentication and per-role isolation need actual verification. Starting a process or seeing online does not prove execution capability; preserve normal gates.

`status/stop` 仅本地操作，不加载 API 凭据；`start` 复用已运行桥接。接入任务只接受未指派或已属于配置成员、处于 todo/in_progress 的团队任务；先核验配置成员和身份，再按需创建/复用标签、用 --no-start 指派，最后添加标签并回读，不改状态、不抢任务。远端调用无事务，失败报告已有完成阶段，不自动回滚或删状态。/ Status and stop stay local; start reuses a running bridge. Opt-in validates configured membership and active task ownership, ensures the label, assigns without starting, and labels last with read-back. No status changes or task stealing; completed stages remain on partial failure.

为什么有效：统一入口只串联已经存在的脚本，固定一次选择并复用；常见失败是缺少工具或授权 runtime、过期 Token、歧义/失效身份、自定义参数冲突与旧版路由配置。预览不会为这些情况偷偷安装、登录或换目标。/ Why it works: compose existing scripts around one validated selection. Common failures are missing tools or authorized runtimes, expired Tokens, ambiguous/stale identities, custom argument conflicts and legacy routes; preview never installs, logs in or silently changes targets.

## 项目初始化与开工检查 / Project setup and readiness

建队后，在本仓库根目录运行 [`scripts/multica-sync/multica-project-setup.ps1`](../../scripts/multica-sync/multica-project-setup.ps1)，传入实际产品仓库路径（分仓各运行一次）。/ After bootstrap, run the root entry point with the actual product-repository path, once per repository when split.

```powershell
.\scripts\multica-sync\multica-project-setup.ps1 -Repo '<PRODUCT_REPO>'                 # 只读预览 / read-only preview
.\scripts\multica-sync\multica-project-setup.ps1 -Repo '<PRODUCT_REPO>' -Mode run       # 新建缺失上下文 / create missing context
.\scripts\multica-sync\multica-project-setup.ps1 -Repo '<PRODUCT_REPO>' -Mode check -Output json
```

Python 等价入口（相对 Repo 按调用目录解析，模板按脚本位置查找）：/ Equivalent Python entry point (relative Repo resolves from the caller's directory; templates resolve from the script location):

```powershell
python scripts/multica-sync/project_setup.py --repo '<PRODUCT_REPO>' --mode dry-run
python scripts/multica-sync/project_setup.py --repo '<PRODUCT_REPO>' --mode run --language en_US
```

| PowerShell 参数 / Parameter | 说明 / Meaning |
| --- | --- |
| `-Repo` | 必填产品仓库目录，不是本模板库 / Required product-repository directory |
| `-Mode` | `dry-run` 默认只读；`run` 仅新建缺失 `MULTICA.md`；`check` 只读检查 / default preview; create missing context; read-only check |
| `-Language` | `zh_CN` 默认 / `en_US`，选择生成语言 / language for generated content |
| `-Output` | `text` 默认 / `json`，报告格式 / report format |
| `-Layout` | 显式声明 `monorepo` / `frontend` / `backend` / `fullstack` / `other`；不凭 package.json 猜 / explicit layout; not guessed from package.json |
| `-UnitTestCommand` | 明确的单测命令；仅写入文本，不执行 / explicit unit-test command, recorded without execution |
| `-InstallCommand` / `-LintCommand` / `-BuildCommand` / `-E2ECommand` | 覆盖自动探测建议，仅用于新文件 / override detected suggestions for a new file |
| `-UiTestPath` / `-ApiTestPath` | 存在的 repo 相对目录，或 `N/A: 原因` / existing repo-relative directories or `N/A: reason` |
| `-Platforms` | 按需选择 `jira,confluence,jenkins,apifox,figma,knowledge-base`；默认不选 / select required platforms only; none by default |
| `-PythonPath` | 默认 `python`，可指定 Python 3.9+ 可执行文件 / defaults to python; accepts an executable path |

Python 使用对应 kebab-case 参数（如 `--unit-test-command`），平台逐个传 `--platform jira --platform confluence`。/ Python uses corresponding kebab-case options; repeat `--platform` for each platform.

Python 3.11+ 使用内置 `tomllib` 校验 `pyproject.toml` 并读取真实 pytest table；旧 Python 无 TOML 解析器时保留待确认并提示显式单测命令，不根据字符串里的节标题猜测。`pytest.ini` / `setup.cfg` / `tox.ini` 的明确 pytest section 仍支持 Python 3.9+。/ Python 3.11+ validates pyproject.toml with built-in tomllib and reads the actual pytest table. Older Python leaves TOML-only detection pending and requests an explicit unit-test command, while INI pytest configuration remains supported on Python 3.9+.

**自动处理范围 / Automation:** 静态读取根 `package.json` 的 scripts 与包管理器/锁文件、明确 pytest 配置和存在的测试目录；生成基于双语模板的上下文草稿。只建议命令，不安装、不执行仓库代码。多锁文件、缺失命令或不确定布局均报告 `PENDING`，不会把不存在的测试目录填成事实。`run` 使用独占创建，重复运行保持已有 `MULTICA.md` 字节不变；已有文件须按报告人工补齐，命令参数不覆盖它。/ Inspect root package scripts, package-manager/lockfile evidence, explicit pytest config and existing test directories; create a bilingual-template-based draft without installing or executing repository code. Unknowns remain PENDING. Exclusive creation preserves existing files byte-for-byte, including repeat runs; fill existing context manually from the report.

**报告与退出码 / Reports and exit codes:** 本地上下文、显式选择的平台和宿主隔离分别报告；上下文区分必需缺口与 `optional_pending` 可选说明，不要求接通所有平台。`dry-run` / `run` 成功返回 0，仅代表预览或初始化成功；`check` 在未通过开工核验时返回 2；输入、读取或写入错误返回 1。实际 runtime 未在本工具中核验，总体保持 `BLOCKED`、`execution_ready=false`；不会把本地文件齐全等同于可开工。/ Context, selected platforms and host isolation are reported separately, with required gaps and optional_pending notes distinguished; not all platforms need configuration. Successful preview / initialization exits 0; check exits 2 when readiness is unverified; invalid input or I/O errors exit 1. Actual runtimes remain unverified, with BLOCKED and execution_ready=false even if local context is complete.

平台只检查本库模板适配与 `.env.example` 中的变量名及进程变量存在性，不读取真实 `.env`，不打印值，也不联网；`UNVERIFIED` 仍需按平台文档核验。此工具不修改宿主全局技能或 Agent 参数；全部角色与接口须按[中文隔离要求](../../docs/zh_CN/role-skills-architecture.md#小队流程隔离) / [English isolation requirements](../../docs/en_US/role-skills-architecture.md#workflow-isolation)在实际新会话中核验。/ Platform inspection reads example variable names and checks process-variable presence only; it neither reads real .env files nor prints values or contacts servers. Connectivity remains UNVERIFIED. No global skills or Agent arguments are modified; verify every execution role and interface in actual new sessions.

**为什么有效 / Why it works:** 将可重复的项目扫描与上下文生成交给脚本，把无法从本机证明的外部条件单独报告。**常见失败 / Common failures:** 在模板库而非产品仓库运行、把 tests 目录误当 pytest 配置、把示例路径当事实、参数未更新已有文件、将静态报告当成平台或隔离验证；按报告修正来源，再核验真实执行环境。/ Automate repeatable inspection and context creation, while reporting external conditions separately. Common errors are targeting this template library, treating a tests folder as pytest configuration, trusting example paths, expecting overrides to replace existing context, or treating static checks as live validation.

## 一键建队（推荐入口）/ One-shot bootstrap

子目录中的 [`launch.ps1`](./launch.ps1) 支持选择 Starter，默认并推荐 `software-development`，默认模式为 `dry-run`。以下 PowerShell 命令仍从仓库根目录执行。/ This directory's launcher selects a Starter and defaults to the recommended `software-development` Starter with `dry-run`. Run the PowerShell examples below from the repository root.

先运行 `.\scripts\multica-login.ps1 -wks-slug "your-workspace-slug"` 选择 CLI 默认工作区。`scripts/multica-sync/launch.ps1` 启动时通过 `multica workspace get --output json` 读取当前工作区，将同一 UUID 固定用于 Python 建队和 CLI 参数设置，不再从本地 `workspace` 或 `MULTICA_WORKSPACE` 选择目标。CLI 自身的 `MULTICA_WORKSPACE_ID` 环境变量仍按其规则优先于 profile 默认值。未配置有效工作区时会在建队前停止。/ Select the default CLI workspace with the login script first. The launcher reads the current CLI workspace once and passes the same UUID to bootstrap and argument setup, ignoring the old local workspace selector. The CLI's own workspace-ID environment override retains precedence over its profile default. An unavailable or invalid workspace stops the launcher before bootstrap.

API 认证仍通过 `MULTICA_API_TOKEN`、`MULTICA_API_URL`，或已被 Git 忽略的 `scripts/multica-sync/config.local.json` 提供。启动脚本可读取其中的 `api_token`，已有环境 Token 优先；Python 直接调用仍使用环境变量认证。/ Supply API connection settings through these environment variables or the git-ignored config below. The launcher reads `api_token` with environment-token precedence; direct Python calls still authenticate through environment variables.

```json
{
  "api_token": "YOUR_API_TOKEN",
  "base_url": "https://multica.example.com"
}
```

```powershell
.\scripts\multica-sync\launch.ps1                                              # 普通开发预览 / preview regular development
.\scripts\multica-sync\launch.ps1 -Starter software-development-reviewed       # 专职评审开发预览 / preview dedicated review
.\scripts\multica-sync\launch.ps1 -Starter bug-fix                              # Bug 修复预览 / preview bug fixing
.\scripts\multica-sync\launch.ps1 -Starter software-development-reviewed -Mode run  # 实际同步 / synchronize
```

使用 Codex 时可增加 `-agent codex`（此分支需要 PowerShell 7.3+）：/ For Codex, add `-agent codex` (requires PowerShell 7.3+):

```powershell
pwsh .\scripts\multica-sync\launch.ps1 -agent codex           # 建队与参数预检查 / preview
pwsh .\scripts\multica-sync\launch.ps1 -agent codex -Mode run # 同步后设置参数 / sync and configure
```

启动脚本使用相同的 API 地址、Token 和工作区配置，在建队成功后为该工作区中使用 Codex runtime 的 Agent 设置 `-c sandbox_mode="danger-full-access" -c approval_policy="never"`；Instructions 带 `MULTICA_BRIDGE_INTERFACE_V1` 标记的接口自动跳过并保留已有参数。其他 runtime 不修改；省略 `-agent` 或传其他值时只建队。默认 `dry-run` 只预检查现有 Agent；`-Mode run` 才备份、更新和回读验证，新建 Agent 在此时一起处理；全部被跳过时不写空备份。其他不同的非空参数会中止，避免覆盖。/ The launcher uses the same connection and workspace, then configures Codex-runtime agents while skipping marked owned interfaces and preserving their arguments. Other runtimes remain unchanged. Dry-run preflights; run backs up, updates and verifies eligible agents, without empty backups when all are skipped. Other conflicting nonempty arguments stop the update.

CLI 优先使用 `-CliPath` 或 `MULTICA_CLI_PATH`，否则查找 PATH 与 Desktop 附带的 CLI。备份写入 `scripts/multica-sync/agent-args-backup-*.json`，已被 Git 忽略。/ CLI lookup uses the explicit path or environment setting first, then PATH and the Desktop bundle. Argument backups are git-ignored in the sync directory.

`scripts/multica-sync/launch.ps1` 也支持 `-PythonPath` 选择 Python 可执行文件和 `-Runtime` 显式传递 runtime ID，统一入口会自动传递两者；省略时保留原有默认行为。/ The launcher also accepts PythonPath and Runtime overrides; unified setup forwards both, while omission preserves existing defaults.

| Starter | 默认小队名 / Default squad name | 成员 / Members |
| --- | --- | --- |
| `software-development` | `DevSquad [software-development]` | 9：常规角色 + 通用 Reviewer / regular roles + general Reviewer |
| `software-development-reviewed` | `DevReviewSquad [software-development-reviewed]` | 15：上述角色 + 6 位专职 Reviewer / above + 6 dedicated Reviewers |
| `bug-fix` | `BugfixSquad [bug-fix]` | 5：Leader / FrontendDev / BackendDev / Tester / Reviewer |

选择 Starter 会同时切换小队指令、成员和对应技能。默认配置按上表区分小队用途；自定义的配置名称仍使用 `<配置的小队名> [<starter>]`。已有 Agent 按名称复用，不会因切换 Starter 重复创建。/ Selecting a Starter switches instructions, members and their skills together. Default names distinguish each workflow as above; custom names retain the `<configured squad name> [<starter>]` format. Existing agents are reused by name across Starters.

仅按当前完整名称创建或复用小队；不识别、迁移、重命名或删除旧名称的小队。/ Create or reuse squads by their current full names only; legacy names are not matched, migrated, renamed or deleted.

`scripts/multica-sync/launch.ps1` 使用示例配置；Python 入口也支持 `--starter`，可与自定义 `--config` 组合，配置须包含该 Starter 所需的成员定义。未传 `--starter` 时保留原配置及小队名称。/ The launcher uses the example config. Python also accepts `--starter` with a custom `--config` containing the required member definitions. Omitting `--starter` preserves the original config and squad name.

`bootstrap_squad.py` 按依赖顺序跑完 5 步，以**名称**为对齐键（已存在则更新、缺失才创建），
因此不必把任何 UUID 提交进仓库：

1. **skills** — `templates/zh_CN/skills/**/SKILL.md` → `POST /api/skills` / `PUT /api/skills/{id}`
2. **agents** — `templates/zh_CN/agents/<stem>.md` → `POST /api/agents`（需 `runtime_id`，自动探测）/ `PUT /api/agents/{id}`
3. **squad** — `POST /api/squads`（`leader_id` 必填）+ `PUT` 写入小队 instructions
4. **members** — `POST /api/squads/{id}/members`（`member_type=agent` + `role`）
5. **bindings** — `POST /api/agents/{id}/skills/add`（ensure，追加）或 `PUT /api/agents/{id}/skills`（replace，精确覆盖）

以下 Python 命令不传 `--starter` 时按配置运行：优先使用本地 `squad-bootstrap.json`，不存在时使用内置的 `squad-bootstrap.example.json`，后者已将 `software-development-reviewed` 指令与 15 人名单及对应技能配套。`scripts/multica-sync/launch.ps1` 默认显式选择 `software-development`，将指令与名单一起切为 9 人组合。/ Without `--starter`, Python uses the local config first, otherwise the bundled example, which pairs the reviewed workflow with 15 agents and their skills. The launcher explicitly selects regular development by default, switching both instructions and membership to 9 agents.

```powershell
cd scripts/multica-sync

$env:MULTICA_API_TOKEN = "mul_xxx"                           # 推荐；Cookie 方式见下
$env:MULTICA_API_URL   = "https://your-multica.example.com"  # 或写进 config.local.json

python bootstrap_squad.py --workspace <workspace-slug> --dry-run   # 先预览
python bootstrap_squad.py --workspace <workspace-slug>             # 再执行
```

想改角色或挂载时，复制一份配置再改：

```powershell
cp squad-bootstrap.example.json squad-bootstrap.json
python bootstrap_squad.py --workspace <workspace-slug> --config squad-bootstrap.json
```

常用变体 / variants：

```powershell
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

Multica CLI 登录并选择工作区：在仓库根目录运行 `.\scripts\multica-login.ps1 -wks-slug "your-workspace-slug"`。`-wks-slug` 为必填参数；登录成功后解析 slug 并切换默认工作区。/ To sign in to the Multica CLI and select a workspace, run this command from the repository root. `-wks-slug` is required; the workspace is switched by slug after login succeeds.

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

```powershell
cd scripts/multica-sync

# 预览
python clone_squad.py `
  --from-workspace 100 `
  --from-squad <source-squad-uuid> `
  --to-workspace 200 `
  --dry-run

# 执行
python clone_squad.py `
  --from-workspace 100 `
  --from-squad <source-squad-uuid> `
  --to-workspace 200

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
| `project_setup.py` | **项目初始化**：只读探测、独占创建缺失 `MULTICA.md`、报告平台 / runtime 待核验项；辅助入口 `scripts/multica-sync/multica-project-setup.ps1` / inspect project, create missing context and report readiness gaps |
| `setup_wizard.py` | **统一入口**：工具 / 认证 / 目标复用、串联初始化、生命周期与明确的任务接入；根入口 `multica-setup.ps1` / discovery, shared auth, orchestration, lifecycle and task opt-in |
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
