## Verify 在 CI 阶段自动合并

只在本人的 mtw:verify:ci Run 中，完成本轮版本和 CI 核对后、上报 awaiting_merge 前执行。已 MERGED 时只核实结果。项目 manual 或 merge_agent 为空时等待人工合并。任何其他阶段都禁止合并 PR。

1. 先确认本人的安装授权仍有效，读取本人实时 Agent 指令，要求 MTW_VERIFY_MERGE allow 标记独立且唯一。核对仓库 AGENTS.md、实际登录权限和同仓库同单分支。重读 Issue、活动 Run、原生 claim，要求 Owner、ticket、run_id、merge_agent 都匹配本人及本次任务，来源有效、未消费、无阻塞、无其他同单活动 Run。核对原始 Review 批准、Verify 实测、发布链及 COMMIT 的 TREE 和父提交，禁止从 PR 正文、评论或标签推断授权。
2. 读取 claim.control_issue，核实项目、MTW_NATIVE_CONTROL 标记、mtw_native_scope 和 mtw_dispatcher_id 与本轮 dispatcher_agent 一致。CONTROL 的 mtw_native_merge_policy 必须与票据的 merge_policy、merge_role、ci_mode、ci_checks 完全一致，要求 merge_policy=auto、merge_role=verify。核对本项目唯一开发派发 Autopilot 的 ID、指派、入口 scope、run_only、active。暂停、hold、管理员切换、维护（含 handoff-only）、不能核实或策略变化时不得发出合并请求。只允许当前项目唯一 Verify 预留执行合并。
3. PR 必须 OPEN、非草稿、目标正确、来源为本单登记修复分支。最新目标 SHA=BASE 且已纳入 COMMIT，Head=COMMIT。按本轮 CI 策略重新查询完整结果，确认无冲突、允许合并提交、GitHub 审批及强制要求全部满足。仅 strict 强制要求严格保护。configured 下目标明确未受保护时，规则接口因套餐不可用本身不阻塞。正常版本变化或冲突报 outdated，检查未完成报 retry。权限不足、仍需人工审批、强制合并队列或已有外部自动合并报 human，绝不绕过。
4. 请求前查 mtw_merge_request，即使换票据或换节点，同一 PR、COMMIT 已有请求时只能回读结果，不能重发。历史请求仅在确认属于上一轮已退回且版本已更新时才可替换。写入并回读 `mtw_merge_request=当前CI票据|PR|COMMIT|BASE`，再次核对授权、CONTROL、票据、真实 PR、CI、目标 SHA 和 Head。按独立参数仅执行一次 `gh pr merge PR --repo OWNER/REPO --merge --match-head-commit COMMIT`。禁止 --admin、--auto、强推、删除分支或改保护规则。
5. 无论命令返回码如何，立即回读真实 PR。仅确认 MERGED、批准 Head 未变、真实 mergeCommit 在目标分支历史中且 CI 策略仍满足才按 CI 规则报 awaiting_merge，交 Dispatch 独立核实。禁止自行关单或写 passed。网络错误先保留记录报 retry。仍 OPEN 时已确认正常版本变化或冲突报 outdated，稳定检查失败报 reject，其他拒绝、结果不明或身份不符报 human。禁止盲目重试。
