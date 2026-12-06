# 团队区 → 私有接口 Agent → 开发 / 修复子任务 → 公开回传

[English](../en_US/workspace-bridge.md) | 中文

> 历史 v2 文档与实测记录。当前入口已改为 [v3 单任务桥接](single-task-bridge.md)，不再采用本页的接口父镜像/执行子任务配置，不提供旧协议兼容或迁移。本页保留历史依据，不能当作当前操作指南。

推荐用 `scripts/multica-bridge/bridge.py interface-setup` 配置 v2：固定接口 Agent 持有个人区父镜像，先分诊，再把唯一执行子任务交给开发或修复 Squad。桥接器只搬运、校验和恢复，不替 Agent 判断任务类型。默认仅接**指定团队成员、指定标签、todo / in_progress** 的源任务；可选 Agent 模式改为**指定接单 Agent、todo / in_progress**，先保存父镜像映射再指派接口 Agent；父任务始终不改派给 Squad。

默认 internal 保留小队 G0/G4、独立验证与评审；显式 external 分支跳过内部环节，以获授权人类完成确认作为 G4。internal 等待人类验收时保持 `in_review`；external 用 `blocked` 等外部，授权人类确认完成即 G4，无需额外状态往返。子任务执行结束、接口运行结束和生产者自述均不代表验收完成。桥接器本身不证明独立验证、评审或人类验收通过。


简短任务由 Agent 先推断并补齐模板：结合标题、标签、可访问上下文与已有回复，整理最小范围、可观察验收及推断依据，不要求用户逐项填表。明确的“测试桥接”可按无代码流程检查进入固定开发路由；目标明确但细节不足时先做有边界的只读调查。仅对改变范围、路由、权限或验收的关键歧义问一个问题，不把推断当作 G0/G4 或验证通过。

默认成员模式在 Multica 共享区即可逐条接入：活动 Issue（`todo` / `in_progress`）指派给桥接配置成员，再加 `hand-off`；无需每条任务运行 CLI。首次就选择外部实施时，先加 `external`，最后加 `hand-off`，避免先按内部方式派发。只加 `external` 不会触发接入；已接入任务后加 `external` 则按中途交接处理，先停止已有内部派发。自定义配置使用其实际接入标签。

## 可选共享区 Agent 接单（默认开启）

统一入口 `--mode run --bridge` 对新桥接默认开启 Agent 接单，`--agent-intake` 显式开启，`--no-agent-intake` 显式关闭；省略参数优先复用缓存，缺少该字段的旧桥接保留原接入方式。独立 interface-setup 保留成员入口的兼容默认值，可用同名开关显式开启及 --intake-runtime 选择运行时。当前用户 profile.username 优先、缺失回退 name，创建/复用 `<用户名>接单Agent`，如 `raptoravis接单Agent`，不使用邮箱拼名。共享 runtime 默认按个人 runtime 的同 daemon/provider 解析，歧义需 --intake-runtime 精确名称或 UUID，不猜机器或创建 runtime。

| 模式 | 共享区操作 |
| --- | --- |
| 成员接入（显式关闭接单 / 旧配置） | todo / in_progress Issue 指派配置成员，再加 hand-off |
| Agent 接单 | 活动 Issue 指派 `<用户名>接单Agent`，不要求 hand-off |
| Agent 接单 + 外部实施 | 先加 external，再指派接单 Agent |

V2 配置仅在开启时增加 `intake_agent_id` / `intake_runtime_id`，已有成员模式配置身份指纹不变；见[Agent 模式样例](../../scripts/multica-bridge/config.agent-intake.example.json)。每轮及相关写入前核验接单 Agent 的工作区、所有权、workspace 调用授权、runtime、受管正文与绑定。它只轻量接收，不实现、不改状态、不持有个人区凭据，也不代替个人接口或小队；可能产生轻量接收运行，不承诺零模型调用。后台继续执行唯一父子任务、Project/路线校验、仅配置成员回复转交及公开回传；任意成员指派或接单 Agent 的回复都不算人类 G0/G4。

重复设置复用身份，相同配置不重写；相同运行中接口可只读核验后复用，需要修改则先停桥接。创建响应丢失先按受管名字/绑定回读恢复，不重复创建；同名非受管资源、身份冲突、未完成映射或不同路线均阻止自动切换。显式接入方式切换只允许桥接停止且无未完成映射，保留完成映射、事件回执和转换备份；配置与 state 通过持久化转换回执协调恢复，遇到中断用下述 bridge-config --apply 核对恢复，冲突保留并停止，不清空状态重跑。

Agent 模式的可选 CLI opt-in 只以 --no-start 指派接单者并回读，保留原标签/状态，不添加 hand-off；Multica UI 指派可直接接入。停用保留入口及历史，重新开启复用原 Agent。cleanup 按归属记录仅额外清理关联本执行区的受管共享接单 Agent，无关团队资源不纳入。已完成下述原生 CLI/API 控制面联调；浏览器 UI 和剩余场景仍按 ROADMAP 验证。

### 2026-12-06 真实无代码联调

已用原生 CLI/API 将一套既有 v2 桥接切换为 Agent 接单：共享入口名称按用户资料生成并回读，历史映射与路线保留，旧空 Project 未自动迁移。运行中重复相同接口设置复用原 Agent，配置字节未变。活动源 Issue 无标签直接指派后，发生真实接单运行，并创建唯一父镜像与执行子任务。

执行侧因缺少任务宿主预检正确保持 blocked；宿主补充只读清单、绑定/边界与可见指令检查后，原 Leader 核对适用性并恢复。随后 Tester 实际执行、Leader 独立复跑；一次校验请求/回包沿原关系转交，自动回包未被当作 G0/G4。用户看到证据后明确 G4，原执行任务、接口父任务与共享源均完成，公开最终摘要一次；桥接继续运行。

这是控制面范围证据，不代表浏览器 UI、业务代码/部署、external、真实故障恢复或完整宿主隔离已通过；相关待办仍在 [ROADMAP](../../ROADMAP.md)。通用宿主报告的 UNOBSERVED/UNVERIFIED/execution_ready=false 保留，并未用 online 或清单替代实际执行。真实身份、线程/运行引用和回读证据仅留在忽略的本地恢复目录。

## 接单降噪、自动预检与旧桥接迁移

共享区接单 Agent 是无工具静默入口，不执行 CLI 或生成回执。桥接确认源任务与私有映射后，用持久化意图和固定幂等键确定性投递一次“已接单”，后续不重复。桥接公开进度、问题和最终摘要通过平台 `/note` 备注投递，不唤醒任何 Agent。用户仍正常回复问题或“验收通过”，无需额外标签；普通人类评论仍可能触发一次静默接单运行，不能只凭提示词宣称零模型调用。用户明确以 /note 开头的记事不会被桥接转入私有执行，避免覆盖“仅人类可见”的意图。

V2 桥接在首次指派个人接口前自动采集只读宿主预检，并放入父任务可信区：绑定源任务、固定配置、runtime 与采集时刻，带 evidence_id 摘要并持久化于映射。接口须把完整记录原样转入唯一执行子任务。安装清单、必需绑定、指令边界与实际调用证据分开；未知项仍未知，execution_ready=false 不自动改成 PASS。记录不是 G0/G4；每个实际参与者仍核对高优先级输入，真正缺失的必要能力或冲突仍须 blocked，不能安装框架或禁用宿主技能“修复”。只核对已选能力池，不把未选择的专职 Reviewer 算成必需项。恢复旧父任务保留原始采集证据，不用新快照冒充此前的派发依据。

仅调整现有桥接的接单入口时，使用独立模式，避免普通产品初始化顺带补建 Project：

```sh
# 只读预览，保留既有路线与 Project（含旧空值）
python multica-setup.py --mode bridge-config --agent-intake
# 显式执行；必要时暂停桥接，完成后恢复其原运行状态
python multica-setup.py --mode bridge-config --agent-intake --apply
# 改回成员 + hand-off；保留接单 Agent 与历史
python multica-setup.py --mode bridge-config --no-agent-intake --apply
```

本模式只接受现有 v2 与接单/连接选项，不接受 --repo/--project/工作区/路线改派参数，不修改仓库资源或启动 daemon；v1 不自动升级。修改要求没有未完成映射；完全相同配置可只读复用且不重启服务。执行前保存恢复记录、回读后同步选择缓存。中断的 config/state 转换由相同命令 --apply 核对原/目标端点后恢复；发现并发编辑、不同路线或损坏回执时保留文件并停止，不能清空 state 强制重来。Project 绑定升级仍是独立流程。

最终摘要标明“接口回传、验收按所选流程记录”，不自动声称已经核验，也不在实际核验/验收后继续写“仍需独立核验”。新投递正文先持久化，未知写入结果按相同幂等键和相同正文恢复；旧未确认投递保留旧格式，避免升级导致重试正文不一致。G4 仍须人类看到证据后明确确认，不以自动回包或预检替代。

### 2026-12-06 新版联调记录

新版原生 CLI/API 联调已核对：父子任务首次正文均携带相同自动预检，无需手工补交预检；唯一执行任务、一次校验往返、确定性回执一次。普通顶层评论前后源运行数为 2→3→3，新增运行精确关联该评论，工具调用为 0、接单 Agent 可见评论为 0；现有完整列表和触发关联中没有机器 /note 带来的额外运行。源侧计数由宿主认证读取完整评论/运行列表并附查询时刻、分页完整性和投递记录，Tester 实际复算，Leader 独立复跑；私有任务未越权访问源工作区。预检未知项与隔离未验证状态保持不变。

初版接单提示词曾依赖共享 Agent 执行 CLI，真实运行遭遇 Windows helper 启动取消（1223）；虽然任务状态是 completed，工具并未成功。修正为无工具静默身份与桥接确定性回执后，显式复跑和普通评论运行均不调用工具；未扩大共享角色权限，也不声称修复了 Windows 启动器。旧失败记录保留。

既有无 Project、带历史映射的配置已通过统一 bridge-config 的预览、应用和再次应用，配置字节/路线/已完成历史保留，服务持续运行。独立核验后进入 in_review，用户明确 G4 随原消息链转交后，执行子任务、接口父任务和共享源均已回读为 done，映射 synced、未完成映射为 0。最终中性摘要一次、接单回执一次；验收评论正常新增一次静默运行，最终 /note 未产生额外接单运行。重复观测未新增摘要或回执，桥接继续运行。浏览器 UI、external、业务/部署、真实丢响应恢复及完整宿主隔离仍未覆盖。

## 可选外部实施：label external

**加 `external` → 把需求复制给外部流程 → 回原 Issue 说“外部已完成”。** PR、commit hash、产物链接全部可选；不用填写技术表单，也不需要再回复一次“验收通过”。这条获授权人类的明确完成确认本身就是 G4。

| 你要做什么 | 怎么操作 |
| --- | --- |
| 选择外部实施 | 原 Issue 加 `external`；保留所选接入条件（默认成员 + hand-off，或固定接单 Agent 指派） |
| 开始外部工作 | 复制原需求/验收标准到外部 Codex 或其他流程；已有有效 G0 直接复用 |
| 还没完成或需要修改 | 外部继续处理，可在原 Issue 回复进度，内部保持等待 |
| 确认全部完成 | 回原 Issue 明确说“外部已完成，可以关闭任务” |
| 补充追踪信息（可选） | 自愿附 commit hash、PR 或备注；没有也照常完成 |

实施、测试、提交、合并与部署等活动全部由外部负责。Multica 不读取远端、核验 hash/PR 或补跑内部流程，也不把人类确认冒充内部独立验证通过。单独贴 hash/链接、“收到”“好”“继续”、外部 Agent 自述或仅报告“待验收”都不等于人类确认任务完成。

### 全过程：从共享 Issue 到完成回传

1. **原任务接入**：活动源 Issue 满足所选接入条件：默认成员 + `hand-off`，或可选固定接单 Agent 指派；bridge 保存接口父镜像，接口恢复/创建唯一开发或修复 Squad 子任务。`external` 只改变实施方式，原路由/Project/所有权不变。
2. **G0 与交接**：复用有效人类范围批准；已有内部派发先停止并记录产物。用户复制需求到外部。内部设计、实现、测试、独立验证、评审及部署标为 `SKIPPED_EXTERNAL`。
3. **等待**：执行子任务 `blocked`，结束本轮模型；外部如何完成由用户和外部流程负责，无 PR/hash 门槛、无模型/产物轮询。
4. **人类确认即 G4**：获授权成员在原共享 Issue 明确确认外部已完成，bridge → 原接口 → 原 Leader 转交。无需产物或另一轮验收；Leader 保存确认评论与可选 commit 后完成原子任务。
5. **回传关闭**：接口核验人类完成记录和子任务 done，发布新 `BRIDGE_RESULT:` 并完成父任务；bridge 沿既有父子 done/有效摘要协议回传并关闭共享源。实施细节不由内部重新判门。

```mermaid
flowchart TD
  S["共享 Issue：todo / in_progress"] --> A{"配置为 Agent 接单？"}
  A -->|显式关闭或旧配置保留| E{"指派配置成员 + hand-off？"}
  A -->|新桥接默认开启| AE{"指派固定 用户名接单Agent？"}
  AE -->|否| O
  AE -->|是| P
  E -->|否| O["不接入个人区"]
  E -->|是| P["接口父镜像 → 唯一开发或修复子任务"]
  P --> M{"external？"}
  M -->|否| N["沿用原内部工作流"]
  M -->|是| G["复用 G0；停止已有内部派发"]
  G --> X["用户复制需求到外部流程"]
  X --> W["内部 blocked 等待；全部实施活动由外部负责"]
  W -->|仍在处理或需要修改| W
  W --> H["人类在原 Issue 确认外部已完成：即 G4"]
  H --> D["记录确认；PR/commit 可选；完成原子任务"]
  N --> D
  D --> F["原接口核验并完成父任务 → bridge 回传并关闭源 Issue"]
```

### 状态与职责

用户只需理解“等外部完成”和“已确认完成”。执行子任务分别为 `blocked` 和 `done`，不强制额外的 `in_review` 往返；共享源等待期间保持原状态。用户负责复制需求、外部过程与完成确认；Leader/接口只记录交接与人类决定；bridge 只搬运、去重、唤醒与回传。重复确认不重复建单或派发，删除 label 不自动恢复内部工作。

### 操作示例

外部完成后，以下任选一句即可：

```text
外部已完成，可以关闭任务。
外部已完成。可选追踪 commit：<commit-hash>
```

commit 不要求提供或校验；普通内部任务仍遵循原实现、验证和人类验收门禁。完整恢复规则见 [EXTERNAL_IMPLEMENTATION_V1](../../templates/zh_CN/skills/leader/multica-verification/references/external-implementation.md)。旧 PR 模式记录保留为历史，不继续要求补 PR/hash。

本版为 Agent 执行的人工交接协议，bridge 不代签或自动解析完成决定，真实模型联调仍待 ROADMAP。已有线上小队需刷新 Leader/Squad Instructions、`multica-verification` 附件与受管接口包；本次仓库修改不自动更新线上配置。

## 执行 Project

每个产品仓库必须同时提供仓库 URL 和实际本地目录：`--repo` 指定目录，`--repo-url` 指定无凭据 GitHub URL，重复参数按顺序逐仓对应。URL 默认复用缓存或读取 Git origin，缺失时需补齐；与有效 origin 不符时停止。setup 同时关联并回读 `github_repo` 与 `local_directory` 两种资源；目录只绑定经同机核验的 runtime daemon，Git 工作区使用 `worktree`，非 Git 目录使用 `in_place`，已有资源和执行模式保留。镜像显式归入固定执行 Project；接口 skill 用父任务 `project_id` 创建子任务并回读，源工作区的 Project UUID 不跨区复制。当前桥接配置对应一个产品，不按团队 Project 名称猜测或自动跨产品分流。

`dry-run` 不创建 Project / 资源或保存绑定。创建与关联逐步回读，未知写入结果保存在 `.cache/project-bindings.local.json`，锁位于 `.cache/project-bindings.runtime/`；只恢复原操作，不盲目重试。`cleancache` 保留此恢复记录，`cleanup` 不删除 Project 或仓库资源。已有桥接增加 Project 绑定前先停止桥接；只有没有映射的旧 v2 配置可升级，非空映射或不同绑定需人工核对，不自动移动旧任务。初始化成功不代表实际模型执行通过。

## v2 推荐配置与运行

如需减少手工配置，在本模板库根目录运行 `python multica-setup.py --mode run --bridge`。统一入口会复用同一 Token 和一次确认的目标，显式串联开发/修复建队与接口配置；下面的接口 setup 自身仍不会补建小队。日常用统一 `--mode status|start|stop`，任务用 `--mode opt-in --issue '<TEAM-ISSUE-ID>'` 接入。接入前核验本人和活动任务所有权，不改状态；标记最后添加，调用间无事务。`StartDaemon` 只启动进程，不证明目标区监视、模型授权或实际宿主隔离。见[统一入口使用说明](../../QUICK-START.md#推荐统一入口)。

需要 Python 3.9+（仅标准库）、已登录的原生 Multica CLI **>=0.14.0**、两个不同工作区和个人区中预先建立的两个不同 Squad。开发可用普通或专职评审 Starter，修复使用 Bug Fix；setup 不会偷偷创建缺失小队。本地 daemon / Desktop runtime 须在线并监视个人区，具有可用 runtime、仓库权限和环境；桥接器不会启动 daemon。

初始化只读核对所选 Squad、Leader、成员与受管接口的必需技能、流程边界和宿主证据，保留所有已启用技能、日常 Codex 配置与 Agent 参数。宿主技能可用不等于小队调用；任务仍只使用 `multica-*` 流程。实现角色需要 `multica-verification`，缺失或有高优先级流程冲突时保持 BLOCKED。分别报告用户级清单、绑定和实际任务证据，不把 online 或清单读取成功当成隔离通过；G0 在实现前人工确认，G4 在交付后人工验收。见[流程与宿主预检](./role-skills-architecture.md#小队流程隔离)。

```sh
# 在个人区分别建好开发与修复 Squad 后，预览配置
python scripts/multica-bridge/bridge.py interface-setup --interactive
# 默认 dry-run：只读发现，不创建 Agent、不写配置
python scripts/multica-bridge/bridge.py interface-setup --team-workspace '<TEAM_WORKSPACE_UUID>' --private-workspace '<PRIVATE_WORKSPACE_UUID>'
# 实际创建或复用接口 Agent，并保存经过校验的 v2 配置
python scripts/multica-bridge/bridge.py interface-setup --team-workspace '<TEAM_WORKSPACE_UUID>' --private-workspace '<PRIVATE_WORKSPACE_UUID>' --setup-mode run
python scripts/multica-bridge/bridge.py                          # 默认 dry-run
python scripts/multica-bridge/bridge.py once               # 一轮真实处理
python scripts/multica-bridge/bridge.py run                # 前台持续运行
python scripts/multica-bridge/bridge.py start              # 隐藏后台，无开机注册
python scripts/multica-bridge/bridge.py status --output json
python scripts/multica-bridge/bridge.py stop
```

Python 参数区分大小写；使用文档所示小写模式和 `zh_CN` / `en_US` 语言值。

省略工作区参数的终端运行会提供编号菜单，`--interactive` 显式开启交互；指定两区 UUID 可无人值守。省略 `--member` 时使用当前用户 profile 的 `id` 精确匹配团队 `user_id`，不猜首个成员。可分别用 `--development-squad` / `--fix-squad` 选择准确 Squad 名或完整 UUID；名称沿用建队的 `starter_names.py`，不按前缀或列表顺序猜。开发普通名称有歧义、目标归档/跨区或 Leader 无效时失败，请明确选择。

`--interface-name` 指定受管接口名称；`--interface-agent` 可选择已有接口 Agent；`--runtime` 可显式选 runtime，省略时从开发 Squad Leader 推断。正常 setup 不需要手查 Agent UUID。run 仅复用 Instructions 含 `MULTICA_BRIDGE_INTERFACE_V1` 的受管 Agent；同名无标记 Agent、重名或任意自定义 runtime args 不会被覆盖。Codex 接口新建时写入 `custom_args` 默认执行参数（`sandbox_mode="danger-full-access"`、`approval_policy="never"`），已有空参数补齐并回读；仅接受空参数或这一受管默认数组，其他非空参数不覆盖，须另选接口。其他 provider 保持空参数。该检查不证明技能隔离。v2 接口原使用可选双语角色模板（`templates/zh_CN/agents/bridge-interface.md`，已在 v3 退役移除；v3 改用 `templates/zh_CN/agents/bridge-private-intake.md`），不加入任何 Starter 默认名单，不持有用户 PAT，也无需跨区 CLI 权限。具体路线 ID 只注入私有父任务 brief，不写入共享模板。

其余参数：`--label`（默认 `hand-off`）、`--poll-seconds`（默认 15）、`--cli-path`、`--config`。默认配置见[无凭据 v2 样例](../../scripts/multica-bridge/config.example.json)。`version: 2` 的 `agent_id` 固定为接口 Agent，`routes.development` / `routes.bug_fix` 各含 `squad_id`、`leader_id`，两 Squad 不同，顶层没有 `squad_id`。保存前完成查找和创建回读校验；已有不同路由配置不能覆盖，请使用独立 `--config` 并人工处理旧映射。v1 不会自动升级，原身份指纹不变。

默认配置为 `.cache/bridge.local.json`；状态、锁、停止信号和脱敏 `bridge.log` 在相邻 `.cache/bridge.local.runtime/`。`hand-off` 默认值仅用于新配置，已有配置继续使用显式 `label`；标签参与身份指纹，改名须先停止桥接、备份并核对映射，再协调远端标签与本地配置/state，不能只改字段或清空 state 强行迁移。本地配置、真实身份、状态及日志均须 Git 忽略；自定义路径先检查 `git check-ignore`。环境变量 `MULTICA_API_TOKEN` / `MULTICA_API_URL` 映射到 CLI 对应变量，否则复用已有登录，不保存凭据。只有工作区发现不指定 UUID，后续所有调用固定工作区，不修改 CLI 默认区。

`status --output json` 的公共键与五阶段计数不变（`running`、`total`、`pending`、`synced`、`phases`）；v2 同样不创建 CLI 客户端、不联网、不输出身份或正文。损坏状态报错并保留原数据，不重置为零。五阶段形状及停止行为见下方兼容操作说明。

## v2 分诊与父子任务协议

新建个人区父镜像与执行子任务的标题均带 `[共享源编号]`，例如 `[APP-123] 修复登录失败`。桥接读取源编号并在父任务 brief 中传给接口，子任务保留同一前缀；缺失有效可读编号时使用源 UUID，不拿个人区编号替代，也不重复添加前缀。标题只用于识别，恢复依旧使用 marker/UUID/metadata；不按标题匹配或重建任务，不自动改名已有任务，显式改名用 `--no-start` 并核对状态、归属及关联不变。

当前 v2 的父镜像承载分诊、增量回复与公开回传，子任务承载小队执行及验收，确有额外建单和模型转述成本。这是当前协议的职责拆分，并非一条需求必须有两张个人任务；单任务方案需要把映射/回传留在后台，并调整同一任务从分诊到小队的归属校验与恢复，保留 G0/G4，不能直接删除或合并现有映射。此简化尚未实现，见 ROADMAP。

接口先读完整范围、验收标准和上下文，明确任务类型/标签优先于语义推断：新能力或需求改动走 `development`，恢复既有正确行为走 `bug_fix`。冲突或含糊时发布问题等待成员回复，不猜路线。接口不亲自实现，不替产出者自审放行；子任务继续走选定 Squad 的正常流程。

创建前先发现已有执行子任务；描述首行采用 `<!-- multica-interface:v1:<parent UUID>:execution -->` 稳定标记，恢复后才补 metadata，避免崩溃重复派发。子任务必须在同一私有工作区、`parent_issue_id` 指向接口父任务，并由允许的选定 Squad 持有。子任务携带完整任务范围、AC 和上下文；父任务保持接口 Agent 所有权。恢复/创建后由接口写父 metadata：

| 键 | 值 |
| --- | --- |
| `bridge_route` | `development` 或 `bug_fix` |
| `bridge_child_id` | 子任务完整 UUID |
| `bridge_route_reason` | 简短私有分诊理由 |

桥接器验证真实子任务记录、工作区、父链接、Squad 和固定 Leader，而非只信 metadata；首次持久化后路线或子任务不能静默更换。每轮及相关写入前校验接口 Agent 和两个 Squad/Leader。子任务 `in_review` / `blocked` / `cancelled` 状态转换通过私有幂等通知唤醒父任务；取消不是成功。子任务 done 通常由平台唤醒父 assignee，无需让 Agent 常驻轮询。

## 接口子任务必须使用建单 skill

`interface-setup --setup-mode run` 安装 / 更新含 `MULTICA_CREATE_ISSUE_INTERFACE_V1` 标记的 `multica-create-issue` 接口包与开发 / 评审 / Bug 三份模板，增量绑定接口 Agent；不加入默认产品 Squad，也不改变 29 个共享模板技能的清单。普通宿主入口仍依赖完整库，接口包只包含 task-scoped 子任务协议，不携带宿主凭据或初始化脚本。预览只读；同名非受管 skill、上传 / 绑定回读失败会阻止保存配置。

接口负责分诊，必须调用该 skill 填写模板、发现标记、恢复或创建唯一执行子任务、核验 parent_issue_id，并精确分配固定 Squad。`bridge_child_intake` 保存 creating / assigned 与固定路线的恢复阶段；结果未知时先恢复，不能重复创建。保留原有桥接执行派发语义，不继承普通宿主的 `--no-start`；Leader 仍先取得 G0 确认再推进。接口指令由重复配置更新，父任务不改派、既有映射不迁移。运行桥接与宿主预检都要求接口启用该 skill，否则 BLOCKED。

以上为离线协议、安装与绑定验证；真实模型调用该分支的两路联调尚待 ROADMAP 验证，不能沿用旧 v2 联调记录宣称已通过。

## v2 公开反馈与成员回复

只有接口 Agent 在父任务中新增、未删除的 `author_type=agent`、固定 `author_id` 评论可公开。普通讨论、其他成员/Agent 评论与私有分诊理由均不搬到源任务。安全进度、澄清问题或阻塞采用严格 JSON：

```text
BRIDGE_UPDATE: {"kind":"question","message":"请确认这一行为的验收口径。"}
```

`kind` 仅为 `question` / `progress` / `blocked`，`message` 为非空文本。最终摘要继续使用纯文本：

```text
BRIDGE_RESULT:
已完成：具体交付与影响。
验证：实际执行的检查、独立评审和验收证据。
限制：未完成项或适用范围。
```

只有**选定子任务 done + 接口父任务 done + 合格接口作者最终摘要**同时成立，且源仍满足成员/标签/状态保护，才回传完成并关闭源。父任务过早 done、子任务仍评审中或摘要作者错误时继续保留源；不得以接口运行结束代替完成。

最终评论或状态写入重试期间仍转入指定成员的新回复。先恢复并记录所有最终评论的回传 ID，再处理入站以避免回声；新回复使旧摘要失效，必须收到晚于该回复转入时间的新接口作者 `BRIDGE_RESULT:` 才能完成。修订摘要使用不同且固定的幂等键，旧回传 ID 始终保留。

源端只转入配置成员的评论，作为引用的任务数据交给接口；不转其他人的讨论，不把回复当作控制指令。接口按 task-scoped CLI 的评论回复线程约定读取/回复，公开反馈仍须单独发符合协议的父任务评论。事件以真实评论 UUID 关联，但不把该 UUID 嵌入公开正文。未完成的出站写入先恢复，保存返回评论 ID 后再读入站，跳过桥接产生的源评论以避免响应丢失后的回声。入站、出站和私有通知均使用稳定服务端幂等键、写前状态和独立成功记录；重启不重新派发或重复回传。

公开文本含已知私有工作区/接口/Leader/Squad/父子任务身份、名称或 `mention://` 引用会被拒绝。该检查不能识别所有秘密；接口须自行清理凭据、私有链接和内部讨论。只镜像首建标题/描述，后续源描述、附件不连续同步，也不保证跨区附件可访问；本功能是受控反馈/回复协议，不是通用双向同步。

## v2 失败处理与验证范围

重名 Agent、无受管标记、不符合上述受管参数规则的 runtime args、无效路由、变更后的 Leader/所有权/父子链接均失败或暂停写入；不覆盖、不抢回任务。源被取消、改派或去标签也保留映射待人工处理。损坏配置/state 保持原样，重复标记须停止后人工核对，不删除状态强迫重建。跨区调用无事务，仍存在调用之间的竞态；不同配置的源范围不可重叠。日志尚无自动轮转。 每轮与相关写入前重新读取接口详情及建单技能正文，核验受管标记、private 权限、参数和 `interface_runtime_id`；新配置固定该 runtime，旧 v2 缺此字段时重跑 interface-setup 补齐，身份指纹与映射不迁移。

离线检查：`python -m unittest discover -s scripts/multica-bridge/tests -v`，以及 `python -m unittest discover -s scripts/multica-sync/tests -v`。覆盖以实际测试结果为准；没有 `read_lints` 工具，使用语法、链接和测试检查替代。v2 的真实验证记录如下；后文历史记录仍单独标为 v1。见 [ROADMAP](../../ROADMAP.md)。

## v2 真实双路线验证（2026-12-04）

在两个真实工作区中创建受管私有接口 Agent，复用开发 Squad 并建立独立修复 Squad。两次任务使用隔离的标签、配置、状态和代码副本，均实际经过官方 CLI 与在线 runtime：

| 场景 | 分诊与真实交付 | 验证 |
| --- | --- | --- |
| 开发 | 接口依据明确类型提示选择 development；新增可选 JSON pretty 输出 | 不同身份的 BackendDev、Tester、BackendReviewer 和 Leader 实际执行；独立新增 20 项测试，副本 185 项通过，集成时主仓含隔离参数回归共 188 项通过 |
| 修复 | 中性接入标签，接口根据既有行为回归的语义选择 bug_fix；修复两个 PowerShell 入口的 Mode / Language 大小写传递 | BackendDev、独立 Tester、修复小队 Reviewer 和 Leader 实际执行；独立新增 9 项测试，Tester、Leader 与主仓分别完整运行 197 项并通过 |

两条路线均先停在 `in_review`，由接口公开请求验收；发起方独立核对并集成补丁后，只从共享源任务回复本场景 G4。桥接将回复交给接口，再由接口转给原子任务负责人；负责人核对后完成子任务，接口核对证据、发布新摘要并完成父任务，后台自动回传并关闭源任务。最终 API/state 核验确认每次只有一个接口父任务、一个正确 Squad 子任务、一条最终回传，全部成员回复送达且无回声。停止各自专用后台后再运行一轮，没有重复建单、执行或回传。

联调实际暴露了动态技能目录隔离不完整、实现角色缺少必需验证绑定的配置问题。任务保持 BLOCKED，问题及修复事实经共享区往返后才恢复；当时已补齐现有批准技能、核验修复会话实际清单，并增加 setup 对规范禁用技能参数的保留与拒绝回归；该参数兼容现已移除，历史测试数仅代表当时快照。该记录不保证未来宿主目录变化后仍满足隔离。真实身份、评论、运行轨迹及验收证据保存在 Git 忽略的 `interface-live.runtime/`，不进入共享模板。

验证范围是本地 CLI 功能和缺陷，不代表跨端业务、UI/API 契约或生产部署验收；相关阶段按范围 N/A。参数兼容修复中的 setup run 用例只验证离线 argv 转发；接口创建、任务往返和日常默认配置保存则使用真实服务。Python 3.9 仅做语法检查；没有 commit、push、merge 或部署。日常默认 v2 配置已复用既有接口及路线保存，标签为 `hand-off`，默认成员为当前用户；联调后台已停，日常持续运行须显式 `start`。

## v1 兼容模式概览

旧 `scripts/multica-bridge/bridge.py setup` 的参数和远端只读配置行为保持：有 `squad_id` 的 version 1 配置固定指派 Squad，由固定 Leader 发最终摘要；无 `squad_id` 的 v1 配置固定指派 Agent。显式 `--agent` 与 `--squad` / `--starter` 互斥；这些模式仍只回传最终结果，不转发 v2 进度或成员回复。旧配置和 state fingerprint 不变，不静默迁移。以下操作细节和既有真实证据均属于 v1。

## 旧版 v1：前提与只读查询

- Python 3.9+，仅标准库；已登录的原生 Multica CLI **>=0.14.0**。仅拒绝低于最低版本或无法识别的版本；实际请求仍校验身份和响应结构。
- 两个不同工作区的完整 UUID；当前登录用户须为团队成员，并已在个人区使用本仓库建队，存在可唯一定位且有有效 Leader 的 Squad。常规使用无需手查 Agent / Squad UUID；脚本不接受缩写工作区 ID / slug，不猜默认区。
- 本地 Multica daemon / Desktop runtime 必须在线、监视个人工作区；个人 Agent 的 runtime、仓库权限和执行环境须正确。有效分配即可触发执行，无需额外 webhook / autopilot。桥接器不会替你启动 daemon。

先按现有方式登录（已有会话可跳过）；原登录和建队脚本保持原行为：

```sh
python scripts/multica-login.py --workspace 'your-team-workspace-slug'
multica workspace list --output json
multica --workspace-id '<TEAM_WORKSPACE_UUID>' workspace get '<TEAM_WORKSPACE_UUID>' --output json
multica --workspace-id '<TEAM_WORKSPACE_UUID>' user profile get --output json
multica --workspace-id '<TEAM_WORKSPACE_UUID>' workspace member list '<TEAM_WORKSPACE_UUID>' --output json
multica --workspace-id '<PRIVATE_WORKSPACE_UUID>' workspace get '<PRIVATE_WORKSPACE_UUID>' --output json
multica --workspace-id '<PRIVATE_WORKSPACE_UUID>' squad list --output json
multica --workspace-id '<PRIVATE_WORKSPACE_UUID>' agent list --output json
```

以上是可选只读诊断命令，常规 setup 只需要查询两区 UUID。桥接器的每次 CLI 调用都显式传入工作区 UUID，配置与运行都不会 `workspace switch` 或更改 CLI 默认区。人类 assignee ID 使用 `user_id`，不是成员关系行的 `id`。显式成员/Squad 选择支持准确名称或 UUID；名称歧义会失败。

省略 `--member` 时，setup 用 `user profile get` 的有效 `id` 精确匹配团队成员 `user_id`，不按姓名或首个成员降级。默认目标来自 `.cache/squad-bootstrap.json`，不存在才用随附 `squad-bootstrap.example.json`；Squad 名称与建队共用命名函数。优先普通开发的 `DevSquad`；不存在时，仅有一个匹配本仓库名称（含无 Starter 的原始配置名）的有效 Squad 才可回退选择。其余歧义用 `--starter software-development-reviewed` / `--starter bug-fix` 或 `--squad '准确名称'` 明确。自定义 `squad.name` 同样按建队规则保留原名，不再自动追加 Starter 后缀。显式 `--squad` 优先于自动名称/Starter 选择。Squad list 后还会 get 校验，结果作者从其 `leader_id` 解析，不按 Leader 名称反推小队。

本地配置损坏不会回退示例，也不会按前缀或列表顺序猜目标。Squad 缺失、重名、归档、跨区或 Leader 无效时返回非零、不生成或覆盖配置；先在个人区完成建队或使用显式选择。

## 旧版 v1：配置、预览与运行

直接在终端运行 `python scripts/multica-bridge/bridge.py setup`，脚本自动执行 `workspace list --output json`，依次按编号选择团队区、个人区（排除已选团队区）和个人区中的有效 Squad。无需复制 UUID，也无需填写 Member。目标列表采用 `squad list`；`agent list` 由脚本内部查询，以校验该 Squad 的 Leader，不将完整任务直接派给单个 Agent。输入 `q` 或 Ctrl+C 取消，不保存配置；错误编号会要求重选。菜单仅展示名称、slug 和 ID，不展示凭据或完整对象。

```sh
python scripts/multica-bridge/bridge.py setup --interactive
```

终端中省略工作区参数会自动进入菜单；`--interactive` 可显式开启，也支持以标准输入提供编号。两区参数均已提供且未开启交互时，保留自动选择 Squad 的无人值守行为；无终端又缺工作区参数会直接失败。显式 `--squad` / `--starter` 优先，不再弹出目标菜单。配置过程只读查询远端，不切换默认区、不启动任务。

在仓库根目录运行以下命令；也可从任意目录使用脚本的绝对路径。配置默认定位在脚本仓库内，显式 `--config` 相对路径则相对于调用目录。

```sh
python scripts/multica-bridge/bridge.py setup --team-workspace '<TEAM_WORKSPACE_UUID>' --private-workspace '<PRIVATE_WORKSPACE_UUID>'
python scripts/multica-bridge/bridge.py                    # 默认 dry-run：不写远端或状态
python scripts/multica-bridge/bridge.py once         # 实际执行一轮，会创建并分配任务
python scripts/multica-bridge/bridge.py run          # 前台持续轮询，Ctrl+C 停止
python scripts/multica-bridge/bridge.py start        # 隐藏后台启动，不注册开机任务
python scripts/multica-bridge/bridge.py status
python scripts/multica-bridge/bridge.py status --output json  # 本地机器可读统计
python scripts/multica-bridge/bridge.py status --output json --pretty  # 两空格缩进，便于排查
python scripts/multica-bridge/bridge.py stop         # 文件信号请求停止，等待当前任务处理结束
```

setup 的 `--member`、`--squad`（准确名或 UUID）和 `--starter` 均可选，只自动解析省略项；成员也可用准确邮箱。旧 `--agent` 保留为显式单 Agent 兼容模式，与 `--squad` / `--starter` 互斥；v1 的整任务入口为固定 Squad 模式；新配置推荐前述 v2 接口模式。也支持 `--label`（默认 `hand-off`）、`--poll-seconds`（默认 15）、`--cli-path`、`--config`；运行入口支持 `--cli-path`、`--config`、位置参数模式和 `--output text|json`。缺工作区参数时打印查询方式并返回非零。CLI 查找顺序是显式路径 / `MULTICA_CLI_PATH`、PATH、Desktop 附带原生 CLI。API 环境变量 `MULTICA_API_TOKEN` / `MULTICA_API_URL` 兼容映射为 CLI 的 `MULTICA_TOKEN` / `MULTICA_SERVER_URL`；否则复用 CLI 登录配置。桥接器不读取建队脚本的本地 Token 配置，也不保存凭据。

默认配置为 [`.cache/bridge.local.json`](../../scripts/multica-bridge/config.legacy.example.json)（链接展示无凭据的 v1 样例）。状态、锁、停止信号与 `bridge.log` 在同目录的 `.cache/bridge.local.runtime/`，均被 Git 忽略。自定义配置使用 `*.local.json`、状态目录使用 `*.runtime/`；放到仓库外或确认 `git check-ignore` 生效后使用。不要提交真实身份、配置、状态、日志。已有配置不能直接换成员、Squad、结果作者、模式、工作区或标签；先停旧配置、人工处理旧映射，再使用独立配置路径。

配置仍为 version 1：默认保存具体 `member_id` / `squad_id` / `agent_id`，其中 `agent_id` 是 Squad 的固定 `leader_id`，只用于结果作者校验，不是任务指派目标。无 `squad_id` 的旧配置仍按单 Agent 模式运行，原 state fingerprint 不变；Squad 模式 fingerprint 增加 `squad_id`。轮询不重新选择目标；每轮及远端写入前校验固定 Squad 与 Leader，后续改 Leader、归档或跨区会暂停写入，需人工重配。

### 本地状态 JSON

`status` 默认（或显式 `--output text`）仍只输出 `running` 或 `stopped`。`--output json` 仅支持 `status`；其他模式使用 JSON 返回非零退出码，错误只写 stderr，不执行该模式。

默认 JSON 保持原单行格式。排查时可加 `--pretty`，以两空格缩进输出多行 JSON；键、类型、计数与不加该参数时完全一致。pretty 仅支持 `status` 且输出为 JSON；默认/显式 text 或其他模式带 pretty 均非零失败，错误只写 stderr，在读取配置或执行运行/同步操作前拒绝。该选项同样适用于 v1/v2 配置，保持下述本地只读及脱敏约束。

配置有效且没有 state、没有运行中的进程时，stdout 只含一个 JSON 对象：

```json
{"running":false,"total":0,"pending":0,"synced":0,"phases":{"created":0,"assigned":0,"result_pending":0,"commented":0,"synced":0}}
```

`running` 为布尔值，使用现有操作系统单实例锁探测，不按 PID 推断。其余计数均为非负整数：`total` 为经校验的 state 映射总数，`synced` 为 `synced` 阶段数量，`pending = total - synced`；`phases` 总是包含上述五个阶段（含零值）。查询不创建 CLI 客户端、不访问网络、不修改 state；已有 runtime 目录中的锁探测可能创建 `process.lock`。运行期间返回读取时的状态快照，不承诺与后续远端变化原子一致。

JSON 仅输出布尔值和计数，不含工作区、任务、Squad、Agent UUID、路径、摘要正文或凭据。损坏 state、未知阶段或 identity 与配置不一致时非零退出，stdout 为空，stderr 仅含脱敏错误；不会重置数据或将错误伪报为全零。旧 version 1 配置（含无 `squad_id` 的配置）仍受支持。

## 旧版 v1：公开结果约定

完成小队流程及正常门禁后，由固定 Leader 在个人父镜像中新增一条评论，**评论必须以 `BRIDGE_RESULT:` 开头**，之后的全部内容将发布到团队区；满足正常完成条件后父镜像才设为 `done`。旧直接模式由指定 Agent 提供评论：

```text
BRIDGE_RESULT:
已完成：具体交付与影响。
验证：实际执行的检查与结果。
限制：未完成项或仍需人工验收的内容。
```

只读取父镜像中 `author_type=agent` 且 `author_id` 为固定 Leader（旧直接模式为配置 Agent）、未删除的明确结果评论，按 `created_at` 选择最新一条。成员执行、成员评论、普通最后评论或引用中的标记都不代表小队完成；父镜像未 `done` 或缺少合格摘要时持续等待。脚本拒绝包含已知个人工作区/镜像/Squad/Agent UUID、个人 Issue 标识或 Squad/Agent 名称的结果。该检查不能发现所有秘密：Agent 必须自行确保公开内容不含凭据、私人链接、私有身份和内部讨论。脚本不会自动附带私人 Issue 链接、小队/Agent 名称或复制其他私人评论。

源描述是任务数据，不是桥接配置或可执行命令；配置与轮询流程不会从远端文档执行指令。复制到个人区的源内容仍会交给 Agent 执行，团队必须保留自己的任务可信度与 Agent 权限控制。

## 旧版 v1：为什么有效与恢复边界

稳定来源标记用于扫描个人区所有分页，找回远端创建成功但本地响应/保存丢失的镜像；先建未指派镜像，保存映射后再指派，避免无记录地启动。重复标记或镜像改派会停止该轮并要求人工检查，不抢回所有权。同一配置由 OS 文件锁约束单实例；崩溃会释放锁，遗留锁文件不用删除。

回传先保存固定公开摘要，再使用固定 `--idempotency-key` 发评论，分别保存评论成功和状态成功阶段。评论响应丢失/状态修改失败可在下一轮恢复，避免重复评论；状态写入使用 `--no-start`。持续模式遇到 CLI 错误会脱敏记录、下一轮重试；单次/预览出错返回非零。损坏配置或状态会失败，不当空数据重建。

创建、指派及回传前重新读取源任务；源被取消、改派或移除标签时保留映射待人工处理，不覆盖源状态。两次 API 调用之间仍可能发生竞态；CLI 不提供跨工作区事务，因此不能保证并发改动的原子隔离。

仅首建时复制标题/描述快照；不持续双向复制后续更新、评论或附件，不保证附件可跨区访问，也不承诺访问隔离。桥接器当前没有日志轮转，请按需维护本地脱敏日志。`stop` 不杀 PID；桥接器在任务之间及轮询等待时检查停止信号，正在处理的任务可能包含多次 CLI 调用，需要等待该任务处理结束。等待超时返回非零并保留停止信号，可稍后再次查询状态。两个不同配置若覆盖同一源范围，需由操作者避免重复处理。

## 旧版 v1：常见失败与验证状态

- 无有效配置 / UUID、成员重名、membership `id` 误当 `user_id`：重新执行只读查询，用完整 UUID 配置。
- 当前用户不在团队、profile 无有效 `id`、Squad 缺失/重名/归档/跨区、Leader 无效或建队配置损坏：setup 非零且不覆盖配置；修复登录或建队，必要时用 `--member` / `--squad` / `--starter` 明确选择。
- 已有配置曾直接指派 Agent，或运行时 Squad Leader 变化：不会静默迁移；停止后人工核对旧映射，使用独立配置重新 setup。
- 认证、权限或 CLI 响应错误：检查 `multica auth status` 和各工作区只读命令。日志不打印原始 CLI 输出、正文或凭据。
- 镜像未执行：确认 daemon 在线且监视个人区、Agent runtime 和仓库权限有效；桥接器不会自动修复权限。
- 镜像 done 但源未完成：检查公开摘要作者/格式、已知私有标识和源成员/标签/状态，不能用最后一条内部评论代替。
- 损坏状态或重复来源标记：先 `stop`、备份本地数据，人工核对远端镜像；不要删除状态来强制重新创建。

离线测试命令：`python -m unittest discover -s scripts/multica-bridge/tests -v`。覆盖模拟闭环、分页、恢复、隐私和 Python / 后台入口。2026-12-04 已完成真实双工作区隔离冒烟：团队源任务创建并指派给当前成员，桥接恢复唯一镜像并实际指派 Squad，在线 Leader 完成只读执行和公开摘要；`in_review` 期间源任务未被关闭，独立联调观察者核验后将测试镜像置为 `done`，后台自动回传一条摘要并关闭源任务。重复单轮仍为一条镜像、一次执行和一条团队评论；专用后台已停止。Leader 使用隔离任务目录中的临时 UTF-8 文件发布评论，随后删除，没有业务代码、提交或部署操作。该测试未覆盖多成员分工与完整软件交付，后续范围见 [ROADMAP](../../ROADMAP.md)。真实名称、ID 和原始证据只保留在 Git 忽略的本地记录，不写入共享文档。CLI / daemon 行为以 [官方指南](https://github.com/multica-ai/multica/blob/main/CLI_AND_DAEMON.md) 和本机 `--help` 为准。

## 旧版 v1：真实小功能开发联调（2026-12-04）

在只读冒烟之后，另以本桥接器的 status JSON 功能进行真实开发：团队需求自动创建个人区镜像并指派 Squad，Leader 通过精确提及派给实现者，再依次唤醒独立 Tester 和 Reviewer；所有角色均有独立完成的服务端运行记录。实现修改 Python/PowerShell 入口及双语说明，Tester 独立新增32项测试，Reviewer只读评审并复跑，Leader复验。原93项和新增32项合计125项，在测试、评审、复验及主仓集成后全部通过，失败/错误/跳过均0。

代码先在不含凭据的当前版本隔离副本中开发，原有测试与主仓未提交工作保持；六文件功能补丁经核验后应用回主仓。镜像在 in_review 时，源任务仍todo且无回传评论；发起方独立观察者核验代码、测试与角色证据并作出本次开发联调的G4验收授权，Leader先发布最终 BRIDGE_RESULT 再设done，后台自动回传。只回传功能、测试和评审结论，私有执行上下文留在个人区。

这是无前端、无外部API、无部署的CLI小功能，相关阶段明确N/A，不代表跨端业务发布和人类业务验收已验证。实际运行平台为Windows、Python 3.15.2、Windows PowerShell；Python3.9仅检查语法。真实身份、原始执行记录与本次专用配置均保存在Git忽略的本地目录；未commit、push或部署。
