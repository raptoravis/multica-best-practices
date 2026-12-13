# Software Development Starter

> **自包含监督**：Leader 开工向同小队独立监督者（默认非产出者 Tester）登记原生事件及一次性超时，不安装外部程序。须复制新版 Leader / Tester / Squad 与完整验证技能，并由真实任务读回登记；诊断回合仍消耗模型，reviewed 门禁不变。见[原生监督](../../../../docs/zh_CN/native-supervision.md)。

> **宿主预检与必需技能**：初始化只读核对角色必需 `multica-*` 技能绑定与宿主证据，保留所有已启用技能和日常配置，不限制任务使用其他技能；缺少必需 `multica-*` 技能时报告 BLOCKED。G0 与 G4 均遵循「能客观确认则自动放行，仅遇真实高风险改动或无法确定时请人类确认」。见[预检说明](../../../../docs/zh_CN/role-skills-architecture.md#宿主预检与必需技能)。

> 开箱即用的 Multica 小队，用于常规软件功能开发。
> **复制 → 粘贴 → 运行**，5 分钟起步。

## 团队

首次可用[统一入口](../../../../QUICK-START.md#推荐统一入口) `python multica-setup.py --mode run`，自动发现工具、复用认证与选择、在指定工作区直接创建带 `<用户>[<机器名>]-` 前缀的开发/修复双队与 Bots 并初始化产品上下文，成功后按终端提示继续。以下保留独立脚本操作。

需要 Agent 代办首次配置时，在模板库调用实验性 `multica-setup` 宿主 skill；它不加入本小队绑定。见[使用入门](../../../../GET-STARTED.md)。

自动化首次配置与重复运行验收的范围见[统一入口验证](../../../../docs/zh_CN/onboarding-validation.md)。

自动建队：在仓库根目录运行 `python scripts/multica-sync/launch.py --starter software-development`，默认预览 9 人组合；加 `--mode run` 执行。参见[同步说明](../../../../scripts/multica-sync/README.md)。

小队与 Bots 直接创建在指定工作区中，统一带有 `<用户>[<机器名>]-` 前缀（如 `alice[pc-work]-DevSquad`、`alice[pc-work]-Leader`），避免同一工作区内多人重名冲突，无需跨工作区桥接。详见[命名规范](../../../../docs/zh_CN/naming-conventions.md)。

默认初始化会扫描项目标识与测试配置，自动补齐可靠事实；只有剩余必需项无法确定时才询问。完整仓库重跑不重复提问；明确暂缓的事实保留 PENDING。见[统一入口](../../../../QUICK-START.md#推荐统一入口)。

默认小队名：`DevSquad`。

```text
Leader（编排 / 独立验证）→ 必要实现者
按风险增派：PM / Architect / Designer / Tester / Reviewer / DevOps
```

## 工作流

```text
Issue → G0 默认确认（高风险/冲突/缺关键信息时人类确认）→ 最少实现者（简短方案 + 实现 + 自测）
      → Leader 独立验证 → 推送分支 & 建 PR → 核对远端必需 CI 绿灯 → 非高风险集成分支（如 `dev`）自动合入 PR → 线上部署版本包含修复 → 同步本地 dev 固定快照验收
      → G4（全部 AC 闭环自动放行 Done；有合入后下游复验则先合入再推进；高风险/生产分支/受阻断时 in_review 人类确认）
```

默认按实际改动只派必要实现者；角色已创建不等于每单都要出场。单次派发连续完成方案、实现和测试，不对每个中间说明单独判门。G2 实现与 G3 验收证据可在同次独立验证中收敛。

## 产物与门禁

| 必需项 | 内容 | 负责方 |
| --- | --- | --- |
| G0 | 目标、范围、非目标、AC、Owner、验证方式与风险；已有适用批准直接引用 | 默认确认，Leader 记录；仅高风险 / 范围冲突 / 缺关键信息时 Human 确认 |
| 实现交付 | 代码与相关测试、变更文件、简短方案、逐项 AC、版本与日志引用 | 对应实现者 |
| 独立验证 | 检查 diff；核对同版本 / 范围 / 环境的可信 CI 或非产出者证据，缺口独立复跑 | Leader（`multica-verification`） |
| G4 | 非必要不打断人类：独立验证 PASS 且 PR 远端必需 CI 全绿无冲突后，非高风险非生产集成分支（如 `dev`）由 Leader 直接自动合入并核对 merge commit SHA（不得以手动交互 PR 指南或合入后才可做的下游部署复验阻塞合入），全部 AC 闭环即自动放行并标为 Done，有合入后下游部署复验则先合入再推进复验；仅高风险、生产主分支（如 `main`）、远端分支保护/权限阻断或变更本身不确定时进入 `in_review` 请人类确认（严禁在 CI 运行中/失败或 PR 未合入时静默标 Done，严禁未经授权合入生产分支或上线） | 自动放行 / 升级时 Human |

合入前验证只对明确列出的合入前范围判 PASS：代码、相关回归及必需评审必须有独立证据。仅对必须在合入后集成版本上验证的 AC（默认同步后的本地 dev 快照），逐项保留为待验并记录依赖原因、Owner、目标环境 / 版本与恢复触发条件，不记 PASS 或 N/A；其他证据缺口仍为 FAIL / BLOCKED，不得借此推迟。合入前范围 PASS 不等于全单验收 PASS，G4 / Done 仍须全部 AC 闭环。

验收确认规则：Tester 用实际执行证据逐项确认其验收范围 PASS 后，自动回报 Leader 并推进后续必需步骤，不向人类索要“是否通过 / 是否继续”的重复确认。Leader 核验可复用的独立证据，reviewed 自动继续 Required 专业评审；全部 AC、必需门禁与交付条件齐备即自动 G4 / Done，不因 G4 标签停等人类。明确 FAIL 自动退原作者修复并复验；暂时环境阻塞按有界恢复继续。只有证据不足、结果矛盾、主观验收无法判断或缺少无法自动补齐的关键输入，导致无法确认通过时，才暂停并一次列出具体疑点与待人类裁决项，未获明确回复不视为通过。本条针对验收确认；合入 / 发布权限等独立授权仍须满足，已有适用批准直接复用，不再额外索要验收确认。

默认在本地 dev 快照验收：本地修改与自测 → 合入前独立核验 → 提交 / 推送非保护分支并提 PR → 必需 CI 全绿 → 合入 `dev` → 线上 dev 已部署包含 merge SHA 的版本 → 立即 fetch 并同步本地 dev、固定验收 SHA → 非产出者在本地执行 AC → G4 / Done。线上 dev 只提供版本就绪信号，不作为默认验收环境，不等待它持续健康或停止合入；不得因线上随后更新而反复重启本地验收。同步使用干净目录与 fast-forward，遇脏目录 / 分叉保留现场并使用隔离快照，禁止 reset / clean / 强推；记录 merge SHA、线上部署 SHA 与本地验收 SHA，确认本地快照包含修复。合入后 Leader 登记并回读可恢复等待：可信部署通知优先，否则每 5 分钟最多 12 次、1 小时到期的版本检查及截止兜底；正常等待进行中，无变化静默 checkin，版本就绪即关闭等待并自动同步验收，可在既有授权内修复的部署失败先实际交接返修并继续，缺必需证据 / 权限、无法自动解阻的失败或等待到期才 BLOCKED。只有用户 / 产品明确要求时另做线上 dev / test / sit 或部署型 T3 验收；本地结果不冒充线上部署型证据，reviewed 保留 Required 产物两层门禁。具体同步、固定版本与恢复遵循 `multica-verification`。

短说明留当前 Issue，完整日志放附件或仓库约定位置，交接只传关键输出与稳定引用。修改后只重验受影响部分并记录依据，范围 / AC 改变重新确认 G0。

| 触发条件 | 增加的环节 |
| --- | --- |
| 需求需多方统一 / 正式 PRD | ProductManager 澄清并发布必要产物 |
| 跨系统、重大约束、难回滚决策 / 新关键交互 | 必要技术 / UI 设计及 G1 |
| 新增 / 变更 API、跨端依赖 | 更新必要契约，真正依赖的工作再等待 |
| 测试缺口、跨模块回归、专门自动化 | Tester 补具体场景与执行；不默认 T1/T2/T3 全套 |
| 安全 / 权限、资金、数据迁移 / 丢失、破坏兼容性、生产事故 / 发布、重大架构 | 先升级人类，再加独立 Reviewer 与必要设计 / 回归 |
| 验收需真实部署 | G2.5 URL / 版本证据后才跑部署型 T3；有效既有环境可复用，缺环境 BLOCKED |

新部署、生产主分支合入与发布仍须授权（非高风险集成分支 PR 在独立验证 PASS + 远端必需 CI 全绿无冲突后可自动合入）；不需要部署时 G0 一次注明 N/A，执行真实本地回归。高风险不能用角色可选性绕过必需控制；缺能力 BLOCKED。每项正式交付物需专业评审时，显式用 [`software-development-reviewed`](../software-development-reviewed)，其两层门禁保持。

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

9 个角色是可用能力池，普通任务默认仅启用 Leader 与必要实现者；有明确风险再增加角色。短流程减少交接和重复读取，同时保留独立验证、真实证据以及 G0/G4 门禁（客观达标自动放行，高风险或不确定时升级人类确认）。

## 常见失败

- 给每个 Agent 都塞一遍完整流程 → 冗余且互相矛盾。
- 让产出者自己判自己「通过」→ 作者会本能地为自己找理由，等于没查。
- 需求没写验收标准 / 没勾「涉及端」就开工 → 小队会卡在 G0，等于白跑。
