# Bug Fix Starter

> **自包含监督**：Leader 开工向同小队独立监督者（默认非产出者 Tester）登记原生事件及一次性超时，不安装外部程序。须复制新版 Leader / Tester / Squad 与完整验证技能，并由真实任务读回登记；诊断回合仍消耗模型，reviewed 门禁不变。见[原生监督](../../../../docs/zh_CN/native-supervision.md)。

> **宿主预检与必需技能**：初始化只读核对角色必需 `multica-*` 技能绑定与宿主证据，保留所有已启用技能和日常配置，不限制任务使用其他技能；缺少必需 `multica-*` 技能时报告 BLOCKED。G0 与 G4 均遵循「能客观确认则自动放行，仅遇真实高风险改动或无法确定时请人类确认」。见[预检说明](../../../../docs/zh_CN/role-skills-architecture.md#宿主预检与必需技能)。

> 最小小队组合：**Bug 修复不需要经过 Architect。**
> 复用 [`../../agents/`](../../agents/) 的 Agents（Leader / FrontendDev / BackendDev / Tester / Reviewer），只换编排。

## 流程

首次完整配置可用[统一入口](../../../../QUICK-START.md#推荐统一入口) `python multica-setup.py --mode run`，在指定工作区直接创建带 `<用户>[<机器名>]-` 前缀的开发/修复双队、Bots 与产品上下文。只同步本修复队则使用下面的独立命令。

需要 Agent 代办首次配置时，在模板库调用实验性 `multica-setup` 宿主 skill；它不加入本小队绑定，统一入口仍默认建立双队。见[使用入门](../../../../GET-STARTED.md)。

自动化首次配置与重复运行验收的范围见[统一入口验证](../../../../docs/zh_CN/onboarding-validation.md)。

自动建队：在仓库根目录运行 `python scripts/multica-sync/launch.py --starter bug-fix`，默认预览 5 人组合；加 `--mode run` 执行。参见[同步说明](../../../../scripts/multica-sync/README.md)。

小队与 Bots 直接创建在指定工作区中，统一带有 `<用户>[<机器名>]-` 前缀（如 `alice[pc-work]-BugfixSquad`、`alice[pc-work]-Leader`），避免同一工作区内多人重名冲突，无需跨工作区桥接。详见[命名规范](../../../../docs/zh_CN/naming-conventions.md)。

默认初始化会扫描项目标识与测试配置，自动补齐可靠事实；只有剩余必需项无法确定时才询问。完整仓库重跑不重复提问；明确暂缓的事实保留 PENDING。见[统一入口](../../../../QUICK-START.md#推荐统一入口)。

默认小队名：`BugfixSquad`。

```text
Bug Issue → G0 默认确认（高风险/冲突/缺关键信息时人类确认）→ 实现者（复现 / 根因 / 修复 / 自测）
          → Leader 独立验证 → 推送分支 & 建 PR → 核对远端必需 CI 绿灯 → 非高风险集成分支（如 `dev`）自动合入 PR → 线上部署版本包含修复 → 同步本地 dev 固定快照验收
          → G4（全部 AC 闭环自动放行 Done；有合入后下游复验则先合入再推进；高风险/生产分支/受阻断时 in_review 人类确认）
```

默认只启用 Leader + 必要实现者。Tester 只补验证缺口，Reviewer 只在风险要求时启用，不因名单中已有角色就增加交接。可信独立证据须匹配本次版本 / 范围 / 环境，Leader 核验后可复用；作者自测或证据缺口必须独立复跑。

安全 / 权限、资金、数据迁移 / 丢失、破坏兼容性、生产事故 / 发布或重大架构风险先升级人类，再补独立评审与必要回归。需要部署验收时保留 G2.5 / 部署型 T3；缺环境 BLOCKED，不能用本地 mock 替代。修改只重验受影响部分；范围 / AC 变化重新确认 G0。

## 阶段分工

| 阶段 | 负责人 | 产出 | 检查人 |
| --- | --- | --- | --- |
| 复现 | Frontend / BackendDev | 可复现步骤 + 根因 | — |
| 修复 | Frontend / BackendDev | 最小范围修复 + 回归测试 | — |
| 验证 | Leader | 核验独立证据或复跑缺口（PASS / FAIL / BLOCKED） | Leader（multica-verification skill） |
| 评审 | Reviewer | 业务风险判断（必要时） | Reviewer |
| 验收 | 自动放行 / 升级时 Human | 非必要不打断人类：独立验证 PASS 且必需 CI 全绿无冲突后，非高风险集成分支（如 `dev`）PR 由 Leader 直接自动合入并核对 merge commit SHA（不以手动 PR 指南或合入后下游复验阻塞合入），全部 AC 闭环即 Done；仅高风险、生产主分支、远端分支保护阻断或修复本身不确定时进 `in_review` 由人类确认 | 自动放行 / 升级时 Human |

合入前验证只对明确列出的合入前范围判 PASS：代码、相关回归及必需评审必须有独立证据。仅对必须在合入后集成版本上验证的 AC（默认同步后的本地 dev 快照），逐项保留为待验并记录依赖原因、Owner、目标环境 / 版本与恢复触发条件，不记 PASS 或 N/A；其他证据缺口仍为 FAIL / BLOCKED，不得借此推迟。合入前范围 PASS 不等于全单验收 PASS，G4 / Done 仍须全部 AC 闭环。

验收确认规则：Tester 用实际执行证据逐项确认其验收范围 PASS 后，自动回报 Leader 并推进后续必需步骤，不向人类索要“是否通过 / 是否继续”的重复确认。Leader 核验可复用的独立证据，reviewed 自动继续 Required 专业评审；全部 AC、必需门禁与交付条件齐备即自动 G4 / Done，不因 G4 标签停等人类。明确 FAIL 自动退原作者修复并复验；暂时环境阻塞按有界恢复继续。只有证据不足、结果矛盾、主观验收无法判断或缺少无法自动补齐的关键输入，导致无法确认通过时，才暂停并一次列出具体疑点与待人类裁决项，未获明确回复不视为通过。本条针对验收确认；合入 / 发布权限等独立授权仍须满足，已有适用批准直接复用，不再额外索要验收确认。

默认在本地 dev 快照验收：本地修改与自测 → 合入前独立核验 → 提交 / 推送非保护分支并提 PR → 必需 CI 全绿 → 合入 `dev` → 线上 dev 已部署包含 merge SHA 的版本 → 立即 fetch 并同步本地 dev、固定验收 SHA → 非产出者在本地执行 AC → G4 / Done。线上 dev 只提供版本就绪信号，不作为默认验收环境，不等待它持续健康或停止合入；不得因线上随后更新而反复重启本地验收。同步使用干净目录与 fast-forward，遇脏目录 / 分叉保留现场并使用隔离快照，禁止 reset / clean / 强推；记录 merge SHA、线上部署 SHA 与本地验收 SHA，确认本地快照包含修复。合入后 Leader 登记并回读可恢复等待：可信部署通知优先，否则每 5 分钟最多 12 次、1 小时到期的版本检查及截止兜底；正常等待进行中，无变化静默 checkin，版本就绪即关闭等待并自动同步验收，可在既有授权内修复的部署失败先实际交接返修并继续，缺必需证据 / 权限、无法自动解阻的失败或等待到期才 BLOCKED。只有用户 / 产品明确要求时另做线上 dev / test / sit 或部署型 T3 验收；本地结果不冒充线上部署型证据，reviewed 保留 Required 产物两层门禁。具体同步、固定版本与恢复遵循 `multica-verification`。

## 与 software-development 的区别

| 环节 | Software Development | Bug Fix |
| --- | --- | --- |
| 设计 | 默认简短方案，重大设计才派 Architect | 默认先复现 + 根因，不设独立设计阶段 |
| 实现 | Frontend / BackendDev（按范围） | Frontend / BackendDev（按影响面） |
| 判门 | Leader 独立验证（默认一次收敛） | Leader 独立验证（默认一次收敛） |
| 测试 | 实现者自测，Tester 按缺口启用 | 针对性回归，Tester 按缺口启用 |
| 验收 | G4（达标自动放行；高风险/不确定时 Human） | G4（达标自动放行；高风险/不确定时 Human） |

## 为什么没有 Architect

Bug 的目标是「恢复正确行为」，不是「引入新能力」。多一个设计角色只会拖慢修复、增加上下文损耗。

这正体现了本仓库的核心原则：

> **最佳实践不是固定的五 Agent 流程，而是针对不同任务选择最小的 Agent 组合。**

## 上手

1. 按 [`../../agents/`](../../agents/) 创建 Leader + 必要 FrontendDev / BackendDev；Tester / Reviewer 按任务风险启用。
2. 复制共享判门 Skill：[`../../skills/leader/multica-verification/SKILL.md`](../../skills/leader/multica-verification/SKILL.md) 挂给 **Leader**（Leader 必备；实现者与按需角色仍须绑定各自必需技能，见[技能索引](../../skills/README.md)）。
3. 把本目录 [`squad.md`](./squad.md) 复制到 Squad Instructions（覆盖默认编排）。
4. 用 [`issue.md`](./issue.md) 创建 Bug Issue。
5. 分配给 Squad。

也可在模板库使用实验性宿主 skill `multica-create-issue`，描述异常、复现条件与期望行为，自动按 Bug 模板创建并分配修复队；默认不启动模型，保留 G0/G4。见[需求建单](../../../../GET-STARTED.md#4-描述需求自动创建任务)。

## 重要提醒

短说明和日志引用留当前 Issue；完整日志留附件 / 仓库约定位置，不为普通 Bug 强制发布新契约或多阶段报告。G0 默认确认，仅高风险 / 范围冲突 / 缺关键信息时由人类确认；G4 在独立验证客观达标且无高风险时自动放行，仅高风险或无法确定验收时请人类确认，已有适用 G0 批准直接引用。修复类任务尤其容易「为了快速上线而跳过验证」。CI、回归测试、独立核验与高风险人类审批这些硬约束必须留在工程系统里，不要只靠 Agent 自觉。

## 何时使用

- 生产事故紧急修复
- 功能行为不符合预期
- 回归问题

## 何时不用

- 新功能开发（用 software-development）
- 大型架构迁移
