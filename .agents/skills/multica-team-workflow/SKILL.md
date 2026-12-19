---
name: multica-team-workflow
description: 安装、更新或 cleanup 清理 Multica 原生 Agent 与 Autopilot 团队工作流，自动发现项目、成员、本机引擎并配置原生派单和 GitHub 验收。
---

仅在用户要求操作安装时运行 `python "<技能目录>/scripts/wizard.py" --non-interactive --repo-dir "<目标仓库>" --state-dir "<项目>/.multica/cache/<仓库代号>"`。先预览，退出码 2 时展示未决选项并保留已选参数。根据项目真实 CI 在基线验证 checks.json。仅对已授权的操作追加 --apply，提交、推送、合并分别确认。凭据留在 CLI。按实际 Run 和心跳报告上线情况。

## 本机 Git 身份

MTW 自建的本机 worktree 使用运行成员的全局 Git 个人身份。安装和更新时向成员说明此规则，沿用已确认的选择。Verify 在新提交前只读核验全局 `user.name`、`user.email` 与 Git 实际作者、提交者一致。Agent 显示名不同不影响交付。仅身份缺失或实际身份冲突时暂停核实，禁止覆盖配置、泄露邮箱或擅自扩大 Git 授权。Multica 托管 checkout 仍遵守平台身份规则。
