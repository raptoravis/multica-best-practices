# Bug Fix Starter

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
Bug Issue
  ↓ 确定影响面（前端? 后端?）
  ↓
FrontendDev / BackendDev（按影响面）
  复现 → 根因 → 修复 + 回归测试
  ↓
Leader（multica-verification skill）
  独立复跑验证
  ├─ FAIL → 回对应实现者
  └─ PASS ↓
  ↓
Reviewer（业务评审，必要时）
  ↓
Human
  验收 → Done
```

## 阶段分工

| 阶段 | 负责人 | 产出 | 检查人 |
| --- | --- | --- | --- |
| 复现 | Frontend / BackendDev | 可复现步骤 + 根因 | — |
| 修复 | Frontend / BackendDev | 最小范围修复 + 回归测试 | — |
| 验证 | Leader | 独立复跑结论（PASS / FAIL） | Leader（multica-verification skill） |
| 评审 | Reviewer | 业务风险判断（必要时） | Reviewer |
| 验收 | Human | 上线 / Done 决策 | Human |

## 与 software-development 的区别

| 环节 | Software Development | Bug Fix |
| --- | --- | --- |
| 设计 | Architect 先设计 | 跳过，先复现 + 定位根因 |
| 实现 | Frontend / BackendDev（按范围） | Frontend / BackendDev（按影响面） |
| 判门 | Leader 用 multica-verification skill（G1–G3） | Leader 用 multica-verification skill 复跑修复验证 |
| 测试 | Tester 全量验收 | 针对性的回归测试 |
| 验收 | Human | Human |

## 为什么没有 Architect

Bug 的目标是「恢复正确行为」，不是「引入新能力」。多一个设计角色只会拖慢修复、增加上下文损耗。

这正体现了本仓库的核心原则：

> **最佳实践不是固定的五 Agent 流程，而是针对不同任务选择最小的 Agent 组合。**

## 上手

1. 按 [`../../agents/`](../../agents/) 创建 Agents：Leader / FrontendDev / BackendDev / Tester / Reviewer。
2. 复制共享判门 Skill：[`../../skills/leader/multica-verification/SKILL.md`](../../skills/leader/multica-verification/SKILL.md) 挂给 **Leader**（本 Starter 只依赖这一个 Skill）。
3. 把本目录 [`squad.md`](./squad.md) 复制到 Squad Instructions（覆盖默认编排）。
4. 用 [`issue.md`](./issue.md) 创建 Bug Issue。
5. 分配给 Squad。

也可在模板库使用实验性宿主 skill `multica-create-issue`，描述异常、复现条件与期望行为，自动按 Bug 模板创建并分配修复队；默认不启动模型，保留 G0/G4。见[需求建单](../../../../GET-STARTED.md#4-描述需求自动创建任务)。

## 重要提醒

修复类任务尤其容易「为了快速上线而跳过验证」。CI、回归测试、人类审批这些硬约束必须留在工程系统里，不要只靠 Agent 自觉。

## 何时使用

- 生产事故紧急修复
- 功能行为不符合预期
- 回归问题

## 何时不用

- 新功能开发（用 software-development）
- 大型架构迁移
