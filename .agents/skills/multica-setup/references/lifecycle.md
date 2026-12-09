# 桥接启动与任务接入 / Bridge startup and task enrollment

仅在需要给出安装后的下一步、用户要求启动服务 / 接入任务，或出现 `not logged in` 时读取。以当前[快速上手](../../../../QUICK-START.md) / [English quick start](../../../../QUICK-START.en.md) 和入口 `--help` 为准。提供下一步命令不等于执行授权；本次只要求初始化时，不启动后台、不登录其他 profile、不接入任务。

Read this when giving post-installation next steps, starting services/enrolling tasks at the user's request, or diagnosing `not logged in`. Follow the current quick start and entry-point help linked above. Providing commands does not authorize execution: initialization alone does not authorize service startup, login to another profile or task enrollment.

## 设置完成后的日常交付 / Post-setup daily handoff

设置成功后，不能只说“安装完成”或泛列桥接命令。先说明实际模式与安装的小队名，再给出最少日常步骤：独立模式保持已授权 runtime 在线，在同区创建 / 分配任务，无需桥接和 opt-in；关联模式保持个人区 runtime 在线，按需启动桥接、每条团队任务单独 opt-in，并在团队源 Issue 继续沟通。`--mode run` 仅用于模板或产品事实更新，不是每日启动命令。

After successful setup, do not stop at “installation complete” or a generic bridge command list. State the actual mode/Squads and minimal daily steps: independent mode keeps the authenticated runtime online and creates/assigns tasks in the same workspace without bridge/opt-in. Linked mode keeps the private runtime online, starts bridging as needed, enrolls each team task and continues discussion on the team source. Run mode synchronizes changed templates/product facts; it is not a daily startup command.

| 场景 / Scenario | 命令 / Command |
| --- | --- |
| 关联模式，桥接停止 / Linked mode, stopped bridge | `python multica-setup.py --mode start --start-bridge` |
| 每条新团队任务 / Each new team task | `python multica-setup.py --mode opt-in --issue APP-123` |
| 查看桥接 / Inspect bridge | `python multica-setup.py --mode status` |
| 立即请求同步（桥接须运行）/ Request immediate sync (running bridge) | `python multica-setup.py --mode flush` |
| 暂停桥接接单 / Pause bridging | `python multica-setup.py --mode stop` |
| 独立模式，仅需另启原生 daemon / Independent mode, separate native daemon needed | `python multica-setup.py --mode start --start-daemon` |
| 只读检查 / Read-only inspection | `python multica-setup.py --mode dry-run` |
| 更新模板 / 产品事实 / Update templates/product facts | `python multica-setup.py --mode run` |

命令在模板库根目录执行，`APP-123` 换为真实任务 key / UUID；英文终端可加 `--output-lang en`。已在运行的服务不必每个任务重启，重启电脑后按实际状态恢复。停止桥接不会停止 runtime 或取消已派发任务；`status` 只证明桥接进程状态。原生 daemon 仅为可选分支，先核对下方原生登录与模型授权；已有 Desktop / daemon runtime 时优先复用。完整说明见[中文日常使用](../../../../QUICK-START.md#设置完成后日常怎么用) / [English daily use](../../../../QUICK-START.en.md#after-setup-daily-use)。

Run from the template-library root, replace APP-123 with the real task key/UUID and add --output-lang en for English output. Leave running services alone and resume them as needed after reboot. Bridge stop does not stop runtimes or cancel dispatched tasks; status proves only bridge process state. The separate native daemon is optional and requires the native login/model authorization below; prefer an existing Desktop/daemon runtime. See the linked daily guides.

## 关联选择的后续动作 / Follow up on the association choice

以下桥接配置步骤仍由宿主在对话中引导：用 `--mode discover` 查询候选，在对话内确定团队区，再给设置命令附加 `--non-interactive` 和已核验的 repo / workspace / runtime / team-workspace selector 后自行执行，不将完整设置菜单交给用户。缺认证只交付 `--mode auth`，保留相同 API / CLI 参数。

The host also guides the bridge configuration below in chat: query candidates with `--mode discover`, resolve the team workspace in chat, then execute setup with `--non-interactive` and validated repo/workspace/runtime/team-workspace selectors. Do not hand users full setup menus. For missing authentication, hand off only `--mode auth`, retaining matching API/CLI arguments.

初始化后的“现在关联”答复仅授权配置团队区到当前个人执行区的桥接，不同时授权启动服务、原生登录或任务 opt-in。保留已有仓库、个人区和 runtime 选择；发现并核对不同于个人区的团队来源工作区，再通过 `--mode run --bridge` 配置。已有固定路线不悄悄改派，用户若要更换须明确指出目标并处理原映射。配置完成后报告实际关联的两区和服务状态，按需询问下一步，不自动启动。

The post-initialization “Associate now” answer authorizes team-to-current-private bridge configuration only, not service startup, native login or task opt-in. Preserve existing repository, private-workspace and runtime selections; discover and validate a team source workspace distinct from the private one, then configure through `--mode run --bridge`. Do not silently retarget fixed routes; a requested change needs an explicit target and handling of the existing mapping. Report the actual workspace pair and service state afterward, asking about a next step when needed rather than starting services automatically.

此处“关联工作区”是跨工作区桥接，不是 `MULTICA.md` 的 `related_repos`（关联产品仓库）字段；不要为关联工作区改写该字段。用户暂不关联时保留现状，未知事实仍按原规则报告。

Workspace association here means cross-workspace bridging, not the `MULTICA.md` `related_repos` field for linked product repositories; do not rewrite that field to associate workspaces. Preserve the existing state when the user defers and report unknown facts under the usual rules.

## 先区分认证范围 / Distinguish authentication scopes

| 范围 / Scope | 能证明什么 / What it establishes | 仍需核实 / Still verify |
| --- | --- | --- |
| 初始化 API Token / Setup API Token | 所选 API 的连接与工作区权限 / Access to the selected API and workspace | 不会写入原生 CLI 登录 profile / Does not save native CLI-profile login |
| 原生 CLI profile 登录 / Saved native CLI-profile login | 当前原生 daemon 启动所需的已保存登录 / Saved login required by the current native daemon | API / profile 必须匹配；环境凭据不能替代 / Matching API/profile; environment credentials are not a substitute |
| 模型 runtime 授权 / Model runtime authorization | 选中 runtime 的模型账号授权 / Model account authorization for the selected runtime | 目标工作区可见性、监视范围与真实执行记录 / Target workspace visibility, watch scope and actual execution records |

只处理当前缺失的一项；不要因原生 daemon 未登录而要求用户重建双队、重填产品上下文或重置初始化 API Token。原生登录会保存 Multica CLI profile，不能把它当只读预检自动执行；保留日常 Codex / Antigravity 配置。

Address only the missing prerequisite. Native daemon login failure does not require recreating Squads, repeating product context or resetting setup API credentials. Native login saves the Multica CLI profile, so do not perform it automatically as read-only preflight; preserve daily Codex/Antigravity configuration.

## 按已有 runtime 选择启动方式 / Choose startup for the existing runtime

命令在模板库根目录执行，使用实际解释器、CLI 和当前 shell 的引用方式。复用已选语言与服务来源；英文终端可附加 `--output-lang en`。

Run from the template repository root with the actual interpreter/CLI and shell quoting. Preserve the selected language and service endpoint; append `--output-lang en` for English terminal output.

1. 需要共享区接单且桥接尚未配置时，先运行 `python multica-setup.py --mode run --bridge`，复用已选双队，并选择与个人执行区不同的团队来源工作区。已有桥接先核对状态与固定路线，不重复配置或悄悄改派。
2. 确认选定 Desktop / daemon runtime 已授权、可见且监视目标工作区后，仅启动桥接：

```sh
python multica-setup.py --mode start --start-bridge
```

1. If shared-workspace intake is needed and bridging is unconfigured, run `python multica-setup.py --mode run --bridge`, reuse the selected Squads and choose a team source workspace distinct from the private execution workspace. For existing bridging, inspect status and fixed routes rather than reconfiguring or silently rerouting.
2. Once the selected Desktop/daemon runtime is authorized, visible and watching the target workspace, start only the bridge using the command above.

只有用户需要另启本机原生 CLI daemon 时才采用双服务启动。若对应 CLI profile 尚未登录，先让用户在本机交互式终端对匹配 API 完成以下登录；`--token` 是启用隐藏输入的开关，后面不追加 Token 值。使用已发现的同一原生 CLI 和 profile，不把初始化凭据直接复制到 profile 文件，也不在聊天或命令日志中传递秘密。

Start both services only when the user needs a separate local native CLI daemon. If the matching CLI profile is not logged in, have the user complete the following login for the matching API in a local interactive terminal. `--token` enables masked input; do not append a Token value. Use the same discovered native CLI/profile rather than copying setup credentials into profile files or exposing secrets in chat/command logs.

```sh
multica --server-url '<API_URL>' login --token
```

原生登录完成后再执行已授权的启动；不要把此登录当模型账号授权：

After native login, perform the authorized startup; this login does not authorize the model account:

```sh
python multica-setup.py --mode start --start-daemon --start-bridge
```

如果只是原生登录缺失，保留已完成的初始化并修复对应前提；已有可用目标 runtime 时可改用仅启动桥接的分支。进程已运行只证明进程状态，不证明工作区监视或模型执行通过。

For missing native login, preserve completed initialization and resolve that prerequisite; an existing usable target runtime allows the bridge-only branch. A running process establishes process state, not workspace monitoring or successful model execution.

## 接入指定任务并复核 / Enroll a named task and verify

用户明确给出要接入的共享区任务后，使用真实 Issue key / UUID 替换占位符；每个任务分别显式 opt-in。保留任务状态，不额外调用启动模型的命令：

After the user names a shared task to enroll, substitute its actual Issue key/UUID. Each task requires explicit opt-in. Preserve task status and do not add model-start commands:

```sh
python multica-setup.py --mode opt-in --issue '<TEAM-ISSUE-ID>'
python multica-setup.py --mode status
```

opt-in 按当前配置设置接单 Agent 或成员/标签，不直接启动模型；后台创建/恢复唯一一张个人区镜像 Issue，先交给 `PrivateIntake` 调用便携 `multica-create-issue` 原位整理模板后再分配固定小队，无接口父镜像或执行子任务。`status` 不证明实际执行通过；查看同一任务中的产出、明确 PASS 的独立核验及有效 G0/G4 引用（默认放行或高风险/不确定时的人类确认）。需要人类确认时可在共享源或该个人任务确认，不重复跨区验收。缺证、身份/范围变化和未完成均不得冒充成功，也不强制启动模型绕过阻塞。

Opt-in sets the configured intake Agent or member/label without directly starting a model. Background code creates/recovers one private mirror Issue and routes it first to `PrivateIntake` (which invokes portable `multica-create-issue` to format the template in place before assigning the fixed Squad), without interface parents or child tasks. Status is not execution proof: inspect actual production, explicit independent PASS and valid G0/G4 references (auto-pass or human confirmation when escalated) on the same Issue. When human confirmation is required, humans may confirm on the source or that private Issue without duplicate cross-workspace acceptance. Missing evidence, changed identity/scope and unfinished work never count as success or justify forced model startup.

## 可选 Agent 接单 / Optional Agent intake

新桥接 Agent 接单默认开启且需要 --bridge；优先保留缓存/旧桥接选择，--agent-intake 可显式开启，--no-agent-intake 可显式关闭。开启时共享区创建/复用“用户名[机器名]接单”。活动任务直接指派即可，无需 hand-off；外部任务留共享区人工流转，不接入个人区桥接。CLI opt-in 在此模式只以 --no-start 指派并回读，不添加标签；仍只转配置成员回复，G0/G4 不变。重复设置复用资源；切换须先停桥接且无未完成映射。--no-agent-intake 保留入口历史，cleanup 按归属记录清理关联共享入口。

Agent intake defaults on for new unified bridges and requires --bridge, preserving saved/legacy choices. Explicit --agent-intake / --no-agent-intake overrides the preference. When enabled it creates/reuses `<username>[<hostname>]接单` in the shared workspace. Assign active Issues without hand-off; external tasks stay shared for manual status updates without bridge enrollment. CLI opt-in assigns with --no-start/read-back and adds no label. Configured-member replies and G0/G4 stay unchanged. Repeats reuse resources; transitions require stopped bridging and no pending maps. --no-agent-intake preserves history; explicit cleanup handles associated owned shared entries.

机器名取设置宿主的 `socket.gethostname()`。已有桥接的旧 `用户名接单Agent` 仅按配置中保存的 ID 在停止桥接后原地改名，同时更新归属回执，保留任务映射；预览不写入。名称冲突或其他机器名称停止处理，全新设置不接管未关联旧入口。

Use `socket.gethostname()` on the setup host. For an existing stopped bridge, rename the legacy `username接单Agent` only by its saved ID, updating ownership receipts and preserving task mappings. Preview is read-only; name conflicts and other-machine names block changes, and fresh setups leave unlinked legacy entries alone.

### 更换个人区 / provider 重配接单 Agent 排障 / Troubleshooting shared intake Agent replacement

已配置单任务桥接时切换 provider（如 Codex ↔ Antigravity）：先 `--mode stop` 停止桥接，再执行 `--mode run --bridge --provider <新provider>`（或用 `--mode bridge-config --intake-runtime <新runtime> --apply` 单独切换共享区接单 runtime），入口会**原地更新**个人区小队、`PrivateIntake` 与活动中的共享区 `<用户名>[<机器名>]接单` 的 `runtime_id`（并按需清理或补齐受管 `custom_args`），保留既有 Agent ID 与任务映射，无需归档重建或 `--cleancache`。

切换新个人执行区或新建单任务桥接（无现存 `bridge.local.json`）时，若团队区已存在同名的受管 `<用户名>[<机器名>]接单`（归属当前成员、带 `MULTICA_BRIDGE_INTAKE` 标记）：

1. **同名受管接单 Agent 仍处于活动状态（未归档）**：在核验其权限（`public_to` 工作区）且无非受管 `custom_args` 后，**直接原地更新其 `--runtime-id` 与 `--instructions` 并复用原 ID**，不再先归档重建。
2. **同名受管接单 Agent 已被归档**：Multica 原生 CLI 对 Agent 仅提供 `archive` / `restore`，没有永久 `delete` 命令，且归档后的 Agent 在服务端仍占用原名称唯一约束（重建同名会报 `Request conflict: an agent named "..." already exists`）。`single-setup --setup-mode run` 会在核验其归属当前成员且带 `MULTICA_BRIDGE_INTAKE` 标记后，**自动将该已归档 Agent 改名为 `<原名>-archived-<id前8位>`** 以释放名称，再创建新的 `<用户名>[<机器名>]接单`；`dry-run` 保持只读不写入。若同名 Agent 不归当前成员、不含受管标记、含非受管 `custom_args` 或已有现存 `bridge.local.json` 发生意外漂移，仍拒绝覆盖并停止，绝不误操作无关团队 Agent。
3. 若此前 `agent create` 因冲突失败在 `.cache/setup-owned.local.json` 留下多条 `status: "pending", id: null` 回执，导致后续收敛报 `Ambiguous pending Agent creation receipts`：先只读核对 `agent list --include-archived` 与回执文件，**仅在确认这些 `id: null` 条目未在远端创建对应资源、且真实新建 Agent 身份明确后**，移除已确认失效的空 `pending` 条目再重跑 `--mode run --bridge` 完成 `.cache/bridge.local.json` 写入；禁止凭猜测清理或删除 `status: "created"` 记录。

When switching provider (e.g. Codex ↔ Antigravity) on an existing single-task bridge, stop the bridge with `--mode stop` and rerun `--mode run --bridge --provider <provider>` (or use `--mode bridge-config --intake-runtime <runtime> --apply` for the shared intake runtime alone): setup **updates in-place** the Squad Agents, `PrivateIntake`, and the active shared `<username>[<hostname>]接单` (`runtime_id` and managed `custom_args`), preserving Agent IDs and mappings without archiving/recreating or `--cleancache`.

When freshly associating a team workspace (no existing `bridge.local.json`) and the shared workspace already has a same-name owned `<username>[<hostname>]接单` (owned by the current member with `MULTICA_BRIDGE_INTAKE`):

1. **Active (unarchived) owned intake Agent**: after verifying workspace `public_to` permissions and empty/managed `custom_args`, `single-setup --setup-mode run` **updates `--runtime-id` and `--instructions` in-place** and reuses its exact ID instead of archiving and recreating it.
2. **Already-archived owned intake Agent**: native Multica CLI provides only `archive` / `restore` for Agents (no permanent `delete`), and archived Agents still hold workspace-wide name uniqueness server-side (`Request conflict: an agent named "..." already exists`). `single-setup --setup-mode run` verifies ownership and `MULTICA_BRIDGE_INTAKE`, then **automatically renames the already-archived Agent to `<name>-archived-<id[:8]>`** to free the exact name before creating the new `<username>[<hostname>]接单`; `dry-run` stays read-only. Unowned/unmanaged same-name Agents, unmanaged `custom_args`, and unexpected drift on an existing `bridge.local.json` remain rejected without touching unrelated team Agents.
3. If earlier failed `agent create` attempts left multiple `status: "pending", id: null` entries in `.cache/setup-owned.local.json` causing `Ambiguous pending Agent creation receipts`, inspect remote reality (`agent list --include-archived`) and the journal read-only first; **only after confirming those `id: null` entries created no remote resource and verifying the real Agent identity**, remove the confirmed-dead `pending` entries and rerun `--mode run --bridge` to converge `.cache/bridge.local.json`. Never guess or delete `status: "created"` records.
