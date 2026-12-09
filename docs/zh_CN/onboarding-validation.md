# 统一入口验证

[English](../en_US/onboarding-validation.md) | 中文

统一入口的常规用法见[快速上手](../../QUICK-START.md)。本页说明维护者如何验证首次配置和重复运行，不增加用户的安装或配置步骤。

所有默认本地配置与状态位于模板库根目录 `.cache/`，验证快照覆盖新路径。检查迁移时，预览保留旧文件且不创建目录；写入时保留连接、创建记录、桥接映射 / 日志与建单进度，活动旧操作、配置冲突、双状态目录、并发修改或链接应停止，不能通过清空映射或重新建单消除迁移问题。显式 cleancache 覆盖新旧配置，但保留创建记录与恢复备份。

## 自动引导回归（中英各 14 段）

[Onboarding guidance regression](../../.github/workflows/onboarding-guidance.yml) 在 PR / push 修改统一入口、`scripts/**`、`templates/**` 或该工作流时自动运行，也支持手动触发。Ubuntu 与 macOS 分别下载并校验固定 SHA-256 的官方 CLI 0.14.0，运行正式 unittest、故障注入和两种输出语言的完整回放，再上传 `onboarding-guidance-<runner>` 脱敏 JSON；下载、校验、阶段或测试失败都会使任务失败，不允许跳过。

本地已有原生 CLI >=0.14.0 时运行：

```sh
python -B -m unittest discover -s scripts/tests -v
python -B scripts/tests/verify_guidance.py --cli-path '<NATIVE_CLI>' --output '<TEMP_DIR>/onboarding-guidance.json'
```

unittest 自动发现 PATH 中的 CLI；Windows 还会检查桌面应用的标准安装位置。可用专用环境变量 `MULTICA_GUIDANCE_CLI` 指定原生可执行文件。未发现 CLI 时本地原生回放清晰 skip，显式路径无效、认证失败或版本不足则失败。独立 runner 始终要求实际回放；POSIX 可省略 `--cli-path`，默认下载已校验的 0.14.0，也可显式选择 `--cli-version 0.14.1`；Windows 必须提供 `--cli-path`。

每种输出语言 `chs/en` 都独立执行同一链路；输出语言不改变模板语言：

| 阶段 | 验证内容 |
| --- | --- |
| 01 | 冷预览退出 2、零写入，并输出可执行的 run 命令 |
| 02 | 执行 01 的实际提示，首次交互安装两队并记录提问顺序 |
| 03 | 缓存预览退出 0、零提问、零写入 |
| 04 | 缺少共享工作区选择时退出 2，恢复命令保留 `--bridge` |
| 05 | 显式团队预览包含接口计划，零写入 |
| 06 | 执行 04 的实际提示，仅询问团队，复用配置 / 两队并生成接口 |
| 07 | 桥接缓存预览零提问、零写入 |
| 07b | 真实本地 status 返回 stopped，零写入 |
| 08 | 执行 06 的启动提示；拦截 daemon / bridge，运行真实桥接只读预检 |
| 09 | 预览提示中的指定任务，不改变指派、标签或状态 |
| 10 | 执行 06 的状态提示，受控 running 反馈且零写入 |
| 11 | 执行 06 的 opt-in 提示，仅写入标签、成员 no-start 指派及标签关联，保留 todo |
| 12 | 重复同一 opt-in 命令，零提问、零新写入 |
| 13 | 真实桥接 dry-run 识别合格源并计划唯一个人区镜像任务（无子任务），零写入 |

正式回放从真实输出提取下一步命令，不在测试中构造替代命令；删除提示或丢失 `--bridge` 的故障注入必须触发带语言 / 阶段的失败。完整快照包含源副本文件、产品文件、本地配置、API 身份 / 绑定、任务和标签，避免只看退出码而漏掉预览或重复接入的副作用。

回放仅使用临时源副本、产品目录、独立 HOME / Windows profile、固定虚构身份和一次性 loopback API。服务拦截同时覆盖 Windows / POSIX 路径，未知启动 / 停止路径一律拒绝；不会启动真实 daemon 或桥接后台服务。证据只保存阶段、摘要、计数与固定标识，不保存原始输出、Token 或本机绝对路径。它不执行模型 / 产品命令，不连接真实工作区，也不替代实际任务隔离、模型授权、公开结果回传及独立 G0/G4 验收。下方原有 macOS 真实终端验收仍保持单独手动运行。

## macOS 自动验收

仓库提供 [macOS onboarding acceptance](../../.github/workflows/macos-onboarding.yml) 工作流，仅手动触发，不会在每次推送时运行。可在 GitHub Actions 中点击 Run workflow，或使用：

```sh
gh workflow run macos-onboarding.yml --ref main
```

任务先检查实际系统必须为 Darwin，然后在 macOS runner 上使用 Python 3.13 执行初始化与桥接两套回归测试。接着下载官方 Multica CLI 0.14.0，按系统架构选择归档并核验固定的 SHA-256，再运行[终端验收程序](../../scripts/tests/verify_onboarding.py)。

验收程序使用全新临时仓库、包含中文和空格的路径、独立 HOME / CLI profile、虚构身份和一次性本机 API，分别验证普通开发与可选桥接：

1. 冷启动预览返回 `2`，不提问、不写文件、不调用 API。
2. 真实 POSIX 伪终端中执行 `python multica-setup.py --mode run`，按提示提供产品目录、仅回答扫描后仍无法确定的必需事实、隐藏 Token 与工作区 / runtime 选择；桥接模式另加 `--bridge`。
3. 已知项目检查必要元信息为 `STATIC_OK`；未知项目允许保留 PENDING，但必须检查上下文仍为 `BLOCKED`，没有伪造单测命令或自动 N/A；两者均应生成所需本地配置及小队。可选缺项如实记录。
4. 清除用于首次发现的 API 地址和 CLI 路径环境变量，只执行 `--mode run`；不给任何输入，确认复用已保存的全部设置。
5. 比较重复运行前后的配置 / 上下文字节摘要、远端身份与技能绑定，并确认随后预览的远端写入量为零。

新增宿主预检回归须覆盖准确身份、inventory 完成 / 空清单 / 不支持 / 超时、成员边界与技能缺口，确认日常 Codex 配置、技能开关和现有 Agent 参数保持不变。预览不得新建 inventory 请求；用户级清单不得冒充实际任务全量验证，初始化与预检绝不代签 G0/G4（运行时仅在客观达标且无真实高风险时按流程自动放行，高风险或不确定时仍须人类确认）。

宿主技能清单的 `local-skills` 请求 ID 与 workspace/runtime 等实体 ID 分开校验：真实 API 返回 32 位无连字符 UUID，也兼容 36 位带连字符 UUID；轮询 URL 使用服务端返回的原始字符串，不能先格式化为另一种 UUID 表示。仅接受非零 UUID 的这两种形式；空值、URN、花括号、路径、query、fragment 和编码分隔符均拒绝。每次轮询仍须匹配原请求 ID 与目标 runtime，异常响应不得记为成功的空清单。

2026-12-05 真实服务复验：统一入口 `--mode run` 返回 0，持久化报告中的 inventory 为 `COMPLETED`，观察到 8 项技能；本次所观察的 11 名 Codex Agent 参数、产品 `MULTICA.md` 和本机 Codex 配置在复验前后未变化。实际任务仍为 `UNOBSERVED`，该结果只验证请求 / 轮询 / 解析与宿主清单观察，不代签 G0/G4 或证明实际任务隔离。

隐藏 Token 不得出现在终端输出。临时 API 与子进程在结束或失败时关闭，临时文件自动清理。成功后上传 `macos-onboarding-evidence`，内容仅含实际平台、Python / CLI 版本、被验证的提交、计数和文件摘要，不包含凭据、真实身份或本机绝对路径。

## 验证记录与边界

### 2026-12-05：当前 QUICK-START 回放

本次针对当前未提交工作区，使用真实原生 CLI 0.14.1、临时仓库 / profile 和本机隔离 API 验证；没有操作真实团队任务或日常配置。

| 检查 | 实测结果 |
| --- | --- |
| 首次初始化 | 普通 / 桥接、已知 / 待确认四种 POSIX 终端场景通过；建立两队，未知事实不伪造，预览零写入 |
| 缓存重跑 | 完整上下文零提问，配置 / 上下文字节、身份与绑定不变；未决必需事实仍会询问 |
| 中英文提示命令 | 各 14 段原生 CLI 回放通过，命令从实际输出提取；该 runner 的 daemon / 桥接启动为拦截预检 |
| 原生 daemon 前提 | 临时 profile 只有环境 Token、无已保存原生登录时，启动退出 1；已补充 QUICK-START 和提示中的登录前提 |
| 服务专项 | 独立测试 profile 中实际启动 daemon 与桥接、重复启动复用原进程、读取状态并停止；已保存登录和 provider 可用性为测试数据，模型操作被拒绝 |
| 任务入口 | 实际桥接进程启停与原生 Issue 创建 / Squad 分配请求通过；opt-in 恰好三次必要写入、重复零写入，状态保持 todo |

真实模型授权、工作区监视、模型业务执行、实验性 Agent 引导及人工 G0/G4 未由这些隔离结果证明。全部临时服务已关闭，真实设置与日常 Codex 配置指纹保持不变。原生 daemon 的已保存 CLI 登录与初始化 API 凭据是两项不同前提；已有可用目标 runtime 时只启动桥接即可。

以下 macOS 记录对应提交 `1715013` 的当时流程；推荐式初始化新增的待确认项目用例，以运行该版本代码的验收结果为准。

2026-12-04 已在真实 GitHub macOS runner 通过[本次任务](https://github.com/raptoravis/multica-best-practices/actions/runs/47343224882)，验证代码提交为 `1715013`，证据位于任务附件 `macos-onboarding-evidence`。

| 项目 | 实测结果 |
| --- | --- |
| 环境 | macOS 26.7.2 / ARM64，Python 3.13.17，官方 CLI 0.14.0 darwin/arm64 |
| 回归测试 | 初始化 100 项、桥接 164 项，全部通过，无跳过 |
| 普通模式 | 首次配置通过，重跑零提问，3 个配置 / 上下文文件字节不变 |
| 桥接模式 | 首次配置通过，重跑零提问，4 个配置 / 上下文文件字节不变 |
| 上下文与身份 | 两种模式均为 `STATIC_OK`、可选缺项为零；Agent / Squad 身份及技能绑定保持 |
| 预览与连接 | 远端写入为零；未发现外部连接尝试 |

本轮修复了 `/var` 与 `/private/var` 别名导致的上下文辅助检查误报，并通过目录别名下的探测、补齐、检查与重复运行回归；仓库自身 / 子路径链接与越界路径继续拒绝。Windows 与 Ubuntu 的 Python 迁移回归已分别通过 100 项初始化及 164 项桥接测试。

这里验证的是实际 macOS 进程、终端、文件系统与原生 CLI 到隔离 API 的配置流程。它不连接真实团队账号、不执行产品构建 / 测试命令、不启动模型或 daemon，也不替代模型授权、逐角色宿主技能隔离、平台连通性与独立 G0/G4 验收。本轮覆盖 ARM64，Intel Mac 未实测；Python 3.9 的最低版本兼容性仍只有语法检查记录。

维护者也可在已有 macOS 或 Linux 环境运行同一程序，默认下载校验后的原生 CLI：

```sh
python -B scripts/tests/verify_onboarding.py --require-system Darwin --output '/tmp/macos-onboarding.local.json'
```

Linux 使用 `--require-system Linux`。如已有 CLI >=0.14.0，可传 `--cli-path '<NATIVE_CLI>'`。`--require-system` 会拒绝不匹配的实际系统，不能用 Linux 结果代替 macOS 结果。

当前生产入口与桥接只检查 `>=0.14.0` 的版本下限，不使用版本白名单。验收下载资产固定校验哈希：默认测试 0.14.0，可用 `--cli-version 0.14.1` 测试另一组已校验资产；这不是生产版本限制。终端输出语言由 `--output-lang chs/en` 独立选择，默认中文。认证用例还覆盖首次 Token 被拒绝后的隐藏重输、取消不写入、无头不提问、已验证地址 / Token 配对保存及稳定重跑；建立身份后不会换账号继续使用旧预检结果。
