---
name: multica-team-workflow
description: 自动发现 Multica 工作区、项目、成员、本机引擎和已有设置，交互安装或更新 QA、Dev、Review、Verify 节点，按需初始化团队调度和 GitHub 验收。
---

# Multica 团队工作流

成员说“安装”“加入项目”“修改设置”或“更新配置”时，由技能操作终端并在对话里提供选择。能读取的信息一律先自行读取，不要求成员查找 ID、复制 Token、编写 JSON、手动执行命令或从后台抄配置。仅评审代码时不要登录或部署。遵守目标仓库的 Git 授权规则。

## 默认入口

从目标 Git 仓库执行，SKILL_DIR 使用本技能的可信绝对路径。先定位仓库和 origin，检查本机 Python 3.10+、Git、Multica CLI（按 0.15.0 编写），开发、审查和验收节点同时检查 gh。优先使用已安装的可执行文件。

```text
python "<SKILL_DIR>/scripts/wizard.py" --non-interactive
```

安装和更新共用该入口。更新当前项目时加 `--reuse`，自动检查并沿用唯一的历史 Workspace 和 Project。成员要求更换目标时去掉该参数。终端用户也可直接运行无参数的 `setup_workflow.py` 打开交互向导。旧的完整参数模式仅用于已有自动化。

1. 向导先尝试读取可访问的 Workspace。已有服务器配置但缺少登录态或凭据过期时自动执行 `multica login`。空白配置在非交互模式下不会静默连 Cloud，确认使用 Cloud 后传 `--setup-cloud`（或先运行 `multica setup`）完成登录和 daemon 初始化；自托管部署请先运行 `multica setup self-host`，不要误连 Cloud。多环境隔离可统一传 `--profile`。成员仅需完成浏览器授权，等待登录完成后继续。Token 由 CLI 自行保存使用，禁止打印、复制、索取或写入项目。不要把网络故障当成需要重新登录。
2. 退出码 2 代表需要选择。将返回的候选名称以编号或选择按钮展示给成员，保留 ID 映射，不展示整段 CLI 数据。每次带上已经选择的参数重跑。已有明确选择则直接匹配，无须重复询问。
   - `--workspace`、`--project` 接受名称或 UUID。先选 Workspace，再列出其可访问的非归档项目。只有一个选项时自动选中。同名时用 slug、项目状态、描述等辅助辨认，由技能传入准确 ID。不会切换全局默认 Workspace。
   - 当前账号、成员代号、默认分支、现有角色和 Runtime 绑定都自动获取。技术负责人优先沿用原设置，其次选项目的人类负责人。缺失或需要更改时从成员列表选择并传 `--tech-lead`。代号或分支有明确要求时可用 `--member`、`--branch`。
   - 只绑定本人当前机器的 Runtime。主机名匹配多个 daemon 或无法唯一匹配时展示本人的设备名和 daemon ID，由成员选当前设备并传 `--device`。没有在线 Runtime 时检查本机 daemon 和已安装的引擎，按授权用 `--start-daemon` 启动并重新探测。不得静默借用其他机器。
   - 首次安装展示已识别的引擎，询问成员希望承担哪些职责。用 `--roles "qa=claude dev=codex,claude review=claude verify=codex"` 传递选择。可省略不承担的角色。同一引擎有多个 Runtime 时由技能传入对应 UUID。更新未指定角色时自动复用。仅新增或调整一个角色时，先读取原配置，合并后传**完整角色集合**，省略已有节点会使其停止接单。
3. 退出码 0 表示已生成预览或已执行。退出码 1 时先根据错误检查权限、网络、重名和设备状态并自行恢复。预览应说明目标项目、分支、负责人、角色和新增、更新、停用范围。确认用户已授权相应范围后使用相同参数追加 `--apply`。不额外要求成员重复确认已明确授权的操作。预览不创建 worktree 或修改项目。浏览器登录和显式启动 daemon 属于独立本机操作。
4. 完成后检查本机清单、worktree 和远端 Agent 配置，重跑预览确认 Unchanged。汇报变更、剩余阻塞与验证范围，不把节点注册等同于全队上线。

工作流版本 3 将验收阶段和实际测试的提交写入验收记录。所有节点与团队清单必须使用相同的仓库、目标分支和版本。升级时先完成在途交接，逐台更新节点，再同步团队清单并重启调度器。详见[版本升级步骤](references/automations-checklist.md#升级到工作流版本-3)。

## 安装和更新行为

所有节点按 `角色-成员-机器名-引擎缩写` 命名，例如 `QA-Alice-home-cc`、`Dev-Alice-office-cd`、`Verify-Alice-home-agy`。角色为 QA、Dev、Review 或 Verify。Claude 用 cc，Codex 用 cd，Antigravity 用 agy，Grok 用 gk，其余引擎使用小写 provider。绑定 Runtime 时仍使用完整 provider。

默认自动取本机短主机名并转为小写。成员说“这台叫 home”时传入 `--machine home` 并沿用保存的别名。`--device` 只用于定位 Runtime。重名时先确认是否来自另一台电脑，禁止覆盖其他机器上的同名节点。更新时核对成员、项目、本机 Runtime、角色和引擎。旧清单中的 Workspace 和项目名称必须能唯一解析到所选 UUID。符合托管条件的节点原地改名，保留 ID 和独占的旧 worktree。共享目录原样保留，各引擎改用新目录，未提交工作需先核实归属。缺少托管标记的同名远端节点必须人工确认，禁止自动接管。

- 每个节点使用独立的 `../wt-<仓库和项目摘要>-<节点名>`。本机清单 `.multica/local-node-<成员>.json` 自动记录节点、账号和 Runtime 绑定，兼容旧 bindings.json。渲染后的 `.multica/skills/<节点>/SKILL.md` 直接传给 Agent instructions。不要让用户手写这些文件。
- 新增角色时自动创建节点，更新仅限本人、相同项目、受本技能管理的空闲节点。并发上限为 1。本机已保存 Agent ID 时，更新、改名、停用和恢复都要核对 ID。记录缺失或同名节点的 ID 变化时停止并人工核实。停用节点记入本机清单的 `retired_agents`，保留原工作目录和本地分支，重新选择时沿用。若有未完成派单，先等 Run 和交接结束。
- 使用独立运行身份与权限，检查 Runtime 可以访问对应目录。默认新 Agent 为私有，跨账号调度时由节点归属者传 `--allow-dispatcher <调度账号>` 仅向调度身份开放调用权限。重复指定该参数传递完整名单，省略此参数沿用历史授权。停用节点时同步改为私有，重新启用时应用当前授权名单。使用 `--private` 撤销调度授权，也会检查本项目、本人、本机同一机器别名下已停用的托管节点。
- 变更前暂停相关派单并等交接完成。新注册完成前不停用旧节点，全部成功后替换本机清单。若中断，保留 `local-node-*.json.new` 和原清单，用同一账号、同一组参数重跑，核对远端变更后再恢复派单。
- 验收节点自动检查现有 `.multica/checks.json`、仓库 CI、测试脚本和构建入口。已明确的命令由技能生成或保留，只有无法推断的验收要求才询问成员。禁止采用无效占位检查。验收节点需要可用的本机 Docker Linux 引擎和预装依赖的本地可信镜像。安装预览就会检查命令格式和镜像可用性。配置示例见[运行手册](references/automations-checklist.md)，旧命令数组需配合环境变量 MTW_CHECK_IMAGE。不要在会被 PR 切换版本的工作区安装可信脚本。

## 团队初始化或更新

独立调度机使用 `--team-only --reuse` 更新，向导在登录前读取 `.multica/team.json` 的 Profile，沿用其 Workspace、Project、分支和负责人。显式指定的 Profile 优先。应用前仍要检查账号权限和项目归属。

仅在用户要求配置全队调度时，在指定的唯一调度机增加 `--team`（若调度机不运行本地引擎，使用 `--team-only`）。先读已有 team.json 和项目 Agent，核对跨账号调用权限、分支保护及[运行手册](references/automations-checklist.md)。预览阶段即检查队列成员、角色完整性、Workflow、标签与 QA Autopilot。向导自动生成团队清单、沿用既有优先顺序并发现新节点，配置 Workflow、标签和 QA Autopilot。若角色尚不齐全，保留已注册节点，等对应成员加入后重跑。普通成员安装不更改全队设置。

```text
python "<SKILL_DIR>/scripts/dispatcher.py" .multica/team.json
```

以上为只读派单预览。获授权后追加 `--apply --interval 60`，通过单机服务管理器运行。调度机使用目标仓库下的 `.multica/team.json`，需能只读访问 origin，关单前会核对目标分支。配置变化后重启该进程加载新清单。不要同时开启旧的后台派单或 Watchdog。对远程操作、实际 PR 合并和本地测试分别说明验证情况。

## 实现审查前置

开发或修复后的固定流程为 Devbot → Reviewbot → Verifybot。Devbot 上报 review 后进入 review:pending；Reviewbot 审查具体 PR 基准与 Head，驳回则交回 Devbot 修复并重新审查，通过才进入 verify:stage-1。审查驳回与开发失败、验收失败共享三次失败预算。每个 Review 节点有独立 worktree，可用 --review-engines 或 --roles 配置；团队清单必须包含 review 池。缺少 Review 节点时任务等待，不绕过审查。部署迁移步骤见运行手册。
