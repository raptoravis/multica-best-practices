# Multica Best Practices

[English](./README.en.md) | 中文

> 一个复用度极高的超级个体编排流程（从 PRD 到 CICD）。
> 面向 [Multica](https://github.com/multica-ai/multica) 的 Agent · Squad · Skill · Issue 实战模板。
> **Copy. Paste. Run.** —— 复制即用；或者一条命令自动建好整套。

本仓库把「一个需求从 Issue 走到可上线」需要的**角色、流程、门禁、平台对接**做成可直接复制的配置。你不必从零写 Prompt：复制一个 Starter → 在平台壳里填 `.env` → 跑真实任务，再按团队情况裁剪。

**默认短流程**：开发队与修复队均为 G0（客观确认默认放行；真实高风险 / 范围冲突 / 缺关键输入时由人类确认）→ 必要实现者一次完成方案 / 实现 / 自测 → Leader 独立验证 → G4（独立验证 PASS 且全部 AC 客观达标、无真实高风险时自动放行；高风险或无法确定验收时由人类确认）。设计、API 契约、Tester 与 Reviewer 按实际依赖和风险启用；高风险先升级人类，再加必要环节。已有可信同版本独立证据可复用，缺口独立复跑；完整日志只传引用。9 人 / 5 人是能力池，不代表每单全员执行；reviewed 的两层门禁仍为显式可选。

外部处理的任务留在共享团队工作区：手工复制 Issue 到外部 coding agent，完成后在共享区手工更新状态并关闭；不指派接单 Agent，也不通过成员 + `hand-off` 接入。已进入个人区的任务转外部前，须先停止并记录已有内部执行；保留镜像和历史记录。

**宿主预检与必需技能**：初始化自动做只读宿主预检，核对角色必需的 `multica-*` 技能绑定并保留日常配置与所有已启用技能，不限制任务使用其他技能；缺少必需 `multica-*` 技能时保持 BLOCKED，不把清单或 online 当成实际执行验证通过。详见[宿主预检与必需技能](docs/zh_CN/role-skills-architecture.md#宿主预检与必需技能)。

> **背景**：很多团队在 Multica 上反复重造「需求 → 设计 → 实现 → 测试 → 部署」的轮子，还把 Confluence / Jira / Jenkins / Figma 等平台地址与凭据写死在 Prompt 里——换一家公司或平台就得重写。
> 桥接 Issue 正文只展示需求与源快照；内部协议和预检保存在同工作区内部文档，由 metadata 引用并校验，详见[单任务桥接](docs/zh_CN/single-task-bridge.md)。
> 本仓库的核心解法：**平台只出现在 `multica-platform-*` 占位壳，角色提示词只说「用哪个 skill」**；Skill 按名字挂载，团队填壳即复用。已验证模板持续公开为「Copy. Paste. Run.」。

![Multica Best Practices 介绍](./display.png)

**Project 与仓库关联**：setup 创建或复用产品 Project，同时关联仓库 URL 与本地目录（`--repo-url` / `--repo`），单任务桥接的个人区镜像归入该 Project（不创建父子任务）。已有手工项目可用 `--project` 精确选择；详见[快速上手](./QUICK-START.md#产品-project-与仓库关联)。

## 这是什么

一句话：**一套面向真实任务持续迭代的 Multica 小队配置**——每个 Agent 只负责一件事，Leader 负责编排与门禁，每步产出都要证据。

```text
Issue → G0（默认放行 / 高风险人类确认）→ 方案 / 实现 / 自测 → Leader 独立验证 → G4（客观达标自动放行 / 高风险或不确定人类确认）
                                        按依赖 / 风险增加设计、测试、评审或部署
```

## 角色与职责（Agent Matrix）

| Agent | 该做 | 不该做 |
| --- | --- | --- |
| ProductManager | 需求与 PRD（需求未就绪时） | 代签人类范围确认 |
| Designer | UI / 交互方案 | 实现业务代码 / 代签验收 |
| Architect | 设计方案 | 大量写代码 |
| FrontendDev | 前端实现（对接 UI 设计） | 修改需求 / 自审自放行 / 发明 API |
| BackendDev | 后端实现 + API 契约 | 修改需求 / 自审自放行 / 处理 UI |
| Tester | 默认补验证缺口；按需正式 T1/T2/T3验证 | 修改需求 / 在 G2.5 前跑部署型 T3 |
| DevOps | G2 后触发 CI/CD、回传部署 URL | 写业务代码 / 自宣部署成功 |
| Reviewer | 业务评审（设计 / 关键改动） | 替代客观验证 / 替代人类验收 |
| Leader | 编排与门禁（用 multica-verification skill） | 亲自实现 / 给自己盖章 |

> 注：`software-development-reviewed` Starter 在上述角色之外，为除 Leader、DevOps 外的每个常规产出角色配备了专属 Reviewer（ArchReviewer / DesignReviewer / ProductReviewer / FrontendReviewer / BackendReviewer / TestReviewer），见 Starters 与 [gates-and-evidence](docs/zh_CN/gates-and-evidence.md#两层门禁通用门禁--专业产出物评审)。

## Starters

| Starter | 用途 | 状态 |
| --- | --- | --- |
| [Software Development (Reviewed)](./templates/zh_CN/squad/software-development-reviewed) | 可选评审流程：每个常规角色配专属 Reviewer，两层门禁（通用门禁 + 专业产出物评审） | 可选 |
| [Software Development](./templates/zh_CN/squad/software-development) | 默认且推荐：短流程，必要实现者一次交付，独立验证，风险触发额外环节 | 推荐 |
| [Bug Fix](./templates/zh_CN/squad/bug-fix) | 根因 / 修复 / 回归（按影响面路由，跳过 Architect） | 实验性 |

更多 Starter（Technical Research 等）将基于真实任务验证后补充。**不要假装最佳实践已经完成。**

## 仓库结构

```text
AGENTS.md     ⭐ Agent 入口：项目约定与改动规范
GET-STARTED.md / GET-STARTED.en.md  使用宿主 skills 完成设置与需求建单的中文 / 英文指南
QUICK-START.md / QUICK-START.en.md  脚本分步配置：登录、建队、可选跨区桥接
multica-setup.py  统一初始化 / 缓存选择 / 桥接启停 / 任务接入
.cache/  本地配置、缓存、创建记录与桥接 / 建单恢复数据（Git 忽略）
.agents/skills/  宿主设置与需求建单（实验性；不属于小队共享技能）
templates/  ⭐ 从这里开始：可直接复制的全部配置
├── zh_CN/              中文模板（默认；复制整个子目录即用）
│   ├── agents/           共享 Agent Instructions（15 个小队角色 + 可选 bridge-private-intake / bridge-intake 入口角色）
│   ├── skills/           共享 Skill（29 个，按角色分组：architect / backend / designer / devops / frontend / leader / platform / product-manager / reviewer / shared / tester；四层模型详见 skills/README.md）
│   └── squad/            小队 Starter
│       ├── software-development/ 默认且推荐：常规开发（squad / issue / README 含工作流）
│       ├── software-development-reviewed/ 可选评审流程：每角色专属 Reviewer + 两层门禁
│       └── bug-fix/             最小修复组合（只换编排）
└── en_US/              英文模板（角色 / Starter 对应；技能附件齐全、文档已翻译）
docs/          ⭐ 先读这一页：指令放哪 / 门禁证据 / 常见错误 / 裁剪扩展
├── zh_CN/              中文方法论
└── en_US/              英文方法论
scripts/       ⚙️ 可选自动化：一键把模板推送到 Multica（建小队 / 建智能体 / 导入并绑定 skills）
├── multica-login.py   独立 CLI 登录辅助
├── multica-sync/       Python 建队 / 项目初始化辅助；详见 scripts/multica-sync/README.md
├── multica-bridge/     Python 单任务桥接、个人区镜像接入与公开回传
└── tests/              原生 CLI / 真实终端的隔离首次配置与重复运行验收
```

## 完整流程一览

默认开发 / 修复队先走短流程，只有实际依赖与风险要求时才增加工作包。完整专业评审路线见 [FLOW](docs/zh_CN/FLOW.md) 与 [reviewed Starter](templates/zh_CN/squad/software-development-reviewed/README.md)。

```mermaid
flowchart TD
    ISSUE[Issue 与必要上游] --> G0[G0：默认放行；高风险 / 冲突 / 缺输入由人类确认]
    G0 --> RISK{需要额外控制？}
    RISK -->|普通任务| IMPL[必要实现者：简短方案 / 实现 / 自测]
    RISK -->|明确依赖或高风险| EXTRA[先确认风险处置，再补必要设计 / 契约 / 独立评审]
    EXTRA --> IMPL
    IMPL --> VERIFY[Leader 独立验证：核验可信证据 / 复跑缺口]
    VERIFY -->|FAIL| IMPL
    VERIFY -->|缺必需证据| BLOCKED[BLOCKED：补输入 / 权限 / 环境]
    VERIFY -->|PASS| G4{G4：无高风险且验收客观确定？}
    G4 -->|是 · 自动放行| DONE[Done]
    G4 -->|高风险或不确定| REVIEW[in_review：人类 G4 验收]
    REVIEW -->|接受| DONE
```

> 部署验收仍需 G2.5 真实 URL 与版本证据；高风险先升级人类，增加必要独立评审。修改只重验受影响部分，可信证据必须匹配本次版本 / 范围 / 环境；客观达标且无真实高风险时 G0/G4 自动放行（代码任务仍推非保护分支建 PR），升级为人类确认的 G0/G4 不可由 Agent 代签。缺必需能力时 BLOCKED。

## 5 分钟快速开始

希望尽量少手动配置？按[脚本快速上手](./QUICK-START.md)逐步完成环境检查、登录、一次性 API 配置、自动建队与可选后台桥接；包含可复制命令、成功检查和常见卡点。

也可在本模板库调用实验性 `multica-setup` skill，提供产品仓库，让 Agent 代读配置、补齐有依据的上下文并执行统一入口；只询问必需决策。见 [GET-STARTED](./GET-STARTED.md) 的使用方法与可复制提示词。

skill 引导时仅在终端用 `--mode auth` 隐藏输入 API Token；工作区、runtime 等选择在 Agent 对话中完成，由 Agent 查询候选并以 `--non-interactive` 执行配置。

设置后按[日常使用说明](./QUICK-START.md#设置完成后日常怎么用)操作：独立模式通常无需终端命令；关联模式按需启动桥接、逐条接入任务，不用每天重新初始化。

按需用 `multica-setup cleanup` 清理本入口创建的工作区资源（支持无创建记录的旧版本，自动核对并展示候选），或用 `multica-setup cleancache` 重置本地连接凭据、缓存和桥接配置，供下次从头设置；范围、预览和确认命令见[清理说明](./QUICK-START.md#清理设置资源与缓存)。

### 前置条件

一个 **Multica 环境**（能创建 Agent / Squad / Skill / Issue）。
还没有？先看 [Multica 文档](https://www.multica.ai/docs) 或 [How Multica works](https://www.multica.ai/docs/how-multica-works)（3 分钟）。

下面两条路，**选一条**即可：

| 模式 | 你要做的 | 耗时 | 适合 |
| --- | --- | --- | --- |
| **方式 A · 自动** | 跑 1 条命令，整套小队自动建好 | ~1 分钟 | 想在自己 workspace 里直接跑起来 |
| **方式 B · 手工** | 按 Step 1–3 复制粘贴 | ~5 分钟 | 只想看模板长什么样，或只取走一两个文件 |

Step 4–6（建 Issue → 分配 → 运行）两种模式**共用**。

---

### 方式 A — 自动（脚本，推荐）

首次推荐运行 `python multica-setup.py --mode run`：自动发现工具、一次输入 Token、选择工作区与产品路径，默认安装 DevSquad 和 BugfixSquad 并初始化项目；加 `--bridge` 配置共享工作区同步接口。安装完成后直接提示桥接配置、服务启动与指定任务接入的后续命令。重复运行复用已确认的选择，无需手工编辑 JSON 或查 UUID。默认不带 `--mode run` 只读预览，缺前置条件时退出 2。日常用统一 `--mode status|start|stop|flush`，或 `--mode opt-in --issue '<TEAM-ISSUE-ID>'` 接入本人任务；运行环境、模型授权与验收仍须核验。详见[统一入口使用说明](./QUICK-START.md#推荐统一入口)。以下保留各脚本的可选独立操作；环境变量示例采用 PowerShell，macOS / Linux 可用 `export NAME=VALUE`。

根目录只保留 `multica-setup.py`；统一入口与辅助调用链使用 Python，适用于 Windows、macOS 和 Linux，无需 PowerShell。若本机命令名为 `python3`，将示例中的 `python` 替换为 `python3`。独立辅助脚本位于 `scripts/`；旧桥接协议不自动导入；历史任务与证据保留，新流程配置。 终端默认中文，用 `--output-lang en` 显示英文；`--language` 只控制模板内容。

统一入口默认按项目标识与配置发现根目录和子项目，自动补齐可靠事实，只对仍无法确定的必需项提问；已有有效字段与说明保留，完整上下文重跑零提问，无需额外补齐参数。宿主只读预检与初始化集成，保留所有已启用宿主技能和日常配置（支持 `codex` / `antigravity` / `claude` / `grok` / `omp`），分别报告可验证项与证据缺口；初始化不代签 G0/G4，运行时按规则客观达标自动放行、高风险或不确定时升级人类确认。独立[项目初始化辅助](./scripts/multica-sync/project_setup.py)仍只读探测和默认仅创建缺失文件。详见[统一入口](./QUICK-START.md#推荐统一入口)。

接单优化：机器消息使用静默评论 API（正文不含 `/note`），一次幂等回执、自动只读预检，个人区只保留一张执行任务；需要人类确认时，G0/G4 可在共享源或该个人任务确认，后台校验实际人类来源及先后关系。`--mode bridge-config` 仅预览/刷新既有桥接配置，不重复产品初始化、不迁移旧协议。见[单任务说明](./docs/zh_CN/single-task-bridge.md)。

可选 Agent 接单：初始化时加 `--bridge`，新桥接默认开启接单；已有缓存或旧桥接保留原选择，可用 `--agent-intake` 显式切换；共享区创建/复用“用户名[机器名]接单”（如 `alice[pc-work]接单`），直接指派活动 Issue 即接入，不再要求 `hand-off`。外部任务留共享区人工流转，不指派接单 Agent。重复设置复用受管身份；`--no-agent-intake` 显式恢复成员 + 标签入口，切换须先停桥接且无未完成映射。见[快速上手](./QUICK-START.md#可选共享区-agent-接单默认开启)。

可选跨工作区流转使用单任务桥接：每个共享 Issue 只创建一张标题带 `[共享源编号]` 的个人区镜像任务，先交 `PrivateIntake` 原位按模板整理，再将同一张任务派发给固定小队。后台维护映射、预检、回复与幂等回传，不创建父镜像或执行子任务，也不用接口 Agent 转述。保留独立核验、G0/G4（客观达标自动放行；高风险或不确定时人类确认）、固定路由与恢复校验；不提供旧协议兼容迁移。见[单任务指南与流程图](./docs/zh_CN/single-task-bridge.md)。

在仓库根目录也可使用 [`scripts/multica-sync/launch.py`](./scripts/multica-sync/launch.py)：默认并推荐普通开发（`software-development`，9 人）预览；`--starter software-development-reviewed` 选择专职评审开发（15 人），`--starter bug-fix` 选择修复小队（5 人），加 `--mode run` 执行同步。指令和成员一起切换，小队名不再自动追加 Starter 后缀；详见[启动参数](./scripts/multica-sync/README.md#一键建队推荐入口-one-shot-bootstrap)。

建队的 `--provider` 支持 `codex`、`antigravity`、`claude`、`grok` 和 `omp`。统一入口按角色配置默认模型和推理强度，并回读核对。详见[各角色的模型与推理强度](./scripts/multica-sync/README.md#各角色的模型与推理强度--role-models-and-effort)。

启动脚本自动复用 `scripts/multica-login.py` 选定的 CLI 工作区，统一传给建队与 Agent 参数设置；无需在 `config.local.json` 中重复填写 workspace。

三个 Starter 的默认小队名分别为 `DevSquad`、`DevReviewSquad`、`BugfixSquad`。建队仅按当前名称创建或复用；显式清理支持核验旧名称后缀的资源。

[`scripts/multica-sync`](./scripts/multica-sync) 把本仓库模板一次性推到你的 workspace：
**导入 skills → 创建/更新 agents → 创建小队 → 加成员 → 绑定 skills**。
幂等（可反复跑）、以**名称**对齐（不用填任何 UUID）、仅依赖 Python 3.9+ 标准库。

```powershell
cd scripts/multica-sync

$env:MULTICA_API_TOKEN = "mul_xxx"                           # 你的 API Token
$env:MULTICA_API_URL   = "https://your-multica.example.com"  # 你的 Multica 地址

python bootstrap_squad.py --workspace <workspace-slug> --dry-run   # 先预览（可选）
python bootstrap_squad.py --workspace <workspace-slug>             # 一条命令建好整套
```

未创建本地 `squad-bootstrap.json` 时，以上命令使用内置的 `squad-bootstrap.example.json`：`software-development-reviewed` 指令与 15 个角色及各自挂载的 skills 配套。`scripts/multica-sync/launch.py` 则默认通过 `--starter software-development` 选择匹配的普通开发指令与 9 人组合。
想改角色或挂载时，复制一份再改：

```sh
mkdir -p ../../.cache
cp squad-bootstrap.example.json ../../.cache/squad-bootstrap.json
python bootstrap_squad.py --workspace <workspace-slug> --config ../../.cache/squad-bootstrap.json
```

> 只想同步部分角色 / 精确覆盖绑定 / 指定 runtime：见 [`scripts/multica-sync/README.md`](./scripts/multica-sync/README.md)。
> 自动模式已完成 Step 1–3，直接跳到 **Step 4 创建 Issue**。

---

### 方式 B — 手工（复制粘贴）

👉 **[`templates/zh_CN/squad/software-development`](./templates/zh_CN/squad/software-development)**（默认且推荐；需要专职评审时选择 [`software-development-reviewed`](./templates/zh_CN/squad/software-development-reviewed)）

你将得到：

- 1 个 Squad Leader（编排 + 门禁）
- 9 个角色的能力池：默认执行只需 Leader + 必要实现者；可选 `software-development-reviewed` 为 15 个角色，正式产物按两层门禁执行
- 29 个 Skill（按需复制；其中 multica-verification 是必备门禁 Skill，推荐起步集见下表）
- 1 个 Issue 模板（含「涉及端」范围声明；来源支持「链接型 / 全量自包含」二选一）
- 1 个软件开发工作流（任意角色可缺失的条件路由，含 G2.5 CI/CD）

#### Step 1 — 创建 Agents

在 Multica 创建 Leader + 本次所需 FrontendDev / BackendDev，其他角色按风险增加。自动建队仍安装完整能力池，不代表每单全员运行。命名遵循 [`docs/zh_CN/naming-conventions.md`](./docs/zh_CN/naming-conventions.md)，下表为可选角色与文件：

| Agent | 复制 |
| --- | --- |
| Leader | `leader.md`（创建或复用 Agent，并设为 Squad Leader） |
| ProductManager | `product-manager.md` |
| Architect | `architect.md` |
| Designer | `designer.md` |
| FrontendDev | `frontend-developer.md` |
| BackendDev | `backend-developer.md` |
| Tester | `tester.md` |
| Reviewer | `reviewer.md` |
| DevOps | `devops.md` |

> 先创建或复用 Leader Agent，再设为 Squad 的 `leader_id`；`leader.md` 定义角色职责，`squad.md` 定义注入该 Leader 的小队编排。9 人包含 Leader，不需再额外创建一个。ProductManager 按范围启用。

#### Step 2 — 创建 Skills

按所选角色绑定必需 Skill，完整清单与分层见 [`skills/README.md`](./templates/zh_CN/skills/README.md)。下表是能力索引，不是每单必调列表；绑定不等于调用，只有正式产物需要落地时才执行对应编排 skill：

| Skill | 来源 | 挂给谁 |
| --- | --- | --- |
| `multica-verification`（门禁，必备） | [`templates/zh_CN/skills/leader/multica-verification/SKILL.md`](./templates/zh_CN/skills/leader/multica-verification/SKILL.md) | **Leader** |
| `multica-pm-requirement-spec` | [`templates/zh_CN/skills/product-manager/multica-pm-requirement-spec/SKILL.md`](./templates/zh_CN/skills/product-manager/multica-pm-requirement-spec/SKILL.md) | ProductManager |
| `multica-technical-design` | [`templates/zh_CN/skills/architect/multica-technical-design/SKILL.md`](./templates/zh_CN/skills/architect/multica-technical-design/SKILL.md) | Architect |
| `multica-backend-impl` | [`templates/zh_CN/skills/backend/multica-backend-impl/SKILL.md`](./templates/zh_CN/skills/backend/multica-backend-impl/SKILL.md) | BackendDev |
| `multica-frontend-impl` | [`templates/zh_CN/skills/frontend/multica-frontend-impl/SKILL.md`](./templates/zh_CN/skills/frontend/multica-frontend-impl/SKILL.md) | FrontendDev |
| `multica-test-orchestration` | [`templates/zh_CN/skills/tester/multica-test-orchestration/SKILL.md`](./templates/zh_CN/skills/tester/multica-test-orchestration/SKILL.md) | Tester |
| `multica-test-t1-design` | [`templates/zh_CN/skills/tester/multica-test-t1-design/SKILL.md`](./templates/zh_CN/skills/tester/multica-test-t1-design/SKILL.md) | Tester |
| `multica-pm-artifact-publish` | [`templates/zh_CN/skills/product-manager/multica-pm-artifact-publish/SKILL.md`](./templates/zh_CN/skills/product-manager/multica-pm-artifact-publish/SKILL.md) | ProductManager |
| `multica-artifact-architect` | [`templates/zh_CN/skills/architect/multica-artifact-architect/SKILL.md`](./templates/zh_CN/skills/architect/multica-artifact-architect/SKILL.md) | Architect |
| `multica-artifact-backend` | [`templates/zh_CN/skills/backend/multica-artifact-backend/SKILL.md`](./templates/zh_CN/skills/backend/multica-artifact-backend/SKILL.md) | BackendDev |
| `multica-design-ui-impl` | [`templates/zh_CN/skills/designer/multica-design-ui-impl/SKILL.md`](./templates/zh_CN/skills/designer/multica-design-ui-impl/SKILL.md) | Designer |
| `multica-artifact-frontend` | [`templates/zh_CN/skills/frontend/multica-artifact-frontend/SKILL.md`](./templates/zh_CN/skills/frontend/multica-artifact-frontend/SKILL.md) | FrontendDev |
| `multica-artifact-cicd-sync` | [`templates/zh_CN/skills/devops/multica-artifact-cicd-sync/SKILL.md`](./templates/zh_CN/skills/devops/multica-artifact-cicd-sync/SKILL.md) | DevOps |
| `multica-platform-jenkins` | [`templates/zh_CN/skills/platform/multica-platform-jenkins/SKILL.md`](./templates/zh_CN/skills/platform/multica-platform-jenkins/SKILL.md) | 平台层占位壳（CI/CD） |
| `multica-platform-jira` | [`templates/zh_CN/skills/platform/multica-platform-jira/SKILL.md`](./templates/zh_CN/skills/platform/multica-platform-jira/SKILL.md) | 平台层占位壳（Issue） |
| `multica-platform-confluence` | [`templates/zh_CN/skills/platform/multica-platform-confluence/SKILL.md`](./templates/zh_CN/skills/platform/multica-platform-confluence/SKILL.md) | 平台层占位壳（Wiki） |
| `multica-platform-apifox` | [`templates/zh_CN/skills/platform/multica-platform-apifox/SKILL.md`](./templates/zh_CN/skills/platform/multica-platform-apifox/SKILL.md) | 平台层占位壳（API 平台） |
| `multica-platform-figma` | [`templates/zh_CN/skills/platform/multica-platform-figma/SKILL.md`](./templates/zh_CN/skills/platform/multica-platform-figma/SKILL.md) | 平台层占位壳（设计平台） |
| `multica-review-*`（×6） | [`templates/zh_CN/skills/reviewer/multica-review-product/SKILL.md`](./templates/zh_CN/skills/reviewer/multica-review-product/SKILL.md) 等 | 对应 Reviewer |

> 共享技能统一使用 `multica-` 前缀，按内容 / 编排 / 平台 / 评审四层组织，另有统计工具。完整清单见[技能索引](./templates/zh_CN/skills/README.md)，挂载以[角色矩阵](./docs/zh_CN/role-skills-architecture.md)和配置为准。6 个平台技能维护连接与凭据变量；`multica-verification` 是独立门禁，实现者自检不能代替 Leader / CI 判门。英文目录已补齐全部技能附件并翻译 Markdown；脚本/配置与中文源一致。资源完整性不代表真实平台验证，验证进度见 [ROADMAP](./ROADMAP.md)。

#### Step 3 — 创建 Squad

创建 Squad，把 `templates/zh_CN/squad/software-development/squad.md` 复制到 Squad Instructions（可选专职评审版使用 `software-development-reviewed/squad.md`）。

单任务桥接中的个人区接入 Agent 处理镜像任务时，会调用 `multica-create-issue` 的镜像接入分支（`MULTICA_CREATE_ISSUE_MIRROR`）原位整理模板并派发固定小队（不创建子任务）。普通宿主建单和镜像接入的权限、启动语义分别处理，见 [QUICK-START](./QUICK-START.md#关联工作区从首次设置到日常使用)。

### Step 4 — 创建 Issue

把 `templates/zh_CN/squad/software-development/issue.md` 复制到新 Issue：若需求已在 Jira/Tapd，选「外部系统链接」只填链接 + 涉及端即可；否则选「全量自包含」完整填写。

也可用实验性宿主 skill `multica-create-issue` 直接描述需求，由 Agent 选择功能 / Bug 模板、补齐信息并创建和分配任务，只询问无法推断的关键事项。默认分配不启动模型，G0/G4 仍保留。见 [GET-STARTED](./GET-STARTED.md#4-描述需求自动创建任务)。

### Step 5 — 分配

把 Issue 分配给这个 Squad。

### Step 6 — 运行

```text
G0（默认放行 / 高风险人类确认）→ 方案 / 实现 / 自测 → Leader 独立验证 → G4（客观达标自动放行 / 高风险或不确定人类确认）
```

默认一次交付、一次独立验证；必要设计、Tester、Reviewer 与部署按风险 / 依赖启用。有效独立证据可复用，缺口独立复跑；G0/G4 在客观达标且无真实高风险时自动放行，高风险、范围冲突、缺关键输入或验收不确定时暂停由人类确认。
就这些。先跑一个真实需求，再按你的团队调整。

## 一条指令该放哪？

| 我想告诉 Agent…… | 放这里 |
| --- | --- |
| 「这次要做什么」 | Issue |
| 「这个项目有哪些背景」 | Project Instructions |
| 「你是什么角色」 | Agent Instructions |
| 「谁负责什么」 | Squad Instructions |
| 「怎么做某类工作」 | Skill |
| 「必须通过测试」 | CI（工程系统） |
| 「谁最终决定上线」 | Human |

```text
Issue   = 我们在做什么？
Project = 我们应该知道什么？
Agent   = 我的职责是什么？
Squad   = 谁应该做什么？
Skill   = 我该怎么做？
CI / PR = 什么必须真的通过？
```

## 原则

1. Agent 职责保持狭窄。
2. 不要把路由逻辑复制进每个 Agent。
3. 由 Squad Leader 统一协调。
4. 完成者不得审批自己的工作（门禁动作标准化为 multica-verification skill，由不产出的 Leader 或 CI 执行）。
5. 用证据代替「做完了」的口头声明。
6. 不用自然语言指令做硬性约束。
7. 复杂多 Agent 之前，先用简单流程。
8. 临时故障重试。
9. 方向错误就重启新会话，别硬推。
10. 在重要的不可逆边界保留人类审批。

> **Instructions 是引导，不是安全边界。** 必须被遵守的规则请放到 LLM 之外：测试、Lint、构建、CI、分支保护、PR 审批。不要依赖「Agent 被要求不要这样做」。

## 两种门禁模式

本仓库的 Squad 工作流统一采用「阶段门禁 + 证据」的框架，但门禁层数有两种模式，按把关强度选择：

| 模式 | 门禁层数 | 评审触发 | 适用 |
| --- | --- | --- | --- |
| 常规开发（software-development，默认且推荐）/ 修复（bug-fix） | 1 层：Leader 通用门禁（multica-verification skill） | 按业务 / 安全 / 数据 / 兼容性风险触发 | 通用协作、起步期、无强把关要求 |
| 可选评审流程（software-development-reviewed） | 2 层：通用门禁 + 每角色专属 Reviewer 专业评审 | Leader 在通用门禁 PASS 后派专属 Reviewer | 高专业把关要求、产物须经得起推敲 |

**两层门禁怎么走**（加强模式）：产出角色完成产物 → Leader 用 multica-verification 复跑验收/流程（管「对不对」）→ PASS 后派专属 Reviewer 用 multica-review-* 做专业分析（管「专不专业」）→ 评审 PASS 才放行；FAIL 则专属 Reviewer 汇报 Leader、指派作者修改、再复审，最多 3 轮，仍不通过升级人类。两层任一 FAIL 均退回，轮次独立计数但共用「3 次上限」。

专属 Reviewer 与产出角色一一对应（架构/UI/需求/前端/后端/测试各一名），不代替作者修改、结论汇报 Leader；Leader 与 DevOps 不配专属 Reviewer。详见 [gates-and-evidence](docs/zh_CN/gates-and-evidence.md#两层门禁通用门禁--专业产出物评审)。

详细说明见：

| 文档 | 内容 |
| --- | --- |
| [where-to-put-things](docs/zh_CN/where-to-put-things.md) | 指令归属速查表（最值得读） |
| [FLOW](docs/zh_CN/FLOW.md) | 交付物驱动的完整流程与门禁裁剪（5 张图 + 工作包表 + 三种裁剪） |
| [role-skills-architecture](docs/zh_CN/role-skills-architecture.md) | Skill 四层模型（内容 / 编排 / 平台 / 评审）与职责清单 |
| [artifact-conventions](docs/zh_CN/artifact-conventions.md) | 协作产物约定：内容规范 + 对接 skill（平台不写进角色提示词，下沉到编排层 skill（`multica-artifact-*` 系列等），换公司只换 skill） |
| [platform-collaboration](docs/zh_CN/platform-collaboration.md) | 平台能力只写一份：URL / 凭据 / REST 细节只存在于 `multica-platform-*` |
| [gates-and-evidence](docs/zh_CN/gates-and-evidence.md) | 门禁 G0–G4（+G2.5 CI/CD）与证据要求 |
| [cicd-and-test-pipeline](docs/zh_CN/cicd-and-test-pipeline.md) | CI/CD 与测试流水线方法论（G2.5、Tester 三阶段、deploy branch） |
| [test-automation-in-repo](docs/zh_CN/test-automation-in-repo.md) | 自动化资产入仓约定：路径只读产品仓根目录的 `MULTICA.md` |
| [multi-repo-and-issue-links](docs/zh_CN/multi-repo-and-issue-links.md) | 多仓矩阵路由与关联 Issue 上游必读 |
| [common-mistakes](docs/zh_CN/common-mistakes.md) | Bad → Good 错误示范 |
| [adapt-and-scale](docs/zh_CN/adapt-and-scale.md) | 裁剪、扩展、试点推广 |
| [naming-conventions](docs/zh_CN/naming-conventions.md) | Agent 命名规范（角色+项目+成员标识） |
| [single-task-bridge](docs/zh_CN/single-task-bridge.md) | 单任务桥接协议、唯一镜像流转、`PrivateIntake` 与公开回传门禁 |
| [workspace-bridge](docs/zh_CN/workspace-bridge.md) | 跨工作区桥接总览、安全边界与内部文档预检约定 |
| [onboarding-validation](docs/zh_CN/onboarding-validation.md) | 原生 CLI 隔离终端回放验收阶段与脱敏证据说明 |

## 与相关项目的关系

| 项目 | 关系 |
| --- | --- |
| [Multica](https://github.com/multica-ai/multica) | 运行与协作底座（Issue、Agent、Squad、Runtime） |
| [multica-agent-workflow-template](https://github.com/wksudud/multica-agent-workflow-template) | Agent/Skill 数量与路由设计方法论，可并用 |
| [oh-my-multica](https://github.com/xiaohei-info/oh-my-multica) | 生产级确定性 DAG / Loop；本仓库偏 Squad 与门禁约定层 |

## 贡献

请不要提交「听起来不错」的 Prompt。一次有价值的贡献应包含：

1. 它解决的问题
2. 适用场景
3. 完整模板
4. 至少一个真实示例
5. 已知失败案例

实战经验比提示词复杂度更有价值。详见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 资源

- [Multica GitHub](https://github.com/multica-ai/multica)
- [Multica 文档](https://www.multica.ai/docs)
- [How Multica works](https://www.multica.ai/docs/how-multica-works)
- [Agents](https://www.multica.ai/docs/agents)
- [Squads](https://www.multica.ai/docs/squads)
- [Tasks](https://www.multica.ai/docs/tasks)

## 安全

分享配置前必读 [SECURITY.md](SECURITY.md)：禁止上传 token、绝对路径、真实 workspace / 邮箱。

## License

[MIT](LICENSE)

## 友链

- [LinuxDo](https://linux.do)
