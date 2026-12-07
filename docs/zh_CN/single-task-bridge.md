# 共享工作区到个人区：单任务桥接

[English](../en_US/single-task-bridge.md) | 中文

每个共享 Issue 只创建一张个人区镜像执行任务，标题为 `[APP-123] 原任务标题`。后台保存映射、幂等投递和恢复记录；不再创建接口父镜像、执行子任务或 `BridgeInterface` 转述。
- **非 `external` 任务**：同步后先交给个人区接入 Agent（`PrivateIntake`），由它调用 `multica-create-issue` 镜像接入分支（`MULTICA_CREATE_ISSUE_MIRROR`）原位整理模板正文与固定路线，再把**同一张镜像 Issue** 派发给对应 Squad。
- **`external` 任务**：免除个人区模板整理，后台直接将镜像 Issue 派发给固定 Squad Leader，按人工外部交接推进。

没有旧协议兼容或迁移分支；旧任务、配置及证据保留为历史，新流程使用独立的新状态记录。

```mermaid
flowchart LR
  S["共享 Issue<br/>指派 用户名[机器名]接单"] --> B["后台桥接<br/>唯一映射、只读预检、创建个人区镜像"]
  B --> M{"external？"}
  M -->|否| PI["个人区接入 Agent<br/>调用 multica-create-issue 原位整理模板 → 派发固定小队"]
  M -->|是| E2["免建单整理<br/>直接分配固定小队"]
  PI --> G0["G0 默认确认（高风险/冲突/缺关键信息时人类批准）"]
  E2 --> G0
  G0 --> M2{"external？"}
  M2 -->|否| W["最少实现者与相关自测 → Leader 独立核验"]
  W --> G4["交付证据后人类 G4"]
  M2 -->|是| X["外部实施；内部 blocked"]
  X --> H["人类明确确认外部完成：G4"]
  G4 --> D["同一执行任务 done"]
  H --> D
  D --> C["桥接校验真实门禁引用<br/>一次回传；共享源 done"]
```

## 用户怎么操作

新桥接默认启用 Agent 接单，名称为 `用户名[机器名]接单`（profile.username 缺失回退 name，机器名读取本机 hostname）。将共享区 `todo` / `in_progress` Issue 指派给该 Agent 即接入，不需要 `hand-off`。首次外部实施先加 `external` 再指派；普通内部流程不加该标签。用户正常在共享源回复范围、问题和验收，不需要操作 CLI、复制内部表单或填写门禁 metadata。

个人区只需搜索共享编号，打开唯一执行任务。共享区和个人区仍有各自原生编号，标题前缀用于关联；后台身份和恢复依据是固定 UUID/marker，不按标题匹配。重复轮询不重复建单、指派或接单回执。

## 为什么更少环节

后台先建立完整源快照和任务绑定预检，在个人区生成唯一镜像 Issue：
- **非 `external` 任务**先交给个人区接入 Agent（`PrivateIntake`），调用随配置安装的 `multica-create-issue`（`MULTICA_CREATE_ISSUE_MIRROR`）原位整理模板、补充可测试验收条件并从配置的开发/修复路线中选择对应 Squad（已有 `bridge_route_hint` 或原生 Bug 类型时严格遵循），然后把同一张镜像派给固定小队。
- **`external` 任务**免除 `multica-create-issue` 模板整理，后台直接交给固定小队 Leader。中途加 `external` 时，若尚未派给小队，接入 Agent 也会立即跳过模板整理并转交固定小队。

这是配置化入口与模板整理，不替 Leader 判断实际能力或代替人类确认 G0/G4。范围或能力不匹配时明确 BLOCKED，不猜路由、抢占任务或创建第二张任务。共享接单 Agent 无工具静默，桥接新增公开消息统一使用评论 API 的 `suppress_agent_ids` 静默投递，正文不含 `/note`，不再经接口父镜像转述结果。

实现者在一次派发中完成简短计划、实施和相关自测；Leader 独立核验，只有真实依赖/风险才追加设计、Tester、Reviewer 或部署。显式 reviewed 和高风险所需独立门禁保留。安装名册只是能力池，不要求全员参加。复用已独立检查、同范围/环境的证据，变更后只补受影响部分。

## 正确性保留哪些约束

- **创建与恢复**：创建前持久化意图，成功后保存 UUID 再分配；丢失响应优先按唯一 marker 恢复。结果不明且找不到任务时阻断，不把空列表当作重新创建的许可。多匹配、归属/路线/Project/预检被改动均停止相关写入。
- **G0**：默认自动放行。Leader 不发常规范围确认、直接按既定范围推进，`g0_ref` 引用共享源 UUID。仅当遇到真实高风险改动（安全、计费/退款规则、数据删除、生产/保护分支）、范围冲突或关键信息缺失时，才暂停请人类确认并引用实际人类批准；Agent 不得自行伪造人类批准。
- **内部核验**：非 Leader 产出者的实际证据和 Leader 的独立核验报告均在同一任务，只有完整通过报告才以 `BRIDGE_VERIFIED: PASS` 开头；部分通过或待补报告不能用于放行。后台核对真实作者、小队成员身份及先后关系，不能自批。
- **G4**：Leader 在独立核验 PASS 后，对有代码变更的内部任务先将已验证提交推送到非保护分支并创建 PR / MR（禁止直接 push 保护分支或未经授权自动 merge），再发一次附 PR 链接的安全待验收摘要；桥接公开投递后，授权成员明确回复“验收通过，同意合入”或“验收通过，由我自行合入”（无代码任务回复“验收通过”即可）。后台验证实际成员回复和时间；自动回包、模糊应答或旧验收不能替代。新增成员意见后旧 G4 失效，必须重新验收。
- 明确选项回复按上下文识别：提问时用唯一编号列出互斥选项并明确允许回复编号；G0 选项写明获批的实施范围，G4 选项以「验收通过」起头并区分合入授权。授权成员回复 `1`、`选 1` 或编号加原选项摘录时，引用该真实回复与其之前最近一道固定 Leader 问题；G4 同时引用该问题为 `ready_ref`。不得凭裸编号、旧问题、条件回复或引用示例推断批准，也不重复索要已明确选择的同一确认。
- **完成回传**：获得人类合入授权后，Leader 先完成 PR 合入并核对远端结果（或确认由人类接管自行合入；严禁仅本地提交、未推远端/未建 PR 就标为 Done），再保存一次 `bridge_delivery` 门禁引用，发晚于最新成员回复的 `BRIDGE_RESULT:`（含 PR/合入结论）并完成同一任务。桥接同时核对 done、G0、独立证据、G4（内部任务达标自动放行，仅高风险/不确定或 `external` 分支要求人类 G4）和有效摘要才完成共享源。最终正文先持久化，再按固定幂等键投递，评论与状态各自恢复；取消不算成功。

`bridge_delivery` 由 Leader 内部记录，用户无需填写；它引用现有证据和批准，不另增评审环节。具体 JSON 与执行协议见 [single-task-protocol](../../scripts/multica-bridge/single-task-protocol.md)。只有固定 Leader 显式发布的公开协议消息可回传，普通实现/核验讨论、私有标识/链接、凭据和推理均不公开。

自动预检是清单、绑定、边界和可见指令证据，不是实际隔离或验收通过。UNOBSERVED、UNVERIFIED、execution_ready=false 保持原值；每个实际参与者仍检查必要能力和高优先级输入。真正缺证或冲突保持 BLOCKED，不禁用宿主技能或安装框架绕过。源需求正文在派发后被改动也会阻断，需显式核对范围，不能悄悄按旧要求完成。

## 外部实施

`external` 选择人工外部实施，同一任务内部 `blocked` 等待。保留 G0、路线和 Project，停止已有内部派发。用户复制需求给自己的外部流程，明确回复“外部已完成”即 G4；PR/hash/产物链接可选。内部实施/测试/独立核验/评审/部署为 `SKIPPED_EXTERNAL`，不冒充 PASS。该显式分支不索要内部产出/核验引用，不增加第二次验收；后台仍核验真实人类完成引用和原任务 done。删除标签不恢复内部执行。

## 配置与日常运行

普通初始化仍通过模板库根目录的统一入口：

```sh
python multica-setup.py --mode run --bridge
python multica-setup.py --mode status
python multica-setup.py --mode start --start-bridge
python multica-setup.py --mode stop
```

仅刷新已有桥接配置用 `--mode bridge-config`，默认预览，`--apply` 执行，不重复产品/Project 初始化。固定身份/路线存在映射时不允许修改。旧协议不自动导入；先保留其任务和本地历史，再显式配置新的，不删除历史任务或清空后冒充迁移成功。停止桥接不取消已派发任务，不停止 daemon。

旧单任务记录可能把 runtime ID 纳入身份指纹。设置流程仅在精确匹配原配置后、切换 runtime 前保存独立的稳定配置指纹，原身份仍用于远端绑定和回传去重；只读查询不写入。已经不匹配时不会自动重置，需要以可核验的原配置恢复，不能删除 `state.json` 绕过检查。

需要独立配置辅助时，先有开发/修复小队，再用原生 CLI 可验证的 selector：

```sh
python scripts/multica-bridge/bridge.py single-setup --team-workspace '<TEAM-UUID>' --private-workspace '<PRIVATE-UUID>' --development-squad '<DEV-NAME-OR-UUID>' --fix-squad '<FIX-NAME-OR-UUID>'
# 核对只读预览后，加 --setup-mode run；自动配置个人区镜像接入 Agent 与 multica-create-issue，无父镜像或子任务
```

配置、完整原始证据、真实工作区/任务标识和恢复状态只放 Git 忽略的 `.cache/`。验证范围和未完成场景见 [ROADMAP](../../ROADMAP.md)；模板或离线回归不代表真实业务交付或完整宿主隔离通过。
