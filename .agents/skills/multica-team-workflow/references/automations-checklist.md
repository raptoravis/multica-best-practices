# Multica Project 自动化规则与标签初始化清单

> 同一团队 Project 只需由第一位初始化的成员在 Multica 后台配置一次即可。

---

## 一、 必须创建的标准标签（Labels）

1. **任务类型**：
   - `type:qa-session`（定时 QA 探索会话单）
   - `type:bug`（QA 发现提交的缺陷单）
   - `regression`（非 Fast-Forward 合并后二次验收失败触发的回归 Bug）
2. **修复尝试计数器**：
   - `attempt:0`、`attempt:1`、`attempt:2`、`attempt:3`
3. **验收门禁阶段**：
   - `verify:stage-1`（PR 已提审，等待合并前首次验收）
   - `verify:stage-2`（发生非 FF 合并，正在执行最新 `main` 二次回归验收）
4. **空闲与额度熔断标记**：
   - `quota-retry`（因上一节点额度耗尽而退回待重派的任务）
   - `exhausted:<AgentName>`（例如 `exhausted:Dev-Alice-Claude`，标记该节点本轮额度耗尽）
   - `need-human`（累计 3 次修复失败或全员额度耗尽，转交人类负责人）

---

## 二、 必须配置的 5 条 Automations 规则

### 规则 1：`Schedule QA Play Session`（定时唤醒 QAbot）
- **触发器**：Cron 定时任务（建议每 `2 小时` 一次）。
- **前置条件**：当前 Project 中未关闭的 `type:bug` 数量 `< 15`。
- **执行动作**：
  - 新建 Issue：标题 `[QA Session] 自动探索测试 - {{timestamp}}`，标签 `type:qa-session`。
  - 查找当前名下 `In Progress == 0` 的空闲 `QA-*` 节点并指派，状态设为 `In Progress`。

### 规则 2：`Dispatch Bug to Idle Devbot`（空闲与额度感知派发）
- **触发器**：Issue 创建时，或 Issue 状态更新为 `Todo` 时。
- **前置条件**：
  - 标签包含 `type:bug`
  - 标签**不包含** `need-human`
  - 状态为 `Todo` 且 `Assignee` 为空
- **执行动作**：
  - 按团队算力优先级顺位遍历所有 `Dev-*` 节点（如 `Claude -> Codex -> Grok -> OMP`）。
  - 筛选第一个满足 **“当前名下 `In Progress` 数量 == 0”** 且 **“Issue 标签不包含 `exhausted:<该节点名>`”** 的空闲节点。
  - 若命中：指派给该节点，状态改为 `In Progress`。
  - 若全队所有 `Dev-*` 节点均已被当前 Issue 标记 `exhausted:*`：添加标签 `need-human` 并指派给人类负责人。

### 规则 3：`Route PR to Verifybot`（提审自动流转）
- **触发器**：Issue 状态变更为 `In Review`。
- **前置条件**：标签包含 `verify:stage-1`。
- **执行动作**：将 `Assignee` 指派给团队的 `Verify-*` 门禁节点。

### 规则 4：`Stale Task Watchdog`（45 分钟离线/休眠看门狗）
- **触发器**：定时巡检（每 `15 分钟`）。
- **前置条件**：状态为 `In Progress`，且距离最后更新时间超过 `45 分钟`。
- **执行动作**：
  - 评论 `[WATCHDOG] 节点响应超时（可能已离线或休眠），自动释放任务重新派发。`
  - 添加冷却标签 `exhausted:<原Assignee>`，清空 `Assignee`，状态重置为 `Todo`（自动触发规则 2 顺位派发）。

### 规则 5：`Reset Daily Quota Exhausted Labels`（每日凌晨重置冷却）
- **触发器**：每天 `00:05` 执行。
- **执行动作**：清除所有处于 `Todo` 状态 Issue 上的 `exhausted:*` 标签，恢复全员算力池。
