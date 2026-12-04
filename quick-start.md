# 快速上手：一个入口完成 Multica 配置

[English](./quick-start.en.md) | 中文

使用统一入口即可自动导入 Skills、创建或更新 Agents、建立 Squad、加入成员、绑定技能并初始化产品上下文；需要跨工作区接单时开启可选桥接。所有命令都在**本仓库根目录的终端（Windows、macOS 或 Linux）**执行。

首次提供一次 API Token、选择执行工作区与产品仓库即可开始配置。统一入口会将同一 Token 同时用于 CLI 和 Python 同步，复用已确认的选择；需求确认、项目未知约定、模型账号授权、独立评审及最终验收仍需按实际情况完成。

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
2. **项目建议确认**：自动扫描已有配置和测试入口，给出项目标识及分支约定建议；回车采用建议并继续。不清楚的项目类型、测试安排和平台信息先标为待确认，无需逐项填写内部字段。也可选择编号引导，现在完善。
3. **API Token**：隐藏输入 Multica 个人访问 Token；已有环境变量或本地 Token 时直接验证。认证失败会说明步骤与原因，终端中可重输有效 Token 继续，无需重答项目建议。
4. **执行工作区**：按编号选择；启用桥接时选择个人执行区。
5. **runtime**：有多个候选且未指定时按编号选择。
6. **团队工作区**：仅启用 `--bridge` 且未指定时选择，与个人执行区不同。

已有明确选择或只有一个可用候选时会自动复用或选择，不重复询问。上下文答案直接写入对应产品仓库的 `MULTICA.md`；路径、命令和不适用声明在终端校验，输入无效时重新询问。

默认流程只需要看一份简短建议：已有声明直接保留，能可靠识别的测试入口直接带出；项目标识可按包名 / 仓库名建议，分支采用推荐命名约定。它们是初始化建议，不代表已有 CI / 部署映射或分支已核验。

回车采用建议后，暂不清楚的内容会保留为 `PENDING`（待确认），继续完成账号、环境和小队初始化。目录不存在不等于“不适用”，单测尚未配置也不会被写成虚假的测试命令或已通过。普通流程无需逐个填写 `layout`、`service`、测试路径和分支表达式，也不要求自己编写 `N/A` 原因。

需要现在完善，或稍后已了解项目时，仍使用同一个入口：

```sh
uv run multica-setup.py --mode run --configure-context
```

入口改用“仓库主要做界面、接口还是多个应用”“是否已有测试入口”等业务语言和编号选项；回车 / 暂不清楚可保留待确认，只有选择自定义时才输入具体名称、路径或命令。明确选择“不由本仓库承担”后才记录带原因的 `N/A`。可选平台细节收在高级选择中；凭据只记录环境变量名。

已有配置的仓库重复运行不会再次弹出项目确认；没有新证据时文件内容保持不变。后续检测到真实测试配置可补齐待确认项；已有有效声明与用户说明保持。高级字段解释与填写示例继续通过 `--help` 查看。

模型 runtime 需要由 Desktop / daemon 提供，并完成模型账号授权、在目标工作区可见；入口负责发现和选择，缺失时会报告，不代替安装模型工具或完成账号授权。

如需先预览，可单独运行 `python multica-setup.py`，无需把预览当作必跑步骤。预览只读，缺少工具、Token 或首次选择时报告待补项（退出码 2），不会弹出登录、输入 Token、写文件或启动后台。

之后更新配置只需 `python multica-setup.py --mode run`，无需重复输入路径、Token 或 UUID。已有有效上下文与自定义说明保留；已初始化仓库即使仍有待确认项也不会反复提问，没有新事实时文件内容保持不变。`run` 成功仅代表初始化完成，实际执行环境未核验时仍为 `BLOCKED`。

需要团队区 → 个人区桥接时，首次运行加 `--bridge`；脚本自动建立开发与修复两个 Squad，并用同一次选择的两区和路线配置接口：

```sh
python multica-setup.py --mode run --bridge
```

后台默认不启动。需要启动 daemon 时加 `--start-daemon`；完成实际宿主核验后，可用 `--mode start` 开启桥接。daemon 已启动不代表已监视选定工作区，仍须通过目标区 runtime 与真实执行记录核验。首次不应通过启动后台跳过模型授权、仓库权限、平台连接或逐角色技能隔离检查。

自建环境可加 `--api-url 'https://your-api.example.com'`；用 `--repo '<PRODUCT_REPO>' --workspace '<workspace-slug>' --runtime '<runtime-id-or-exact-name>'` 明确选择，或交互选择一次。分仓可重复传 `--repo '<FRONTEND_REPO>' --repo '<BACKEND_REPO>'`。不要把 Token 写进命令参数；已有环境变量与本地配置可直接复用。完整参数见[统一初始化](./scripts/multica-sync/README.md#统一初始化--unified-setup)。

入口会按需补齐以下 Git 忽略的本地文件并保留已有设置；显式环境变量仍优先用于本次运行：

| 文件 | 保存内容 |
| --- | --- |
| `scripts/multica-sync/config.local.json` | API 地址和 Token，凭据仅留本机 |
| `scripts/multica-sync/setup.local.json` | 已确认的产品路径、工作区、runtime 和初始化选项 |
| `scripts/multica-bridge/config.local.json` | 启用桥接后固定的接口与两条路线 |

终端运行会在写入配置和同步小队前完成各仓库的方案选择与校验。上下文未知可以保留草稿；真正执行开发 / 测试前仍须补齐必需事实，缺项时保持 `BLOCKED`。已有文件并发改动、字段冲突或不安全路径仍会停止，保留原内容；取消不会留下半填写的上下文。非终端默认运行采用安全建议并记录待确认项，但认证与目标选择缺失仍报错；`--configure-context` 需要终端，预览始终不提问。

运行结束后查看 `Completed / 已完成`，需要复查时运行 `python multica-setup.py`。上下文补齐不执行产品命令；实际模型授权、平台连接、宿主技能隔离和验收继续按项目流程核验。凭据相关字段只填写环境变量名，密钥值仍由本机或平台的秘密配置提供。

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
