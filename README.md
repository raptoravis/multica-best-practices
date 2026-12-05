# Multica Best Practices

[English](./README.en.md) | 中文

> 一个复用度极高的超级个体编排流程（从 PRD 到 CICD）。
> 面向 [Multica](https://github.com/multica-ai/multica) 的 Agent · Squad · Skill · Issue 实战模板。
> **Copy. Paste. Run.** —— 复制即用；或者一条命令自动建好整套。

本仓库把「一个需求从 Issue 走到可上线」需要的**角色、流程、门禁、平台对接**做成可直接复制的配置。你不必从零写 Prompt：复制一个 Starter → 在平台壳里填 `.env` → 跑真实任务，再按团队情况裁剪。

**小队流程仅由 `multica-*` 控制**：任务只调用此前缀的 skills；Squad 与所有成员 Instructions 均声明此边界。初始化自动做只读宿主预检，保留日常 Codex 配置和所有已启用技能，分别报告绑定、边界与实际任务证据，不把技能存在或 online 当成验证通过。详见[小队流程隔离](docs/zh_CN/role-skills-architecture.md#小队流程隔离)。

> **背景**：很多团队在 Multica 上反复重造「需求 → 设计 → 实现 → 测试 → 部署」的轮子，还把 Confluence / Jira / Jenkins / Figma 等平台地址与凭据写死在 Prompt 里——换一家公司或平台就得重写。
> 本仓库的核心解法：**平台只出现在 `multica-platform-*` 占位壳，角色提示词只说「用哪个 skill」**；Skill 按名字挂载，团队填壳即复用。已验证模板持续公开为「Copy. Paste. Run.」。

![Multica Best Practices 介绍](./display.png)

**Project 与仓库关联**：setup 创建或复用产品 Project，同时关联仓库 URL 与本地目录（`--repo-url` / `--repo`），桥接镜像与执行子任务归入该 Project。已有手工项目可用 `--project` 精确选择；详见[快速上手](./QUICK-START.md#产品-project-与仓库关联)。

## 这是什么

一句话：**一套面向真实任务持续迭代的 Multica 小队配置**——每个 Agent 只负责一件事，Leader 负责编排与门禁，每步产出都要证据。

```text
你创建：Agent（角色） + Squad（编排） + Skill（做法） + Issue（任务）
                  ↓
       Leader 带队：需求收敛(G0) → 设计 → 实现 → 单测 → 部署 → 自动化测试
                  ↓
   每步门禁（multica-verification skill 复跑）→ Human 最终验收
```

## 角色与职责（Agent Matrix）

| Agent | 该做 | 不该做 |
| --- | --- | --- |
| ProductManager | 需求与 PRD（需求未就绪时） | 代签人类范围确认 |
| Designer | UI / 交互方案 | 实现业务代码 / 代签验收 |
| Architect | 设计方案 | 大量写代码 |
| FrontendDev | 前端实现（对接 UI 设计） | 修改需求 / 自审自放行 / 发明 API |
| BackendDev | 后端实现 + API 契约 | 修改需求 / 自审自放行 / 处理 UI |
| Tester | T1/T2 用例与覆盖率 / T3 部署后自动化验证 | 修改需求 / 在 G2.5 前跑部署型 T3 |
| DevOps | G2 后触发 CI/CD、回传部署 URL | 写业务代码 / 自宣部署成功 |
| Reviewer | 业务评审（设计 / 关键改动） | 替代客观验证 / 替代人类验收 |
| Leader | 编排与门禁（用 multica-verification skill） | 亲自实现 / 给自己盖章 |

> 注：`software-development-reviewed` Starter 在上述角色之外，为除 Leader、DevOps 外的每个常规产出角色配备了专属 Reviewer（ArchReviewer / DesignReviewer / ProductReviewer / FrontendReviewer / BackendReviewer / TestReviewer），见 Starters 与 [gates-and-evidence](docs/zh_CN/gates-and-evidence.md#两层门禁通用门禁--专业产出物评审)。

## Starters

| Starter | 用途 | 状态 |
| --- | --- | --- |
| [Software Development (Reviewed)](./templates/zh_CN/squad/software-development-reviewed) | 可选评审流程：每个常规角色配专属 Reviewer，两层门禁（通用门禁 + 专业产出物评审） | 可选 |
| [Software Development](./templates/zh_CN/squad/software-development) | 默认且推荐：前后端按范围路由，任意角色可缺失，仅一层通用门禁（无专业评审） | 推荐 |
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
│   ├── agents/           共享 Agent Instructions（15 个小队角色 + 可选 bridge-interface 接口角色）
│   ├── skills/           共享 Skill（29 个，按角色分组：architect / backend / designer / devops / frontend / leader / platform / product-manager / reviewer / shared / tester；四层模型详见 skills/README.md）
│   └── squad/            小队 Starter
│       ├── software-development/ 默认且推荐：常规开发（squad / issue / README 含工作流）
│       ├── software-development-reviewed/ 可选评审流程：每角色专属 Reviewer + 两层门禁
│       └── bug-fix/             最小修复组合（只换编排）
└── en_US/              英文模板（角色 / Starter / 技能名对应；部分技能附件待补齐）
docs/          ⭐ 先读这一页：指令放哪 / 门禁证据 / 常见错误 / 裁剪扩展
├── zh_CN/              中文方法论
└── en_US/              英文方法论
scripts/       ⚙️ 可选自动化：一键把模板推送到 Multica（建小队 / 建智能体 / 导入并绑定 skills）
├── multica-login.py   独立 CLI 登录辅助
├── multica-sync/       Python 建队 / 项目初始化辅助；详见 scripts/multica-sync/README.md
├── multica-bridge/     Python 接口配置、桥接生命周期与公开回传
└── tests/              原生 CLI / 真实终端的隔离首次配置与重复运行验收
```

## 完整流程一览

一个需求从 Issue 进来到测试通过的全链路（基于 `templates/zh_CN/squad/software-development-reviewed`，展示可选的双层门禁；默认且推荐使用 `software-development`）：

```mermaid
flowchart TB
    IN([需求 / 想法 / Issue 输入])

    subgraph P0["阶段 0：需求收敛与 G0"]
        direction TB
        L0["@Leader<br/>读取 Issue，判断事实源"]
        PM["@ProductManager（可选）<br/>multica-pm-requirement-spec<br/>+ multica-pm-artifact-publish<br/>落地平台由 sync skill 决定"]
        REQ[/"需求事实源<br/>PRD 或已有 Issue<br/>G- FR- BR- AC- OP- RISK-"/]
        SCOPE["@Leader<br/>确定范围、在场角色、路由图<br/>声明 deploy branch"]
        OP{"OP- 关闭且范围明确？"}
        CLARIFY["人类 / @ProductManager<br/>补充口径与待确认项"]
        G0["G0 人工确认<br/>范围、业务规则、参与角色"]

        L0 --> PM --> REQ
        REQ --> SCOPE --> OP
        OP -->|"否"| CLARIFY --> SCOPE
        OP -->|"是"| G0
    end

    subgraph P1["阶段 1：设计、测试左移与 G1"]
        direction TB
        ARCH["@Architect（可选）<br/>multica-technical-design<br/>+ multica-artifact-architect<br/>Output: 技术设计稳定引用"]
        DESIGNER["@Designer（可选）<br/>multica-design-ui-impl<br/>Output: UI、全状态、Token、标注"]
        T1["@Tester T1（可选）<br/>multica-test-t1-design<br/>+ multica-test-orchestration<br/>Output: 功能用例 + AC- 追溯"]
        R1["@ProductReviewer / @ArchReviewer / @DesignReviewer（可选）<br/>G1 专业产出物评审<br/>（需求 / 技术设计 / UI 各自独立评审）"]
        V1["@Leader<br/>multica-verification<br/>检查设计与 AC- 对齐"]
        G1{"G1 通过？"}
        FIX1["退回对应设计角色<br/>最多返工 2 次"]

        ARCH --> R1
        DESIGNER --> R1
        T1 --> R1
        R1 --> V1 --> G1
        G1 -->|"FAIL"| FIX1 --> R1
    end

    subgraph P2["阶段 2：契约先行、并行实现与 G2"]
        direction TB
        API["@BackendDev（可选）<br/>先发布 API 契约<br/>multica-artifact-backend"]
        BDEV["@BackendDev（可选）<br/>multica-backend-impl<br/>Output: 服务端代码 + 单测"]
        FDEV["@FrontendDev（可选）<br/>依赖 UI + API 契约<br/>multica-frontend-impl"]
        APICASE["@Tester（可选）<br/>与开发并行写接口用例<br/>multica-test-orchestration"]
        SELF["开发自查<br/>multica-verification"]
        R2["@FrontendReviewer / @BackendReviewer（可选）<br/>G2 专业产出物评审<br/>（前端 / 后端各自独立评审）"]
        V2["@Leader<br/>multica-verification<br/>独立复跑实现证据"]
        G2{"G2 通过？"}
        FIX2["退回对应开发角色<br/>附失败证据与修改清单"]
        PUSH["各端 merge 到 deploy branch 并 push"]

        API --> BDEV
        API --> FDEV
        API --> APICASE
        BDEV --> SELF
        FDEV --> SELF
        APICASE --> R2
        SELF --> R2 --> V2 --> G2
        G2 -->|"FAIL"| FIX2 --> SELF
        G2 -->|"PASS"| PUSH
    end

    subgraph P25["阶段 2.5：覆盖率评估、CI/CD 与部署"]
        direction TB
        T2["@Tester T2（可选）<br/>multica-test-t2-coverage<br/>Output: 用例补充 + AC- 覆盖率评估"]
        DEVOPS["@DevOps（可选）<br/>multica-artifact-cicd-sync<br/>（内部调用 multica-platform-* 壳）"]
        DISCOVER["discover-only<br/>复制上次成功参数，仅改 deploy branch"]
        READY{"discover ready？"}
        CICD["触发 CI/CD 构建、打包、部署<br/>（平台由 platform 壳决定）"]
        DEPLOY[/"CI/CD 证据<br/>Build URL + 日志摘要 + 环境 URL"/]
        G25["G2.5 @Leader 门禁<br/>核对部署证据"]
        FIX25["BLOCKED / FAIL<br/>补参数、修流水线或退回开发"]

        DEVOPS --> DISCOVER --> READY
        READY -->|"否"| FIX25 --> DEVOPS
        READY -->|"是"| CICD --> DEPLOY --> G25
    end

    subgraph P3["阶段 3：真实环境自动化测试与 G3"]
        direction TB
        T3["@Tester T3（可选）<br/>输入: T1 + 接口用例 + T2 + 环境 URL<br/>multica-test-t3-ui-automation<br/>+ multica-test-orchestration"]
        RT["@TestReviewer（可选）<br/>G3 测试评审"]
        REPORT[/"测试报告<br/>自动化日志 + AC- 逐条结果<br/>PASS / FAIL / BLOCKED"/]
        V3["@Leader<br/>multica-verification<br/>复核测试证据"]
        G3{"G3 通过？"}
        FAIL3["FAIL: 建缺陷并退回开发<br/>修复后重新经过 G2 / G2.5 / G3"]
        BLOCK3["BLOCKED: 补环境、数据或权限"]

        T3 --> RT --> REPORT --> V3 --> G3
        G3 -->|"FAIL"| FAIL3
        G3 -->|"BLOCKED"| BLOCK3
    end

    subgraph P4["阶段 4：人工验收"]
        direction TB
        G4["G4 人工验收<br/>业务价值、发布风险、最终放行"]
        DONE([测试通过 / 可合并 / Done])
        REJECT["不通过: 指定责任角色返工<br/>重新经过对应门禁"]
        ESC["统一升级人类<br/>返工超 2 次 / 安全或发布风险 / 证据矛盾"]

        G4 -->|"通过"| DONE
        G4 -->|"不通过"| REJECT
        REJECT -. "达到升级条件" .-> ESC
    end

    IN --> L0
    G0 -. "范围含技术设计" .-> ARCH
    G0 -. "范围含 UI" .-> DESIGNER
    G0 -. "Tester 在场，启动 T1" .-> T1
    G1 -->|"PASS"| API
    G1 -. "仅前端或无后端时跳过 API 契约" .-> FDEV
    PUSH --> T2
    PUSH --> DEVOPS
    T2 --> T3
    G25 -->|"PASS"| T3
    G25 -->|"FAIL"| FIX25
    G3 -->|"PASS"| G4

    classDef terminal fill:#1f2937,color:#fff,stroke:#111827,stroke-width:2px;
    classDef role fill:#e8f5e9,color:#173b1b,stroke:#2e7d32,stroke-width:1.5px;
    classDef artifact fill:#f3e5f5,color:#3b1742,stroke:#8e24aa,stroke-width:1.5px;
    classDef gate fill:#ffebee,color:#56151b,stroke:#c62828,stroke-width:2px;
    classDef human fill:#eeeeee,color:#222,stroke:#616161,stroke-width:1.5px;
    classDef action fill:#fff8e1,color:#3d3100,stroke:#b58500,stroke-width:1.2px;

    class IN,DONE terminal;
    class L0,PM,SCOPE,ARCH,DESIGNER,T1,R1,V1,API,BDEV,FDEV,APICASE,SELF,R2,V2,T2,DEVOPS,T3,V3 role;
    class REQ,DEPLOY,REPORT artifact;
    class OP,G0,G1,G2,READY,G25,G3,G4 gate;
    class CLARIFY,ESC human;
    class FIX1,FIX2,PUSH,DISCOVER,CICD,FIX25,FAIL3,BLOCK3,REJECT action;
```

> 关键约束：① 所有门禁由 Leader 用 `multica-verification` 独立复跑，不采信成员自述；② T3 **必须**等 G2.5 PASS 后才派发；③ 外部工具（Confluence / JIRA / Jenkins / Figma / 用例平台）经编排层 skill（`multica-artifact-*` 系列等）与 `multica-platform-*` 壳层可替换接入，公开仓库只保留占位壳；④ 任一产物被修改后，其下游门禁立即失效、必须重新门禁。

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

首次推荐运行 `python multica-setup.py --mode run`：自动发现工具、一次输入 Token、选择工作区与产品路径，默认安装 DevSquad 和 BugfixSquad 并初始化项目；加 `--bridge` 配置共享工作区同步接口。安装完成后直接提示桥接配置、服务启动与指定任务接入的后续命令。重复运行复用已确认的选择，无需手工编辑 JSON 或查 UUID。默认不带 `--mode run` 只读预览，缺前置条件时退出 2。日常用统一 `--mode status|start|stop`，或 `--mode opt-in --issue '<TEAM-ISSUE-ID>'` 接入本人任务；运行环境、模型授权与验收仍须核验。详见[统一入口使用说明](./QUICK-START.md#推荐统一入口)。以下保留各脚本的可选独立操作；环境变量示例采用 PowerShell，macOS / Linux 可用 `export NAME=VALUE`。

根目录只保留 `multica-setup.py`；统一入口与辅助调用链使用 Python，适用于 Windows、macOS 和 Linux，无需 PowerShell。若本机命令名为 `python3`，将示例中的 `python` 替换为 `python3`。独立辅助脚本位于 `scripts/`；已有配置和桥接状态无需迁移。 终端默认中文，用 `--output-lang en` 显示英文；`--language` 只控制模板内容。

统一入口默认按项目标识与配置发现根目录和子项目，自动补齐可靠事实，只对仍无法确定的必需项提问；已有有效字段与说明保留，完整上下文重跑零提问，无需额外补齐参数。宿主只读预检与初始化集成，保留所有现有 Codex 技能和配置，分别报告可验证项与证据缺口；G0/G4 保留人工确认。独立[项目初始化辅助](./scripts/multica-sync/project_setup.py)仍只读探测和默认仅创建缺失文件。详见[统一入口](./QUICK-START.md#推荐统一入口)。

可选跨工作区流转：先在个人区建立开发与修复两个 Squad，再用 [`scripts/multica-bridge/bridge.py interface-setup`](./scripts/multica-bridge/bridge.py) 预览（默认 `dry-run`），加 `--setup-mode run` 创建或复用受管接口 Agent 并保存 v2 配置。可交互选择工作区和两条路线，默认当前成员，常规无需手查 Agent UUID；可用 `--development-squad` / `--fix-squad` / `--interface-name` / `--interface-agent` / `--runtime` 明确选择。固定接口 Agent 持有父镜像，分诊后把唯一执行子任务派给开发或修复 Squad；父任务不改派。`scripts/multica-bridge/bridge.py` 默认预览，支持单次、持续与隐藏后台，仅接固定成员带配置标签的活动任务。只回传接口 Agent 显式公开进度/问题和最终摘要；选定子任务与父任务均 `done` 且摘要有效才完成源任务，保留 G0/G4、独立评审和 `in_review`。旧 `scripts/multica-bridge/bridge.py setup` 仍提供 v1 固定 Squad / 显式 `--agent` 直接模式，不自动迁移。参见[操作指南与实测限制](./docs/zh_CN/workspace-bridge.md)。

在仓库根目录也可使用 [`scripts/multica-sync/launch.py`](./scripts/multica-sync/launch.py)：默认并推荐普通开发（`software-development`，9 人）预览；`--starter software-development-reviewed` 选择专职评审开发（15 人），`--starter bug-fix` 选择修复小队（5 人），加 `--mode run` 执行同步。指令和成员一起切换，小队名不再自动追加 Starter 后缀；详见[启动参数](./scripts/multica-sync/README.md#一键建队推荐入口-one-shot-bootstrap)。

建队的 `run` 会直接写入目标 Codex Agent 的 `custom_args`：`["-c", "sandbox_mode=\"danger-full-access\"", "-c", "approval_policy=\"never\""]`。新建时随创建请求发送；已有参数为 null / 空数组时补齐；已有非空自定义参数逐项保留。创建 / 补齐后读取 Agent，核对身份、runtime 和完整参数数组，失败即停止；不会遍历修改工作区内其他 Agent。`dry-run` 只预览，不写参数。无需额外传 `--agent codex`，该参数仅保留命令兼容。宿主 Codex 配置、技能和只读预检不变。

启动脚本自动复用 `scripts/multica-login.py` 选定的 CLI 工作区，统一传给建队与 Codex 参数设置；无需在 `config.local.json` 中重复填写 workspace。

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
- 9 个 Agent：默认 `software-development` 使用通用 `Reviewer`（含 Leader 共 9 人）；可选 `software-development-reviewed` 为 15 个，增加 6 个专属 `*-reviewer`
- 29 个 Skill（按需复制；其中 multica-verification 是必备门禁 Skill，推荐起步集见下表）
- 1 个 Issue 模板（含「涉及端」范围声明；来源支持「链接型 / 全量自包含」二选一）
- 1 个软件开发工作流（任意角色可缺失的条件路由，含 G2.5 CI/CD）

#### Step 1 — 创建 Agents

在 Multica 创建 9 个 Agent（命名遵循 [`docs/zh_CN/naming-conventions.md`](./docs/zh_CN/naming-conventions.md)），把 [`templates/zh_CN/agents/`](./templates/zh_CN/agents/) 下对应文件的代码块复制到各自 Instructions：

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

把 `templates/zh_CN/skills/` 下的 Skill 按需复制到 Multica 的 `skills/`（完整清单与分层见 [`skills/README.md`](./templates/zh_CN/skills/README.md)，目前共 29 个，分**内容 / 编排 / 平台 / 评审**四层）。推荐起步最少集：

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

> 共享技能统一使用 `multica-` 前缀，按内容 / 编排 / 平台 / 评审四层组织，另有统计工具。完整清单见[技能索引](./templates/zh_CN/skills/README.md)，挂载以[角色矩阵](./docs/zh_CN/role-skills-architecture.md)和配置为准。6 个平台技能维护连接与凭据变量；`multica-verification` 是独立门禁，实现者自检不能代替 Leader / CI 判门。英文目录的部分附件仍待补齐，详见 [ROADMAP](./ROADMAP.md)。

#### Step 3 — 创建 Squad

创建 Squad，把 `templates/zh_CN/squad/software-development/squad.md` 复制到 Squad Instructions（可选专职评审版使用 `software-development-reviewed/squad.md`）。

桥接接口创建个人区执行子任务时必须调用 `multica-create-issue` 的专用分支；桥接初始化安装并仅绑定接口 Agent。普通宿主建单和子任务派发的权限、启动语义分别处理，见 [QUICK-START](./QUICK-START.md#关联工作区从首次设置到日常使用)。

### Step 4 — 创建 Issue

把 `templates/zh_CN/squad/software-development/issue.md` 复制到新 Issue：若需求已在 Jira/Tapd，选「外部系统链接」只填链接 + 涉及端即可；否则选「全量自包含」完整填写。

也可用实验性宿主 skill `multica-create-issue` 直接描述需求，由 Agent 选择功能 / Bug 模板、补齐信息并创建和分配任务，只询问无法推断的关键事项。默认分配不启动模型，G0/G4 仍保留。见 [GET-STARTED](./GET-STARTED.md#4-描述需求自动创建任务)。

### Step 5 — 分配

把 Issue 分配给这个 Squad。

### Step 6 — 运行

```text
Issue → [设计] → [API 契约 ∥ 功能用例] → [前端 ∥ 后端实现 ∥ API 测试用例] → [G2.5 CI/CD 部署] → [T3 测试报告] → Human
```

每个产物的门禁由 Leader 用 multica-verification skill 执行，PASS 才进入下一阶段；范围里没有的角色直接跳过；设计与关键改动由 Reviewer 做业务评审；G2 后由 DevOps 触发 CI/CD（G2.5），Tester 在其部署环境跑自动化（T3）。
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
| 常规开发（software-development，默认且推荐）/ 修复（bug-fix） | 1 层：Leader 通用门禁（multica-verification skill） | 仅 G1 单点业务评审 | 通用协作、起步期、无强把关要求 |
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
