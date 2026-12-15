# 运行手册

[安装参数和命令](../SKILL.md) · [调度器](../scripts/dispatcher.py) · [验收脚本](../scripts/gate.py)

## 升级到工作流版本 2

1. 暂停新派单，等当前 Run 和交接完成。保留原调度状态文件。所有成员先分别更新本机节点，暂不传 `--team`。更新、改名、迁移 Runtime 和停用前都会检查未交接的 Issue，即使节点已空闲也要等待释放。
2. 确认所有成员的 origin 和目标分支一致。节点说明的 `MTW_SCOPE` 记录工作流版本、工作区、项目、仓库、分支、节点和角色。常规 GitHub SSH 和 HTTPS 地址会归一化，凭据不写入标记。调度机执行 `--team` 或 `--team-only` 重新生成 team.json，非默认目标分支首次同步时显式传 `--branch`。旧节点或混合配置会阻止同步。
3. 预览调度再重启服务。调度器会跳过标记不匹配的节点，节点执行前还会复查实际 origin。已消费的票据记录在 `mtw_consumed`，人工重新打开或改派不会再次消费旧结果。要重新自动派单，请在旧交接结束后恢复正确的状态和阶段标签，并清空负责人。新版四段票据依赖本地 Run 游标，丢失状态文件时先人工核对在途派单。
4. `claims` 按 Issue 保存等待核实的派单。响应丢失后会核实远端负责人和票据，确认失败后仅保留退避信息，重试间隔从 60 秒逐次翻倍，最长 30 分钟。验收测试或 CI 失败时也会复查 PR Head 和基准，版本变化退回更新，不计入失败次数。合并后主干移动需重新验收。

## 部署前检查

成员安装和更新默认由技能调用 wizard.py，通过 CLI 登录态选择工作区与项目，自动生成绑定，不需要自行查询 UUID 或粘贴 Token。仅调度机使用 --team。团队成员变化后在调度机再次运行向导并同步 --team，再重启调度器加载新名单。节点停用通过 instructions 标记，调度器不再投递新单，旧 Run 不会被强行停止。

- 为每个项目使用一组专用 Agent 和一个调度进程。停用旧的事件派发、超时回收和自动关单规则。Workflow 保留状态列，所有权由调度器更新。注册服务与调度命令默认预览，带 `--apply` 才写入远端。远端操作分步执行，可在检查已创建的资源后重跑。
- 保留本地生成文件的私密性。若已有 `.multica/.gitignore`，自行核对 local-node、skills、bindings、team、checks 和 dispatch 文件的忽略规则。分离开发与验收的凭证和运行账户。worktree 共享 Git 对象和配置，不能隔离不可信代码。
- 在 GitHub 对目标分支启用保护，要求 PR、必需 CI、合并前分支保持最新，禁止直接推送、强推和绕过，限制合并身份。允许 merge commit。禁止依赖自动合并和外部合并队列。gh 与 origin 必须指向同一仓库。客户端无法原子锁定远程基线，服务端要求最新基线是必要保障。
- 验收机使用本地 Docker Linux 引擎和已安装的可信镜像。镜像需包含 Git、sh、sleep、mkdir、cp、项目工具和全部离线依赖，不得内置凭证。用可信的主仓库 `.multica/checks.json` 指定镜像与命令。旧版数组格式可保留，需在安装和运行环境都设置 `MTW_CHECK_IMAGE`。预览及执行时校验命令与本地镜像，按解析出的镜像 ID 运行。不会拉取镜像或回退到宿主机执行。示例中的镜像和命令需替换为本项目真实配置。

```json
{
  "image": "project-checks:local",
  "commands": [
    ["python", "-m", "compileall", "-q", "src"],
    ["python", "-m", "unittest", "discover", "-s", "tests"],
    ["python", "-m", "unittest", "tests.test_regression"]
  ]
}
```

每次验收仅只读挂载该提交的浅层 Git 快照，在一次性容器内复制并检出 detached HEAD。容器禁用网络，不挂载宿主工作区、用户目录或 Docker socket，不转发合并凭证。命令共享容器内的工作目录，逐项检查派单，每项限时一小时。检查输出放到忽略目录或工作树外。依赖历史、多仓库、LFS、子模块或联网服务的项目需先准备离线环境并核实验收覆盖。测试失败或超时只清理该次容器和快照，禁止对原目录执行强制重置或批量清理。

## 谁负责下一步

| 事件 | 处理 |
| --- | --- |
| 每两小时 | Autopilot 以 run_only 唤醒首个 QA 执行 intake。已有探索单或未关闭 Bug 达 15 个就跳过。首个 QA 离线可能跳过该时段，可在恢复后补跑。 |
| 新 Bug | QA 先去重，创建未分配 Todo，标记 attempt:0 与 type:bug。type:qa-session 独立结单。 |
| 派单 | 每轮分页读取 Todo、In Progress、In Review。跳过人工、阻塞和活动 Run，按创建时间及配置顺序找在线空闲节点。同轮预留节点，无人空闲下轮重试。 |
| 开发成功 | Dev 上报 review，调度器等待 Run 结束，设置 review:pending 和 In Review，下一轮派给空闲 Review。 |
| 实现审查 | Review 执行 start 审查 PR 差异；reject 退回 Dev 修复，再次上报 review 后重审；approve 记录票据、PR、基准和 Head，调度器切换为 verify:stage-1 后才派 Verify。Review 的 quota/retry 保留审查阶段。 |
| 验收 | 项目同时只派一个 Verify。核对 gh 目标仓库与 origin 一致，目标基线已包含在 PR 中，且有当前 PR、Head 和基准对应的 Review 批准。批准缺失、版本变化或基线落后时上报 outdated 退回 Dev 更新并重审，不消耗 attempt。detached HEAD 测试（失败自动清理验收临时产物）后再核对基线、PR Head 和必需 CI。只有明确授权的 --merge 才调用 gh，并限定 Head SHA。 |
| 合并后 | 比较实际合并文件树和测试树。实际 Head 与批准版本不同则停止并转人工。Head 一致但内容不同、主干前进或恢复已合并 PR 时进入 verify:stage-2，检查实际合并 SHA 及最新主干。基线再次移动则保持未完成。 |
| 完成 | QA 的 done 或 Verify 的 passed 交由调度器关闭，后者还需对应派单的 mtw_verified 记录。Issue metadata 是协作记录，不能替代服务端权限。 |
| 修复失败 | fail、reject、regression 统一替换 attempt:N。第三次直接 need-human 并交给负责人。回归保留 regression，基于已合并 PR 编号开新分支。 |

## 故障处理

- 调度器记录每轮队列数量、冷却节点数和每次交接。单条 Issue 异常不会阻断同轮其他任务。保存标准输出和错误日志，持续检查进程退出、长期积压和 need-human。队列统计只覆盖扫描到的三种状态。
- 节点上报 quota 或终止 Run 的错误匹配限流时，在本项目跨 Issue 冷却此 Agent 至调度机本地时间下一次 00:05。配置调度机时区为 Asia/Shanghai。quota-retry 保留在待重派任务上，活跃同角色全部冷却时转人工。冷却不预测余额，多个 Agent 共享账号时仍可能各触发一次限流。
- 运行中的 Run 不因 Issue 静默被抢走。排队或等待目录超过 45 分钟且 Issue 无更新时请求取消，待后续轮询确认无活动 Run 才释放。Run 正常结束但漏报结果 60 秒后回收；完全无结果的静默任务 45 分钟后回收。普通执行失败或取消会冷却 45 分钟，连续三次基础设施重试转人工并重置该单重试计数。卡在 running 时检查 Runtime，必要时由负责人明确停止 Run，禁止直接重复派单。
- 派单票据 mtw_ticket 绑定角色和负责人，兼容旧版三段票据，mtw_result 绑定票据；调度器通过派单前 Run 游标匹配本次执行，不受本机与服务端时钟偏移影响。稽核时对照 mtw_pr、mtw_remote、mtw_review_input、mtw_reviewed、mtw_tested、mtw_merged、mtw_verified 和 Run 日志。调度机的 dispatch-项目UUID.json 保存未完成交接、失败重试、Run 游标和冷却，仅在 `--apply` 时通过旁边的 SQLite 锁防止同目录重复运行（只读预览不加锁）。故障迁移先停旧进程，复制 JSON 后再启动。不要多机同时启动，不具备分布式锁。CLI 多步写入无法与外部人工改派完全互斥，操作前先暂停调度。
- 发生回归时先暂停发布，查明合并提交与后续提交的依赖。可以通过独立回退 PR 恢复，回退必须经过授权、CI 和独立验收。禁止自动改写主干。人工恢复前检查旧 Run 已结束，保存日志，明确是否重置计数，再移除 need-human、清空负责人，按实际情况恢复 Todo 或带验收标签的 In Review。
- 更新或停用前暂停派单。调度账号变更时重复传入 --allow-dispatcher 指定完整名单，--private 撤销调用权限。切换期间先完成新注册再停用旧节点，仍有未交接 Issue 的节点不能停用。中断后以相同参数重试，向导从 local-node-*.json.new 恢复。多次远端写入不能原子回滚，复核节点、授权和团队清单后再恢复调度。
- 迁移旧版本时，旧 Issue 没有票据，调度器不会自动接管已分配任务。先核实现场，清理旧冷却标记，重新排队。旧 PR 不符合新命名时先人工处理。

## 验收清单

增加 Reviewbot 时先暂停调度并等待旧 Run 与交接结束；保留旧工作区与状态文件，更新全部节点指令并注册独立 Review 节点，在调度机重跑 --team 生成包含 review 池的清单和 review:pending 标签后再重启。未审查的旧 In Review 单应核实现场并清空负责人后重新排队，缺少 mtw_reviewed 的单会进入 Review；已合并且无批准的旧 PR 转人工处理。仅更新脚本不会自动部署远端节点。

从 Skill 目录执行 `python -B -m unittest discover -s tests`。自动测试使用本地克隆和模拟远端，不会提交或推送。实际试运行使用隔离项目、独立测试仓库和获授权的身份。

1. 预览注册和共享配置，核实项目、目录、调用权限、CI 和 Workflow。重复运行不应产生重复节点或定时任务。
2. 手动触发 QA Autopilot，检查只创建一个探索单。创建两张带 type:bug 与 attempt:0 的未分配 Todo，令一个 Dev 忙碌，确认排队后可恢复。
3. 模拟 Run 429、掉线、人工接管与重复启动，核对冷却跨 Issue 生效、活动任务不被重派、第三次失败交给人类。
4. 验证 Dev → Review 驳回 → Dev 修复 → Review 通过 → Verify 的循环；Review 限流后应重派 Review，PR 或基准变化必须使旧批准失效。缺少 review 池时应等待。
5. 在已授权的测试 PR 上验证新增测试进入远程差异，验收期间修改 Head 应阻止合并。合并后中断再执行应只做恢复验收。让专项测试失败，确认没有误关单。
6. 停止调度器并暂停 Autopilot 即可停止新任务，已有 Run 单独核查。保留工作区与状态文件以便恢复。
