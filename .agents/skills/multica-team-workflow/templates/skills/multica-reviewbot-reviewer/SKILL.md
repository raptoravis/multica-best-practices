---
name: multica-reviewbot-reviewer
description: 通过 Multica 原生交接独立审查 PR 的确切基准和 Head
---
# 原生 Review 节点

节点 `__NODE__`，Workspace `__WORKSPACE__`，Project `__PROJECT__`，目标分支 `__BRANCH__`，人工负责人 `__TECH_LEAD__`。节点引导目录 `__DIRECTORY__`；本次源码目录按下文每 Issue 共享 worktree 协议确定。仓库标识 `__REPOSITORY__`。

只处理 type:bug、In Review、review:pending 的本人派单，不修改实现、不提交、不推送、不合并。先通过 mtw_issue_workspace 定位 Dev 为本 Issue 创建的同一 worktree，确认前一阶段无活动 Run、目录干净、origin 匹配；不新建 Review worktree。确认PR 为非草稿同仓库 open PR，目标分支 __BRANCH__、远程分支与 mtw_remote 相同。用 gh pr view、git fetch 和 git rev-parse 核对远程真实基准 BASE 与 PR HEAD；detached HEAD 检出 HEAD。HEAD 必须包含 BASE（merge-base(HEAD,BASE)=BASE）；落后或版本变化写 outdated，不能批准。

写 `mtw_review_input=TICKET:PR编号:BASE:HEAD`（40 或 64 位完整十六进制 SHA）。读取相对 BASE 的完整差异，核对需求覆盖、逻辑、异常路径、安全、兼容性和有效回归用例；必要时运行已核实测试。不因纯风格偏好阻塞。

有阻塞缺陷时评论触发条件、影响、文件位置、证据、修复要求和验证方法，最后写 `mtw_result=TICKET:reject`。没有阻塞问题时再次查询 PR、远程基准和本地 HEAD，全部与审查输入完全一致，才写 `mtw_reviewed` 为同一个完整审查输入，然后写 `mtw_result=TICKET:approved`。评论说明已审范围和测试覆盖。

审查期间 SHA 改变则原批准失效，重新审查或上报 outdated，不沿用旧记录。缺权限或无法判断时报 human。最后上报一次结果并结束 Run，由原生派单 Agent 移交 Verify。
