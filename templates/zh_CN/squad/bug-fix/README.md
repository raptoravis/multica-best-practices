# Bug Fix Starter

**可选外部实施（实验性）**：加 `external`（成员入口保留 `hand-off`；Agent 入口先加 `external` 再指派），复制需求给外部，内部 blocked 等待。负责人明确说“外部已完成”即 G4，无需 PR、commit hash 或额外验收回复；其他工作全部由外部负责。内部环节 `SKIPPED_EXTERNAL`，未选择的任务保持以下原流程。见[人工交接协议](../../skills/leader/multica-verification/references/external-implementation.md)，真实联调待验证。

> **流程隔离**：小队任务只调用 `multica-*` skills，Squad 与全部成员均携带此边界。初始化只读检查宿主证据，保留所有已启用技能和日常配置；技能存在不等于调用，清单与模板不等于实际任务验证。G0/G4 保留人工确认。见[隔离检查](../../../../docs/zh_CN/role-skills-architecture.md#小队流程隔离)。

> 最小小队组合：**Bug 修复不需要经过 Architect。**
> 复用 [`../../agents/`](../../agents/) 的 Agents（Leader / FrontendDev / BackendDev / Tester / Reviewer），只换编排。

## 流程

首次完整配置可用[统一入口](../../../../QUICK-START.md#推荐统一入口) `python multica-setup.py --mode run`，默认建立开发/修复双队和产品上下文；需要共享工作区同步时按安装后的终端提示加 `--bridge` 配置接口。只同步本修复队则使用下面的独立命令。

需要 Agent 代办首次配置时，在模板库调用实验性 `multica-setup` 宿主 skill；它不加入本小队绑定，统一入口仍默认建立双队。见[使用入门](../../../../GET-STARTED.md)。

自动化首次配置与重复运行验收的范围见[统一入口验证](../../../../docs/zh_CN/onboarding-validation.md)。

自动建队：在仓库根目录运行 `python scripts/multica-sync/launch.py --starter bug-fix`，默认预览 5 人组合；加 `--mode run` 执行。参见[同步说明](../../../../scripts/multica-sync/README.md)。

可选团队区 → 个人区接口 Agent 流转：先建立开发与修复两个 Squad，再运行 `scripts/multica-bridge/bridge.py interface-setup` 预览，加 `--setup-mode run` 创建或复用受管接口 Agent 并保存 v2 配置。可交互选择两区及路线；可选 `--development-squad` / `--fix-squad` / `--interface-name` / `--interface-agent` / `--runtime`，常规无需手查 Agent UUID。接口 Agent 保持父任务所有权，把唯一执行子任务派给开发或修复 Squad，本 Starter 的成员数不变。`scripts/multica-bridge/bridge.py` 默认预览；只有选定子任务与父任务均 `done`、接口 Agent 提供有效公开摘要才回传完成，保留 G0/G4、独立评审及 `in_review`。旧 `scripts/multica-bridge/bridge.py setup` 保留 v1 固定 Squad / 显式 `--agent` 模式，不自动迁移。参见[桥接指南](../../../../docs/zh_CN/workspace-bridge.md)。

默认初始化会扫描项目标识与测试配置，自动补齐可靠事实；只有剩余必需项无法确定时才询问。完整仓库重跑不重复提问；明确暂缓的事实保留 PENDING。见[统一入口](../../../../QUICK-START.md#推荐统一入口)。

默认小队名：`BugfixSquad`。

```text
Bug Issue → G0 人类确认 → 实现者（复现 / 根因 / 修复 / 自测）
          → Leader 独立验证 → in_review → G4 人类验收 → Done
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
| 验收 | Human | 上线 / Done 决策 | Human |

## 与 software-development 的区别

| 环节 | Software Development | Bug Fix |
| --- | --- | --- |
| 设计 | 默认简短方案，重大设计才派 Architect | 默认先复现 + 根因，不设独立设计阶段 |
| 实现 | Frontend / BackendDev（按范围） | Frontend / BackendDev（按影响面） |
| 判门 | Leader 独立验证（默认一次收敛） | Leader 独立验证（默认一次收敛） |
| 测试 | 实现者自测，Tester 按缺口启用 | 针对性回归，Tester 按缺口启用 |
| 验收 | Human | Human |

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

短说明和日志引用留当前 Issue；完整日志留附件 / 仓库约定位置，不为普通 Bug 强制发布新契约或多阶段报告。G0/G4 必须由人类确认，已有适用 G0 批准直接引用。修复类任务尤其容易「为了快速上线而跳过验证」。CI、回归测试、人类审批这些硬约束必须留在工程系统里，不要只靠 Agent 自觉。

## 何时使用

- 生产事故紧急修复
- 功能行为不符合预期
- 回归问题

## 何时不用

- 新功能开发（用 software-development）
- 大型架构迁移
