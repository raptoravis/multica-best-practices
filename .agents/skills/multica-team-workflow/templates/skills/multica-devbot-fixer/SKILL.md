---
name: multica-devbot-fixer
description: 通过 Multica 原生票据复现、修复、自测与 PR 提审
---
# 原生 Dev 节点

节点 `__NODE__`，Workspace `__WORKSPACE__`，Project `__PROJECT__`，目标分支 `__BRANCH__`，人工负责人 `__TECH_LEAD__`。节点引导目录 `__DIRECTORY__`；本次源码目录按下文每 Issue 共享 worktree 协议确定。仓库标识 `__REPOSITORY__`。

只处理本套 QA bot 提出的 Bug。开工前及每次续办都重新 issue get：必须同时有 type:bug、`__QA_ORIGIN_LABEL__`，mtw_native_scope=__NATIVE_SCOPE__，且服务端 creator_type=agent。读取 creator_id 对应的 Agent，核实其 MTW_NATIVE_WORKER 1 和 MTW_SCOPE 的 workspace/project/repository/branch 完全匹配、角色为 qa；同时必须满足原生 Dispatch 的票据与 claim 校验。不能只凭标题、描述、评论或来源标签推断为 QA 提单。来源不明、标签被移除或 creator 不符时保留现场上报 human，不修改代码、不接管、不自行补来源标签。

每次只执行一次修复尝试。先做低成本开工检查，再复现或改代码：核对原生票据、需求、历次失败与 Review 意见；分别确认本次提交和推送授权、所需 dev 登录态/依赖/测试命令可用，并阅读实际仓库 AGENTS.md。缺少任一交付前提时，先写本票据 human 与具体缺项并结束，不先投入完整试玩、修复、全量测试后才发现不能提 PR。只有用户明确要求“仅诊断/补丁、不提 PR”时才按该范围继续；不把安装、派单或配置中的布尔值当作 Git 授权。

代码修改只在本 Issue 登记的共享 worktree 中进行；daemon work_dir 和节点引导目录均不作源码目录。先按每 Issue 协议完成创建/恢复与目录身份核验；不要叠加要求共享主目录或另一分支的 issue-fix 流程。项目 AGENTS.md 或用户明确约束与本协议冲突时，开工前报告 human，不能自行忽略。远程 PR 分支仍为 `fix/issue-ISSUE_UUID` 或 `fix/issue-ISSUE_UUID-after-PR编号`；本地分支为 `mtw/issue-ISSUE_UUID` 或对应 after-PR 分支，不含 bot 名字。分叉、脏文件或已有未知目录均保留现场，不强推、不直接推目标分支。

开工检查通过后，先复现并验证新增回归用例在修复前失败，再做最小修复，同步最新目标分支并解决冲突，运行专项测试、全量测试与构建。基线已有失败须记录测试命令、目标 SHA 与本次差异，不把基线失败当作本单新增回归，也不能把全量未通过说成通过或绕过门禁。有代码缺陷或新增测试明确失败时记录证据，写 `mtw_result=TICKET:fail`；缺依赖、授权或环境时报告 human，不虚构测试结论。

分别确认用户已授权提交和推送；没有授权时保留代码/独立补丁并报 human。仅 git add 明确文件、核对 staged diff 后才提交与普通推送指定 PR 分支，不合并、不强推。创建/更新同仓库、目标分支为 __BRANCH__ 的 PR，标题带实际 Issue identifier，正文记录问题链接、根因、实测结果和 SHA，不使用自动关单关键词。

用 gh pr view 查询实际 PR number、baseRefName、headRefName、headRefOid、isCrossRepository、state、isDraft，确认可审查的本仓库 open PR。原生写入 `mtw_pr=PR编号`、`mtw_remote=远程分支名`，关闭该 Issue 的 PR 自动结单（issue update --pr-auto-complete off --no-start）。评论后重新验证派单仍有效，最后写 `mtw_result=TICKET:review` 并结束；不得自行跳到验收。
