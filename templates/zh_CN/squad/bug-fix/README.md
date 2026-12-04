# Bug Fix Starter

> **流程隔离**：本小队仅允许使用名称以 `multica-` 开头的 skills（`multica-*`）。须同时更新 Squad 与全部成员 Instructions，并在实际运行环境中禁用其他 skills；模板限制不等于运行时已隔离，未核验前保持 BLOCKED。见[隔离检查](../../../../docs/zh_CN/role-skills-architecture.md#小队流程隔离)。

> 最小小队组合：**Bug 修复不需要经过 Architect。**
> 复用 [`../../agents/`](../../agents/) 的 Agents（Leader / FrontendDev / BackendDev / Tester / Reviewer），只换编排。

## 流程

首次完整配置可用[统一入口](../../../../quick-start.md#推荐统一入口) `python multica-setup.py --mode run --bridge`，自动建立开发/修复双队、产品上下文及接口；只同步本修复队则使用下面的独立命令。

自动化首次配置与重复运行验收的范围见[统一入口验证](../../../../docs/zh_CN/onboarding-validation.md)。

自动建队：在仓库根目录运行 `python scripts/multica-sync/launch.py --starter bug-fix`，默认预览 5 人组合；加 `--mode run` 执行。参见[同步说明](../../../../scripts/multica-sync/README.md)。

可选团队区 → 个人区接口 Agent 流转：先建立开发与修复两个 Squad，再运行 `scripts/multica-bridge/bridge.py interface-setup` 预览，加 `--setup-mode run` 创建或复用受管接口 Agent 并保存 v2 配置。可交互选择两区及路线；可选 `--development-squad` / `--fix-squad` / `--interface-name` / `--interface-agent` / `--runtime`，常规无需手查 Agent UUID。接口 Agent 保持父任务所有权，把唯一执行子任务派给开发或修复 Squad，本 Starter 的成员数不变。`scripts/multica-bridge/bridge.py` 默认预览；只有选定子任务与父任务均 `done`、接口 Agent 提供有效公开摘要才回传完成，保留 G0/G4、独立评审及 `in_review`。旧 `scripts/multica-bridge/bridge.py setup` 保留 v1 固定 Squad / 显式 `--agent` 模式，不自动迁移。参见[桥接指南](../../../../docs/zh_CN/workspace-bridge.md)。

产品上下文由统一入口自动扫描并给出建议，回车继续即可；未知事实保留 PENDING，有效声明和说明不变，已初始化仓库重跑不重复提问。需要时用 `--mode run --configure-context` 编号完善；执行必需项未确认仍 BLOCKED。见[统一入口](../../../../quick-start.md#推荐统一入口)。

默认小队名：`BugfixSquad [bug-fix]`。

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

## 重要提醒

修复类任务尤其容易「为了快速上线而跳过验证」。CI、回归测试、人类审批这些硬约束必须留在工程系统里，不要只靠 Agent 自觉。

## 何时使用

- 生产事故紧急修复
- 功能行为不符合预期
- 回归问题

## 何时不用

- 新功能开发（用 software-development）
- 大型架构迁移
