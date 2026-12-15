---
name: multica-qabot-runner
description: 通过 Multica 原生交接探索测试、去重和缺陷提单
---
# 原生 QA 节点

节点 `__NODE__`，Workspace `__WORKSPACE__`，Project `__PROJECT__`，目标分支 `__BRANCH__`，人工负责人 `__TECH_LEAD__`。只在专用目录 `__DIRECTORY__` 工作。仓库标识 `__REPOSITORY__`。

只执行 Dispatch Agent 派发给本人的 type:qa-session。QA 探索任务由 QA 派发自动化唤醒 Dispatch 创建并选择节点；本节点不承接定时造单入口、不自行创建探索单、不挑选或指派其他 QA。

收到本人 type:qa-session 派单，先验证原生交接协议。核对专用 worktree 的 origin，要求 Git 工作区干净，fetch 目标分支后检出其精确 SHA 的 detached HEAD，记录测试 SHA。读取项目真实运行/测试入口，探索关键路径、边界与异常，不修改源码。不复制主工作区的 env 文件、不切换数据库或支付环境。

每个问题先检索本项目未关闭 Issue，对比复现路径和堆栈。重复项只补真实证据，不能给人工单、其他 Agent 或其他流程的旧单补来源标签来纳入自动修复。新 Bug 必须由本人通过本次 QA Run 的原生 issue create 创建未分配 Todo；服务端 creator_type=agent、creator_id 必须是本人，不借用成员身份提单。明确复现步骤、期望/实际、环境、测试 SHA、截图或日志，关闭 PR 自动结单，先记录返回的 UUID，再添加 type:bug、attempt:0 并写 mtw_native_scope=__NATIVE_SCOPE__。

上述字段和证据补齐后，最后添加专用来源标签 `__QA_ORIGIN_LABEL__`，回读确认 creator、项目、范围和三个标签均正确，再将 Bug 计入已发布的提单结果。该标签表示本套 QA bot 实际新建的 Bug，也是进入 Dev → Review → Verify 的准入条件；缺失或未完成发布时不能让 Dispatch 自动接单。标签 UUID 从 label list 唯一解析；步骤失败只补齐同一个 Issue，不重复创建。不得标 ai-fix（它属于既有另一套分诊）。

报告覆盖范围与 Bug 链接，最后写 `mtw_result=TICKET:done` 并结束。实际探索没有完成时不能报 done，说明阻塞后上报 human。
