# Software Development Starter

> **流程隔离**：小队任务只调用 `multica-*` skills，Squad 与全部成员均携带此边界。初始化只读检查宿主证据，保留所有已启用技能和日常配置；技能存在不等于调用，清单与模板不等于实际任务验证。G0/G4 保留人工确认。见[隔离检查](../../../../docs/zh_CN/role-skills-architecture.md#小队流程隔离)。

> 开箱即用的 Multica 小队，用于常规软件功能开发。
> **复制 → 粘贴 → 运行**，5 分钟起步。

## 团队

首次可用[统一入口](../../../../QUICK-START.md#推荐统一入口) `python multica-setup.py --mode run`，自动发现工具、复用认证与选择、默认建立开发/修复双队并初始化产品上下文；可选 `--bridge` 配置共享工作区同步接口，成功后按终端提示继续。以下保留独立脚本操作。

需要 Agent 代办首次配置时，在模板库调用实验性 `multica-setup` 宿主 skill；它不加入本小队绑定。见[使用入门](../../../../GET-STARTED.md)。

自动化首次配置与重复运行验收的范围见[统一入口验证](../../../../docs/zh_CN/onboarding-validation.md)。

自动建队：在仓库根目录运行 `python scripts/multica-sync/launch.py --starter software-development`，默认预览 9 人组合；加 `--mode run` 执行。参见[同步说明](../../../../scripts/multica-sync/README.md)。

可选团队区 → 个人区接口 Agent 流转：先建立开发与修复两个 Squad，再运行 `scripts/multica-bridge/bridge.py interface-setup` 预览，加 `--setup-mode run` 创建或复用受管接口 Agent 并保存 v2 配置。可交互选择两区及路线；可选 `--development-squad` / `--fix-squad` / `--interface-name` / `--interface-agent` / `--runtime`，常规无需手查 Agent UUID。接口 Agent 保持父任务所有权，把唯一执行子任务派给开发或修复 Squad，本 Starter 的成员数不变。`scripts/multica-bridge/bridge.py` 默认预览；只有选定子任务与父任务均 `done`、接口 Agent 提供有效公开摘要才回传完成，保留 G0/G4、独立评审及 `in_review`。旧 `scripts/multica-bridge/bridge.py setup` 保留 v1 固定 Squad / 显式 `--agent` 模式，不自动迁移。参见[桥接指南](../../../../docs/zh_CN/workspace-bridge.md)。

默认初始化会扫描项目标识与测试配置，自动补齐可靠事实；只有剩余必需项无法确定时才询问。完整仓库重跑不重复提问；明确暂缓的事实保留 PENDING。见[统一入口](../../../../QUICK-START.md#推荐统一入口)。

默认小队名：`DevSquad`。

```text
                Leader
                  │
    ┌─────────────┼─────────────┐
    ↓             ↓             ↓
Architect  FrontendDev  BackendDev
    │             │             │
    └──────┬──────┴──────┬──────┘
           ↓             ↓
        Tester（用例左移）   ↓
        Reviewer（业务评审）
```

## 工作流

按 Issue 范围裁剪，任意角色可缺失：

```text
Issue → [ProductManager 补齐 PRD（需求未就绪时）]
  ↓ G0 人类确认范围（技术设计? UI? 前端? 后端? CI/CD?）── 范围含糊 → 回写 Issue / 问人类
  ↓
[设计] Architect 技术设计 / Designer UI（按范围并行）
  ↓ G1：Leader(multica-verification skill) 对齐验收标准 + Reviewer 业务评审 ── FAIL → 回对应作者
  ↓ PASS
[并行]
  ├─ [后端] BackendDev：API 契约 → Leader 判门
  └─ [测试] Tester：功能用例 → Leader 判门
  ↓
[实现]（并行互不等待）
  ├─ [前端] FrontendDev（对接 UI 设计）→ G2：Leader 复跑验证命令
  └─ [后端] BackendDev → G2：Leader 复跑验证命令
  ↓
[部署] DevOps：G2 PASS + deploy branch 已推送 → CI/CD → G2.5 核对部署证据与 URL
  ↓ G2.5 PASS（无 CI/CD 时注明 N/A 与本地 / 手动验证方式）
[测试] Tester：T2 覆盖评估 + T3 执行 → 测试报告
  ↓ G3：Leader 复核是否逐条覆盖验收标准 ── FAIL → 回对应实现者
  ↓ PASS
Human（G4 人类验收）
  ↓
Done
```

> `[xxx]` = 范围包含该角色才执行；缺失的角色直接跳过对应行，门禁链不断。

## 产物与门禁

| 产物 | 产出者（按范围） | 门禁 |
| --- | --- | --- |
| 需求就绪 | Issue / ProductManager | G0（人类确认范围 + 目标 + 验收标准） |
| 技术 / UI 设计 | Architect / Designer | G1（Leader 用 multica-verification skill + Reviewer 业务评审） |
| API 契约 | BackendDev | Leader 判门（前端 / 测试的并行输入） |
| 功能用例 | Tester | Leader 判门 |
| 前端实现 | FrontendDev | G2（Leader 复跑验证命令） |
| 后端实现 | BackendDev | G2（Leader 复跑验证命令） |
| 接口测试用例 | Tester | Leader 判门 |
| 部署证据与 URL | DevOps（范围含 CI/CD） | G2.5（Leader 核对 CI 与部署证据） |
| 测试报告 | Tester | G3（Leader 复核逐条对照） |
| 验收 | Human | G4（交付决策） |

## 何时使用

- 新功能 / 小到中型改动
- API、后端、前端开发（前后端可拆分，按 Issue 范围路由）
- 需求清晰的重构

## 何时不用

- 生产事故紧急修复 → 用 [`bug-fix`](../bug-fix) Starter
- 大型架构迁移
- 高度模糊的产品探索

## 5 分钟上手

### Step 1 — 创建 Agents

在 Multica 创建 Agent（按你的范围决定建哪些；命名遵循 [`docs/naming-conventions.md`](../../../../docs/zh_CN/naming-conventions.md) 的「角色+项目+成员标识」）。最小可用集合：

```text
Architect
FrontendDev
BackendDev
Tester
Reviewer
```

范围含 CI/CD 时再加 `DevOps`；`ProductManager` 在 Issue 未给出就绪范围时启用。把 [`../../agents/`](../../agents/) 下对应文件的代码块分别复制到各 Agent 的 Instructions。

> 创建或复用 Leader Agent 并设为 Squad 的 `leader_id`。`leader.md` 定义角色职责，`squad.md` 定义只注入 Leader 的编排；自动建队的 9 人包含 Leader。需要 UI 产出时启用 Designer。

### Step 2 — 创建 Skills

按所选角色创建并绑定所需 Skills；完整 29 项清单见[技能索引](../../skills/README.md)。下表是部分常用项，不能替代逐角色必需绑定：

| Skill | 来源 | 挂给谁 |
| --- | --- | --- |
| `multica-verification`（判门，必备） | [`../../skills/leader/multica-verification/SKILL.md`](../../skills/leader/multica-verification/SKILL.md) | **Leader** |
| `multica-test-t1-design` | [`../../skills/tester/multica-test-t1-design/SKILL.md`](../../skills/tester/multica-test-t1-design/SKILL.md) | Tester |
| `multica-pm-requirement-spec` | [`../../skills/product-manager/multica-pm-requirement-spec/SKILL.md`](../../skills/product-manager/multica-pm-requirement-spec/SKILL.md) | ProductManager |
| `multica-technical-design` | [`../../skills/architect/multica-technical-design/SKILL.md`](../../skills/architect/multica-technical-design/SKILL.md) | Architect |
| `multica-backend-impl` | [`../../skills/backend/multica-backend-impl/SKILL.md`](../../skills/backend/multica-backend-impl/SKILL.md) | BackendDev |
| `multica-frontend-impl` | [`../../skills/frontend/multica-frontend-impl/SKILL.md`](../../skills/frontend/multica-frontend-impl/SKILL.md) | FrontendDev |
| `multica-pm-artifact-publish` | [`../../skills/product-manager/multica-pm-artifact-publish/SKILL.md`](../../skills/product-manager/multica-pm-artifact-publish/SKILL.md) | ProductManager |
| `multica-design-ui-impl` | [`../../skills/designer/multica-design-ui-impl/SKILL.md`](../../skills/designer/multica-design-ui-impl/SKILL.md) | Designer |
| `multica-artifact-architect` | [`../../skills/architect/multica-artifact-architect/SKILL.md`](../../skills/architect/multica-artifact-architect/SKILL.md) | Architect |
| `multica-artifact-backend` | [`../../skills/backend/multica-artifact-backend/SKILL.md`](../../skills/backend/multica-artifact-backend/SKILL.md) | BackendDev |
| `multica-test-orchestration` | [`../../skills/tester/multica-test-orchestration/SKILL.md`](../../skills/tester/multica-test-orchestration/SKILL.md) | Tester |
| `multica-artifact-cicd-sync` | [`../../skills/devops/multica-artifact-cicd-sync/SKILL.md`](../../skills/devops/multica-artifact-cicd-sync/SKILL.md) | DevOps |
| `multica-test-t3-ui-automation` | [`../../skills/tester/multica-test-t3-ui-automation/SKILL.md`](../../skills/tester/multica-test-t3-ui-automation/SKILL.md) | Tester（T3） |
| `multica-platform-jenkins` | [`../../skills/platform/multica-platform-jenkins/SKILL.md`](../../skills/platform/multica-platform-jenkins/SKILL.md) | 平台层占位壳（CI/CD） |
| `multica-platform-jira` | [`../../skills/platform/multica-platform-jira/SKILL.md`](../../skills/platform/multica-platform-jira/SKILL.md) | 平台层占位壳（Issue） |
| `multica-platform-confluence` | [`../../skills/platform/multica-platform-confluence/SKILL.md`](../../skills/platform/multica-platform-confluence/SKILL.md) | 平台层占位壳（Wiki） |

> 共享 Skill 按内容 / 编排 / 平台 / 评审四层组织，完整索引放在 [`../../skills/`](../../skills/)，统一 `multica-` 前缀命名空间；平台层唯一维护平台连接和凭据变量。Skill 靠**名称**挂载，谁需要就在自己的 Instructions 里写「用 xxx skill」，与仓库路径无关。

### Step 3 — 创建 Squad

创建一个 Squad，把 [`squad.md`](./squad.md) 的代码块复制到 Squad Instructions。

### Step 4 — 创建 Issue

把 [`issue.md`](./issue.md) 的模板复制到新 Issue，填上你的需求。

也可在模板库使用实验性宿主 skill `multica-create-issue`，直接描述需求，自动按模板创建并分配本小队；默认不启动模型，保留 G0/G4。见[需求建单](../../../../GET-STARTED.md#4-描述需求自动创建任务)。

### Step 5 — 分配

把 Issue 分配给这个 Squad。

### Step 6 — 运行

小队会自动按上面的「工作流」走完：

```text
Issue → [设计] → [并行产物] → [实现] → [测试] → Human
```

每个产物的门禁由 Leader 用 multica-verification skill 判门，PASS 才放行；范围里没有的角色直接跳过。
就这些。先跑一个真实需求，再按你的团队调整。

## 重要提醒

这个流程是**协调指引**，不是硬性约束。它不能替代：

- CI 硬门禁（见 [`../../skills/devops/multica-artifact-cicd-sync/`](../../skills/devops/multica-artifact-cicd-sync/)）
- 分支保护 / PR Review
- 人类审批

multica-verification skill 是 Agent 世界的**软门禁**（由 Leader 执行判门），「必须通过」的硬约束请放在工程系统里强制执行，不要只依赖「Agent 被要求这样做」。

## 目录

| 文件 | 用途 |
| --- | --- |
| `squad.md` | Squad Instructions（条件路由 + 产物门禁 + 证据要求） |
| `issue.md` | 标准 Issue 模板（精简为需求契约：来源二选一 + 背景/目标/范围含涉及端/非目标/验收标准，仅此） |
| `README.md` | 本文件（工作流 + 产物门禁 + 上手步骤） |
| [`../../agents/`](../../agents/) | 共享 Agent Instructions（architect / frontend-developer / backend-developer / tester / reviewer / devops / leader） |
| [`../../skills/`](../../skills/) | 共享 Skill（统一 multica- 前缀：判门 / 集成 CI / 测试设计 / 需求分析 / 技术设计 / 实现 / 产物落地 / 平台层占位壳） |

## 为什么有效

这个 Starter 有 9 个角色：Leader 负责编排与判门，ProductManager（产品需求 / PRD）把想法变可评审交付物，Architect（技术架构）/ Designer（UI）/ FrontendDev / BackendDev / Tester（T1/T2/T3 三阶段）/ DevOps（G2.5 触发 CI/CD）各管一段产物，**Reviewer 做业务评审**。
判门动作标准化为 [`../../skills/leader/multica-verification/SKILL.md`](../../skills/leader/multica-verification/SKILL.md)，由不产出的 Leader 执行（执行者与判门者不同源）；客观验证能机器化就升级到 CI 硬门禁（见 [`../../skills/devops/multica-artifact-cicd-sync/`](../../skills/devops/multica-artifact-cicd-sync/)）。
**门禁锚定产物而不是角色**：Issue 的「涉及端」决定路由，缺失角色对应产物跳过、门禁链不断——无设计 / 无前端 / 无后端 / 全栈都是同一套指令的排列组合。
路由逻辑只写一次（Squad），不复制进每个 Agent；每个 Agent 职责很窄，可以原样照搬。

## 常见失败

- 给每个 Agent 都塞一遍完整流程 → 冗余且互相矛盾。
- 让产出者自己判自己「通过」→ 作者会本能地为自己找理由，等于没查。
- 需求没写验收标准 / 没勾「涉及端」就开工 → 小队会卡在 G0，等于白跑。
