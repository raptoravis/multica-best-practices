# Multica 模板同步 / Multica template sync

可选自动化：把本仓库 `templates/zh_CN` 下的 **skills / agents / squad** 推送到你的 Multica workspace。
Python 3.9+，**仅标准库**，全部操作**幂等**。
Optional automation that pushes this repo's templates to your Multica workspace — Python 3.9+, stdlib only, fully idempotent.

> 只想手动复制粘贴？直接用 [`templates/zh_CN/squad/software-development`](../../templates/zh_CN/squad/software-development) 即可，不必用脚本。
> Prefer copy-paste? Skip this folder — the starters work on their own.

## 一键建队（推荐入口）/ One-shot bootstrap

仓库根目录的 [`launch.ps1`](../../launch.ps1) 支持选择 Starter，默认 `software-development` 和 `dry-run`。/ The root launcher selects a Starter and defaults to `software-development` with `dry-run`.

先运行 `.\multica-login.ps1 -wks-slug "your-workspace-slug"` 选择 CLI 默认工作区。`launch.ps1` 启动时通过 `multica workspace get --output json` 读取当前工作区，将同一 UUID 固定用于 Python 建队和 CLI 参数设置，不再从本地 `workspace` 或 `MULTICA_WORKSPACE` 选择目标。CLI 自身的 `MULTICA_WORKSPACE_ID` 环境变量仍按其规则优先于 profile 默认值。未配置有效工作区时会在建队前停止。/ Select the default CLI workspace with the login script first. The launcher reads the current CLI workspace once and passes the same UUID to bootstrap and argument setup, ignoring the old local workspace selector. The CLI's own workspace-ID environment override retains precedence over its profile default. An unavailable or invalid workspace stops the launcher before bootstrap.

API 认证仍通过 `MULTICA_API_TOKEN`、`MULTICA_API_URL`，或已被 Git 忽略的 `scripts/multica-sync/config.local.json` 提供。启动脚本可读取其中的 `api_token`，已有环境 Token 优先；Python 直接调用仍使用环境变量认证。/ Supply API connection settings through these environment variables or the git-ignored config below. The launcher reads `api_token` with environment-token precedence; direct Python calls still authenticate through environment variables.

```json
{
  "api_token": "YOUR_API_TOKEN",
  "base_url": "https://multica.example.com"
}
```

```powershell
.\launch.ps1                                              # 普通开发预览 / preview regular development
.\launch.ps1 -Starter software-development-reviewed       # 专职评审开发预览 / preview dedicated review
.\launch.ps1 -Starter bug-fix                              # Bug 修复预览 / preview bug fixing
.\launch.ps1 -Starter software-development-reviewed -Mode run  # 实际同步 / synchronize
```

使用 Codex 时可增加 `-agent codex`（此分支需要 PowerShell 7.3+）：/ For Codex, add `-agent codex` (requires PowerShell 7.3+):

```powershell
pwsh .\launch.ps1 -Starter software-development-reviewed -agent codex           # 建队与参数预检查 / preview
pwsh .\launch.ps1 -Starter software-development-reviewed -agent codex -Mode run # 同步后设置参数 / sync and configure
```

启动脚本使用相同的 API 地址、Token 和工作区配置，在建队成功后为该工作区中使用 Codex runtime 的 Agent 设置 `-c sandbox_mode="danger-full-access" -c approval_policy="never"`。其他 runtime 不修改；省略 `-agent` 或传其他值时只建队。默认 `dry-run` 只预检查现有 Agent；`-Mode run` 才备份、更新和回读验证，新建 Agent 在此时一起处理。已有不同的非空参数会中止，避免覆盖。/ The launcher uses the same API connection and workspace as bootstrap, then configures only agents bound to Codex runtimes after bootstrap succeeds. Other runtimes remain unchanged; omitting `-agent` or using another value only bootstraps. Dry-run preflights existing agents; run mode backs up, updates and verifies arguments, including newly created agents. Conflicting existing arguments stop the update.

CLI 优先使用 `-CliPath` 或 `MULTICA_CLI_PATH`，否则查找 PATH 与 Desktop 附带的 CLI。备份写入 `scripts/multica-sync/agent-args-backup-*.json`，已被 Git 忽略。/ CLI lookup uses the explicit path or environment setting first, then PATH and the Desktop bundle. Argument backups are git-ignored in the sync directory.

| Starter | 默认小队名 / Default squad name | 成员 / Members |
| --- | --- | --- |
| `software-development` | `软件开发小队 [software-development]` | 9：常规角色 + 通用 Reviewer / regular roles + general Reviewer |
| `software-development-reviewed` | `软件开发评审小队 [software-development-reviewed]` | 15：上述角色 + 6 位专职 Reviewer / above + 6 dedicated Reviewers |
| `bug-fix` | `修复小队 [bug-fix]` | 5：Leader / FrontendDev / BackendDev / Tester / Reviewer |

选择 Starter 会同时切换小队指令、成员和对应技能。默认配置按上表区分小队用途；自定义的配置名称仍使用 `<配置的小队名> [<starter>]`。已有 Agent 按名称复用，不会因切换 Starter 重复创建。/ Selecting a Starter switches instructions, members and their skills together. Default names distinguish each workflow as above; custom names retain the `<configured squad name> [<starter>]` format. Existing agents are reused by name across Starters.

仅按当前完整名称创建或复用小队；不识别、迁移、重命名或删除旧名称的小队。/ Create or reuse squads by their current full names only; legacy names are not matched, migrated, renamed or deleted.

`launch.ps1` 使用示例配置；Python 入口也支持 `--starter`，可与自定义 `--config` 组合，配置须包含该 Starter 所需的成员定义。未传 `--starter` 时保留原配置及小队名称。/ The launcher uses the example config. Python also accepts `--starter` with a custom `--config` containing the required member definitions. Omitting `--starter` preserves the original config and squad name.

`bootstrap_squad.py` 按依赖顺序跑完 5 步，以**名称**为对齐键（已存在则更新、缺失才创建），
因此不必把任何 UUID 提交进仓库：

1. **skills** — `templates/zh_CN/skills/**/SKILL.md` → `POST /api/skills` / `PUT /api/skills/{id}`
2. **agents** — `templates/zh_CN/agents/<stem>.md` → `POST /api/agents`（需 `runtime_id`，自动探测）/ `PUT /api/agents/{id}`
3. **squad** — `POST /api/squads`（`leader_id` 必填）+ `PUT` 写入小队 instructions
4. **members** — `POST /api/squads/{id}/members`（`member_type=agent` + `role`）
5. **bindings** — `POST /api/agents/{id}/skills/add`（ensure，追加）或 `PUT /api/agents/{id}/skills`（replace，精确覆盖）

以下 Python 命令不传 `--starter` 时按配置运行：优先使用本地 `squad-bootstrap.json`，不存在时使用内置的 `squad-bootstrap.example.json`，后者已将 `software-development-reviewed` 指令与 15 人名单及对应技能配套。根目录 `launch.ps1` 默认显式选择 `software-development`，将指令与名单一起切为 9 人组合。/ Without `--starter`, Python uses the local config first, otherwise the bundled example, which pairs the reviewed workflow with 15 agents and their skills. The root launcher explicitly selects regular development by default, switching both instructions and membership to 9 agents.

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

Multica CLI 登录并选择工作区：在仓库根目录运行 `.\multica-login.ps1 -wks-slug "your-workspace-slug"`。`-wks-slug` 为必填参数；登录成功后解析 slug 并切换默认工作区。/ To sign in to the Multica CLI and select a workspace, run this command from the repository root. `-wks-slug` is required; the workspace is switched by slug after login succeeds.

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
