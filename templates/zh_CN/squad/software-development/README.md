# Software Development Starter

**可选外部实施（实验性）**：加 `external`（成员入口保留 `hand-off`；Agent 入口先加 `external` 再指派），复制需求给外部，内部 blocked 等待。负责人明确说“外部已完成”即 G4，无需 PR、commit hash 或额外验收回复；其他工作全部由外部负责。内部环节 `SKIPPED_EXTERNAL`，未选择的任务保持以下原流程。见[人工交接协议](../../skills/leader/multica-verification/references/external-implementation.md)，真实联调待验证。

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
Leader（编排 / 独立验证）→ 必要实现者
按风险增派：PM / Architect / Designer / Tester / Reviewer / DevOps
```

## 工作流

```text
Issue → G0 人类确认 → 最少实现者（简短方案 + 实现 + 自测）
      → Leader 独立验证 → in_review → G4 人类验收 → Done
```

默认按实际改动只派必要实现者；角色已创建不等于每单都要出场。单次派发连续完成方案、实现和测试，不对每个中间说明单独判门。G2 实现与 G3 验收证据可在同次独立验证中收敛。

## 产物与门禁

| 必需项 | 内容 | 负责方 |
| --- | --- | --- |
| G0 | 目标、范围、非目标、AC、Owner、验证方式与风险；已有适用批准直接引用 | Human 确认，Leader 记录 |
| 实现交付 | 代码与相关测试、变更文件、简短方案、逐项 AC、版本与日志引用 | 对应实现者 |
| 独立验证 | 检查 diff；核对同版本 / 范围 / 环境的可信 CI 或非产出者证据，缺口独立复跑 | Leader（`multica-verification`） |
| G4 | 查看证据后验收；Agent 不代签或自动 Done / 上线 | Human |

短说明留当前 Issue，完整日志放附件或仓库约定位置，交接只传关键输出与稳定引用。修改后只重验受影响部分并记录依据，范围 / AC 改变重新确认 G0。

| 触发条件 | 增加的环节 |
| --- | --- |
| 需求需多方统一 / 正式 PRD | ProductManager 澄清并发布必要产物 |
| 跨系统、重大约束、难回滚决策 / 新关键交互 | 必要技术 / UI 设计及 G1 |
| 新增 / 变更 API、跨端依赖 | 更新必要契约，真正依赖的工作再等待 |
| 测试缺口、跨模块回归、专门自动化 | Tester 补具体场景与执行；不默认 T1/T2/T3 全套 |
| 安全 / 权限、资金、数据迁移 / 丢失、破坏兼容性、生产事故 / 发布、重大架构 | 先升级人类，再加独立 Reviewer 与必要设计 / 回归 |
| 验收需真实部署 | G2.5 URL / 版本证据后才跑部署型 T3；有效既有环境可复用，缺环境 BLOCKED |

新部署 / merge / push / 发布仍须授权；不需要部署时 G0 一次注明 N/A，执行真实本地回归。高风险不能用角色可选性绕过必需控制；缺能力 BLOCKED。每项正式交付物需专业评审时，显式用 [`software-development-reviewed`](../software-development-reviewed)，其两层门禁保持。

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

在 Multica 创建 Agent（按你的范围决定建哪些；命名遵循 [`docs/naming-conventions.md`](../../../../docs/zh_CN/naming-conventions.md) 的「角色+项目+成员标识」）。默认执行只需 Leader + 对应实现者：

```text
Leader
FrontendDev 或 BackendDev（跨端时按需两者）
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
G0 → 实现 + 自测 → 独立验证 → G4
```

默认一次交付、一次独立验证；只有本次风险要求的设计、测试或评审才单独派发。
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

9 个角色是可用能力池，普通任务默认仅启用 Leader 与必要实现者；有明确风险再增加角色。短流程减少交接和重复读取，同时保留独立验证、真实证据与人类 G0/G4。

## 常见失败

- 给每个 Agent 都塞一遍完整流程 → 冗余且互相矛盾。
- 让产出者自己判自己「通过」→ 作者会本能地为自己找理由，等于没查。
- 需求没写验收标准 / 没勾「涉及端」就开工 → 小队会卡在 G0，等于白跑。
