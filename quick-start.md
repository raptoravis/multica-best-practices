# 快速上手：一个入口完成 Multica 配置

[English](./quick-start.en.md) | 中文

使用统一入口即可自动导入 Skills、创建或更新 Agents、建立 Squad、加入成员、绑定技能并初始化产品上下文；需要跨工作区接单时开启可选桥接。所有命令都在**本仓库根目录的 PowerShell 终端**执行。

首次提供一次 API Token、选择执行工作区与产品仓库即可开始配置。统一入口会将同一 Token 同时用于 CLI 和 Python 同步，复用已确认的选择；需求确认、项目未知约定、模型账号授权、独立评审及最终验收仍需按实际情况完成。

## 推荐：统一入口

根目录仅保留 `multica-setup.ps1` 这一入口；被调用的辅助脚本位于 `scripts/multica-sync/`、`scripts/multica-bridge/`，独立登录辅助位于 `scripts/multica-login.ps1`。

已安装 PowerShell 7.3+、Python 3.9+ 和原生 Multica CLI 0.14.0（可由 Desktop 附带）后，在本仓库根目录运行；保存本地选择与凭据还需要 Git 可用，并保留本仓库的 Git 元数据以核验忽略规则：

```powershell
.\multica-setup.ps1 -Mode run
```

`run` 在交互式终端中会自动询问缺失信息。已有配置直接复用；重定向输入、CI 等非终端环境不自动提问，缺少必需信息时退出并报告。

这一条命令完成首次设置：自动发现 Python 和 Desktop 附带 CLI，收集缺失信息，自动建队、初始化项目并保存选择。按终端提示操作即可。

首次缺少配置时，提示依次包括：

1. **产品仓库路径**：输入实际产品仓库的位置，不能填写本模板库。
2. **API Token**：隐藏输入一次；已有环境变量或本地 Token 时跳过。
3. **执行工作区**：按编号选择；启用桥接时选择个人执行区。
4. **runtime**：有多个候选且未指定时按编号选择。
5. **团队工作区**：仅启用 `-Bridge` 且未指定时选择，与个人执行区不同。

已有明确选择或只有一个可用候选时会自动复用或选择，不重复询问。

模型 runtime 需要由 Desktop / daemon 提供，并完成模型账号授权、在目标工作区可见；入口负责发现和选择，缺失时会报告，不代替安装模型工具或完成账号授权。

如需先预览，可单独运行 `.\multica-setup.ps1`，无需把预览当作必跑步骤。预览只读，缺少工具、Token 或首次选择时报告待补项（退出码 2），不会弹出登录、输入 Token、写文件或启动后台。

之后更新配置只需 `.\multica-setup.ps1 -Mode run`，无需重复输入路径、Token 或 UUID。已有 `MULTICA.md` 保持原样，未知字段按报告补齐。`run` 成功仅代表初始化完成，实际执行环境未核验时仍为 `BLOCKED`。

需要团队区 → 个人区桥接时，首次运行加 `-Bridge`；脚本自动建立开发与修复两个 Squad，并用同一次选择的两区和路线配置接口：

```powershell
.\multica-setup.ps1 -Mode run -Bridge
```

后台默认不启动。需要启动 daemon 时加 `-StartDaemon`；完成实际宿主核验后，可用 `-Mode start` 开启桥接。daemon 已启动不代表已监视选定工作区，仍须通过目标区 runtime 与真实执行记录核验。首次不应通过启动后台跳过模型授权、仓库权限、平台连接或逐角色技能隔离检查。

自建环境可加 `-ApiUrl 'https://your-api.example.com'`；用 `-Repo '<PRODUCT_REPO>' -Workspace '<workspace-slug>' -Runtime '<runtime-id-or-exact-name>'` 明确选择，或交互选择一次。分仓可从 PowerShell 传 `-Repo @('<FRONTEND_REPO>', '<BACKEND_REPO>')`。不要把 Token 写进命令参数；已有环境变量与本地配置可直接复用。完整参数见[统一初始化](./scripts/multica-sync/README.md#统一初始化--unified-setup)。

入口会按需补齐以下 Git 忽略的本地文件并保留已有设置；显式环境变量仍优先用于本次运行：

| 文件 | 保存内容 |
| --- | --- |
| `scripts/multica-sync/config.local.json` | API 地址和 Token，凭据仅留本机 |
| `scripts/multica-sync/setup.local.json` | 已确认的产品路径、工作区、runtime 和初始化选项 |
| `scripts/multica-bridge/config.local.json` | 启用桥接后固定的接口与两条路线 |

运行结束后，查看 `Completed / 已完成` 和每个仓库的必需待补字段。若提示 `layout`、`unit_test` 等缺口，在对应产品仓库的 `MULTICA.md` 补齐真实信息，再运行 `.\multica-setup.ps1` 只读复查。实际模型授权、平台连接、宿主技能隔离和验收继续按项目流程核验。

| 退出码 | 含义与处理 |
| --- | --- |
| `0` | 本次操作成功；初始化完成后仍需核验实际开工条件 |
| `2` | 只读预览缺少前提条件或首次选择，按提示准备后使用 `-Mode run` |
| `1` | 配置、身份或执行错误；按已完成阶段排查，保留已有数据后重试 |
| `130` | 用户取消；已完成的阶段保留 |

之后仍使用同一个入口：

| 日常操作 | 命令 |
| --- | --- |
| 更新模板与配置 | `.\multica-setup.ps1 -Mode run` |
| 为已有设置补开桥接 | `.\multica-setup.ps1 -Mode run -Bridge` |
| 查看桥接 | `.\multica-setup.ps1 -Mode status` |
| 启动桥接 | `.\multica-setup.ps1 -Mode start` |
| 停止桥接 | `.\multica-setup.ps1 -Mode stop` |
| 预览任务接入 | `.\multica-setup.ps1 -Issue '<TEAM-ISSUE-ID>'` |
| 接入已有本人活动任务 | `.\multica-setup.ps1 -Mode opt-in -Issue '<TEAM-ISSUE-ID>'` |

## 常见卡点

| 现象 | 处理 |
| --- | --- |
| 统一入口预览退出 2 | 表示尚缺首次设置信息或工具；按缺口提示准备后运行 `-Mode run`，预览不会自行登录或写配置 |
| 本地选择失效、名称歧义或配置损坏 | 不会自动换目标或清空数据；用统一入口的明确 selector 修正目标，保留原文件与桥接状态排查 |
| PowerShell 禁止执行脚本 | 若本机策略允许，在当前终端执行 `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` 后重试；组织策略限制需由管理员处理 |
| `python` / `multica` 找不到 | 优先用统一入口自动发现；工具未安装时先安装。单独脚本可传 `-CliPath` / `-PythonPath`，launcher 也支持 `-PythonPath` |
| API 认证或地址错误 | 核对 `MULTICA_API_TOKEN` / `MULTICA_API_URL` 与本地 API 配置；自建环境可通过统一入口的 `-ApiUrl` 指定地址 |
| 找不到 runtime，或没有 Codex Agent | 在 Desktop / daemon 准备已授权且目标区可见的 runtime，再用统一入口 `-Runtime` 指定准确名称或 ID；`-Agent codex` 不切换 runtime |
| 需要更换执行工作区 | 用统一入口 `-Mode run -Workspace '<workspace-slug>'` 明确选择；已有桥接路线不自动改派，需先核对原映射 |
| `Existing custom args need manual merging` | 保留已有参数与备份，人工合并权限 / 隔离设置；建队可能已完成，不要清空参数强行通过 |
| 缺少桥接路线、同名接口不受管 | 首次桥接使用统一入口 `-Mode run -Bridge` 自动补齐两队；同名接口冲突按桥接指南选择独立接口，不覆盖无关 Agent |
| 提示已有不同路由配置 | 用统一入口 `-Mode stop` 停止旧桥接并核对映射；需要独立 `-Config` 时按桥接指南操作，保留原状态 |
| 后台运行但不接单 / 不回传 | 核对本人指派、标签、状态、daemon 监视区、技能隔离及门禁；按桥接指南检查已脱敏的本地日志 |

详细参数和独立辅助脚本用法见[同步与项目初始化](./scripts/multica-sync/README.md)及[桥接指南](./docs/zh_CN/workspace-bridge.md)。
