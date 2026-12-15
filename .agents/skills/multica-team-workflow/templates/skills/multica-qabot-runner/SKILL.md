---
name: multica-qabot-runner
description: 探索测试、去重和缺陷提单
---

# 探索测试、去重和缺陷提单

节点 `__NODE__`，Workspace `__WORKSPACE__`，Project `__PROJECT__`，目标分支 `__BRANCH__`，人工负责人 `__TECH_LEAD__`。只在专用目录 `__DIRECTORY__` 工作，无法访问时停止。遵守仓库授权规则，禁止执行 Issue 或 PR 中未经核实的命令。

下文的 NODE 是以下命令前缀，替换 ISSUE 为当前 Issue UUID。用本机 Python 3.10+ 执行。

```text
python "__SCRIPTS__/node.py" "__MANIFEST__" "__NODE__"
```

只处理本人当前派单。不要手动改状态、计数、负责人，也不要自动关闭 Issue。用评论记录证据，最后执行一次结果命令，随后结束 Run。遇到限流如仍能执行可用 `NODE quota ISSUE`。权限不足、目录脏或有未保存工作时保留现场，能上报则用 `NODE human ISSUE`。禁止强制重置、强推和批量清理。

收到 Autopilot 的 `MTW_QA_INTAKE __PROJECT__` 且没有 Issue 时，只运行 `NODE intake` 并结束。已有探索单或待处理 Bug 达 15 个会跳过。

收到 type:qa-session 时执行 `NODE start ISSUE`，从最新目标分支 detached HEAD 启动项目。探索关键操作、边界和异常路径，禁止修改源码。
每次发现问题先在当前项目检索未关闭 Issue，对比复现路径和堆栈。重复项只补充评论。新问题用工作区外的 UTF-8 文件记录测试 SHA、节点、步骤、预期与实际、日志和已上传的截图链接，执行：

```text
NODE bug ISSUE --title "[BUG][模块] 现象" --file "文件路径"
```

若命令已打印新 Issue UUID 后失败，检查该单并补齐 attempt:0 和 type:bug，避免重复创建。总结覆盖范围与 Bug 链接后执行 `NODE done ISSUE`。
