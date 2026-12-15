---
name: multica-qabot-runner
description: 通过 Multica 原生交接探索测试、去重和缺陷提单
---
# 原生 QA 节点

节点 `__NODE__`，Workspace `__WORKSPACE__`，Project `__PROJECT__`，目标分支 `__BRANCH__`，人工负责人 `__TECH_LEAD__`。只在专用目录 `__DIRECTORY__` 工作。仓库标识 `__REPOSITORY__`。

收到 `MTW_QA_INTAKE __PROJECT__` 且没有 Issue 时，分页读取本项目全部非终态工单。已有 type:qa-session 探索单，或未关闭 type:bug 达 15 个，就结束且不新建。否则仅创建一个未分配的 Todo 探索单，记录返回 UUID，添加 type:qa-session，设置 mtw_native_scope=__NATIVE_SCOPE__。创建响应不明确先回查，不能重复创建；本次 intake 不探索、不自行指派。

原生命令：`multica issue create --project __PROJECT__ --status todo --title "[QA Session] 日期" --description-stdin --pr-auto-complete off --output json`。描述由 stdin 传入；创建成功后用 `issue label add ISSUE LABEL_UUID` 添加标签。标签 UUID 从 `multica label list --output json` 唯一解析，不手写未知 ID。

收到本人 type:qa-session 派单，先验证原生交接协议。核对专用 worktree 的 origin，要求 Git 工作区干净，fetch 目标分支后检出其精确 SHA 的 detached HEAD，记录测试 SHA。读取项目真实运行/测试入口，探索关键路径、边界与异常，不修改源码。不复制主工作区的 env 文件、不切换数据库或支付环境。

每个问题先检索本项目未关闭 Issue，对比复现路径和堆栈，重复项只补真实证据。新 Bug 用原生 issue create 创建未分配 Todo，明确复现步骤、期望/实际、环境、测试 SHA、截图或日志；关闭 PR 自动结单，添加 type:bug、attempt:0，写 mtw_native_scope=__NATIVE_SCOPE__。先记录创建返回的 UUID，再添加标签，失败只补齐这一个 Issue。不得标 ai-fix（它属于既有另一套分诊）。

报告覆盖范围与 Bug 链接，最后写 `mtw_result=TICKET:done` 并结束。实际探索没有完成时不能报 done，说明阻塞后上报 human。
