# 快速上手：一个入口完成 Multica 配置

[English](./quick-start.en.md) | 中文

使用统一入口即可自动导入 Skills、创建或更新 Agents、默认建立 DevSquad 和 BugfixSquad、加入成员、绑定技能并初始化产品上下文；需要跨工作区接单时开启可选桥接。所有命令都在**本仓库根目录的终端（Windows、macOS 或 Linux）**执行。

首次提供 API Token、选择执行工作区与产品仓库后，统一入口会自动发现项目配置、补齐可靠事实、建立开发与修复小队，并执行宿主只读预检。只有无法确定的必需事实才询问；已确认的选择会缓存复用。宿主保留所有现有技能和日常 Codex 配置，G0/G4 继续由人工确认。

## 可选：让 Agent 引导完成

首次使用 skill 可先看 [GET-STARTED](./GET-STARTED.md#中文)，了解打开仓库、调用方式、必要授权与常用提示词。

在支持项目级 skills 的 Agent 中打开本模板库，调用实验性 `multica-setup`，提供产品仓库路径即可：

```text
用 multica-setup 按 quick-start 帮我设置 <PRODUCT_REPO>。先分析仓库，自动补齐有依据的配置，只问必须由我决定的事项，并执行设置。
```

它会代读项目与测试配置、分析上下文缺口并调用下方统一入口，保留已有声明与缓存；未知事实保留 `PENDING`，Token 仍由本机隐藏输入，G0/G4 仍由人类确认。此 skill 用于宿主引导，不绑定到产品小队；真实接入验证待完成，范围见 [ROADMAP](./ROADMAP.md)。

## 推荐：统一入口

根目录仅保留 `multica-setup.py` 这一入口；被调用的辅助脚本位于 `scripts/multica-sync/`、`scripts/multica-bridge/`，独立登录辅助位于 `scripts/multica-login.py`。

已安装 Python 3.9+ 和原生 Multica CLI >=0.14.0（可由 Desktop 附带）后，在本仓库根目录运行；保存本地选择与凭据还需要 Git 可用，并保留本仓库的 Git 元数据以核验忽略规则：

```sh
python multica-setup.py --mode run
```

同一条命令适用于 Windows、macOS 和 Linux，无需 PowerShell。若本机使用 `python3`，将命令中的 `python` 替换为 `python3`；后续子进程默认复用当前解释器。

使用 uv 时也可运行 `uv run multica-setup.py --mode run`。需要先了解参数时，运行 `python multica-setup.py --help` 或 `uv run multica-setup.py --help`：帮助包含参数含义、缺省行为、完整命令示例和交互字段说明；不会读取本地凭据或启动配置流程。

终端输出默认使用中文（`--output-lang chs`）；英文用 `--output-lang en`。输出按阶段分组，建议、待确认项和错误分行展示，并按终端宽度换行。此选项只影响本次显示，与生成模板 / 上下文所用的 `--language zh_CN/en_US` 独立，也不改变已缓存的模板语言。

```sh
uv run multica-setup.py --mode run --output-lang en
uv run multica-setup.py --output-lang en --help
```

`run` 在交互式终端中会自动询问缺失信息。已有配置直接复用；重定向输入、CI 等非终端环境不自动提问，缺少认证或目标选择时退出并报告，项目未知事实可保留待确认。

这一条命令完成首次设置：复用当前 Python，并从 PATH 查找 CLI（Windows 也查找 Desktop 附带 CLI），收集缺失信息，自动建队、初始化项目并保存选择。按终端提示操作即可。

首次缺少配置时，提示依次包括：

1. **产品仓库路径**：输入实际产品仓库的位置，不能填写本模板库。
2. **项目事实补齐**：按项目标识与配置发现根目录和子项目，不限定目录名称；可靠结论直接补齐，只对仍缺少依据或有歧义的必需项提问。
3. **API Token**：隐藏输入 Multica 个人访问 Token；已有环境变量或本地 Token 时直接验证。认证失败会说明步骤与原因，终端中可重输有效 Token 继续，无需重答项目建议。
4. **执行工作区**：按编号选择；启用桥接时选择个人执行区。
5. **runtime**：有多个候选且未指定时按编号选择。
6. **团队工作区**：仅启用 `--bridge` 且未指定时选择，与个人执行区不同。

已有明确选择或只有一个可用候选时会自动复用或选择，不重复询问。上下文答案直接写入对应产品仓库的 `MULTICA.md`；路径、命令和不适用声明在终端校验，输入无效时重新询问。

完成选择校验并保存项目与连接设置后，入口会在建队前缓存这些选择。后续建队或桥接接口失败，重跑仍复用仓库、工作区和 runtime，并重新验证目标；只有尚未解决的必需项目事实会继续询问。缓存不代表初始化成功；旧版失败时未保存过的选择需要再选一次。

默认流程复用已有声明，并在有界目录扫描中寻找项目标识、测试配置与实际测试目录，跳过依赖、构建产物和链接。可靠事实自动补齐；多个候选或未知事实才进入精简编号问答。项目标识和分支约定仍只是初始化提案，不代表已有 CI / 部署映射已核验。

只有无法确定的必需事实才需要回答；明确暂缓后保留为 `PENDING`，不伪造事实。目录不存在不等于“不适用”，单测尚未配置也不会被写成虚假的命令或已通过。检测出的命令仅记录，不在初始化时执行。

补齐已并入默认流程，首次与后续完善都使用同一个命令，无需额外参数：

```sh
uv run multica-setup.py --mode run
```

问题使用“仓库主要做什么”“测试由哪个项目承担”等业务语言；只有选择自定义时才输入具体值。明确选择“不由本仓库承担”后才记录带原因的 `N/A`。高级可选字段不加入默认问答，凭据只记录环境变量名。

必需上下文完整后，重复运行不再提问；仍有必需缺口时只询问这些缺口。后续真实配置可自动补齐待确认项；已有有效声明与用户说明保留，无新事实时文件字节不变。字段解释与示例继续通过 `--help` 查看。

模型 runtime 需要由 Desktop / daemon 提供，并完成模型账号授权、在目标工作区可见；入口负责发现和选择，缺失时会报告，不代替安装模型工具或完成账号授权。

如需先预览，可单独运行 `python multica-setup.py`，无需把预览当作必跑步骤。预览只读，缺少工具、Token 或首次选择时报告待补项（退出码 2），不会弹出登录、输入 Token、写文件或启动后台。

预览缺少必要信息或选择时，直接复制终端给出的 `--mode run` 命令继续；命令保留本次桥接开关、语言及显式目标参数，带空格的参数会按当前系统 shell 引用。缺少的仓库、Token 或工作区选择由终端继续询问，无需手工替换可选参数标记。

之后更新配置仍用 `python multica-setup.py --mode run`，无需重复输入路径、Token 或 UUID。默认流程继续发现新证据并补齐必需缺口；已有有效上下文与说明保留。`run` 成功仅代表初始化完成，不替代实际执行证据与人工门禁。

普通安装与 `--no-bridge` 都会安装开发和修复两个 Squad；`--starter software-development-reviewed` 将开发队换为 DevReviewSquad，仍同时安装 BugfixSquad。需要共享（团队）区 → 个人区任务同步时，首次或安装后运行加 `--bridge`，复用已选两队并配置接口：

```sh
python multica-setup.py --mode run --bridge
```

成功安装后会输出桥接配置、服务启动、任务接入和状态命令。先配置桥接，并确认目标 runtime 已授权且监视相应工作区；若已有可用的 Desktop / daemon runtime，只启动桥接即可：

```sh
python multica-setup.py --mode start --start-bridge
```

只有需要另行启动本机原生 CLI daemon 时，才使用 `python multica-setup.py --mode start --start-daemon --start-bridge`。**该 CLI profile 须先完成原生登录**；统一入口保存的 API Token 不会写入原生 CLI 登录配置，环境变量也不能替代当前原生 daemon 所需的已保存登录。未登录时，在对应 API 服务完成 `multica --server-url '<API_URL>' login --token`，按隐藏提示输入 Token；这会保存 Multica CLI 登录，不修改 Codex 配置。

最后用 `python multica-setup.py --mode opt-in --issue APP-123` 接入指定共享区任务，并用 `--mode status` 查看桥接状态。opt-in 只分配成员并添加标签，保留任务状态，**不会直接启动模型任务**；桥接后由受管接口与执行小队按流程推进。已配置桥接时不重复提示配置，每个任务仍需显式 opt-in。

后台默认不启动。需要启动 daemon 时加 `--start-daemon`；完成实际宿主核验后，可用 `--mode start` 开启桥接。daemon 已启动不代表已监视选定工作区，仍须通过目标区 runtime 与真实执行记录核验。首次不应通过启动后台跳过模型授权、仓库权限、平台连接或逐角色技能隔离检查。

自建环境可加 `--api-url 'https://your-api.example.com'`；用 `--repo '<PRODUCT_REPO>' --workspace '<workspace-slug>' --runtime '<runtime-id-or-exact-name>'` 明确选择，或交互选择一次。分仓可重复传 `--repo '<FRONTEND_REPO>' --repo '<BACKEND_REPO>'`。不要把 Token 写进命令参数；已有环境变量与本地配置可直接复用。完整参数见[统一初始化](./scripts/multica-sync/README.md#统一初始化--unified-setup)。

入口会按需补齐以下 Git 忽略的本地文件并保留已有设置；显式环境变量仍优先用于本次运行：

| 文件 | 保存内容 |
| --- | --- |
| `scripts/multica-sync/config.local.json` | API 地址和 Token，凭据仅留本机 |
| `scripts/multica-sync/setup.local.json` | 已确认的产品路径、工作区、runtime 和初始化选项 |
| `scripts/multica-sync/preflight.local.json` | 本次上下文与宿主预检的状态、计数和证据缺口，不含原始配置或凭据 |
| `scripts/multica-bridge/config.local.json` | 启用桥接后固定的接口与两条路线 |

终端运行会在写入配置和同步小队前收集并校验各仓库的必要答案。未知可以明确暂缓，但实际开发 / 测试前仍须补齐必需事实。并发改动、字段冲突或不安全路径会停止；取消不留下半填写的上下文。非终端仅采用可靠事实与建议，缺项如实报告；预览始终不提问、不写入。

初始化还会自动执行宿主只读预检，报告所选 runtime 的身份归属、所选角色的必需技能与流程边界、用户级技能清单及尚不可见的实际任务证据。保留所有现有技能，不修改日常 Codex 配置、Agent 参数或 daemon 状态。技能存在不等于调用违规，online 也不等于实际执行已验证。G0 由人类在实现前确认范围，G4 在交付后人工验收；初始化不代签。

运行结束后查看“初始化与主机预检结果”和“安装完成”，需要复查时运行 `python multica-setup.py`。详细结果保存在上表的本地预检报告中：

| 结果 | 如何理解与继续 |
| --- | --- |
| 上下文 `STATIC_OK` / `PENDING` | 分别表示必需元信息已齐全或仍有缺口；检测到的命令尚未执行，缺口在下次 `--mode run` 中继续补齐 |
| 技能清单 `COMPLETED` | 当前 runtime 的用户级清单已读取；仓库、插件和实际任务的覆盖范围另看报告 |
| 选中角色 `DECLARED` / `BLOCKED` | 分别表示逐队名册、必需技能与边界声明已核对，或存在缺项 / 冲突；实际执行证据另行核验 |
| 实际任务 `UNOBSERVED` | 初始化尚未执行模型任务；后续依据实际调用、测试与评审证据推进 |

### 开始第一条任务

在 Multica 用[开发 Issue 模板](./templates/zh_CN/squad/software-development/issue.md)创建任务，写明产品仓库、目标、范围和可测试的验收标准，再分配给相应的开发队或修复队。Leader 汇总范围与未决项后，由你确认 **G0**，再派发实现；完成独立验证和评审后，由你做 **G4** 交付验收。初始化不会代签这两个门禁。

上下文补齐不执行产品命令；模型授权、平台连接和实际任务证据按项目流程核验。凭据相关字段只填写环境变量名，密钥值由本机或平台的秘密配置提供。

| 退出码 | 含义与处理 |
| --- | --- |
| `0` | 本次操作成功；初始化完成后仍需核验实际开工条件 |
| `2` | 只读预览发现前提条件、首次选择或项目待确认项；`--mode run` 可先完成初始化，执行前再核实项目事实 |
| `1` | 配置、身份或执行错误；按已完成阶段排查，保留已有数据后重试 |
| `130` | 用户取消；已完成的阶段保留 |

之后仍使用同一个入口：

| 日常操作 | 命令 |
| --- | --- |
| 更新模板与配置 | `python multica-setup.py --mode run` |
| 为已有设置补开桥接 | `python multica-setup.py --mode run --bridge` |
| 查看桥接 | `python multica-setup.py --mode status` |
| 启动桥接 | `python multica-setup.py --mode start` |
| 停止桥接 | `python multica-setup.py --mode stop` |
| 预览任务接入 | `python multica-setup.py --issue '<TEAM-ISSUE-ID>'` |
| 接入已有本人活动任务 | `python multica-setup.py --mode opt-in --issue '<TEAM-ISSUE-ID>'` |

## 常见卡点

| 现象 | 处理 |
| --- | --- |
| 统一入口预览退出 2 | 表示尚缺首次设置信息或工具；按缺口提示准备后运行 `--mode run`，预览不会自行登录或写配置 |
| 本地选择失效、名称歧义或配置损坏 | 不会自动换目标或清空数据；用统一入口的明确 selector 修正目标，保留原文件与桥接状态排查 |
| `python` / `multica` 找不到 | 先安装 Python 3.9+，再运行入口；CLI 可通过 PATH 或 `--cli-path` 指定。macOS / Linux 若命令名为 `python3`，将示例中的 `python` 替换为 `python3` |
| 工作区查询失败，CLI 退出码 3 | 原生 CLI 的 3 表示认证 / 权限被拒绝（401 / 403），不表示项目上下文填写失败。核对 API 服务来源，输入新的有效 Multica 个人访问 Token 并确认账号有工作区权限；自建环境用 `--api-url` 指定对应地址。初始工作区发现阶段可当场重输；选择身份后失败会停止并要求重新验证，预览 / CI 不提问 |
| 网络、地址或输入错误 | 错误指出失败操作和类别。CLI 2 为网络问题，4 为目标不存在，5 为输入校验失败；按对应提示检查 API 地址、代理、目标或参数 |
| daemon 启动提示 `not logged in` | API Token 验证与原生 daemon 登录是两项前提；在对应 CLI profile / API 服务完成原生登录后再启动。已有可用目标 runtime 时可仅用 `--mode start --start-bridge` 启动桥接 |
| 找不到 runtime，或没有 Codex Agent | 在 Desktop / daemon 准备已授权且目标区可见的 runtime，再用统一入口 `--runtime` 指定准确名称或 ID；`--agent codex` 不切换 runtime |
| 需要更换执行工作区 | 用统一入口 `--mode run --workspace '<workspace-slug>'` 明确选择；已有桥接路线不自动改派，需先核对原映射 |
| `Existing custom args need manual merging` | 保留已有参数与备份，人工合并权限 / 隔离设置；建队可能已完成，不要清空参数强行通过 |
| 缺少桥接路线、同名接口不受管 | 首次桥接使用统一入口 `--mode run --bridge` 自动补齐两队；同名接口冲突按桥接指南选择独立接口，不覆盖无关 Agent |
| 提示已有不同路由配置 | 用统一入口 `--mode stop` 停止旧桥接并核对映射；需要独立 `--config` 时按桥接指南操作，保留原状态 |
| 后台运行但不接单 / 不回传 | 核对本人指派、标签、状态、daemon 监视区、技能隔离及门禁；按桥接指南检查已脱敏的本地日志 |

详细参数和独立辅助脚本用法见[同步与项目初始化](./scripts/multica-sync/README.md)及[桥接指南](./docs/zh_CN/workspace-bridge.md)。

首次配置、重复运行和 macOS 自动验收的范围与证据见[统一入口验证](./docs/zh_CN/onboarding-validation.md)。

认证通过前不会写入产品上下文或同步小队。明确重输并验证成功的新 Token 会在正常安全保存阶段成对更新已验证 API 地址和凭据，保留其他配置；取消或再次失败不清空旧文件。若父终端仍导出了旧 `MULTICA_API_TOKEN`，需更新该环境变量供下次使用；入口不会修改父终端环境或 CLI 登录 profile。

上述 2 / 3 / 4 / 5 是原生 CLI 的退出码；统一入口自身的退出码仍按上表 0 / 1 / 2 / 130 处理。
