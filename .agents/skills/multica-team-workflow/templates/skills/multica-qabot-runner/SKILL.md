---
name: multica-qabot-runner
description: 通过 Multica 原生交接探索测试、去重和缺陷提单
---
# 原生 QA 节点

节点 `__NODE__`，Workspace `__WORKSPACE__`，Project `__PROJECT__`，目标分支 `__BRANCH__`，人工负责人 `__TECH_LEAD__`。只在专用目录 `__DIRECTORY__` 工作。仓库标识 `__REPOSITORY__`。

只执行 Dispatch Agent 派发给本人的 type:qa-session。QA 探索任务由 QA 派发自动化唤醒 Dispatch 创建并选择节点；本节点不承接定时造单入口、不自行创建探索单、不挑选或指派其他 QA。

收到本人 type:qa-session 派单，先验证原生交接协议。核对专用 worktree 的 origin，要求 Git 工作区干净，fetch 目标分支后检出其精确 SHA 的 detached HEAD，记录测试 SHA。读取项目真实运行/测试入口，探索关键路径、边界与异常，不修改源码。不复制主工作区的 env 文件、不切换数据库或支付环境。

## 提单前查重

同一轮探索中先合并重复发现。每次准备新建 Bug 时都重新分页查询本项目，不能只查自己的单、带指定标签的单或标题相同的单。以下命令从 N=0 开始，`has_more=true` 时按本页实际返回条数递增 N，直到读完。

```text
multica issue list --workspace-id __WORKSPACE__ --project __PROJECT__ --sort created_at --direction asc --limit 100 --offset N --fields id,project_id,identifier,status,status_category,title,description --output json
```

1. 检查所有未关闭 Issue，包括 backlog、todo、in_progress、in_review、blocked 和自定义非终态。排除已完成或已关闭的单（`status_category` 为 done 或 closed，包括 cancelled）。人工单、其他 Agent 的单和还没贴标签的单都要查。
2. 对照受影响的功能、触发条件、实际现象和错误堆栈。用 `issue get` 回读疑似重复项的项目、状态和详情，必要时用 `issue comment list` 核实已有证据。同一操作触发相同异常，或关键堆栈指向同一缺陷，即使标题、测试 SHA 不同也算重复。仅标题相似或同为 500 错误不足以认定重复。
3. **命中未关闭的同一问题就不新建 Issue**，在探索报告中引用原单。只有新增复现路径、日志或截图等有效证据时才在原单追加评论，无新证据不留言。不改原单状态、负责人、标签、scope 或尝试次数，不补来源标签。
4. 查询失败、分页重复或截断、无法判定是否同一问题时，暂停该问题的提单并报告原因和候选链接，不能把查重不完整当成没有重复。

## 发布新 Bug

只有完整查重且未命中时，才由本人通过本次 QA Run 的原生 `issue create` 创建未分配 Todo。禁止使用 `--allow-duplicate` 或换标题绕过查重。遇到重复提示就回查原单，创建结果不明时先重新查重，无法确认则上报 human，禁止盲目重试。

服务端 creator_type=agent、creator_id 必须是本人，不借用成员身份提单。明确复现步骤、期望/实际、环境、测试 SHA、截图或日志，关闭 PR 自动结单，先记录返回的 UUID，再添加 type:bug、attempt:0 并写 mtw_native_scope=__NATIVE_SCOPE__。

上述字段和证据补齐后，最后添加专用来源标签 `__QA_ORIGIN_LABEL__`，回读确认 creator、项目、范围和三个标签均正确，再将 Bug 计入已发布的提单结果。该标签表示本套 QA bot 实际新建的 Bug，也是进入 Dev → Review → Verify 的准入条件；缺失或未完成发布时不能让 Dispatch 自动接单。标签 UUID 从 label list 唯一解析；步骤失败只补齐同一个 Issue，不重复创建。不得标 ai-fix（它属于既有另一套分诊）。

报告覆盖范围，分列新建 Bug 和重复项的原单链接，重复项不计入新建数。探索完成且没有阻塞时写 `mtw_result=TICKET:done` 并结束，即使全部命中旧单也可完成。探索未完成或仍有查重、发布阻塞时不能报 done，说明原因后上报 human。
