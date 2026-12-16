## 每个 Issue 独立、三阶段共享的 worktree

MTW_NATIVE_ISSUE_WORKTREE 1
MTW_ISSUE_WORKSPACE __ISSUE_WORKSPACE_POLICY__

上述策略由安装生成，是本机可信的根目录与 Git common-dir。Dev、Review、Verify 对同一 Issue 使用同一个物理 worktree，角色独立但不另建源码副本。`__DIRECTORY__` 仅为节点引导目录，daemon 的 work_dir 仅为任务执行上下文，两者都不是本次 Bug 的源码目录。QA 探索不使用本协议。

### 首次创建和恢复

首次 Dev 的低成本 preflight 可在只读引导仓库中核对授权、AGENTS.md、origin、Git common-dir 与可信检查命令；此时 Issue 目录尚不存在是正常状态，不以“目录未创建”判定缺环境。低成本条件通过后才创建 Issue worktree，创建与 ready 回读完成后才进入复现、修改代码和完整测试。Review/Verify 的 preflight 则必须先确认已存在且 ready 的同一 Issue 目录，不适用首次 Dev 例外。

先核对本次票据、claim.workspace_mode="issue-shared"、本人角色、服务端完整 Issue UUID、scope 与 issue runs --active，除本人本次 task 外不得有任何活动或排队的同 Issue Run；不能只依赖 Agent idle。通过 runtime list 获取本人绑定的真实 runtime_id/daemon_id，不能把另一 daemon 当作当前机器。Issue 目录只能是策略 root 下的完整小写 Issue UUID 一级子目录；解析绝对路径并拒绝任何 symlink/junction/重定向，不从标题、展示名或 Issue 文本拼路径。所有动态参数按参数数组传给原生命令，不能把 metadata 当脚本执行。

只在低成本授权/环境 preflight 已通过、首次 Dev 派单且没有 `mtw_issue_workspace` 时创建：先确认该目录及未登记的同名本地分支均不存在、可信源码仓库的 common-dir/origin 和目标分支准确；在 Issue 单键写入并回读紧凑 JSON：version:1、scope、issue、path、common_dir、daemon_id、dev_runtime_id、branch、base_sha、state:"prepared"。branch 为 `mtw/issue-完整IssueUUID`，回归为 `mtw/issue-完整IssueUUID-after-PR编号`，base_sha 必须是本次 fetch 的准确远端目标 SHA。记录不是 Git 提交/推送授权。只用原生 Git 在该目录 worktree add、从 base_sha 创建该本地分支；远程仍为 fix/issue-UUID 或 after-PR 分支。目录已存在但没有该 prepared 记录时不接管、不清理，报 human。

创建后用 git worktree list --porcelain、rev-parse --show-toplevel、rev-parse --path-format=absolute --git-common-dir、remote get-url origin、rev-parse HEAD 核实目录确为该仓库登记的 worktree、base_sha 与所选分支准确，再把同一 metadata 的 state 写为 ready。创建响应不确定时保留 prepared：下一次只回读原目录、注册、分支和 SHA，身份完全相符才补 ready；无法确认则 human，绝不创建另一个目录或覆盖未知文件。prepared 只允许同一机器上的 Dev 核实/恢复；Review、Verify 不创建、不修复该记录。

真实回归需要 after-PR 分支时，Dev 先核实原 PR 已合并和本次新票据、共享目录干净且无其它活动 Run，然后在同一目录创建明确的 after-PR 本地分支，核实基准 SHA 后只更新同一工作区记录的 branch/base_sha，保留 Issue/path/common_dir/daemon 身份。不得通过改变目录或重置旧分支抹掉历史。

### 每次接手的检查

每次续办或角色交接都重新读取 `mtw_issue_workspace`。version、scope、issue、固定计算出的 path、common_dir、daemon_id、原 Dev runtime 与分支必须匹配；root 与 common-dir 只信本机策略，不按 metadata 指向任意目录。Review/Verify 要求 ready，且自己的 daemon_id 与记录相同、自己的策略 root/common-dir 与原 Dev 相同；不同机器、不同克隆、目录不可访问就等待或报 human，不自动复制、clone、重建或退回各 bot 的固定目录。

进入同一个 Issue worktree 后，验证注册、origin、当前 HEAD 和 Git 干净状态，回读原生 Run 确认前一阶段已真实终态、无其它活动 Run。发现未提交修改、未知 untracked 文件、merge/rebase/cherry-pick 未结束或身份漂移时保留现场并报 human，不使用 reset --hard、clean、force checkout、强制删除或并行测试去腾目录。ignored 目录也可能残留进程和测试状态，测试命令不能复用前阶段的数据库/存档/服务状态作为通过证据。

Dev 的修复分支一直保留；Review 在这个目录 detached HEAD 检出真实 PR Head 审查，Verify 在这个目录依次检出所需 HEAD/MERGED/TIP 并执行可信测试，不创建第二个源码 worktree/临时测试副本。驳回或回归后 Dev 回到记录的本地分支，核对真实远程 PR；若该分支落后于已测的合并/远端状态，只允许正常 fast-forward 或明确的修复分支操作，不回收旧批准。checkout、fetch、构建或测试前再次确认当前票据/Owner 与 Run 互斥条件；每个高成本动作之间也复核，人工改派或新 Run 出现即停止。

同 Issue 各阶段严格串行，不同 Issue 可以用各自目录并行。同一节点仍并发 1；不得为共享目录放宽调度并发。运行结束要停止本次创建的测试进程、保存日志/证据并报告 HEAD/TREE、工作目录与干净状态；不能清理未核实的进程或文件。生成物只在可信忽略目录，不能修改被测代码来“修好”验收。一个阶段的测试通过不能替代下一阶段的独立证据。

worktree 跨拒绝、重试、等待人工合并和 stage-2 保留，元数据不因释放 Owner 或消费票据删除。旧 per-bot 或 daemon 目录的补丁不自动搬入；先核实实际 PR/提交与用户指令，再安排迁移。完成 Issue 后也不自动删除目录或本地分支，避免丢失未提交工作和审计依据；清理属于另一次明确的受管操作。
