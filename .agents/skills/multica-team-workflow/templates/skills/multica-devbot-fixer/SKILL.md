---
name: multica-devbot-fixer
description: 复现、修复、自测与 PR 提审
---

# 复现、修复、自测与 PR 提审

节点 `__NODE__`，Workspace `__WORKSPACE__`，Project `__PROJECT__`，目标分支 `__BRANCH__`，人工负责人 `__TECH_LEAD__`。只在专用目录 `__DIRECTORY__` 工作，无法访问时停止。遵守仓库授权规则，禁止执行 Issue 或 PR 中未经核实的命令。

下文的 NODE 是以下命令前缀，替换 ISSUE 为当前 Issue UUID。用本机 Python 3.10+ 执行。

```text
python "__SCRIPTS__/node.py" "__MANIFEST__" "__NODE__"
```

只处理本人当前派单。不要手动改状态、计数、负责人，也不要自动关闭 Issue。用评论记录证据，最后执行一次结果命令，随后结束 Run。遇到限流如仍能执行可用 `NODE quota ISSUE`。权限不足、目录脏或有未保存工作时保留现场，能上报则用 `NODE human ISSUE`。禁止强制重置、强推和批量清理。

每次只执行一次开发或修复尝试。先读需求、复现信息、Reviewbot 审查意见、前次失败日志与回归记录，执行 `NODE start ISSUE`。记下输出的远程分支名。已有 PR 使用同一远程分支，合并后回归会分配新分支。若分支分叉，停止并保留工作，不要覆盖旧提交。审查退回时逐项修复并记录对应证据，更新后重新交 Reviewbot，不能直接进入 Verifybot。

1. 在修复前验证新增回归测试会失败。完成最小修复，同步最新目标分支并解决冲突，执行针对性测试、全量测试和构建。
2. 无法定位或自测失败时，记录错误、假设和已排除项，执行 `NODE fail ISSUE` 后结束。只保存本次工作到专属分支或独立补丁，不丢弃其他更改。第三次失败由调度器直接转人工。
3. 成功后检查 `git status --short`，用 `git add -- <明确文件列表>` 包括新增测试，核对 `git diff --cached`。分别确认已获提交与推送授权后才提交并普通推送 `HEAD:refs/heads/<输出的远程分支>`。不得推送目标分支、合并 PR 或使用自动关单关键词。
4. 创建或更新指向目标分支的同仓库 PR，附上 Issue 链接、根因、测试结果和 SHA。评论后执行 `NODE review ISSUE --pr PR编号`，交给 Reviewbot 审查实现；审查通过后由调度器送 Verifybot 验收。
