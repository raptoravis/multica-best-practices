---
name: multica-team-workflow
description: 安装、更新或 cleanup 清理 Multica 原生 Agent 与 Autopilot 团队工作流，自动发现项目、成员、本机引擎并配置原生派单和 GitHub 验收。
---

# Multica 团队工作流

用户要求调度采用 Multica 原生机制：使用原生 Agent、Workflow 和 Autopilot，不部署独立常驻 dispatcher.py、service.py、Windows 计划任务、systemd 或外部轮询器。现有 dispatcher.py/service.py 仅供旧安装诊断与清理。向导已实现四类原生执行节点、Issuebot、Scanbot、极薄壳 Dispatch Agent、原生状态工单、QA 派发、开发派发、CI 失败修复与功能扫描 Autopilot。Dispatch Agent 每次被 Autopilot 唤醒后调用无状态单轮脚本 `scripts/native_dispatch.py`，全部运行状态均直接存放在 Multica Issue（CONTROL 与业务单 metadata）上，不写本机可变状态文件；执行节点交接仍只使用 Multica 原生命令，禁止调用旧版 dispatcher.py/node.py/gate.py/service.py。必须回读原生 Run 与 heartbeat 后才报告上线。

成员说“安装”“加入项目”“修改设置”“更新配置”“cleanup”或“卸载清理”时，由技能操作终端并在对话里提供选择。能读取的信息一律先自行读取，不要求成员查找 ID、复制 Token、编写 JSON、手动执行命令或从后台抄配置。仅评审代码时不要登录或部署。遵守目标仓库的 Git 授权规则。

## 核心原则：自动流转优先

整个工作流必须坚决遵守**自动流转优先原则**：
- **能自动解决和自动流转的，一律自行解决并自动流转**，不得动辄中断或上报 `human` 将本可自动处理的工作转嫁给人类。
- **仅在真正必要时才停下等待人工确认或解决**：真正高风险且超出已授权限的操作（如破坏性操作、生产/付费变更、强推或绕过分支保护、未获明确授权的 Git 提交/推送/合并）、即便在项目代码、配置、文档与运行状态中充分核实后仍无法确定的产品意图或外部依赖/凭证/环境缺失，以及达到重试上限或身份/状态冲突无法安全自愈的异常。
- 技能自身在安装、更新、修复与恢复操作中同样遵守此原则：凡已有明确授权或可在项目与远端状态中核实判断的步骤直接完成并回读验证，不重复打断确认。

## 默认入口

从调用技能的当前项目执行，SKILL_DIR 使用本技能的可信绝对路径。先定位目标代码仓库和 origin，检查本机 Python 3.10+、Git、Multica CLI（按 0.15.0 编写），开发、审查、验收和派单节点同时检查 gh；安装或更新本机节点时同步检查 `ego-browser` 和 `cua-driver`。优先使用已安装的可执行文件。配置缓存保存在当前项目的 `.multica/cache/<目标仓库代号>/`，不要写入目标代码仓库；由技能确定绝对 CACHE_DIR，并在每次安装、预览和更新中显式传入 `--state-dir`。不同目标使用不同缓存目录，缓存中的 repo_dir 明确记录目标仓库路径，避免按缓存目录位置推断仓库。

### 本机工具前置安装（`ego-browser` 与 `cua-driver`）

执行安装、更新或管理员接管（`--switch-admin accept`）前（仅评审代码、`--mode cleanup` 或 `--switch-admin release|grant` 时跳过），先运行前置检查确认本机已安装且可用 `ego-browser` 和 `cua-driver`；已安装且可用则直接跳过，不擅自升级或重装：

```text
python "<SKILL_DIR>/scripts/local_tools.py"
```

向导（`wizard.py`、`setup_workflow.py` 与 `--switch-admin accept`）也会在登录和修改配置前自动复核这两项工具，任一缺失或健康检查未通过时会直接阻止继续并输出处理指引：

- **`ego-browser`**：检查 `ego-browser` 可执行文件及 `ego-browser skill` 是否正常输出指南。若缺失，按本机 `ego-browser` 技能的安装指引执行对应平台官方安装（Windows 使用 `powershell -NoProfile -ExecutionPolicy Bypass -File "<ego-browser技能目录>\scripts\install.ps1"` 并提前提醒用户确认 UAC 弹窗；macOS 使用 `sh "<ego-browser技能目录>/scripts/install.sh"`；无本地技能脚本时引导从 `https://lite.ego.app/` 安装），待用户完成首次 GUI onboarding 后复核；若 `ego-browser skill` 报 `Unknown command`，经用户确认后执行 `ego-browser upgrade`（不支持时重装）。
- **`cua-driver`**：检查 `cua-driver --version` 与 `cua-driver doctor`。若缺失，告知用户后执行官方安装命令（Windows PowerShell：`irm https://cua.ai/driver/install.ps1 | iex`；macOS / Linux：`/bin/bash -c "$(curl -fsSL https://cua.ai/driver/install.sh)"`），安装完成后复核 `cua-driver --version` 与 `cua-driver doctor`（macOS 若缺辅助功能/录屏权限，引导用户执行 `cua-driver permissions grant`）。
- **`playwright-test-agents`（启用管理员专用 `Testbot` 时必需）**：运行 `python "<SKILL_DIR>/scripts/local_tools.py" --playwright --repo-dir "<目标代码仓库>" --playwright-root "<Playwright子目录>" --test-engine "<引擎>"` 检查本机 Node.js/`npx` 与目标仓库（或 `--playwright-root`）的 `@playwright/test >= 1.56`。缺失或版本过低时在目标前端/测试目录执行 `npm install -D @playwright/test@latest && npx playwright install chromium`；`claude`/`codex` 引擎由向导优先使用预检仓库中已安装的 Playwright，在 `Testbot` 专用 worktree 内按需运行 `playwright init-agents --loop=<engine>`，保留已有定制代理定义。Claude 目标目录已有 `.mcp.json` 时跳过初始化，避免覆盖现有服务。`antigravity` 等无官方 `--loop` 的引擎采用 `npx playwright run-test-mcp-server` + 内嵌 Planner/Generator/Healer 规程。
- 上述必需工具补装完成后重新运行 `python "<SKILL_DIR>/scripts/local_tools.py"`（启用 Testbot 时追加 `--playwright`）确认均返回 `OK` 再继续执行向导；若刚安装完但当前终端尚未刷新 `PATH`，提示用户确认新终端与 Multica daemon 可读取更新后的 `PATH`。

```text
python "<SKILL_DIR>/scripts/wizard.py" --non-interactive --repo-dir "<目标代码仓库>" --state-dir "<CACHE_DIR>"
```

安装和更新共用该入口。发现已有缓存且没有明确选择时，先询问“沿用哪一套 / 创建新的一套”，不能默认覆盖旧套。`--reuse` 沿用已有设置；多套缓存时使用 `--set <套件ID>` 明确选择。更新会沿用该套的 Workspace、Project、角色、模型、effort、名字和 Agent ID。成员要求更换目标时去掉该参数。终端用户也可直接运行无参数的 `setup_workflow.py` 打开交互向导。旧的完整参数模式仅用于已有自动化。

### 已确认设置的持久化

成员明确选择的设置必须落实到脚本、原生资源和所选套件缓存，不能只留在本次对话或诊断记录。再次运行先发现并选择原套件，使用 `--reuse --set <套件ID>`；不因换了安装会话、机器显示名或模型目录优先级就重新选择。缓存和资源账本是准确 ID 与个人选择的保存位置，保留它们；共享技能中不硬编码个人账户、项目或本机路径。

| 设置 | 后续运行规则 |
| --- | --- |
| 管理员／成员 | 项目已有管理员时后来者加入为 member；不提供仅调度模式 |
| QA、Dev、Review、Verify、Dispatch、Issuebot、Scanbot、Testbot（可选） | 沿用本套完整角色集合及各自 engine、Runtime、model、effort、名字、空或自定义 postfix 和 Agent ID；Testbot 为管理员侧单并发全层级测试节点，可独立指定 `--test-engine` / `--test-model` / `--test-effort` 与 `--test-publish allow|deny` |
| 浏览器优先级 | 除不访问网页的 Issuebot 与负责单测/集成测试/Playwright Test Agents 的 Testbot 外，其他角色需要操作网页时优先使用 `ego-browser`，先运行 `ego-browser skill`。更新后回读各节点 instructions，实际使用情况以 Run 的工具记录为准。派单仍只用原生 CLI |
| 原生自动化（四条基础 + 可选 Testbot） | `mtw:派发QAbot自动化` 每 30 分钟，`mtw:派发Devbot自动化` 每 5 分钟，均由 Dispatch 挑选 worker。`mtw:CI失败修复自动化` 每 20 分钟检查目标分支最新 push。`mtw:Scanbot功能扫描自动化` 每 30 分钟直达 Scanbot。启用 Testbot 时增加 `mtw:Testbot测试自动化`（`13,43 * * * *`，每 30 分钟）直达 Testbot。时区均为 Asia/Shanghai |
| 业务来源门禁 | QAbot 最后贴 `mtw:source:qabot`（覆盖 `mtw:type:bug`、`mtw:type:optimization`），Issuebot 最后贴 `mtw:source:issuebot`（覆盖 `mtw:type:bug`、`mtw:type:feature`、`mtw:type:optimization`，建单入 Backlog 后由 Dev 派发自动化自动领取），Testbot 最后贴 `mtw:source:testbot`（覆盖 `mtw:type:bug`，建单入 Todo 后自动进入 Dev → Review → Verify）；三类来源严格配对创建者身份与 scope，互斥且不接受手工贴标；独立 CI 修复单按下文核实 Dispatch 和 GitHub 来源 |
| Codex custom_args | 除 Issuebot 外使用下文 best-practices 受管默认，已有非空自定义值保留 |
| 任务网络兼容项 | 保存并复用 `managed_task_environment`，仅给目标 Codex 的缺失/空环境项补齐，保留非空自定义值 |
| Verify 交付授权 | 安装成员分别决定提交、普通推送和 PR 合并，在本套 local-node 清单中保存 `verify_git_authorization`。只写入本人本套 Verify 的原生指令，禁止代其他成员授权 |
| Runtime 认证来源 | 同一 Runtime 保留 `auth_context.expected_runtime`，实际 Run 的历史核对另存，不按当前会话静默改绑 |
| 暂停和额度恢复 | 保留每条规则原状态，历史 quota_blocked 不因更新自动恢复 |

Codex 派发节点首次配置默认使用快速模型 `gpt-6.2-sol`、effort `medium`，先校验本机实时目录可见且支持该 effort。派发涉及多步骤 claim/handoff 与原生状态核对，采用 Sol medium；不默认使用 Astra。模型不可见时停止并从实际目录明确选择，不暗中回退 Astra。更新沿用本套已保存的 model/effort；成员明确要求改用快速模型时，修改原 Dispatch 并保存选择。全角色选择 Codex、空 postfix 等个人决定保存在套件中，不强加给其他安装。

应用后逐项回读并重跑只读预览；只有需变更的设置才应出现 Update/Register。维护记录不能冒充当前 Run 验证；保存期望账户来源不代表 daemon 启动环境已永久改变。

首次安装必须先选择模式：`--mode member` 为普通成员，仅安装本机节点；`--mode admin` 为管理员／调度机，保留本机节点并配置 Issuebot、Scanbot、团队队列与四条基础自动化，可另启用 Testbot 及其自动化；`--mode cleanup` 为卸载本安装创建的资源，包括缓存，默认先预览。不提供仅调度模式，旧的 `--mode dispatcher` 和 `--team-only` 参数在读取或修改安装前拒绝。未指定且缓存未保存模式时，向导退出 2 并提供选择，不得静默按普通成员完成。安装模式记录为 installation_mode，后续更新沿用；cleanup 是一次性操作，不覆盖已保存的安装模式。旧缓存没有该字段，或保存的是已移除的 dispatcher 模式时，先选择支持的模式；迁移沿用原 Workspace、Project、Profile、分支和准确资源 ID，选择 admin 后须选择本机职责。--team 兼容 admin，已有明确授权时直接匹配。模式表示工作流职责，不提升系统或 Workspace 权限；管理员模式需核对实际账号权限。

选定 Workspace 和 Project 后先读取该项目的原生派单入口，包括暂停中的规则。项目已有管理员时，后加入的人按普通成员接入；即使选择 admin 或兼容的 --team，也说明原因并改为 member，只配置本机执行节点，把最终模式保存为 member，不修改现有 Dispatch、Issuebot、Scanbot、自动化、Workflow、标签或团队队列。节点仍按原规则授权，由原管理员同步队列。原管理员沿用具有准确资源 ID、账号和项目归属的缓存时允许更新；同账号在另一套缓存安装也不能按名称接管。多个派单入口、原记录身份变化、未完成迁移或无法读取规则时停止核实。应用前再次读取规则，发现新管理员时取消团队变更。客户端检查不提供服务端原子唯一约束，两人同时首次安装仍需避免并发初始化。

1. 向导先尝试读取可访问的 Workspace。已有服务器配置但缺少登录态或凭据过期时自动执行 `multica login`。空白配置在非交互模式下不会静默连 Cloud，确认使用 Cloud 后传 `--setup-cloud`（或先运行 `multica setup`）完成登录和 daemon 初始化；自托管部署请先运行 `multica setup self-host`，不要误连 Cloud。多环境隔离可统一传 `--profile`。成员仅需完成浏览器授权，等待登录完成后继续。Token 由 CLI 自行保存使用，禁止打印、复制、索取或写入项目。不要把网络故障当成需要重新登录。
2. 退出码 2 代表需要选择。将返回的候选名称以编号或选择按钮展示给成员，保留 ID 映射，不展示整段 CLI 数据。每次带上已经选择的参数重跑。已有明确选择则直接匹配，无须重复询问。
   - `--workspace`、`--project` 接受名称或 UUID。先选 Workspace，再列出其可访问的非归档项目。只有一个选项时自动选中。同名时用 slug、项目状态、描述等辅助辨认，由技能传入准确 ID。不会切换全局默认 Workspace。
   - 当前账号、成员代号、默认分支、现有角色和 Runtime 绑定都自动获取。技术负责人优先沿用原设置，其次选项目的人类负责人。缺失或需要更改时从成员列表选择并传 `--tech-lead`。代号或分支有明确要求时可用 `--member`、`--branch`。
   - 只绑定本人当前机器的 Runtime。主机名匹配多个 daemon 或无法唯一匹配时展示本人的设备名和 daemon ID，由成员选当前设备并传 `--device`。没有在线 Runtime 时检查本机 daemon 和已安装的引擎，按授权用 `--start-daemon` 启动并重新探测。不得静默借用其他机器。
   - 首次安装展示已识别的引擎，询问成员希望承担哪些职责。用 `--roles "qa=claude dev=codex,claude review=claude verify=codex"` 传递选择。可省略不承担的角色。同一引擎有多个 Runtime 时由技能传入对应 UUID。更新未指定角色时自动复用。仅新增或调整一个角色时，先读取原配置，合并后传**完整角色集合**，省略已有节点会使其停止接单。
   - 选择 coding agent 后，读取该引擎的实时模型目录，按职责选择明确的 model 和 effort，不能只绑定 Runtime。Codex 向导自动读取本机 `codex debug models`：首次安装使用可见目录中 priority 最小的模型，QA、Verify 优先 high，Dev、Review 优先 xhigh；不支持时沿用该模型公布的默认 effort。这是基于目录优先级与职责的默认选择，不代表性能评测结论。更新保留已有设置并校验兼容性。其他引擎由技能发现其模型和推理选项后传入；可用 `--models "codex=MODEL review.codex=MODEL"`、`--efforts "qa=high dev=xhigh review=xhigh verify=high"` 覆盖，role.engine 优先于 role，再优先于 engine。无推理控制的引擎不填写 effort。预览展示选择，写入本机清单和远端 Agent 的 model、thinking_level，并在复查时核对。
3. 退出码 0 表示已生成预览或已执行。退出码 1 时先根据错误检查权限、网络、重名和设备状态并自行恢复。预览应说明目标项目、分支、负责人、角色和新增、更新、停用范围。确认用户已授权相应范围后使用相同参数追加 `--apply`。不额外要求成员重复确认已明确授权的操作。预览不创建 worktree 或修改项目。浏览器登录和显式启动 daemon 属于独立本机操作。
4. 完成后检查本机清单、worktree 和远端 Agent 配置，重跑预览确认 Unchanged。汇报变更、剩余阻塞与验证范围，不把节点注册等同于全队上线。

工作流版本 3 将验收阶段和实际测试的提交写入验收记录。所有节点与团队清单必须使用相同的仓库、目标分支和版本。升级时先完成在途交接，逐台更新节点，再同步团队清单并重启调度器。详见[版本升级步骤](references/automations-checklist.md#升级到工作流版本-3)。

## 安装时确认 Verify 的 Git 授权

### QAbot、Issuebot 与 Testbot 的业务工单来源门禁

业务开发链（Dev → Review → Verify 暂存审查、独立验收、交付、CI 和合并后复验）同时接受三类严格配对且互斥的 Agent 来源（与独立 `mtw:type:ci-repair` 互斥）：
- **QAbot 来源（`mtw:source:qabot`）**：由 `mtw:派发QAbot自动化` 在常规功能探索（`qa_mode=standard`）中按 3:1 比例轮转穿插专用只读源码重构审计（`qa_mode=refactor`，按代码目录与「多套系统收敛 / 遗留与死代码清理 / 模块架构不合理 / 结构性性能与内存占用」四视角轮扫，无需等待线上部署同步；同时常规探索顺带发现满足证据门槛的重构机会也可提单）。发布两类互斥的可见业务工单——缺陷与功能异常归 `mtw:type:bug`，有实测或代码证据的优化项（涵盖**性能优化**与**重构优化**）归 `mtw:type:optimization`。均要求充分证据、同项目跨类型完整查重、真实 QA 创建者身份与 `mtw_native_scope`，最后贴 `mtw:source:qabot`，创建未分配 `Todo` + `mtw:attempt:0`。开放 Bug 和优化项合计达到 15 个时暂停新探索。
- **Issuebot 来源（`mtw:source:issuebot`）**：通过 Multica 或飞书聊天整理并查重后，创建未分配 `Backlog` 工单，按性质唯一标记为缺陷单（`mtw:type:bug`）、需求单（`mtw:type:feature`）或优化单（`mtw:type:optimization`），写入 `mtw_native_scope` 与 `mtw:attempt:0`，最后贴 `mtw:source:issuebot`。Dev 派发自动化核实服务端 Issuebot 创建者身份、`MTW_NATIVE_ISSUEBOT 1`、`MTW_SCOPE`、scope 与配对标签后，直接从无阶段 `Backlog`（或 `Todo`）派发给 Devbot 处理；无合规来源的普通人工或外部 Backlog 单仍保持原样不被自动升级。
- **Testbot 来源（`mtw:source:testbot`）**：管理员侧单并发专用自动化测试节点（`mtw:Test-<成员>[postfix]`，含 `MTW_NATIVE_TESTBOT 1`），围绕**单元测试 + 集成测试 + Playwright E2E（Planner / Generator / Healer）**全测试金字塔，在专用 worktree 中结合 `git diff`、`.mtw/features/` 差集与 `.mtw/tests/manifest.json` 覆盖账本维护白名单测试路径（`.mtw/tests/manifest.json`、各层单测/集成测试目录与同位测试文件 `**/tests/**` / `**/__tests__/**` / `**/*.test.*` / `**/test_*.py`、以及 Playwright E2E 的 `specs/**`、`tests/e2e/**`、`tests/seed.spec.*`、`playwright*.config.*`；可通过 `--playwright-root` 与 `--playwright-test-dir` 指定 Playwright 子目录）。当 `--test-publish allow` 获授时，仅将全部实测退出 `0` 的白名单测试资产提交并普通推送至目标分支（绝不提交生产业务源码、`.mtw/features/**`、`.github/`、`package.json`、`.env*`、`.claude/`、`.codex/`、`.mcp.json` 或报告目录）；当任一层测试定位到真实产品缺陷时，严格禁止通过删除断言或跳过用例掩盖失败，经全项目未关闭工单查重后创建未分配 `Todo` + `mtw:type:bug` + `mtw:attempt:0` + `mtw_native_scope`，最后贴 `mtw:source:testbot`，由 Dispatch 自动纳入 Dev → Review → Verify 流水线（沿用 Bug 的 `MTW_VERIFY_DELIVERY` / `MTW_VERIFY_MERGE` 授权）。

`mtw:type:bug`、`mtw:type:feature`、`mtw:type:optimization` 与 `mtw:type:ci-repair` 均留在业务看板，不属于隐藏的内部调度记录。Bug 与需求单沿用 Verify 的 `MTW_VERIFY_DELIVERY` / `MTW_VERIFY_MERGE` 授权；优化项（含性能优化与重构优化，无论 QAbot 或 Issuebot 来源）继续仅使用独立的 `MTW_VERIFY_OPTIMIZATION` 授权。

优化项（性能优化与重构优化）交付授权独立保存于本套 `verify_git_authorization.optimization`，scope 沿用该授权对象完整范围。用 `--verify-optimization-commit allow|deny`、`--verify-optimization-push allow|deny`、`--verify-optimization-merge allow|deny` 分别选择；未选择且没有同 scope 的保存值时为 deny，不继承 Bug、Dev 或 CI 修复授权。明确授权后同 scope 更新沿用，撤销同名参数传 deny。只写入本人本套 Verify 的唯一 `MTW_VERIFY_OPTIMIZATION` JSON 指令；重复、非法或缺失标记均不授予动作权限。Dispatch 按工单类型核对独立授权和同机节点，不能改贴 Bug 标签放行。优化项的自动合并仍需项目 auto、CI 策略、唯一合并名额及真实分支保护同时满足。

首次选择 Verify 时，把下面三项与角色、名字一起展示。管理员和普通成员都要选择，旧套件没有记录时也要补选。成员已明确授权的项目直接匹配，不重复询问。只安装 QA、Dev、Review 时跳过。旧版 dev_git_authorization 不授予 Verify 任何权限，首次升级要由成员重新选择。展示实际仓库、目标分支和套件，说明授权持续到撤销，适用于本套 Verify 处理的所有通过来源校验的 QA Bug 及对应回归。

1. 是否授权 Verify 在该单共享工作区的 `mtw/issue-完整UUID` 本地分支提交本单修复？用 `--verify-commit allow` 或 `--verify-commit deny`。
2. 是否授权 Verify 将该提交普通推送到同仓库的 `fix/issue-完整UUID` 并创建或更新指向目标分支的 PR？用 `--verify-push allow` 或 `--verify-push deny`。

3. 是否授权本套 Verify 在项目 auto 模式下，按指定 CI 策略核实后合并已验收的 PR？用 `--verify-merge allow` 或 `--verify-merge deny`。旧套件只有 commit 和 push 时保留这两项，单独补选 merge。管理员的项目选择不能代成员授权。

三项均包含对应的 `-after-PR编号` 分支。禁止直推目标分支、强推或绕过保护。提交或推送未授权时，自动交付在开工检查转人工。拒绝合并不影响已授权的提交与推送。安装、派单、GitHub 登录成功均不隐含授权。不得自行填入 allow。未选齐时非交互向导返回 2，带上已确认的选项继续。选择与预览要在写入节点和启用自动化之前完成。

使用 `--reuse --set <套件ID>` 更新时，在相同成员、账号、Profile、Workspace、Project、仓库、目标分支和套件范围内沿用原选择。可单独用 `--verify-merge deny` 撤销合并授权，全部撤销用 `--verify-commit deny --verify-push deny --verify-merge deny`。更换范围、新建套件或移除全部 Verify 后重新加入须重新选择。应用后核对原生 Verify 指令和本机清单，重跑预览确认 Unchanged。授权不改变平台的工作区策略。项目资源若限定只能在私有分支交付，与共享工作区冲突时单独报告，不自动切换项目资源、重派人工单或绕过仓库规则。

## 管理员选择 CI 模式

安装或接管管理员套件时展示 A 严格（`--ci-mode strict`）、B 全部实际检查（`--ci-mode configured`，默认）和 C 仅本地验收（`--ci-mode verify-only`）。独立选择合并方式。旧安装无记录时默认 B，更新、重试和接管沿用已保存模式和检查名。普通成员安装 Verify 时不选项目模式。不得为消除阻塞自行改成 C。

B 至少要有一个预期检查名。通过 gh 只读查询同仓库、同目标分支的代表性 PR，核对工作流及实际 `gh pr checks PR --repo OWNER/REPO --json name,workflow,event,state` 的 name 字段。向用户展示可核实的准确名称并纳入预览，不要硬编码某个项目。名称无法确认时让管理员选择。每项传一个 `--ci-check "完整名称"`，替换时传入完整名单。预期名称全部出现且所有实际任务成功才放行。A 要求严格分支保护和非空必需检查。C 仍核对 PR 和验收版本，不能伪造 CI 通过。所有模式遵守 GitHub 强制要求。

迁移前暂停派单并完成旧交接，先逐机更新执行节点。Verify 必须有唯一的 `MTW_NATIVE_CI_POLICY 1` 和 `MTW_VERIFY_MERGE allow` 或 `MTW_VERIFY_MERGE deny`。再由原管理员更新 Dispatch、核对 CONTROL 合并策略与 Verify 授权标记，确认 Dispatch 无合并命令后才恢复原状态。核对 team.json、native.json 与 Dispatch 的 ci_mode、ci_checks，一并回读真实 Verify 指令。CI 和复验票据从 Dispatch 取得项目策略，Dispatch 独立复查结果，运行时不得使用本机缓存代替原生配置。详见[选择 CI 模式](README.md#选择-ci-模式)。

## 管理员选择 PR 合并方式

安装管理员套件时展示目标仓库、分支和两项选择。新安装默认 `--merge-policy auto`，由获授权的 Verify 在 CI 票据内确认所选策略满足后合并精确版本。无获授权的同机 Verify 时等待人工合并。选择 `--merge-policy manual` 等待人工合并。交互向导回车接受显示的默认值，非交互预览和应用省略参数使用相同默认值。更新或管理员接管时沿用原策略，旧安装没有记录按 manual 处理。切换时显式传参，普通成员不能更改。应用前在预览中说明影响，应用后核对 team.json、native.json、embedded.merge_policy 和远端 Dispatch 指令。

上述三项授权仅限本套 QA Bug 的同仓库 PR，独立于 Verify 的提交、推送授权。Dispatch 对 GitHub 只读，只能在正常开发入口为项目唯一持有合并名额的 Verify CI 票据填写 merge_agent。Verify 必须核对本人授权、服务器 CONTROL 的 mtw_native_merge_policy 与票据、批准版本、目标基准、CI 策略和实际生效的分支保护。不得绕过人工审批、在维护期间合并或对旧票据补授权。快进、同树或核实两侧改动文件无重叠且合入内容完整时直接关单。合入树有变化且发现文件重叠或合入内容异常时须复验通过才能关单。

## 修改已有 bot 的 coding agent、model 和 effort

### 先区分当前选择的账户与 Runtime 实际认证来源

在配置过设备账户绑定的机器上，先按目标 Runtime 的 daemon ID 读取本机 `~/.multica/codex-accounts/<daemon_id>.json`。只对本机所有者匹配的内置 Codex 生效。文件包含 `daemon_id`、`daemon_profile`、`owner_id`、绝对路径 `codex_home` 和 `account_fingerprint`（账户 ID 的 SHA-256 前 16 位十六进制），禁止存放凭据。新工作区沿用设备绑定，Runtime UUID 取该工作区的实际记录。不要把旧工作区的 Runtime UUID 带到新工作区，也不要从安装会话推断设备的目标账户。

新建或改绑至已固定的 Codex 前，`provision.register` 在预览和应用时核对 Desktop profile 下的 daemon、工作区和 Runtime，借助本机 Python 的 `psutil` 检查进程的 `CODEX_HOME`，用 Codex `account/rateLimits/read` 核对账户指纹和 `ordinaryUsageAllowed`。不符、额度不可用或核对失败时停止注册，不自动改用其他账户。沿用同一 Runtime 的现有 bot 更新不要求可用额度。安装会话即使使用另一账户，也从已固定的目录发现模型。仅在 daemon 已停止、profile 和绑定均匹配时，`--start-daemon` 才能用该绑定启动。

Desktop 直接创建的 bot 沿用 daemon 环境，不走脚本的额度预检。配置了专用启动入口的机器须通过该入口启动 Desktop，升级后检查快捷方式目标是否保留。若通过其他路径启动，重新核对实际 daemon 目录。设备绑定文件和套件缓存本身都不会改变 Desktop 的进程环境。不要为修复 Multica 覆盖全局登录或复制认证文件。

coding agent 的 provider、model、effort 和登录账户是不同设置。Orca／Codex 会话选择有额度的账户，不代表独立运行的 Multica Desktop daemon 使用同一账户；它可能在另一个登录状态下启动，或从另一份 CODEX_HOME／默认 ~/.codex 生成任务认证上下文。当前会话的 `codex login status`、实时模型目录、Runtime online 或另一账户的历史 usage limit，都不能单独证明本次 Run 的账户和可用额度。

多账户场景先读取当前安装会话的 CODEX_HOME、桌面 daemon 的 profile／启动来源、所选 Runtime 的绑定和失败 Run 的时间与 ID；按本机已有诊断能力核对该 Run 实际使用的认证来源。只展示路径、账号别名或不可逆指纹，不输出、复制、索取 Token，不自动 logout/login、覆盖默认认证、换账号或重启共享桌面 daemon。无法读取当时的账户标识时明确记为“Runtime 账户未核对”，不把推测写成确定事实。向导会提示安装会话认证目录，并在 Codex 的 native.json 记录本地 auth_context；其中 runtime_account_verified=false 表示没有完成 Runtime 账户核对，不代表认证无效或账户没有额度。

同一 Runtime 的期望目录、账户指纹、daemon ID/profile 保存为 `auth_context.expected_runtime`，重跑沿用；切到不同 Runtime 不继承。旧安装的 runtime-source-change.json 仅在明确授权、Runtime ID 和实际 Run 的账户指纹/来源路径均相符时迁移。每次更新仍将当前核对状态记为未核对，历史证据保存在 last_verified_run。经授权通过原生 CLI 启动或重启该共享 daemon 时，用已保存的期望 CODEX_HOME，并等待实际 Run 核对；不能改用安装会话目录。`--start-daemon` 只在 stopped 时启动：已有绑定须同时符合本套 scope/owner、当前 profile、本机离线 Runtime 和准确 daemon ID，使用保存的 CODEX_HOME 与 `--daemon-id`，并只接受原 Runtime/daemon 重新 online；无法确认时停止，已有在线 daemon 不重启。该记录不会让未来 Desktop 自行启动的 daemon 自动继承环境；启动来源变化须重新核对，不安装外部常驻器或计划任务，不复制认证文件，也不为仅保存配置而重启运行中的 daemon。

实际 Run 返回 usage limit 时保留原始失败证据，并按配额规则暂停本安装的自动化；quota_blocked 只描述该失败 Run 引起的暂停，不代表当前所选账户没有额度。成员说明当前账户有额度时，应优先诊断是否沿用了旧账户的认证来源，不建议仅因此切换 coding agent。修正运行来源必须使用平台或 CLI 支持的账户选择机制；不得复制 auth.json 或自行将账户凭据注入项目。需要改变共享 daemon／系统默认登录状态时，先说明具体影响并取得成员对此操作的明确授权。确认 Runtime 已绑定成员指定的可用账户、且成员要求恢复后，才用 --resume-native 并等待自然 Run 验证。若来源还未核对，报告“失败 Run 曾报额度错误，Runtime 账户待核对”，不能报告“当前 Codex 账户已无额度”。

成员要求“切换 coding agent”“更换模型”“调整 effort”时，先读取所选套件的本机清单和 native.json，展示当前 bot、coding agent、model、effort 与暂停状态，再读取本人当前设备的在线 Runtime 和目标引擎模型目录。不因配额失败自动换引擎；成员明确要求的切换可按本节执行。不要求成员手写配置或提供 Runtime UUID。只有开发或评审这项功能时，不登录或修改正在使用的部署。

`--roles` 表示完整角色集合；更换已有 bot 的 coding agent 使用 `--reuse --switch-engine`，避免新增 bot、停用旧 bot。全套原 Codex 节点（包含已有 Dispatch）切换到 Antigravity 的预览示例：

```text
python "<SKILL_DIR>/scripts/wizard.py" --non-interactive --repo-dir "<目标代码仓库>" --state-dir "<CACHE_DIR>" --reuse --set default --switch-engine "codex=antigravity" --models "antigravity=MODEL" --efforts "antigravity=none" --dispatch-model MODEL --dispatch-effort none
```

MODEL 是由技能从目标引擎实时目录发现并与成员选择匹配的实际 model ID，不把示例占位符写入配置。不猜测 Antigravity 的模型名称或其推理控制能力；有 effort 控制时选择该模型支持的级别，无此控制时用 `none` 明确清除旧 provider 的 effort。`default` 同样表示清除非 Codex 引擎的显式 effort；Codex 则按模型目录重新选择受支持的职责默认值。切换 provider 必须选择新 provider 的明确模型，不继承 Codex 的 model/effort。

只切换一个角色可用 `--switch-engine "dev.codex=antigravity"`，目标也接受该设备的 Runtime UUID；多个切换以空格分隔，`role.provider` 优先于 `provider`。角色包括 qa、dev、review、verify、dispatch。保留未指定的节点和角色；同角色多 bot 切到同一 provider 会阻止操作，不能暗中覆盖。此参数必须带 `--reuse`，不能与 `--roles`、`--new-set` 或 cleanup 混用。更新 Dispatch 和共用其配置的 Issuebot、Scanbot 也可沿用 `--dispatch-engine`、`--dispatch-model`、`--dispatch-effort`；不要同时为 Dispatch 指定两种切换入口。

切换保留 Agent ID、展示名、local_name、worktree、分支、调用授权和资源账本；名字中的旧引擎缩写不自动改写。需要改名时显式传 postfix。应用前核对节点归属和精确 ID、目标 Runtime 属于当前设备且在线、节点空闲且没有未完成交接。预览与重试使用相同参数，完成后回读 Runtime/model/effort 并再次预览确认 Unchanged。

只调整模型或 effort，无需 `--switch-engine`：使用 `--reuse --models "dev.codex=MODEL" --efforts "dev.codex=high"`，Dispatch 使用对应 `--dispatch-model` / `--dispatch-effort`。未指定的设置沿用，不能把缺少模型目录或依赖当成验证通过。

成员明确要求只修改 Dispatch 的 model/effort 时，也可按原生 `agent update <准确ID> --model MODEL --thinking-level EFFORT` 定向更新这两个字段。先核对套件、账号、项目 scope、名字、Runtime 与原 model/effort，并读取原生任务与该 Runtime 对应 daemon profile 的状态；不把默认 profile 的 stopped 当成桌面 daemon 已停止。若忙碌来自在途或排队 Run，只修改后续执行配置，保留现有 Run、票据、队列和两条自动化的暂停状态，不取消任务或重启 daemon，也不同时修改 instructions/Runtime/权限。更新前再次核对精确身份与原设置，更新后回读，写回 native.json 中同一 Dispatch 的 model/thinking_level；保留其余缓存字段。读取后续自然执行的 Run 验证新模型，不能手动制造业务 Run。更换 provider、instructions 或角色仍须等待节点空闲与交接完成。

已因配额暂停的 Dispatch/QA 规则在切换后继续暂停。只有成员确认目标 provider 可用并明确要求恢复时才追加 `--resume-native`，然后等待自然 Run 并回读 heartbeat；不能把 bot 配置更新成功当作恢复上线。

## 安装和更新行为

所有本技能拥有的管理资源展示名统一使用 `mtw:` 前缀：所有受管 Agent、共享视图、受管 Autopilot、工作流标签、专用 Workflow、CONTROL 和 QA Session 内部工单标题。模型、引擎、Runtime、ID、Git 分支、文件路径和 `mtw_*` 协议键不属于展示名，不作冒号迁移；借用的自定义 Workflow、其他人的资源、真实业务 Issue 标题保持原样。`resource_prefix.py` 按资源账本准确 ID 原地迁移管理资源，登记 pending 并回读后更新账本；新安装自动采用前缀。Agent 更新通过现有改名流程迁移，保留 local_name、目录、Runtime、权限与 Agent ID，改名前须暂停本套规则并等待节点及交接空闲。旧 `mtw-` 自动化名继续用于精确 ID 的历史兼容识别，不能按同名接管。


除 Issuebot 外，Codex 执行参数沿用 best-practices 分支 `scripts/multica-sync/agent_args.py` 的受管默认：`["-c","sandbox_mode=\"danger-full-access\"","-c","approval_policy=\"never\""]`。这会使本安装的 Codex 节点使用完整访问且不请求交互批准，首次配置时在预览中说明。只给新建或 custom_args 为 null/空数组的目标 Codex Agent 补齐，远端回读准确 ID、名字、Runtime、归属和完整数组，并写入本机清单；已有非空自定义参数原样保留，其他 provider 默认不注入 Codex 参数。显式切换 provider 时只清除这组受管 Codex 参数，非受管参数阻止切换。不要为此改动宿主日常 Codex 配置、关闭 Windows sandbox 设置、扫描或覆盖无关 Agent；模型与 effort 继续使用实时目录和原生字段。

Multica 隔离任务不一定继承宿主 CLI 的网络配置。首次选择任务兼容项时，按当前已解析 profile 和官方 MULTICA_TASK_CONFIG_ROOT 目录规则读取宿主配置，不跨 profile 借用偏好。仅当明确设置 `disable_tls_mlkem=true` 或 `GODEBUG` 中显式 `tlsmlkem=0`，保存 `managed_task_environment={"GODEBUG":"tlsmlkem=0"}`；显式 tlsmlkem=1 不启用。已有空映射也作为决定保存，重跑不按新的宿主环境重新推导。通过官方 `agent env get/set --custom-env-stdin` 只给本套目标 Codex Agent 的缺失/空项补齐；非空 GODEBUG 与其余环境保留，用官方 `****` 占位保留已有密钥，不打印值。因 CLI 连空值也掩码，需在内存用 --show-values 判断受管项及完整键集合，写前复读并检查准确身份和空闲状态，写后回读；平台无原子环境条件写入，若有外部同时编辑应串行操作。local/team/native 清单传递同一选择，不修改系统全局环境、宿主认证或其他 provider。

新建名字统一为 `mtw:角色-成员[postfix]`；[postfix] 表示可选部分，默认不添加字面方括号，也不对成员代号做首字母大写。成员代号沿用缓存或规范化的小写值，除统一补齐 `mtw:` 命名空间外，已有缓存名字（包括旧格式与大小写）默认原样保留，不能因重新运行技能顺手改名。

首次安装、创建新套件或首次创建 Dispatch 时，必须先让成员选择或指定 postfix；不能因为已有推荐模板就直接生成截图中的 `角色-成员-机器-cd` 名字。先展示以下方案和实际成员、设备、引擎对应的完整名字，支持选择空后缀或输入任意自定义后缀。未提供 `--postfix` 且未为所有新节点显式指定 `--node-postfix` 时，非交互向导退出 2，即使带 `--apply` 也不创建节点或 worktree；交互向导回车不会接受默认值。已有节点更新沿用原名，不重复询问或顺手改名；单独开发此功能不会重命名现有 bot。

postfix 是按原样附加的字符串，不自动补横线。推荐模板为 `-{machine}-{engine}`，只有成员明确选中后才使用；{machine} 是本机别名，{engine} 是 coding agent 缩写，{provider} 是完整 provider，{set} 是缓存套件 ID。Claude=cc、Codex=cd、Antigravity=agy、Grok=gk，其余使用小写 provider。可使用以下形式：

| 选择 | 参数 | 示例 |
| --- | --- | --- |
| 机器名 + 引擎缩写 | `--postfix=-{machine}-{engine}` | mtw:QA-raptoravis-pc-work-cd |
| 仅机器名 | `--postfix=-{machine}` | mtw:QA-raptoravis-pc-work |
| 机器名 + 定制后缀 | `--postfix=-{machine}-team1` | mtw:QA-raptoravis-pc-work-team1 |
| 任意后缀 | `--postfix=-night` | mtw:QA-raptoravis-night |
| 实际需要方括号 | `--postfix=[{machine}-{engine}]` | mtw:QA-raptoravis[pc-work-cd] |
| 空后缀 | `--postfix=` | mtw:QA-raptoravis |

通过终端调用时把包含空格、方括号或模板的整个参数加引号，例如 `"--postfix=-{machine}-{engine}"`。每节点可用可重复的 `--node-postfix role.provider=SUFFIX` 覆盖，如 `--node-postfix dev.codex=-A --node-postfix dev.claude=-B`。同角色多引擎配固定/空后缀导致重名时必须请成员区别后缀，禁止暗中覆盖或改用大小写制造另一名字。

缓存名字独立于当前机器和模板。仅显式传 --postfix、对应 --node-postfix，或改变模板实际引用的 --machine 时才重算展示名；角色被停用后恢复也优先沿用其缓存名字。改名保留 Agent ID、节点引导目录和稳定 local_name；Issue 源码 worktree 不按 bot 名字命名。展示名可含中文、空格和普通标点，不能含控制字符或末尾空白；节点引导目录和 instructions 路径使用独立、安全的 local_name；Issue 源码目录与分支使用完整 Issue UUID，不把任意 postfix 拼进路径或分支。

### 多套 bot 配置

每个目标基础缓存可保存多套：原有目录 `<CACHE_DIR>` 兼容为 default，新增套件用同级 `<CACHE_DIR>--<套件ID>`，不搬动或覆盖旧缓存。`set.json` 记录套件 ID、基础目录标识、实际主机、账号、项目和配置阶段；各套自己的本机清单/native.json 保存名字、ID、Runtime、model/effort 和角色。套件 ID 与名字后缀互相独立，需要把套件 ID 放进名字时显式用 {set}。

创建另一套用 `--new-set --set office`，选择角色和 postfix；省略 --set 时向导生成可用 ID并显示，后续预览、应用和重试都要带上该明确 ID。重复指定同一个新套 ID 在本机恢复/沿用这一套，不另造重复 bot；真正再建一套选另一个 ID。默认可沿用同项目的 Workspace/Project/分支上下文，但不会复制旧节点 ID、旧 Runtime 绑定或停用旧节点，也不会默认继承管理员模式。

另一台机器再次运行时同样可新建一套，使用该机器自己的 Runtime；复制过来的缓存允许作为项目上下文，不跟随旧电脑的绝对缓存路径。旧机器的套件不能因新机器上线被悄悄重新绑定。若有名称冲突（包括只差大小写），请选不同 postfix，不按同名接管；明确选择沿用时核对原 ID 和设备。新套的普通成员节点注册完成后，由管理员同步原生队列才能接单；同项目仍只有一套 QA/Dev 原生派单，不能为第二台机器重复复制派单自动化。

需要更换机器别名时可用 --machine；--device 只用于定位 Runtime。更新、改名、停用、授权和恢复都限定当前选择的套件、当前账号和本机 Runtime。--private 不扫描或撤销别套 bot 的授权。缺少缓存 ID、同名对象 ID 变化或目录归属无法核实时停止，不能接管。

- 每个节点保留引导目录（默认在目标仓库旁的 `../wt-<仓库和项目摘要>-<节点名>`；可通过 `--worktree-root <绝对目录>` 统一指定引导目录与每 Issue 共享工作树根目录，并持久化到套件缓存中）。已有工作树的套件在更新和接管时沿用本机原根目录，不支持直接改路径。首次安装无缓存 `worktree_root` 时，向导交互模式会提示确认根目录，由技能代跑时也应先询问成员是否指定自定义目录，避免默认落到仓库父目录后再迁移；QA 在自己的目录探索，Dev/Review/Verify 的源码工作改在每 Issue 共享 worktree，不能回退到引导目录改代码。本机清单 `<CACHE_DIR>/local-node-<成员>.json` 自动记录目标仓库路径、节点、账号和 Runtime 绑定，兼容旧 bindings.json。渲染后的 `<CACHE_DIR>/skills/<节点>/SKILL.md` 直接传给 Agent instructions。checks.json 和 team.json 同样保存在 CACHE_DIR。不要让用户手写这些文件。迁移旧配置时先复制并保留原清单和节点 ID，使用新 --state-dir 预览、应用并回读远端 instructions；确认 Unchanged 后才清理目标仓库中由本技能生成且内容未变化的旧缓存，保留原 worktree 和其他文件。
- 新增角色时自动创建节点，更新仅限本人、相同项目、受本技能管理的空闲节点。QA、Dev、Review、Verify 按各自的并行上限执行，Issuebot 独立配置，默认 3，Dispatch、Scanbot 并发上限为 1。本机已保存 Agent ID 时，更新、改名、停用和恢复都要核对 ID。记录缺失或同名节点的 ID 变化时停止并人工核实。停用节点记入本机清单的 `retired_agents`，保留原工作目录和本地分支，重新选择时沿用。若有未完成派单，先等 Run 和交接结束。
- 使用独立运行身份与权限，检查 Runtime 可以访问对应目录。普通成员首次加入（含从管理员模式转入）时，核实同一 Workspace、项目、仓库、分支的 QA 和 Dev 两条原生派发规则，包含暂停中的规则。两条规则须指向同一可见 Dispatch，且其所有者与两条规则创建者相同。自动授权仅接受服务端项目负责人（lead_type=member）或工作区 admin、owner，不能用本机选择的技术负责人代替。预览展示该账号，应用前复查规则、定时触发器、成员管理身份和 Agent 范围，仅向该账号开放本套执行节点，写入后回读并保存授权。无派发入口、私有 Dispatch 不可见或管理身份无法确认时新节点保持私有。身份冲突或已保存的自动授权无法复核时停止。切换为管理员时撤销原成员模式的自动授权，保留显式授权名单。
- CLI 0.16 未返回定时触发器创建者时，依据本向导使用同一账号创建规则和触发器的约定，以两条规则的共同创建者为调度账号。若触发器由其他人重建，需核实实际调度账号。更新不自动替换已保存的派发身份，也不自动给旧安装补授权。节点所有者可用 `--allow-dispatcher <调度账号>` 明确指定或覆盖，重复传入完整名单。`--private` 可拒绝或撤销授权，后续更新沿用，亦检查本套已停用的托管节点。停用节点时改为私有，重新启用时应用当前授权名单。
- 变更前暂停相关派单并等交接完成。新注册完成前不停用旧节点，全部成功后替换本机清单。若中断，保留 `local-node-*.json.new` 和原清单，用同一账号、同一组参数重跑，核对远端变更后再恢复派单。
- Verify 在该 Issue 与 Dev/Review 共用的 worktree 中优先通过 `native_verify.py` 独立执行 `checks.json` 的可信命令，覆盖依赖准备、构建、全量与专项验证；不需要 Docker，不调用 gate.py/node.py。向导脚本不会主动改写已存在的 `checks.json`；安装或 `cleanup` 重装时若 `<CACHE_DIR>/checks.json` 缺失，由技能先读取目标仓库的 `MULTICA.md`、`.github/workflows/`、`package.json`、`pyproject.toml` 等真实构建/CI 配置，核对本机工具链并在目标分支基线实测全部退出 `0` 后再生成 host 模式 `checks.json`（禁止占位检查，禁止写入当前基线本身已失败的命令）。生成 `checks.json` 时：1）对含 PR diff 空白检查的仓库默认开启 `"diff_whitespace_check": true`（在 stage-1 自动前置 `git diff --cached --check`）；2）对前后端或多包仓库优先将公共轻量检查放 `"commands"`、将目录专属的重型依赖/构建/测试放 `"scoped_commands": [{"paths": [...], "commands": [...]}]`，避免纯后端/纯前端单互跑无关构建。旧 Docker 配置需先迁移为 host。代码、命令、状态和实测 SHA 必须来自本次真实执行。


## 执行节点并发设置与自动合并串行

安装和更新通过 `--dev-concurrency N`、`--qa-concurrency N` 分别指定每个本机 Dev、QA Agent 的并行上限。范围 1–50，首次及无记录的旧套件默认各 3。用户指定数量时直接传入，未指定时复用本套 local-node 的 worker_concurrency。角色停用再加入、改名或切换引擎保留选择。Review 和 Verify 默认跟随本套 Dev 的上限，旧版清单中固定为 1 的节点若没有对应个人选择则按跟随升级。`--review-concurrency N`、`--verify-concurrency N` 独立固定为 1–50，传 `dev` 恢复跟随。worker_concurrency 中保存 `dev` 或指定数字，原生 max_concurrent_tasks 始终为本次解析出的整数。Issuebot 并发独立设置，默认 3。Dispatch 和 Scanbot 固定为 1。预览列出每节点上限，应用前要求相关节点空闲且无未完成交接，保留自动化暂停、hold 和现有票据。

应用后核对原生 max_concurrent_tasks、本机节点清单和四类执行节点指令中唯一的 MTW_NATIVE_CONCURRENCY。管理员刷新成员池，复查 team.json 和 native.json 的 worker_limits、Dispatch 的 embedded.pools 和 MTW_NATIVE_WORKER_CONCURRENCY 1。旧节点无标记只接受并发 1。成员修改后由原管理员同步，配置不符时停止该节点的新派单。

Dispatch 逐个核对不同 Issue 的实际占用及预留，同一工单严格串行。QA 逐个创建独立会话，CONTROL 的 mtw_native_qa_session 只保护尚未确认的创建请求。独立工单的 claim 和 Run 核实并持久化后才释放创建键。无法确认时保留记录，不重复创建。支持并行的 QA 入口每轮最多 36 次业务写入，每张新探索单预留 12 次，其余入口仍限 20 次。不得改动共享 daemon 上限或启动额外调度服务。

Review 和 Verify 只接受原生 Dispatch 的有效票据，并发设置不改变调用权限。不同工单可并行验收，等待 CI 或人工合并时确认原 Run 终态且没有活动或排队任务后释放执行名额。等待 CI 使用 `awaiting_ci`，等待合并使用 `awaiting_merge`。两者都不扣失败预算。

项目的自动合并串行。升级先核对没有旧在途合并，再核对 Dispatch 和所有 Verify 的 `MTW_NATIVE_MERGE_SLOT 1`，CONTROL 的 mtw_native_merge_policy 包含 `merge_slot=mtw_native_merge_slot` 和 `max_concurrent_merges=1`。仅单并发 Dispatch 在正常开发入口写入项目级唯一合并记录，Verify 在合并前逐项比对 scope、Issue、PR、COMMIT、BASE、ticket、Verify ID。请求或交接不明时保留记录核实，不按超时释放或给其他 PR 授权。不得在安装、清理或管理员切换时清除未完成记录。健康检查报告 `merge_slot_held`。此协议依赖单写者，不提供平台原子锁，也不约束外部人工合并。

## 每 Issue 独立 worktree，三个阶段共享

安装时先核对目标项目在本机的资源绑定。Multica 项目级 local_directory 的 worktree 模式会要求在每个 Run 的私有分支上交付，in_place 模式会让长任务锁住整个目录，连 Dispatch 也会排队。使用每单共享工作树时，建议保留 GitHub 项目资源，避免再绑定本机主目录。已有资源先说明影响并取得授权，仅解除对应项目、设备和准确路径的关联，不删除目录。切换前已启动或排队的 Run 可能仍沿用原绑定。

QA 不加入开发工作树。QA 只能读取仓库，在试玩、发布证据和结束前通过 git ls-remote 及可信部署信息核对远端目标分支最新 SHA。仅测试版本一致的站点，禁止在仓库内写入或切换版本。所有截图、日志保存在仓库外的临时目录。QA 的工作产出仅为 Multica Issue、附件与原生交接记录。

QA 单次探索只测一个功能的一条路径。时间上限仅作防卡死兜底，token 消耗主要通过工具调用次数、截图读取数与精简上下文控制。默认 `qa_mode=standard`，最多 60 分钟、80 次工具调用、8 张截图读取，55 分钟或 68 次调用后只收尾。Dispatch 指定剧本、起点和目标节点的多轮试玩用 `qa_mode=story`，沿同一分支推进，最多 120 分钟、160 次工具调用、10 张截图读取，110 分钟或 140 次调用后只收尾。两种模式均优先核对 DOM 和响应，前置条件无法满足立即停止。若仅因线上部署版本暂时落后于目标分支最新 SHA（部署工作流运行中或刚推新提交），QA 写入 `mtw_native_wait=deploy` 并上报 `awaiting_deploy` 立即释放名额，由 QA 派发入口在部署追平后自动同步最新版本继续执行；部署失败、环境不可用或超过等待上限（`qa_deploy_wait_budget` / `qa_deploy_wait_seconds`）才转人工。其他未完成阻塞保留原因并交人工，禁止自动续跑同版本同阻塞的任务。限额由原生 Agent 指令执行，平台不据此强制中止或限制美元费用。更新时回读 Dispatch 和 QA 的独立行 `MTW_NATIVE_QA_BUDGET 3`，新 Dispatch 跳过缺失标记的 QA，保留旧票据交接。修改模板不会自动部署或恢复已暂停的派单。

开工检查即停止的单，只有成员要求重派并核实原 Run、已消费的 human 结果、无活动运行、未创建共享工作树、没有代码改动、补丁、提交或 PR 后，才可在原单用 mtw_delivery_recheck 记录 previous_run 与本次决定，单键 mtw_archived_claim.<原RunUUID> 保存原始 claim、preflight、ticket、result、consumed 全文。回读存档后再逐键核对并移除对应旧指针，保留 scope、尝试次数和历史 Run，交由原生调度生成新票据。已有成果或不明确时仍需人工迁移。工作区托管署名与独立工作树冲突须单独处理，不能代成员更改整个工作区的署名设置。

Dev 首次接单并通过低成本 preflight 后，按本机策略在 `<worktree_root 或目标仓库父目录>/mtw-issues-<scope>/<完整IssueUUID>` 创建唯一 worktree，单键登记 `mtw_issue_workspace` 的 prepared→ready 状态、path/common_dir、机器 daemon_id、原 Dev runtime、分支和基准 SHA。Review、Verify 使用同一个物理目录，不新建审查 worktree 或临时源码副本。测试独立性来自准确 SHA、状态核验和独立证据；不把 Dev 的测试结果当成 Verify 通过。

模板 [Issue 工作区协议](templates/issue-workspace.md) 由安装脚本嵌入 Dev/Review/Verify，含 `MTW_NATIVE_ISSUE_WORKTREE 1` 和唯一 `MTW_ISSUE_WORKSPACE` 本机策略。root/common_dir 由安装从可信仓库推导，不从 Issue 文字或任意 metadata 路径直接执行。manifest 的 working_directory 保留为引导目录，三个角色另存 workspace_mode=issue-shared 和 issue_workspace_policy；改名、换引擎不改变 Issue UUID 目录。运行中只用原生 Git/Multica，不能调用 issue_workspace.py（该文件仅为安装和测试规范）。

源码在 Issue 维度隔离，Dev→Review→Verify 同单串行、前阶段 Run 真正终态且无其它同单活动/排队 Run 才交接；不同 Issue 可用不同目录并行，Dev、Review、Verify 都可按本节点并发上限处理不同 Issue。Review/Verify 在共享目录核对登记的暂存树，交付前不得切换分支或提交，合并后复验才 detached HEAD 检出；Dev 修复分支为 mtw/issue-UUID（回归加 after-PR），远程仍为 fix/issue-UUID。驳回/重试沿用原目录与分支，产生新提交时 stage-2 也在该目录依次验证真实 MERGED 与最新 TIP。

共享物理目录要求角色在同一 daemon、相同策略 root/common_dir 且具备文件访问权限。Dispatch 没有同机候选就等待，不把 Windows 路径当跨机器共享或擅自复制源码；多个机器可各自承担完整的 Dev/Review/Verify 链。准备中、路径/仓库/机器漂移、未登记的修改或未核实的 Git 操作存在时保留现场，不强制 reset/clean/checkout。ignored 服务、存档与数据库也不能成为下阶段的隐式测试输入，须停止本阶段进程、按可信命令准备测试状态。

所有受管自动化保持现有暂停/hold，部署只更新空闲节点指令并回读，不启动业务。旧节点引导目录、旧 daemon 目录和未提交补丁保留；已有工作成果/旧票据而没有共享目录记录的单先报 workspace_migration_required，不能补造 ready 或另建目录假装迁移完成。每张新 Bug 的 claim 标记 workspace_mode=issue-shared 和 delivery_mode=precommit-v2；缺少该标记的旧票据不在新目录模式下执行。新目录只在首次真实 Dev 任务中创建，不为测试在产品仓库预建 Issue worktree。

Issue worktree 跨交接、重试和合并保留，不随 Run 结束自动删除。cleanup 若发现该范围下仍有 Issue 目录会停止，保留缓存、分支和文件；先对照原生记录与真实 Git 注册核实、明确安排清理，不按目录名批量强删，也不在卸载后遗留未说明的工作树。

## 单个 bot 暂停派发和恢复接单

成员要求某个 Devbot、QAbot（同样支持 Review/Verify）暂时不接新单时，使用所选原管理员套件的准确缓存，调用 `scripts/bot_dispatch.py`。它是一次性的管理入口，不是调度器。先不带操作读取名单，按准确名字或 UUID 选择；同名歧义时用 UUID，不让成员自己查 ID。不得用删除 Agent、退出角色池、修改权限或关闭共享 Runtime 来替代暂停。

```text
python "<SKILL_DIR>/scripts/bot_dispatch.py" --state-dir "<CACHE_DIR>"
python "<SKILL_DIR>/scripts/bot_dispatch.py" --state-dir "<CACHE_DIR>" --pause-bot "mtw:Dev-成员" --pause-bot "mtw:QA-成员"
python "<SKILL_DIR>/scripts/bot_dispatch.py" --state-dir "<CACHE_DIR>" --resume-bot "mtw:Dev-成员"
```

默认只读预览；成员明确要求暂停或恢复后，核对预览并追加 `--apply`，无需重复批准。可重复传入不同 bot，不能对同一个 bot 同时暂停和恢复；不传操作只查看状态。多个套件时传对应套件的真实缓存路径。入口核对当前账号是原安装管理员、Dispatch 准确 ID/Runtime/scope、原生控制工单身份和池内 worker 身份；普通成员请由该项目管理员操作，不借用账号。

状态只保存在原生 CONTROL metadata 的独立 `mtw_dispatch_pause.AgentUUID` 键：暂停为字符串 `paused`，恢复删除该键；不以本地副本作权威，不改写整个 metadata。幂等重复操作保持结果，失败或批量中断后先重新读取再继续；这是多个独立节点操作，不承诺整批原子性。每 bot 占一键，受平台 50 键/8KB 限制，不能为腾空间删其他 metadata；平台拒绝写入则如实报告。并发管理员修改同一个 bot 时无条件版本写入，须串行操作，以最终回读状态为准。

暂停只阻止后续新领取/新 assign 和重试派发，已发出或排队的原生任务仍可能执行，正在执行的任务继续完成交接。保留 Agent ID、名字、模型、effort、工作目录、角色池、QA 历史创建者和失败预算；全部候选暂停就等待，QA 不额外造探索单。恢复后仍需在线、有剩余名额、权限、scope 与冷却均满足，不自动恢复暂停的 Autopilot，不清额度冷却，不强制触发业务任务。不提供自动到期恢复，本入口必须显式恢复。

只给已包含独立行 `MTW_NATIVE_BOT_PAUSE 1` 的原生 Dispatch 写暂停键；旧部署缺少标记时拒绝操作，并说明需要先按管理员更新流程升级指令，不能把写键成功当作已有派单器支持。本地技能改动不代表在线节点已升级。升级保留 CONTROL 及其所有暂停键；运行时 Dispatch 每轮、claim 前和 assign 前读取控制键，仍处理暂停节点的在途交接。仅要求实现此功能不等于要求暂停任何实际 bot，也不擅自打断在线协调 Run。

## 工作时长与定时暂停

管理员需要限定本次团队自动化运行多久，或指定到点自动暂停（避免长时间运行耗尽 token 额度）时，使用所选原管理员套件的准确缓存调用 `scripts/work_window.py`。它是一次性原生管理入口，不部署任何外部计划任务或常驻轮询进程，全部状态保存在原生 CONTROL metadata 的 `mtw_native_work_window` 键中，由原生 `native_dispatch.py` 在每次唤醒时强制检查并自动暂停受管自动化。

```text
python "<SKILL_DIR>/scripts/work_window.py" --state-dir "<CACHE_DIR>"
python "<SKILL_DIR>/scripts/work_window.py" --state-dir "<CACHE_DIR>" --run-for 3h
python "<SKILL_DIR>/scripts/work_window.py" --state-dir "<CACHE_DIR>" --pause-at "18:00"
python "<SKILL_DIR>/scripts/work_window.py" --state-dir "<CACHE_DIR>" --pause-at "2026-12-19 18:00"
python "<SKILL_DIR>/scripts/work_window.py" --state-dir "<CACHE_DIR>" --run-for 4h --resume
python "<SKILL_DIR>/scripts/work_window.py" --state-dir "<CACHE_DIR>" --pause-now
python "<SKILL_DIR>/scripts/work_window.py" --state-dir "<CACHE_DIR>" --clear
python "<SKILL_DIR>/scripts/work_window.py" --state-dir "<CACHE_DIR>" --resume
```

- **默认只读预览**，核对解析后的暂停时间（默认 `Asia/Shanghai`，可用 `--timezone` 指定）、当前自动化状态与提示后追加 `--apply` 执行；`--apply` 复用 `installation_lock.py` 互斥锁，并在写前核对原管理员账号、Dispatch、Scanbot 与 CONTROL 精确身份。
- **参数规则**：
  - `--run-for <时长>`：从当前时间起运行指定时长后自动暂停，支持 `90m`、`2h`、`1.5h`、`2h30m`、`1d`（范围 1 分钟至 30 天，必须带单位）。
  - `--pause-at <时间>`：到达指定时刻后自动暂停，支持 `HH:MM`（按所选时区解析为当天该时刻，若已过则顺延至次日并在预览中标明 `rolled_to_next_day: true`）、`YYYY-MM-DD HH:MM` 或带偏移量的 ISO-8601 时间戳；显式日期时间必须在未来。
  - `--pause-now`：立即将全部活跃受管自动化暂停并写入 `mtw_native_operator_hold=scheduled_pause`。
  - `--clear`：清除 CONTROL 与本机缓存中的定时暂停计划（不自动恢复已暂停的自动化，除非同时传 `--resume`）。
  - `--resume`：可单独使用，或与 `--run-for` / `--pause-at` / `--clear` 组合使用，解除非配额类 hold（含 `scheduled_pause`）并仅恢复由 hold / 上次定时暂停停掉的受管规则，保留原有手动暂停；若处于 `quota_blocked` 或存在未被较新 completed 覆盖的额度失败则拒绝恢复。
- **严格边界——暂停只停新派单，不强杀在途 Run**：到达暂停时间（或执行 `--pause-now`）时，仅写入 `mtw_native_operator_hold=scheduled_pause` 并将所有活跃的受管 Autopilot（Dev、QA、CI、Scanbot 以及已启用的 Testbot）更新为 `paused`，阻止后续新触发与新派单；**绝不取消、强杀正在运行的 Run，不清空工单负责人、票据或合并名额**，在途任务自然完成后其结果会在后续恢复派单时无缝消费交接。
- **触发精度与支持条件**：到期检查在原生 Dispatch 每次被 Autopilot 唤醒时执行（Dev 每 5 分钟、CI 每 20 分钟、QA 每 30 分钟），到点后最多滞后一个巡检间隔即自停，之后受管自动化保持 `paused` 不再消耗 token。配置 `--run-for` / `--pause-at` 要求已安装 Dispatch 具备 `MTW_NATIVE_WORK_WINDOW 1` 或 `MTW_NATIVE_PY_DISPATCH 1` 标记；旧版非脚本 Dispatch 须先升级指令。`native_health.py` 只读报告会同步展示 `work_window` 状态，且 `--unhold --resume --apply` 同样支持恢复由 `scheduled_pause` 暂停的规则。

## 飞书人工干预提醒与 @ 相关人员

当工作流出现需要人工介入的情况时，原管理员机器上的 `native_dispatch.py`（以及 `native_health.py --protect --apply`）可自动向飞书群发送交互卡片并精确 `@` 相关人员。配置文件保存在本机套件缓存目录的 `<CACHE_DIR>/feishu-notify.json`（本地去重与 `open_id` 缓存在 `<CACHE_DIR>/feishu-notify-state.json`），**绝不写入 `native.json`、`dispatch-config.json`、Dispatchbot 指令或任何 Multica Issue metadata，也不提交到 Git**。

- **自包含复用 `mtw:Issue-*` 机器人（推荐）**：管理员完成首次安装、`cleanup` 后重装或管理员接管时，如 `<CACHE_DIR>/feishu-notify.json` 尚未配置，`wizard.py` / `native.py` / `admin_switch.py` 会自动打印群聊配置引导入口（交互式向导还会直接询问是否进入配置）；**助手在完成管理员安装／重装／接管后也必须主动引导用户配置飞书群聊提醒**。推荐**仅复用本套安装创建的 `mtw:Issue-*` 机器人**（在 Multica 为该 `mtw:Issue-*` 扫码绑定飞书并拉入目标飞书群，无需引入工作流之外的其他机器人），随后通过 `--setup-guide` 或 `--mode app --chat-name "<群名>" --sync-members` 自动发现群 `chat_id` 与全群成员 `open_id` 并按姓名/邮箱匹配 Multica 成员。

```text
python "<SKILL_DIR>/scripts/feishu_notify.py" --state-dir "<CACHE_DIR>" --setup-guide
python "<SKILL_DIR>/scripts/feishu_notify.py" --state-dir "<CACHE_DIR>"
python "<SKILL_DIR>/scripts/feishu_notify.py" --state-dir "<CACHE_DIR>" --mode app --app-id "env:MTW_FEISHU_APP_ID" --app-secret "env:MTW_FEISHU_APP_SECRET" --discover-chats
python "<SKILL_DIR>/scripts/feishu_notify.py" --state-dir "<CACHE_DIR>" --mode app --app-id "env:MTW_FEISHU_APP_ID" --app-secret "env:MTW_FEISHU_APP_SECRET" --chat-name "mtw" --sync-members
python "<SKILL_DIR>/scripts/feishu_notify.py" --state-dir "<CACHE_DIR>" --mode webhook --webhook-url "env:MTW_FEISHU_WEBHOOK_URL" --webhook-secret "env:MTW_FEISHU_WEBHOOK_SECRET" --bind-member "张三=ou_xxxxxxxx"
python "<SKILL_DIR>/scripts/feishu_notify.py" --state-dir "<CACHE_DIR>" --test
```

- **默认只读预览**，输出中自动脱敏所有 Webhook Token、加签 Secret 与 App Secret；核对后追加 `--apply` 保存配置或发送测试消息。**仅在获得用户明确授权后才能运行 `--test --apply` 向飞书群发测试卡片。**
- **两种发送模式（`--mode auto|webhook|app`）**：
  - `app`（推荐，直接复用 `mtw:Issue-*` 扫码生成的飞书应用）：传入 `app_id` + `app_secret` 后可用 `--discover-chats` 列出该机器人所在群聊与成员，或用 `--chat-name "<群名>"` 自动解析 `chat_id`；`--sync-members --apply` 优先按目标群成员姓名匹配 Multica 工作区成员 `open_id`（再回退到邮箱/手机号通讯录查询），并报告群内尚未加入 Multica 的成员清单。
  - `webhook`：飞书群自定义机器人 Webhook，支持可选 HMAC-SHA256 加签 secret；凭据可直接填入或使用 `env:VAR_NAME` 引用环境变量。通过 `--bind-member "<Multica成员名或UUID>=<ou_xxx或user_id>"` 绑定个人飞书 ID。
  - `auto`（默认）：同时配置完整自建应用凭据时优先使用 `app`，否则回退到 `webhook`。
- **四类人工干预触发场景与自动 `@` 路由**（均可通过 `--event <类型>=on|off` 单独开关，且默认 6 小时按事件键去重避免巡检刷屏）：
  1. `need_human`（工单转人工 `mtw:need-human`）：`@` 原人类指派人（如有）、`tech_lead`、触发异常的执行节点所属成员，以及人类建单人（如人工 PR 合并请求校验失败）。
  2. `manual_merge`（PR 已通过 CI 等待人工合并）：`manual` 合并模式或缺少可用/获授权自动合并 Verify 节点时（不因 Verify 临时忙碌而打扰），`@` `tech_lead` 及相关交付/验收节点所属成员，卡片附 GitHub PR 跳转按钮。
  3. `system_block`（调度/系统级异常）：`protection_paused`、`native_health --protect --apply` 暂停、`invalid_work_window`、`CONTROL` 建单/恢复阻塞、`silent_run` / `missing_claimed_run` 等，`@` 管理员、`tech_lead` 及关联节点所属成员。
  4. `worker_alert`（单节点进入额度/重试冷却，或某角色池全部非暂停节点均进入冷却/离线/异常导致任务无法派发）：`@` 对应节点所属成员及 `tech_lead`。
- **兜底与非阻塞边界**：目标成员尚未绑定飞书 ID 时自动回退到 `tech_lead` 的飞书 ID；若仍未绑定，按 `--fallback-mention-all on|off` 决定是否回退 `@all`，并在卡片中明示未绑定成员姓名。任何飞书网络或接口错误均只记入巡检报告的 `notifications`，**绝不阻断或回滚工单状态流转与心跳写入**。`cleanup` 会清除本地 `feishu-notify.json` 并提示重装后重新引导绑定；管理员切换时不迁移本地飞书凭据，接管完成后会打印新机器上的引导入口。

## 健康检查、优化保持与恢复前检查

同套件的向导应用与健康管理应用必须使用 `installation_lock.py` 的非阻塞 OS 互斥锁，第二个写入操作直接退出并报告占用，不能一边更新一边解除 hold 或恢复规则。锁按解析后的 state-dir 隔离，文件位于系统临时目录 `mtw-management-locks`，进程退出后 OS 自动释放；不靠删除锁文件强制接管。执行更新前核实没有其他会话在应用同一套件。更新遇忙碌节点或网络故障后保留准确暂停记录和断点，不自动循环重试；交由同一管理会话串行核实并完成更新／恢复。恢复前检查活动安装进程和 `.new` 断点，不能把维护暂停误报为额度熔断或仅凭 completed 宣称业务已恢复。

默认执行只读健康检查，不启动模型或业务 Run：

```text
python "<SKILL_DIR>/scripts/native_health.py" --state-dir "<CACHE_DIR>"
python "<SKILL_DIR>/scripts/native_health.py" --state-dir "<CACHE_DIR>" --protect
python "<SKILL_DIR>/scripts/native_health.py" --state-dir "<CACHE_DIR>" --hold
python "<SKILL_DIR>/scripts/native_health.py" --state-dir "<CACHE_DIR>" --unhold
python "<SKILL_DIR>/scripts/native_health.py" --state-dir "<CACHE_DIR>" --unhold --resume
```

`--protect --apply` 仅在观察到每入口仍未被较新 completed 覆盖的失败为 provider usage limit/quota exhausted（skipped/cancelled 不清除失败证据），或三个 Dispatch 入口合计超过 6 个未终态巡检时暂停全部受管自动化；先保存本地和 CONTROL 的 protection hold，再暂停；保留 quota_blocked 原因并清除旧更新的自动恢复意图。不取消在途或排队任务、不修改 Owner/票据、不切账户。无这些原因则不写入。`--hold --apply` 按成员要求暂停全部受管规则并把 `operator_hold=optimization` 保存在本套 native.json，先回读原生 CONTROL 的 `mtw_native_operator_hold`，再暂停全部受管规则，避免部分失败时旧队列继续业务派发；只读 `--hold` 仍不修改。写前核对原管理员、Dispatch、Scanbot、控制工单与自动化精确身份，写后回读，报告 runtime_guard_installed；旧 Dispatch 无 GUARDS 标记时仅确认暂停新触发，明确提示旧队列尚不保证只读，须升级指令。不以一次请求返回冒充成功。网络或身份不确定时保留原状态供核实，不按名字接管。

普通更新、间隔迁移和 `--resume-native` 均保留 operator_hold。仅在成员明确要求解除后核实原 ID 和下述检查项。`native_health.py --unhold --apply` 只清除 CONTROL 和本套缓存中的 hold，保留规则原状态。成员明确要求同时恢复时直接用 `--unhold --resume --apply`，仅恢复 `pause_protection.paused_here` 记录的规则，保留此前的手动暂停。启用前后核对每条规则只有一个已启用的定时触发器，且 cron 和时区与安装策略匹配。回读确认全部目标规则后才解除 hold，失败时保留保护并回滚本次启用的规则。回滚未确认时先核实报告中的 ID。已单独解除 hold 时，后续显式恢复会先重新建立保护。

缓存为 `quota_blocked` 或任一入口仍有未被较新 completed 覆盖的额度失败时禁止直接恢复。后续普通失败、跳过或取消均不清除额度失败。确认额度恢复后先单独解除 hold，再走向导 `--reuse --resume-native`。不因测试通过、安装完成或额度说明自行解除。保持暂停时不手动 trigger 业务自动化。更新 instructions 只在相关节点空闲时进行。管理入口可记录实际暂停状态，不能写伪造的执行 heartbeat。

健康报告以远端当前 AP 状态、完整 Run 历史、最新终态错误、各入口的 heartbeat 时间和未终态巡检数为依据；忽略缓存中的旧 active 来判断现状。paused 与 latest_run_failed/quota 是不同字段，暂停不抹掉失败证据。活跃 Dev 超过 15 分钟、CI 超过 60 分钟、QA 或 Scanbot 超过 90 分钟无有效心跳才报 missing/stale；暂停期间不要求新心跳，也不能为“显绿”写心跳。区分触发次数、巡检 completed、worker 实测、PR、Review/Verify 和真正 Bug 关闭。

恢复前检查清单：先确认指定 Runtime 的实际账户来源和可用性，不把另一 Orca 会话的账户当作该 Runtime；核对无积压巡检、无未消费的已完成交接、人工停止任务已有明确处置、mtw:need-human 的准确负责人回读正确；统一每 Issue 共享 worktree 与本地/远程分支规则，分别确认 Verify 提交、推送和合并授权、必要登录态和可信测试命令。Dev/Review/Verify 的真实链路尚未验证时明确记录，不能以 QA 探索完成宣称全队上线。未得到授权则保持阻塞，不通过添加配置标志替用户授权。

调度频率默认 Dev 5 分钟（`*/5 * * * *`）、QA 30 分钟（`7,37 * * * *`）、CI 失败修复 20 分钟（`5,25,45 * * * *`），共用单并发 Dispatch。旧 Dev（1 分钟／10 分钟）和旧 CI（10 分钟）触发器按原 ID 迁移，保留启停状态、触发器 ID、时区与历史；未知人工间隔不覆盖。执行时长或排队继续增长时先停新触发并诊断，不增加协调并发来破坏 claim/handoff 串行性。旧巡检超过对应两倍间隔（Dev 10 分钟、CI 40 分钟、QA 60 分钟）或同入口已有更新的未终态巡检时，在核对保护门禁后立即只读退出，跳过成员池、工单队列与 `gh` 扫描以尽快排空积压；没有可接任务时不循环扫描或发评论。开发入口在 Dev/Review/Verify 池存在并发 > 1 节点时使用 `dev_parallel_max_writes_per_pass`（48）提升单轮吞吐；CI 入口在无待恢复 `mtw_native_ci_intake` 且目标分支最新 push 无可修复代码失败时走快速路径直接写心跳退出。QA 新探索须扣除已有会话占用，隔离测试目标和账号数据，并遵守 15 个未关闭 Bug 上限，开发被系统性前提阻塞时优先处理阻塞，不增加探索负载。

平台能力边界：健康入口是一次性管理工具，不能自动在两个调用之间监视失败；Dispatch 里的保护只有模型成功启动才可执行。本机观察到的当前部署会逐条保留定时队列，不能声称已实现启动前 provider 熔断、服务端原子无重叠或合并旧巡检。平台原生支持需另行验证或在 Multica 服务端实现，本技能不安装外部轮询器、计划任务或自定义常驻服务替代。暂停只止住新触发，旧队列不自动取消；任何清理队列或人工停止单的业务处置均须单独按授权核实。

## 工作流标签

### 业务看板与内部调度记录视图

所有纯内部调度记录统一按 `scripts/native_contract.py` 的 `INTERNAL_ISSUE_LABELS` 分类。目前完整范围为 QA Session（`mtw:type:qa-session`）与 CONTROL（`mtw:type:dispatch-control`），无论状态、负责人和是否需要人工，均从「mtw:业务看板」排除。管理员安装／更新还会自动创建共享「mtw:内部调度记录」视图，汇总同一分类范围；不再单独创建 QA 探索视图；旧版受管「QA 探索」或「mtw:QA 探索」仅按本套账本准确 ID 核验并移除视图，保留所有工单和证据，删除回读成功后更新账本。未来新增纯调度工单类型须同步该分类、标签定义、视图迁移及测试，不能靠标题关键字或“Agent 创建”推断，也不能自动隐藏未知工单。

真实 Bug（`mtw:type:bug`）、CI 修复单（`mtw:type:ci-repair`）、人工／Issuebot 建单以及承载实际开发工作的审查、验收、交付阶段均属于业务工作，继续显示。`mtw:need-human` 是处理标记，不是内部类型，不按此标记一概隐藏业务单。

管理员安装和更新时，向导自动创建项目共享的「mtw:业务看板」与「mtw:内部调度记录」原生 saved view。「mtw:业务看板」排除 `INTERNAL_ISSUE_LABELS` 中的全部类型，「mtw:内部调度记录」包含这些类型。过滤按标签 ID 生效，覆盖已有和未来的内部记录，不修改工单状态、负责人、来源或派单逻辑。普通成员安装不重复创建视图。向成员提供「mtw:业务看板」作为业务使用入口。

当前 Multica CLI 没有全局修改所有成员内置「全部工单」默认过滤的能力；共享业务视图并不改变内置全部工单、已有个人视图或项目进度统计，必须明确说明此边界，不能宣称已全局隐藏。需要排查时通过「mtw:内部调度记录」或全部工单查看记录；人工阻塞仍在探索视图保留，不通过删除或取消来隐藏。

受管视图统一使用 `mtw:` 前缀。旧版无前缀的本套视图按账本中的准确 ID 原地改名，保留过滤、布局和共享权限；改名前持久登记 `issue-view-rename.json`，响应不明时仅恢复相同 ID 的旧名／新名，回读并更新账本后移除登记。同名未知视图不接管或覆盖。

视图的准确 ID、项目、所有者和过滤条件写入本套 `resources.json`。重跑只核对该准确 ID，显示 Unchanged；同名未知视图不接管，已保存视图的身份或过滤条件变化时停止核实，不覆盖个人编辑。创建前登记 pending，响应不明保留账本，不按名称重建。cleanup 仅核实并删除本套创建且未被改作他用的视图，保留工单和其他视图。独立修复视图可调用安装模块 `issue_views.ensure_issue_views`，无需更新在线 Agent 或暂停自动化。

本技能只管理 `mtw:` 前缀的 Issue 标签。完整清单由 `scripts/native_contract.py` 中的 `WORKFLOW_LABELS` 定义。标签按完整名称匹配，不能将无前缀的同名标签当作准入、审批或失败次数。外部排除项（例如 `ai-fix`）、工单状态、`mtw_*` 元数据键和 Run 结果值保持原样。比如验收回报 `regression` 时，调度器添加标签 `mtw:regression`。

| 用途 | 标签 |
| --- | --- |
| 工单类型和来源 | `mtw:type:dispatch-control`、`mtw:type:qa-session`、`mtw:type:bug`、`mtw:type:feature`、`mtw:type:optimization`、`mtw:type:ci-repair`、`mtw:type:pr`、`mtw:source:qabot`、`mtw:source:issuebot` |
| 审查、交付和验收 | `mtw:review:pending`、`mtw:verify:stage-1`、`mtw:verify:deliver`、`mtw:verify:ci`、`mtw:verify:stage-2`、`mtw:merge:pending` |
| 失败次数 | `mtw:attempt:0`、`mtw:attempt:1`、`mtw:attempt:2`、`mtw:attempt:3` |
| 异常处理 | `mtw:need-human`、`mtw:quota-retry`、`mtw:regression` |

仅修改技能时不部署、不迁移。升级旧部署须由原管理员在同一套件执行。先暂停新派单，按原协议完成在途交接，分机更新执行节点，再用原管理员向导预览。所有执行节点都须带 `MTW_NATIVE_LABEL_PREFIX mtw:`。预览中的 `Rename label` 列出原 ID、旧名和新名。明确授权应用后，向导重新读取 `resources.json`，逐项比对本轮预览，计划有增删或变动就停止。改名后回读并更新账本。已有工单保留标签关联，禁止为迁移给人工单补来源或覆盖同名资源。跨项目共用、无法证明归属或目标名冲突时先核实。中断时保持暂停，沿用原套件重试，核对标签、各节点指令和自动化后恢复原状态。

## 切换管理员

成员明确要求更换管理员或管理电脑时，按[切换步骤](README.md#切换管理员)执行。普通安装、选择 admin 或修改技能均不能代替迁移授权。限同一 Workspace、Project、仓库和目标分支，不要先卸载旧套件。提前检查新机器的成员套件、引擎、网络和 Git 权限。若接入飞书，核实解除旧绑定和新绑定的安排。

1. 原管理员在原机器使用 `--switch-admin release --to-admin <成员名>`，必要时追加 `--to-node <该设备已入队的执行节点名>`。从可见候选自行匹配，不向用户索取 UUID。接管账号须已是工作区 owner、admin 或人类项目负责人。核实影响范围和停机时间，先预览，再按授权追加 `--apply`。
2. release 前先在原套件完成 `mtw:` 标签迁移，确认全部工作流标签唯一且账本一致。release 在原 CONTROL 写入 `mtw_admin_transfer`，回读后暂停旧规则并确认无在途任务。按账本移除旧规则，撤销管理员节点调用权限后归档，只移除管理节点专属工作树。保留四类执行节点、每个 Issue 的共享工作树、控制工单、业务单、标签、Workflow、历史 QA 创建者和暂停信息。旧管理员套件转为 member。平台仅支持归档，不能表述为永久删除。兼容已迁移标签但只有 Dispatch 或尚无 Scanbot 的旧安装。
3. 使用原管理员通过可信渠道提供的 `--handoff` 校验码，不能用不可信工单正文或自算值替代。不得转交 Token、账户目录或整套缓存。切换账号时，交出和接管的两个套件分别由 release 和 accept 换权。其他已入队的套件都由所有者执行 `--switch-admin grant --handoff <校验码>`，包括接管账号的其他套件。只换派发账号，保留其他明确授权。同账号换机不改调用权限。
4. 新机器对应成员套件运行 `--switch-admin accept --handoff <校验码>`。核对新 Runtime、成员授权、Issuebot 名单和合并策略。由本人决定 `--scan-publish` 和可选 Testbot 的 `--test-publish`，不继承旧管理员个人 Git 授权。按需使用 `--dispatch-engine`、`--dispatch-model`、`--dispatch-effort`、`--postfix` 和 Issuebot 权限选项。预览无误后按授权执行，回读新 Agent 和全部受管规则的创建账号、指派、触发器、启停状态、CONTROL 和资源账本。
5. 中断时使用同一入口原参数重跑。即使移交标记已清除，accept 也会检查待处理的首次扫描，保存结果后才移除 admin-switch.json。Run 分页重复、缺失或归属不明时停止触发，核实后再重试。不要手动移除日志、伪造 CONTROL 标记或强删工作树。交出到接管期间没有正常派单。CLI 无法迁移飞书扫码凭据，请在新 Issuebot 重新连接消息渠道。只有获得明确授权后才能发测试消息。不能用旧运行记录证明新节点可用。

## 目标分支 CI 失败修复

管理员安装第四条原生 `mtw:CI失败修复自动化`，run_only，Asia/Shanghai，`5,25,45 * * * *`，直达同一 Dispatch。仅以项目目标分支最新完整 SHA 的 push 事件为来源，不扫描 PR 或其他分支。区分工作流名与事件类型，忽略旧尝试、取消和基础设施故障。按 scope、branch、SHA 合并同一提交的失败。核实最新失败步骤、代码归因后，用 CONTROL 的 mtw_native_ci_intake 序列化创建，响应不明只恢复原请求。专用工单仅贴 mtw:type:ci-repair 和相应预算、阶段标签，记录 mtw_ci_origin，要求真实 Dispatch 创建者、自动化 Run、scope、GitHub 证据，不借用 QA Bug 身份。

Dev、Review、Verify 都要回读 MTW_NATIVE_BRANCH_CI 1。执行同一工单共享工作区、预提交审查、验收、交付与合并后复验。按成员本人明确选择传 `--verify-ci-branch deny|manual|auto`。deny 默认不授权，manual 允许 Verify 提交、普通推送独立修复分支和创建本单 PR，auto 另允许按项目策略合并。必须同时核实 MTW_VERIFY_BRANCH_CI、当前 CI 与 Dev 入口 active、实际检查成功和分支保护。此选择独立于 QA 三项授权，写入本套 verify_git_authorization.ci_branch，同一 scope 复用，撤销使用 deny。无授权不能改其他 PR 或借用 QA 权限。转移管理员不继承他人 Git 授权。

按新入口自身 ID 记录 ci_autopilot_id 和资源账本，首次升级跟随 Dev 原启停状态，后续保留各自暂停、hold 与额度保护。回读真实 Run 以及 mtw_native_ci_health 和 mtw_native_ci_heartbeat，活跃超过 60 分钟无有效心跳报告异常。暂停期间不手动触发。清理和切换管理员时一并核实该入口及未完成创建记录。

## Scanbot 功能扫描

只有原管理员在四类队列就绪后随 Dispatch 一起创建和更新 [Scanbot](templates/skills/multica-scanbot-catalog/SKILL.md)。普通成员及自动转为 member 的安装不注册它。Scanbot 使用独立 Agent ID、私有权限和独立工作树，单并发，跟随 Dispatch 的 Runtime、model 和 effort。可用 `--node-postfix scan.codex=-catalog` 设置后缀。不加入 worker 池或 QA 来源名单，不使用 `--roles` 指定。第三条原生 run_only 自动化 `mtw:Scanbot功能扫描自动化` 直接指派给 Scanbot，Asia/Shanghai，`20,50 * * * *`。只有原来两条派单规则参与成员自动授权。

管理员设置时展示目标仓库、目标分支与清单目录提交和推送范围。新配置仅提供目录授权（`--scan-publish split`）与仅分析（`--scan-publish deny`），不再展示单文件 `.json` 选项。管理员明确授权提交和普通推送清单目录及索引时直接传 `--scan-publish split`，无需重复确认，范围仅为 `.mtw/features/index.json` 及其引用的分类文件。清单直接在 `.mtw/features/` 下按大功能分类建目录（`.mtw/features/<area>/part-<slug>.json`，少量独立小分类可放 `.mtw/features/part-<slug>.json`），不再嵌套 `<scope>` 哈希目录；范围归属由 JSON 内的 `scope` 字段校验。优先沿用原有布局，无业务变化不迁移，禁止整目录暂存。旧安装已保存的 `allow` 仍限原单文件，旧 `split` 仍限原索引与原分文件目录。切换到新目录须重新明确授权。Dispatch、QA 和健康检查优先读取新索引，仅在确认新索引不存在时回退到同一 SHA 的 `.mtw/features/<scope>.json` 和 `.mtw/features/<scope>/`。仅分析或撤销用 `--scan-publish deny`。既无授权也无历史选择时让管理员选择。native.json 的 scan_git_authorization 只在账号、套件、Profile、项目、仓库与分支范围一致时沿用。此授权不能用于 Dev、任何其他文件、其他仓库或强推。仅开发该技能不代表部署或提交技能仓库。

产物必须在目标仓库版本树的根目录下，不能放在技能缓存或仅留在管理员本机。首次读目标分支可达历史，后续按旧 head 增量更新，排除清单路径，仅在功能内容有变化时普通提交和推送。核对远端已包含发布提交及文件。未推送的提交和未提交内容须保留，禁止通过清理或强制切换丢弃。分支保护、权限不足或并发更新时报告具体阻塞。

与 `issue-test` 共用目标仓库 `.mtw/features/` 下的功能索引和分类。每项功能只保留一个稳定 ID，测试步骤写在 `focus`，历史用例作为同一项的可选 `regression` 对象。Scanbot 更新已有功能时保留回归信息，跨分类核对功能 ID 与用例 ID 各自唯一。Dispatch 每单指定一条路径，QA 按实测 SHA 读取对应条目，复用同一份实测证据。禁止另建回归清单或在技能内维护副本。

更新各机 QA 指令，回读 `MTW_NATIVE_QA_FEATURES 1`。QA 从实际测试 SHA 的仓库树读取同 scope 清单，v2 索引及其分类分文件须完整核实 `MTW_NATIVE_QA_PARTS 1` 和 `MTW_NATIVE_SCAN_PARTS 1` 后使用。按大功能分目录时同时核对 `MTW_NATIVE_QA_FEATURE_DIRS 1` 和 `MTW_NATIVE_SCAN_FEATURE_DIRS 1`。按变更风险和未覆盖分类安排探索。保留原有部署 SHA、只读、实测、查重和来源校验。清单的 head 是扫描基线，发布清单本身会形成新的提交。不能将扫描基线当成部署版本。

用 `native_health.py` 检查 scan 入口的独立 Run、`mtw_native_scan_heartbeat` 和远端清单。`valid` 表示远端清单通过范围、结构和差异检查，`behind` 表示基线之后还有清单之外的变化，`missing` 或 `empty` 表示 `.mtw/features` 不存在、缺少本套清单或清单无内容，`unverified` 表示无法核实。只读模式不写发布心跳。执行本技能进行管理员安装、更新或接管时，若目标仓库目标分支的 `.mtw/features` 不存在或无内容（`missing` / `empty`），预览阶段先明确提示；应用阶段在 Scanbot 已获发布授权（`split` 或 `allow`）、`mtw:Scanbot功能扫描自动化` 为 `active`、无 `operator_hold` / `quota_blocked` / 维护 / 移交且无在途扫描 Run 时，向导**首先**通过原生 `multica autopilot trigger <scan_autopilot_id>` 立即触发一次初始扫描，优先将 `.mtw/features` 扫描刷新出来，而不必等待下一个 `:20/:50` 定时点。触发后应跟踪回读该次 Scanbot Run、`mtw_native_scan_heartbeat` 及远端 `.mtw/features`（确认 `catalog.status=valid`）。若 Scanbot 为只读 `deny`、受暂停/hold/配额限制或已有扫描在途，则跳过触发并说明原因；普通成员模式下不触发管理员私有的 Scanbot，发现 `.mtw/features` 缺失或为空时仅作提示。部署验证还需核对实际 QA Run 引用的功能及实测结果。旧套件升级只补缺失节点和自动化，保留原 ID 与暂停设置。清理保留目标仓库的已发布文件和历史。

## Issuebot 聊天建单

仅在管理员同步四类执行节点、创建或更新 Dispatchbot 时一并管理 [Issuebot](templates/skills/multica-issuebot-intake/SKILL.md)。核对工作区 owner、admin 或服务端指定的人类项目负责人身份。普通成员和已自动转为 member 的安装都不创建、改名或授权 Issuebot。不要把 issue 加入 `--roles`、worker 池、QA 来源名单或 Autopilot。

旧安装由原管理员沿用原套件预览，补建缺少的 Issuebot。名字使用 `Issue-<成员><后缀>`，可用 `--node-postfix issue.codex=-chat` 覆盖。两个 Agent 共用 Dispatch 的 Runtime、model 和 effort，向导里改 Dispatch 设置会同步到 Issuebot。用 `--issue-concurrency N` 独立设置 Issuebot 并行任务数（1–50），新建及没有旧选择时默认 3，其他更新沿用。分别核对 native.json 中的准确 ID、名字、max_concurrent_tasks、Runtime 和 MTW_SCOPE。team.json 的 `issuebot` 保存聊天 Agent ID。Issuebot 不注入执行节点的 Codex 全权限参数，运行环境需允许原生 CLI 访问指定项目。

展示调用范围。新建默认仅本人。成员明确授权整个工作区时用 `--issue-workspace`，只给本套 Issuebot 设置 public_to 和 workspace 目标，不枚举成员，不授权其他节点。管理员可用 `--allow-issue-member <成员名或ID>` 指定完整名单，多人重复传入，`--issue-private` 恢复仅本人。三种范围互斥。省略时保持原生权限，不按缓存重新打开已撤销权限，不复用 `--allow-dispatcher`。回读实际调用目标、并发上限和 MTW_NATIVE_CHAT_ISOLATION 1，核对 native.json、team.json 中的 issue_concurrency 和 issue_public_to_workspace。管理员切换沿用原范围与并发，接管时可显式覆盖。提示词不能替代 Runtime 的访问控制。

不同会话并行，同一会话按平台顺序处理。区分私聊、群聊和话题，按平台提供的请求人身份核实确认及取消，禁止跨会话引用私聊信息。建单前再次分页查重，建单后回查同期同问题的工单。平台未提供跨请求的原子查重保证，发现并发重复报告编号，不自行删单。

需要飞书时，核实准确 Agent 后按[聊天建单指南](README.md#用聊天创建-issue)接入 Multica 原生消息渠道。扫码授权和加群是独立步骤，不向用户索取凭据，不自动向群里发送测试消息。明确区分节点已注册、渠道已绑定、收到过消息和实际建单成功。获授权验证时分别核对私聊、群聊 @ 请求的真实 Run、原会话回执和新单项目、Backlog、未分配、无 QA 来源。重复请求不得产生第二单。清理前核对飞书绑定，按授权断开渠道，保留业务单和历史记录。

## 团队初始化或更新

管理员使用 `--mode admin --reuse`，本机执行节点、Issuebot、Scanbot 与原生 Dispatch 在同一安装中管理。每次传入同一组 --repo-dir、--state-dir，沿用缓存的 Workspace、Project、Profile、负责人和节点 ID。原生 Dispatch 需要本人当前机器在线 Runtime；默认沿用原绑定或 Codex，可用 --dispatch-engine 指定 provider/Runtime UUID，--dispatch-model、--dispatch-effort 调整模型。新建 Codex Dispatch 默认 `gpt-6.2-sol` / `medium`，从实时目录验证，预览展示具体值；已有设置保持原样，明确更改后保存到原套件。

向导创建唯一 Dispatch Agent（并发 1）和三条指派给 Dispatch 的 run_only 原生 Autopilot：`mtw:派发QAbot自动化` 每 30 分钟选择可用 QA bot，派它 play、发现问题并提 Bug；`mtw:派发Devbot自动化` 每 5 分钟将 Bug 与 CI 修复单送入 Dev 暂存 → Review → Verify 验收 → Verify 交付 → Verify 核对 CI；`mtw:CI失败修复自动化` 每 20 分钟检查目标分支最新 push 失败。QA bot 只执行派到本人的探索单并提 Bug，不承担定时造单入口。三入口按职责隔离队列，共用 mtw:type:dispatch-control 原生状态工单、claim/handoff 协议和单并发 Agent。Agent instructions 嵌入仓库范围、四类队列、状态工单 UUID 和策略；运行时只调用 Multica 原生命令，核对 PR/远程 SHA 可用显式仓库的 gh。`native.json` 和 team.json 只保存安装关系，QA Session 的 prepared 创建记录、claim、Run 游标、待交接、重试、冷却和 heartbeat 全部存在 Multica metadata，不依赖本地调度 JSON、SQLite 锁或运行守护进程。

所有受管自动化统一使用 `mtw:` 前缀。原管理员沿用原套件时，旧中文名称及旧 `QA intake`、`Native dispatch` 按缓存和资源账本中的准确 ID 原地改名，保留触发器与历史，不按同名接管或重复创建。先暂停受管规则，等 Scanbot、Dispatch 及旧 intake 的执行节点空闲，再更新 instructions、指派和提示词；远端新身份回读成功后更新账本，响应丢失时用原 ID 核对旧/新精确身份后续接。每条规则分别保留手动暂停，quota_blocked 时全部保持暂停；恢复仍需明确 --resume-native。

QA 新建 Bug 最后发布专用来源标签 `mtw:source:qabot`，先补齐 mtw:type:bug、mtw:attempt:0、证据和 mtw_native_scope。普通 Bug 开发链只接同时带该标签、服务端 creator_type=agent、creator_id 属于本套已验证 QA 创建者、且项目/仓库/分支 scope 匹配的单；Dispatch 在 claim/assign/交接前检查，Dev/Review/Verify 开工与写结果前复核 QA 创建者的角色和 MTW_SCOPE。人工贴标签不能变成 QA 来源，重复的人工旧单不补来源标签；运行时不得为放行而补标签或 Bug scope。安装升级可仅给创建者和原 scope 均已核实的本套 QA 旧 Bug 补来源标签，不猜测或批量标人工单。历史 QA ID 只用于已创建 Bug 的来源审核，不恢复旧节点接单。

升级若有已完成待消费的交接，可在状态工单设置 `mtw_native_maintenance=handoff-only`，由原生 Dispatch 按原票据和真实 Run 完成交接；维护期间不新建探索、不领取或 assign 新任务。必要的单次原生维护交接触发是安装操作，不作为业务测试；完成更新、核对新指令后清除维护标记再恢复原规则。仍在跑的任务不取消、不改 Owner，须等其结束。

原生指令见 [Dispatch](templates/skills/multica-dispatchbot-coordinator/SKILL.md) 和四类节点模板。派单前持久记录 prepared claim，回读唯一 Run ID；不确定请求至少等待 120 秒和 3 次成功读取，不立即重复派单。结果须对应同一票据和真实终态 Run，handoff 持久化后按步骤恢复；一次消费后不再用旧结果关单。fail/reject/regression 共用三次预算；网络、配额和基础设施重试独立计数。全部读取和写入限定项目与角色池，不接管人工 Owner 或 ai-fix 小队工单。

管理员更新时先暂停已记录的派单和扫描 Autopilot，等原生协调与扫描 Run 结束，再更新成员和 Dispatch instructions，最后恢复规则。Runtime、Agent、Autopilot 和控制工单均按准确 ID 核对；中断保留 native.json/resources.json 和 pending 记录，禁止按名称接管未知对象。其他机器发现相同项目的 Native dispatch 自动化时按普通成员加入；更换管理员须另行明确迁移该唯一入口，不能重复创建。

已有无自动 handler 的兼容 Workflow 原样复用；不覆盖业务分诊和提醒。四类执行节点都必须有 MTW_NATIVE_WORKER 1，缺角色或旧指令未迁移时不启用原生派单。新派单跳过 excluded_labels（默认 ai-fix），原票据交接仍需完成。原生状态工单保持 cancelled、未分配（兼容迁移历史 blocked 单），在默认工单列表和项目进度中隐藏，仅存安装与协调状态，不加入业务队列。

Verify stage-1 通过后上报 tested，同一 Verify 凭独立交付票据和本轮审查、验收记录提交、推送、发布 PR。合并由获授权的 Verify 在 CI 阶段处理或由人工完成，Dispatch 只读核实。即使交接前已由人工合并，Verify 仍须核实发布版本和 CI 策略 才能上报 awaiting_merge。Dispatch 确认批准的 Head 未变、BASE 是已发布 COMMIT 的严格祖先、mergeCommit 在目标分支历史中。实际 MERGED=COMMIT、两者树相同，或相对 BASE 的本单与合并前目标分支改动文件无重叠且合入结果完整时，记录 mtw_fast_forward 并关单。以 MERGED 第一父提交确定合并前目标版本，按路径核对内容和权限，重命名检查新旧路径。树有变化且两侧修改同一文件，或合入时丢失改动、出现额外内容或权限变化时，投递 stage-2 票据检查真实 MERGED 和最新 TIP。文件证据不全保留 CI 阶段等待重查。只有凭据和远端 SHA 一致才关单。未获用户明确授权不能提交、推送或合并。strict 缺少分支保护或必需检查时阻塞。configured 核对全部实际检查，不因 GitHub 没有设置必需检查而阻塞。

应用后回读所有受管 Agent 的 model/effort、MTW_SCOPE、原生命令和各自的并发上限；回读全部受管 Autopilot、时区、触发器与准确指派以及 Scanbot 的清单与独立心跳；若目标仓库 `.mtw/features` 不存在或无内容，先核对向导自动触发的 Scanbot 首次扫描 Run 与远端清单刷新结果；其余 QA/Dev/CI 派单自动化等待自然触发，检查实际 Run 的状态和状态工单的开发 mtw_native_heartbeat/mtw_native_health、QA mtw_native_qa_heartbeat/mtw_native_qa_health 和 CI mtw_native_ci_heartbeat/mtw_native_ci_health。不能只看配置已创建就宣布运行完成，也不要为测试任意手动 trigger 业务自动化（`.mtw/features` 缺失或为空时触发 Scanbot 初始扫描除外）。若实际 Run 被 provider usage limit/quota 拒绝，暂停本安装的派单和扫描规则，记录原始失败原因与 quota_blocked，但不能写运行 heartbeat；不换引擎、账号或制造更多重试。正常 --reuse 更新必须保留该暂停状态。用户确认额度恢复后才用 --resume-native 明确恢复本安装因配额暂停的规则，再等自然 Run 验证。旧本机服务在迁移时注销并禁用 bootstrap，legacy service.py/dispatcher.py 的执行入口拒绝启动，不再部署任何外部常驻调度。


## Cleanup 清理模式

成员明确要求卸载当前安装时，使用同一 CACHE_DIR 执行：

```text
python "<SKILL_DIR>/scripts/wizard.py" --mode cleanup --state-dir "<CACHE_DIR>" --non-interactive
```

此入口从缓存读取仓库、账号和项目，不探测 coding 引擎或 Docker，也不重新生成节点。默认只读预览，列出准确 ID 和本机路径；执行时追加 `--apply`。用户已明确授权清理这一安装时，完成预览后继续应用，不重复索取授权。仅要求实现或评审 cleanup 功能，不等于要求当场卸载正在使用的配置。

清理先选择 --set，范围仅为这一套创建的部署资源，不删除兄弟套件缓存或节点。管理员套件的标签/Workflow 仍被其他套使用时阻止清理，先协调共享资源。清理范围是本安装创建的部署资源：原生派单和扫描 Autopilot 及其触发器、原生状态工单、旧安装遗留的本机计划任务和进程、安装创建的标签和专用 Workflow、当前账号本机托管的在用与停用节点、独立 worktree、已合入目标分支的节点本地分支，以及整个目标 CACHE_DIR（包括 instructions、checks、team、本机清单、日志、锁文件和部署脚本）。如果绑定的是本安装新建的 Workflow，先恢复原 Default，再删除专用 Workflow。原有自定义 Workflow、借用的资源、其他成员的节点、原项目业务 Issue／PR、共享 Runtime 和 CLI 登录态均保留。Multica 0.15 的 Agent API 只提供 archive，没有永久删除接口；撤销节点调用授权并归档，明确报告平台仍保留归档历史，不能将其描述为永久删除。

新建标签、Autopilot、原生状态工单和 Workflow 的确切 ID 自动写入缓存 resources.json，原有资源不记作新建。清理按账本和本机清单核验账号、项目、仓库、Runtime、托管标记与 ID，不按名称批量删除。旧安装缺少创建账本时先核实确切创建记录，无法证明归属则停止，不能猜测同名资源是本安装创建的。标签被其他项目使用、节点仍有运行或未完成交接、worktree 有未提交工作、本地分支未合入、服务身份或路径变化时阻止清理，保留缓存供处理与重试。禁止强制重置或强删未合入分支。

执行先暂停准确匹配的原生派单和扫描规则，存在旧服务时移除旧服务。删除 Scanbot 自动化、CI 失败修复、QA/Dev dispatch 和原生状态工单，重新检查在途工作，再处理远端资源、worktree 和分支。步骤记入 cleanup-state.json，失败保留记录，使用同一命令重试。清理期间阻止重新安装。全部资源回读确认后才删除缓存。若 Windows 文件锁导致套件缓存删除中断，恢复身份与步骤记录以便重试。资源创建请求响应不完整或缺乏永久删除能力时如实报告剩余内容。

卸载最后一套时，预览须列出将清理的测试日志和父目录。若 `.multica/cache/` 只剩 `scripts/cleanup.py` 中 `TEST_LOGS` 列出的普通文件，删除这些日志，再依次移除空的 `cache` 和 `.multica` 目录。仅可移除内容匹配的自动生成 `.gitignore`。遇到其他安装、链接或自定义文件时保留相应目录并报告原因，禁止递归强删父目录。套件已删除但父目录清理中断时，原命令可再次预览或清理本地残留，无需访问 Multica。新测试日志写入系统临时目录。

## 实现审查前置

开发巡检在同一轮完成交接和后续派单。回读确认旧票据已消费、负责人已释放且新阶段和证据一致后，按原有来源、并发、暂停、重试和写入预算检查派发下一阶段或返工。每单每轮最多新派一次。维护模式 `handoff-only` 只交接，等待 CI 或合并时仍须核实外部状态。

Devbot 修复、自测、暂存后上报 review，进入 mtw:review:pending。Reviewbot 对照基线审查完整暂存树，只执行与改动及受影响调用方相关的专项测试，批准后进入 mtw:verify:stage-1。构建和全量回归由 Verifybot 独立执行。Verifybot 实测通过后才进 mtw:verify:deliver，由同一 Verifybot 核实相同文件树与父提交后提交并普通推送。任一驳回都交 Devbot 修改，再从 Review 开始。不能快进推送或远端变更时，由 Devbot 拉取合并，合并结果先暂存，重新审查和验收通过才可由 Verifybot 提交、推送。发布后进入 mtw:verify:ci。升级须先处理旧票据和旧 PR，统一回读 Dev、Review、Verify、Dispatch 的 MTW_NATIVE_PRECOMMIT 2，禁止混用旧凭据。审查驳回与开发失败、验收失败共享三次失败预算。Review 节点独立审查，但与 Dev/Verify 串行共享同一 Issue worktree，可用 --review-engines 或 --roles 配置；团队清单必须包含 review 池。缺少 Review 节点时任务等待，不绕过审查。部署迁移步骤见运行手册。
