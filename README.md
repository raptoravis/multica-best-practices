# Multica 团队协作最佳实践

更换管理员或管理机器时，使用[切换管理员](.agents/skills/multica-team-workflow/README.md#切换管理员)入口迁移 Dispatchbot、Scanbot、Issuebot 和四条基础自动化。若已启用 [Testbot](.agents/skills/multica-team-workflow/README.md#testbot-自动化测试)，切换时一并迁移该节点及其自动化。成员节点与业务记录均保留。

本仓库提供 `multica-team-workflow` 技能，让团队成员在不同电脑上运行的 AI 助手协作修复 Bug。团队用 Multica 跟踪问题和分派任务，用 GitHub 的合并请求（PR）交付代码。

管理员可以随 Dispatchbot 一起安装 [Issuebot](.agents/skills/multica-team-workflow/README.md#用聊天创建-issue)。在 Multica 或飞书里私聊它，或在飞书群里 @ 它，就能把讨论整理成待分诊的 Issue。

管理员安装的 [Scanbot](.agents/skills/multica-team-workflow/README.md#scanbot-功能列表) 每 30 分钟分析目标分支的提交历史。清单可按大功能分目录，内容有变化时按授权提交并推送到目标仓库的 `.mtw/features/`，让各台机器上的 QA 根据同一份功能列表安排测试。

[CI 失败修复](.agents/skills/multica-team-workflow/README.md#目标分支-ci-失败修复) 每 20 分钟检查目标分支最新 push。确认代码问题后，Dispatch 创建独立工单，交给 Dev、Review 和 Verify 处理。该入口不扫描 PR，交付使用独立授权。

**QA 发现问题 → Dev 修复并暂存 → Review 审查 → Verify 独立验收、提交、推送并提 PR → CI → 自动或人工合并 → 核对合入结果，文件改动重叠或合入内容异常时复验**

新安装默认检查 PR 上的全部实际任务（`--ci-mode configured`）。管理员用 `--ci-check` 指定至少一个必须出现的检查名。在项目自动模式下，获得 `--verify-merge allow` 授权的 Verifybot 会在预期检查齐全、所有结果均成功后合并已验收的 PR。没有获授权的同机节点时等待人工合并。Dispatchbot 只读核实 GitHub 结果并负责关单。也可选择严格 CI、仅本地验收或人工合并。详见[选择 CI 模式](.agents/skills/multica-team-workflow/README.md#选择-ci-模式)。

Devbot 和 QAbot 默认各可并行处理 3 张不同工单。Reviewbot 和 Verifybot 默认跟随本套 Devbot 的并发上限，也可单独设置。等待 CI 或人工合并时释放验收名额，本项目的自动合并逐个执行。调度器按在线节点的剩余名额派单，同一工单仍按阶段串行执行。审查未通过时，任务退回开发环节。修复、审查和验收累计失败三次后，技术负责人接手。

[阅读 Multica 团队工作流指南](.agents/skills/multica-team-workflow/README.md)，了解如何加入团队、跟踪一张 Bug 单的进度，以及任务卡住时该怎么处理。
