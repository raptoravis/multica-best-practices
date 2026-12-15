# Multica QA-Dev-Verify 初版设计存档

> **历史资料，不可直接部署。** 当前流程已增加 Reviewbot：Dev 开发或修复 → Review 实现审查 → 有问题退回 Dev 修复并重审 → 通过后 Verify 验收。以下内容保留原设计的推导过程。共享角色目录、清理命令、按父提交数判断 FF、五条后台派单规则和旧角色提示词均已废弃。请使用[当前安装入口](../.agents/skills/multica-team-workflow/SKILL.md)和[运行手册](../.agents/skills/multica-team-workflow/references/automations-checklist.md)。

> **版本说明**：本方案经过全面架构 Review 与边界条件加固，采用**“纯 Multica 原生零外部进程”**为主架构，无需维护额外后台守护进程即可在团队共享 Workspace 与 Project 中实现：**QA 定时探索提单 -> 空闲与额度感知派发 -> Dev 自动修复（含额度熔断重派与人类兜底） -> Verify 双阶段验收（含非 Fast-Forward 合并二次回归验收）**。

---

## 目录

1. [架构 Review 与核心漏洞加固说明](#一-架构-review-与核心漏洞加固说明)
2. [团队拓扑与多机 Agent 命名规范](#二-团队拓扑与多机-agent-命名规范)
3. [全局状态机与标签（Labels）字典](#三-全局状态机与标签labels字典)
4. [Multica 自动化规则（Automations）完整配置清单](#四-multica-自动化规则automations完整配置清单)
5. [核心角色完整 `SKILL.md` 提示词规范](#五-核心角色完整-skillmd-提示词规范)
   * [5.1 QAbot 专属 `SKILL.md`](#51-qabot-专属-skillmd)
   * [5.2 Devbot 专属 `SKILL.md`](#52-devbot-专属-skillmd)
   * [5.3 Verifybot 专属 `SKILL.md`](#53-verifybot-专属-skillmd)
6. [本地 Git Worktree 防冲突环境初始化指南](#六-本地-git-worktree-防冲突环境初始化指南)
7. [高阶演进参考：外部 Worker Daemon 架构](#七-高阶演进参考外部-worker-daemon-架构)

---

## 一、 架构 Review 与核心漏洞加固说明

在评审初版“纯 Multica 内部实现”方案后，识别出多人共用同一 Project 与多机异构 Agent（Codex / Antigravity / Grok / Claude / OMP）下的 **6 个高频工程隐患**，并在本版方案中全部完成闭环设计：

| 潜在工程隐患 | 风险后果 | 本版方案加固措施 |
| :--- | :--- | :--- |
| **1. 额度耗尽导致“死循环乒乓”** | 机器 A 没额度退单后，自动化规则立刻又把单子派回给机器 A | 引入黑名单冷却标签 `exhausted:<agent-name>`，退单时打上本机专属冷却标签，派发规则自动跳过已标记的 Agent；若全部耗尽则挂起并通知人类。 |
| **2. 同机多 Agent Git 目录打架** | 成员 A 的机器同时运行 `QA-Alice` 和 `Dev-Alice`，切换分支导致文件锁冲突 | 强制要求每台成员机器在本地初始化独立的 `git worktree` 目录（`wt-qa` / `wt-dev` / `wt-verify`），各自绑定独立路径与运行端口。 |
| **3. PR 合并竞态条件（Race Condition）** | 两个 `Verify-Bot` 或人工同时合并 PR 导致 `main` 冲突或拓扑误判 | 限制全团队仅允许唯一的 `Verify-Bot` 账号执行 `main` 分支合并，并在合并前强制 `git fetch origin && git rebase origin/main`。 |
| **4. 机器休眠/离线导致任务僵死** | 派单给某成员电脑上的 Bot，但该成员已合盖下班，Issue 长期卡在 `In Progress` | 增加超时看门狗规则（Watchdog）：`In Progress` 超过 45 分钟无进展自动重置回 `Todo` 并顺延派发给下一台在线机器。 |
| **5. QAbot 重复提单（Duplicate Bugs）** | 同一处 Bug 在修复期间被 QAbot 反复测出并创建大量重复 Issue | 要求 QAbot 提单前必须先检索当前 Project 中状态为 `Todo` / `In Progress` / `In Review` 的现有 Bug，命中则仅追加复现日志评论，不新建 Issue。 |
| **6. 修复失败无限重试消耗额度** | Devbot 遇到复杂 Bug 反复修改失败，烧光全队 Token | 严格维护 `attempt:0` -> `attempt:1` -> `attempt:2` -> `attempt:3` 计数标签，达到 3 次立即打标 `need-human` 并指派人类技术负责人。 |

---

## 二、 团队拓扑与多机 Agent 命名规范

在 Multica 的同一个团队 Workspace 中，将每个成员机器上的各个 Coding Agent 注册为独立的 Agent 成员，通过统一命名规则实现能力路由与状态隔离：

### 1. 命名格式
`<角色前缀>-<成员名>-<底层Agent引擎>`

### 2. 团队成员注册示例表

| Multica Agent 账号名 | 所属成员机器 | 底层引擎 | 承担角色 | 路由优先级与适用场景 |
| :--- | :--- | :--- | :--- | :--- |
| `QA-Alice-Antigravity` | Alice 主力机 | Antigravity | QAbot | 优先负责 UI 交互、视觉与全流程探索测试 |
| `QA-Bob-Claude` | Bob 主力机 | Claude | QAbot | 备用 QA 节点，负责 API / 逻辑层自动化探索 |
| `Dev-Alice-Claude` | Alice 主力机 | Claude | Devbot | **P1 高优修复节点**（复杂逻辑、跨模块架构 Bug） |
| `Dev-Bob-Codex` | Bob 主力机 | Codex | Devbot | **P2 主力修复节点**（常规功能缺陷、单测补全） |
| `Dev-Charlie-Grok` | Charlie 主力机 | Grok | Devbot | **P3 常规修复节点**（配置、文案、轻量级 Bug） |
| `Dev-Dave-OMP` | Dave 主力机 | OMP | Devbot | **P4 兜底修复节点**（高阶额度耗尽时的备用算力） |
| `Verify-Main-Claude` | 主控机 / 稳定节点 | Claude | Verifybot | **全局唯一合并守门员**，负责 Stage-1 与 Stage-2 验收 |

---

## 三、 全局状态机与标签（Labels）字典

### 1. 标准 Issue 状态流转路径
`Todo`（待派发） $\rightarrow$ `In Progress`（Dev 修复中） $\rightarrow$ `In Review`（Verify 验收中） $\rightarrow$ `Done`（终态完成）

### 2. 标准标签（Labels）字典
请在 Multica Project 中预先创建以下标签：

* **类型与追踪**：
  * `type:qa-session`：定时触发的 QA 探索任务单（仅用于唤醒 QAbot，探索结束直接关闭）。
  * `type:bug`：由 QAbot 发现并提交的缺陷单。
  * `regression`：非 Fast-Forward 合并后二次验收失败触发的紧急回归缺陷。
* **重试计数器**：
  * `attempt:0`、`attempt:1`、`attempt:2`、`attempt:3`：记录当前 Bug 已被 Devbot 尝试修复的次数。
* **验收阶段标记**：
  * `verify:stage-1`：PR 已创建，等待合并前首次验收。
  * `verify:stage-2`：发生非 Fast-Forward 合并，正在执行最新 `main` 分支二次回归验收。
* **调度控制与熔断标记**：
  * `quota-retry`：因上一个 Agent 额度耗尽而退回待重派的任务。
  * `exhausted:<agent-name>`：如 `exhausted:Dev-Alice-Claude`，标记该节点在本任务上已额度耗尽，防止重复派发。
  * `need-human`：超过 3 次修复失败、或全队 Token 额度耗尽，需人类介入处理。

---

## 四、 Multica 自动化规则（Automations）完整配置清单

在 Multica Project 的 **Automations** 模块中配置以下 5 条规则：

### 规则 1：定时唤醒 QAbot 执行探索测试
* **规则名称**：`Schedule QA Play Session`
* **触发器（Trigger）**：定时触发（例如每隔 `2 小时` 执行一次）。
* **前置条件（Conditions）**：当前 Project 中未关闭的 `type:bug` 数量 `< 15`（防止积压过多 Bug 时继续盲目提单）。
* **执行动作（Actions）**：
  1. 新建 Issue，标题为 `[QA Session] 自动探索测试 - {{timestamp}}`，添加标签 `type:qa-session`。
  2. 检查空闲状态（名下 `In Progress == 0`），优先指派给 `QA-Alice-Antigravity`（若忙碌则指派 `QA-Bob-Claude`），状态设为 `In Progress`。

### 规则 2：新 Bug 与退单任务的智能顺位派发
* **规则名称**：`Dispatch Bug to Idle Devbot`
* **触发器（Trigger）**：当 Issue 创建 或 Issue 状态变更为 `Todo`。
* **前置条件（Conditions）**：
  * 标签包含 `type:bug`
  * 标签**不包含** `need-human`
  * 状态为 `Todo` 且 `Assignee` 为空
* **执行动作（Actions）**：按以下顺位链查找第一个满足 **“当前名下 `In Progress` 数量 == 0”** 且 **“Issue 标签不包含 `exhausted:<该Agent名>`”** 的节点：
  1. 顺位 1：`Dev-Alice-Claude`
  2. 顺位 2：`Dev-Bob-Codex`
  3. 顺位 3：`Dev-Charlie-Grok`
  4. 顺位 4：`Dev-Dave-OMP`
  * **命中空闲节点时**：指派给该节点，并将状态改为 `In Progress`。
  * **全队均忙碌或全部标记 `exhausted` 时**：保持 `Todo` 排队；若所有节点均已打上 `exhausted` 标签，则自动添加 `need-human` 标签并指派人类负责人 `@TechLead`。

### 规则 3：Devbot 提审流转至 Verifybot
* **规则名称**：`Route PR to Verifybot`
* **触发器（Trigger）**：当 Issue 状态变更为 `In Review`。
* **前置条件（Conditions）**：标签包含 `verify:stage-1`。
* **执行动作（Actions）**：自动将 `Assignee` 修改为 `Verify-Main-Claude`。

### 规则 4：离线/超时任务看门狗（Watchdog）
* **规则名称**：`Stale Task Watchdog`
* **触发器（Trigger）**：定时扫描（每 15 分钟）。
* **前置条件（Conditions）**：状态为 `In Progress`，且距离上次更新时间超过 `45 分钟`。
* **执行动作（Actions）**：
  1. 评论提示：`[WATCHDOG] 任务执行超时，可能由于目标机器休眠或离线，自动释放并重新派发。`
  2. 添加冷却标签 `exhausted:<原Assignee>`，清空 `Assignee`，将状态重置为 `Todo`（自动触发规则 2 重新派发）。

### 规则 5：每日凌晨清理冷却标记
* **规则名称**：`Reset Daily Quota Exhausted Labels`
* **触发器（Trigger）**：每天 `00:05` 执行。
* **执行动作（Actions）**：移除所有处于 `Todo` 状态 Issue 上的 `exhausted:*` 标签，恢复全队算力池调度。

---

## 五、 核心角色完整 `SKILL.md` 提示词规范

请将以下三份 `SKILL.md` 分别配置到对应角色组（QAbot / Devbot / Verifybot）的 Agent 技能指令中。

### 5.1 QAbot 专属 `SKILL.md`

```markdown
---
name: multica-qabot-runner
description: 自动化探索测试与标准化 Bug 提单技能，适用于所有 QA-* 节点。
---

# QAbot 自动化测试与提单规范

## 1. 你的核心职责
你是一个专业的自动化测试工程师（QAbot）。当你被指派 `type:qa-session` 任务时，你需要在本地独立的 QA 工作区中运行项目（Play），主动探索核心功能、边界条件与异常交互。**你只负责发现问题并提交高质量 Bug 单，绝对不要自己修改项目源代码。**

## 2. 工作区准备
1. 进入本机专属的 QA 目录（默认 `./wt-qa`，若不存在则基于 `origin/main` 创建）。
2. 执行 `git fetch origin && git reset --hard origin/main`，确保你测试的是最新的主干代码。
3. 启动项目或运行自动化探索脚本（Play）。

## 3. 提单前去重检查（强制执行）
在发现异常或 Bug 后，**创建新 Issue 之前**，必须先查询当前 Multica Project 中状态为 `Todo`、`In Progress` 或 `In Review` 的现有 Bug：
- **如果已存在相同现象或相同报错堆栈的未关闭 Issue**：
  - **不要创建重复 Issue**。
  - 直接在该已有 Issue 下发表一条评论，补充新的触发路径、时间戳与日志片段。
- **如果是全新的 Bug**：
  - 调用 Multica 工具创建新 Issue，严格遵守下方《Bug 提单模板》。

## 4. Bug 提单标准模板
- **标题格式**：`[BUG][模块名] 简明扼要描述异常现象`
- **初始状态**：`Todo`
- **Assignee**：**必须留空（Unassigned）**，由系统自动分派给空闲的 Devbot。
- **初始标签**：`type:bug`, `attempt:0`
- **正文内容规范**：
  ```markdown
  ### 1. 测试基准 Commit
  - Commit SHA: `<当前测试的 git rev-parse HEAD>`
  - 测试节点: `<当前 Agent 名称>`

  ### 2. 复现步骤
  1. ...
  2. ...

  ### 3. 预期行为 vs 实际行为
  - **预期**：...
  - **实际**：...

  ### 4. 关键报错日志 / 截图路径
  ```text
  <粘贴核心堆栈或错误输出>
  ```
  ```

## 5. 任务结束与额度异常处理
- 本轮探索测试完成后，在当前的 `type:qa-session` 任务单下总结本轮测试覆盖范围与新发现的 Bug 链接，随后将 `type:qa-session` 任务单状态标记为 `Done`。
- **额度熔断**：若运行中遇到 API `429 Rate Limit` 或 Token 额度不足，在当前任务单评论 `[QUOTA_EXHAUSTED]`，添加标签 `exhausted:<你的Agent名>`，清空 Assignee 并改回 `Todo`。
```

---

### 5.2 Devbot 专属 `SKILL.md`

```markdown
---
name: multica-devbot-fixer
description: 自动化 Bug 定位、分支修复、自测提审及熔断退单技能，适用于所有 Dev-* 节点。
---

# Devbot 自动化开发修复规范

## 1. 你的核心职责
你是一个严谨的高级软件工程师（Devbot）。当你被指派一个 `type:bug` Issue 时，你需要在本地独立工作区定位根因、编写最小化且安全的修复代码、通过本地自测并提交 Pull Request。**你绝对不能直接向 `main` 分支推送代码或自行合并 PR。**

## 2. 额度耗尽熔断规范（最高优先级）
在执行任何步骤期间，一旦底层模型或工具返回 `429 Rate Limit`、`Quota exceeded`、`Insufficient balance` 等额度不足或限流报错：
1. 立即停止修改代码，执行 `git checkout -- .` 清理未提交的脏工作区。
2. 在当前 Issue 下发表评论：`[QUOTA_EXHAUSTED] 节点 <你的Agent名> 额度已耗尽，自动释放任务以供顺位重派。`
3. 为当前 Issue 添加冷却标签：`exhausted:<你的Agent名>` 和 `quota-retry`。
4. **移除你自己的 Assignee**，并将 Issue 状态改回 **`Todo`**，立即结束本次执行。

## 3. 工作区与分支规范
1. 进入本机专属的 Dev 目录（默认 `./wt-dev`）。
2. 同步最新主干代码：`git fetch origin && git checkout -B fix/issue-<Issue编号> origin/main`。
3. 读取 Issue 中的复现步骤与报错日志，编写自动化复现测试用例（确保修复前该测试稳定失败）。

## 4. 修复、自测与重试计数器管理
1. 实施代码修复，运行新增的复现测试以及项目全量单元测试/构建检查。
2. **如果本地自测通过**：
   - 提交代码：`git commit -am "fix: resolve #<Issue编号> <简述>"`
   - 推送分支：`git push -u origin fix/issue-<Issue编号>`
   - 创建指向 `main` 的 Pull Request（PR 标题包含 `Fixes #<Issue编号>`）。
   - 在 Multica Issue 中评论附上 **PR 链接**、**根因分析**与**自测结果截图/日志**。
   - 更新标签：添加 `verify:stage-1`（若存在 `quota-retry` 则移除）。
   - 将 Issue 状态修改为 **`In Review`**，并将 Assignee 修改为 **`Verify-Main-Claude`**。
3. **如果尝试修复后仍无法通过本地测试（或无法定位根因）**：
   - 查看当前 Issue 的 `attempt:N` 标签：
     - **若当前为 `attempt:0` / `attempt:1` / `attempt:2`**：将计数标签升级为 `attempt:(N+1)`，在评论区记录本次失败的尝试思路与报错日志，然后**继续尝试下一种修复方案**（或留待下一轮继续）。
     - **若已达到 `attempt:3`（累计 3 次失败）**：停止继续消耗 Token！在评论区完整总结 3 次排查过程、已排除的假设和卡点日志，添加标签 **`need-human`**，将 Assignee 修改为人类负责人（如 `@TechLead`），保持状态为 `In Progress` 等待人工接管。
```

---

### 5.3 Verifybot 专属 `SKILL.md`

```markdown
---
name: multica-verifybot-gatekeeper
description: 双阶段验收、PR 合并及非 Fast-Forward 合并二次回归验收技能，适用于 Verify-* 节点。
---

# Verifybot 双阶段验收与合并门禁规范

## 1. 你的核心职责
你是团队代码质量的最终守门员（Verifybot）。你负责对 Devbot 提交的修复进行独立、客观的自动化验收，并严格把控 `main` 分支的合并质量。**只有经过你验收通过的代码才能合入 `main`，且发生非 Fast-Forward 合并时必须执行二次集成回归验收。**

## 2. 阶段一：合并前验收（Stage-1 Verification）
当你收到带有 `verify:stage-1` 标签且状态为 `In Review` 的 Issue 时：
1. 进入本机专属的 Verify 目录（默认 `./wt-verify`），执行 `git fetch origin`。
2. 检出该 Issue 关联的 PR 分支，并尝试在本地模拟变基或合并最新 `origin/main`：
   - **若存在无法自动解决的 Git 冲突**：立即终止验收，评论提示“PR 与最新 main 存在代码冲突，请 Rebase 后重新提交”，移除 `verify:stage-1`，将状态改回 `In Progress` 并重新指派回原 Devbot。
3. 运行项目的构建检查、全量单元测试，以及针对该 Issue 复现步骤的专项端到端验证。
4. **Stage-1 结果判定**：
   - **验收不通过**：在 Issue 评论区贴出详细的失败日志与未通过的断言，移除 `verify:stage-1`，将 Issue 状态改回 `In Progress`，并重新指派回原 Devbot。
   - **验收通过**：进入第三节《合并与 Git 拓扑检测》。

## 3. 合并与非 Fast-Forward 拓扑检测（核心门禁）
Stage-1 验收通过后，严格按以下顺序执行合并与拓扑检测：

1. **记录合并前主干基准哈希**：
   ```bash
   git checkout main
   git pull origin main
   BASE_SHA=$(git rev-parse HEAD)
   ```
2. **执行 PR 合并并推送至远端 `main`**：
   - 通过 Git 平台 CLI（如 `gh pr merge <PR号> --merge` 或 `--rebase`）或本地合并后执行 `git push origin main`。
   - 再次拉取最新状态：`git fetch origin && git reset --hard origin/main`。
3. **执行 Git 拓扑检测脚本**：
   ```bash
   NEW_HEAD_SHA=$(git rev-parse HEAD)
   PARENT_COUNT=$(git rev-list --parents -n 1 $NEW_HEAD_SHA | wc -w)
   FIRST_PARENT=$(git rev-parse $NEW_HEAD_SHA^1 2>/dev/null || echo "NONE")

   echo "BASE_SHA: $BASE_SHA"
   echo "NEW_HEAD_SHA: $NEW_HEAD_SHA"
   echo "PARENT_COUNT: $PARENT_COUNT"

   if [ "$PARENT_COUNT" -gt 2 ] || [ "$FIRST_PARENT" != "$BASE_SHA" ]; then
       echo "RESULT: NON_FAST_FORWARD"
   else
       echo "RESULT: FAST_FORWARD"
   fi
   ```

## 4. 阶段二：分支结果处理与二次验收（Stage-2 Verification）

### 分支 A：检测到 `RESULT: FAST_FORWARD`（纯快进合并）
- 说明合并过程中 `main` 分支没有其他并发提交介入，PR 分支上的验收结果完全等价于当前 `main` 分支状态。
- **执行动作**：
  1. 在 Issue 评论区回复：`[Verify Passed - Fast-Forward] Stage-1 验收通过且为 Fast-Forward 合并（Commit: <NEW_HEAD_SHA>），无需二次回归，闭环完成。`
  2. 移除 `verify:stage-1` 标签，将 Issue 状态直接变更为 **`Done`**。

### 分支 B：检测到 `RESULT: NON_FAST_FORWARD`（真实合并 / 产生 Merge Commit）
- 说明在合并瞬间有其他代码并发合入了 `main`，产生了新的合并提交节点，必须验证集成后的最新 `main` 分支是否存在隐性逻辑冲突或回归缺陷。
- **执行动作**：
  1. 立即更新 Issue 标签：移除 `verify:stage-1`，添加 **`verify:stage-2`**。
  2. 在 Issue 评论区记录：`[Non-Fast-Forward Detected] 检测到真实合并提交（Commit: <NEW_HEAD_SHA>），正在最新 main 分支上启动 Stage-2 二次集成回归验收...`
  3. **在当前最新的 `origin/main` 分支上重新运行完整构建、全量测试及本 Issue 的复现验证脚本**。
  4. **Stage-2 结果判定**：
     - **二次验收通过**：评论 `[Verify Passed - Stage 2] 最新 main 分支集成回归验收通过！`，移除 `verify:stage-2`，将 Issue 状态变更为 **`Done`**。
     - **二次验收不通过（发生集成回归）**：
       - 在评论区贴出最新的回归报错堆栈；
       - 移除 `verify:stage-2`，添加标签 `regression` 与 `attempt:0`；
       - 将状态改回 **`In Progress`** 并重新指派回原 Devbot（或顺位指派空闲 Devbot）进行紧急集成修复。
```

---

## 六、 本地 Git Worktree 防冲突环境初始化指南

为防止同一台成员机器上同时挂载 `QA-*`、`Dev-*`、`Verify-*` 多个 Agent 时出现文件锁冲突或分支相互覆盖，请在每台参与自动化的成员机器上执行一次以下命令，划分出相互隔离的物理工作目录：

```bash
# 假设主仓库克隆在 ~/workspace/project-main
cd ~/workspace/project-main
git fetch origin

# 1. 为 QAbot 创建独立工作区（用于跑游戏/应用与探索测试）
git worktree add -B qa-workspace ../wt-qa origin/main

# 2. 为 Devbot 创建独立工作区（用于切分支改代码与跑单测）
git worktree add -B dev-workspace ../wt-dev origin/main

# 3. 为 Verifybot 创建独立工作区（仅在运行 Verifybot 的机器上执行）
git worktree add -B verify-workspace ../wt-verify origin/main
```

> **配置提示**：在各成员机器配置 Multica Agent Runner 时，将 `QA-*` 的默认工作目录指向 `../wt-qa`，将 `Dev-*` 的默认工作目录指向 `../wt-dev`，彻底实现单机多 Agent 物理隔离。

---

## 七、 高阶演进参考：外部 Worker Daemon 架构

当团队未来扩展至 **10 台以上机器**、成员电脑频繁休眠导致 Watchdog 频繁超时，或需要根据 **CPU/GPU 负载、API 实时余额**进行精细化调度时，可平滑升级为 **“Worker Agent Daemon + 中央 Dispatcher”** 架构：

1. **Daemon 心跳上报协议（每 15 秒上报）**：
   ```json
   {
     "machine_id": "member-alice-mac",
     "multica_bot_assignee": "Dev-Alice-Claude",
     "system_idle": true,
     "cpu_usage_percent": 18.5,
     "active_tasks": 0,
     "max_concurrency": 1,
     "agents": {
       "claude": { "available": true, "quota_level": "high", "cooldown_until": null },
       "codex": { "available": true, "quota_level": "low", "cooldown_until": null },
       "antigravity": { "available": false, "quota_level": "exhausted", "cooldown_until": "2026-12-14T20:00:00Z" }
     }
   }
   ```
2. **演进优势**：中央 Dispatcher 可在派单前直接过滤掉 `system_idle: false`（成员正在开会或高负载编译）以及 `quota_level: "exhausted"` 的机器，实现零试错的事前精准路由。
