# 桥接启动与任务接入 / Bridge startup and task enrollment

仅在需要给出安装后的下一步、用户要求启动服务 / 接入任务，或出现 `not logged in` 时读取。以当前[快速上手](../../../../quick-start.md) / [English quick start](../../../../quick-start.en.md) 和入口 `--help` 为准。提供下一步命令不等于执行授权；本次只要求初始化时，不启动后台、不登录其他 profile、不接入任务。

Read this when giving post-installation next steps, starting services/enrolling tasks at the user's request, or diagnosing `not logged in`. Follow the current quick start and entry-point help linked above. Providing commands does not authorize execution: initialization alone does not authorize service startup, login to another profile or task enrollment.

## 先区分认证范围 / Distinguish authentication scopes

| 范围 / Scope | 能证明什么 / What it establishes | 仍需核实 / Still verify |
| --- | --- | --- |
| 初始化 API Token / Setup API Token | 所选 API 的连接与工作区权限 / Access to the selected API and workspace | 不会写入原生 CLI 登录 profile / Does not save native CLI-profile login |
| 原生 CLI profile 登录 / Saved native CLI-profile login | 当前原生 daemon 启动所需的已保存登录 / Saved login required by the current native daemon | API / profile 必须匹配；环境凭据不能替代 / Matching API/profile; environment credentials are not a substitute |
| 模型 runtime 授权 / Model runtime authorization | 选中 runtime 的模型账号授权 / Model account authorization for the selected runtime | 目标工作区可见性、监视范围与真实执行记录 / Target workspace visibility, watch scope and actual execution records |

只处理当前缺失的一项；不要因原生 daemon 未登录而要求用户重建双队、重填产品上下文或重置初始化 API Token。原生登录会保存 Multica CLI profile，不能把它当只读预检自动执行；保留 Codex 配置。

Address only the missing prerequisite. Native daemon login failure does not require recreating Squads, repeating product context or resetting setup API credentials. Native login saves the Multica CLI profile, so do not perform it automatically as read-only preflight; preserve Codex configuration.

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

如果只是原生登录缺失，保留已完成的初始化并修复对应前提；已有可用目标 runtime 时可改用仅启动桥接的分支。进程已运行只证明进程状态，不证明工作区监视、技能隔离或模型执行通过。

For missing native login, preserve completed initialization and resolve that prerequisite; an existing usable target runtime allows the bridge-only branch. A running process establishes process state, not workspace monitoring, skill isolation or successful model execution.

## 接入指定任务并复核 / Enroll a named task and verify

用户明确给出要接入的共享区任务后，使用真实 Issue key / UUID 替换占位符；每个任务分别显式 opt-in。保留任务状态，不额外调用启动模型的命令：

After the user names a shared task to enroll, substitute its actual Issue key/UUID. Each task requires explicit opt-in. Preserve task status and do not add model-start commands:

```sh
python multica-setup.py --mode opt-in --issue '<TEAM-ISSUE-ID>'
python multica-setup.py --mode status
```

opt-in 只分配成员并添加标签，不直接启动模型任务；之后由桥接受管接口与执行小队按流程推进。`status` 查看桥接状态，不能单独证明任务已执行；继续依据接口公开更新、执行子任务与实际调用 / 测试 / 评审证据核验。未接单时按快速上手检查本人指派、标签、任务状态、固定路线和 runtime 监视区，不通过改状态或强制启动绕过问题。G0/G4 仍由人类确认，缺少实际证据时如实报告。

Opt-in assigns membership and adds a label without directly starting model execution; the owned interface and execution Squad subsequently advance the workflow. `status` reports bridge status, not task execution. Verify interface-authored public updates, the execution child and actual invocation/test/review evidence. If intake stalls, check member assignment, labels, task status, fixed routes and runtime watch scope as described in the quick start; do not bypass the cause by changing status or forcing a model start. Humans still confirm G0/G4; report missing execution evidence explicitly.
