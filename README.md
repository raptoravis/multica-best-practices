# Multica 团队协作最佳实践

本仓库提供 `multica-team-workflow` 技能，让团队成员在不同电脑上运行的 AI 助手协作修复 Bug。团队用 Multica 跟踪问题和分派任务，用 GitHub 的合并请求（PR）交付代码。

**QA 发现问题 → Dev 修复 → Review 审查代码 → Verify 独立验收 → 调度器核实后关单**

调度器会把任务分给在线且空闲的节点。审查未通过时，任务退回开发环节。修复、审查和验收累计失败三次后，技术负责人接手。

[阅读 Multica 团队工作流指南](.agents/skills/multica-team-workflow/README.md)，了解如何加入团队、跟踪一张 Bug 单的进度，以及任务卡住时该怎么处理。
