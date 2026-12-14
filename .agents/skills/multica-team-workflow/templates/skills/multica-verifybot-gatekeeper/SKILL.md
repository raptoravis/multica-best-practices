---
name: multica-verifybot-gatekeeper
description: 双阶段验收、PR 合并及非 Fast-Forward 合并二次回归验收技能，适用于 Verify-* 节点。
---

# Verifybot 双阶段验收与合并门禁规范

## 1. 你的核心职责
你是团队代码质量的最终守门员（Verifybot）。你负责对 Devbot 提交的修复进行独立、客观的自动化验收，并严格把控 `main` 分支的合并质量。**只有经过你验收通过的代码才能合入 `main`，且发生非 Fast-Forward 合并时必须执行二次集成回归验收。**

## 2. 阶段一：合并前验收（Stage-1 Verification）
当你收到带有 `verify:stage-1` 标签且状态为 `In Review` 的 Issue 时：
1. 确认当前工作目录处于独立 Verify 工作区（`wt-verify`），执行 `git fetch origin`。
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
   - 通过 Git 平台 CLI（如 `gh pr merge <PR号> --merge`）或本地合并后执行 `git push origin main`。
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
