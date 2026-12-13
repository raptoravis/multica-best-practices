# Software Development (Reviewed) 全流程图

采用[推进契约](../../templates/zh_CN/skills/leader/multica-verification/references/progress-contract.md)试点：一个恢复点保留下一动作、Owner、就绪条件和原截止；先排除重复触发，只读增量，优先 Multica 原生通知 / 条件等待。10 倍目标分别度量无效运行和重复上下文，未实测不宣称收益，不改变门禁。

> **演示用** — 主文讲**交付物驱动裁剪**与 **Leader 编排**；[`software-development-reviewed`](../../templates/zh_CN/squad/software-development-reviewed/squad.md) 的 S0–S6 / Skill 细节见 **附录 A**。  
> 配套：[`gates-and-evidence.md`](gates-and-evidence.md) · [`cicd-and-test-pipeline.md`](cicd-and-test-pipeline.md) · [`artifact-conventions.md`](artifact-conventions.md)

---

## 默认开发 / 修复短流程

### 先确认路径，再执行决定

首次派发前建立按真实入口、方法 / 关键请求头和持久状态映射的矩阵，并核对固定版本、依赖、普通页面、API 与应用实际登录态；失败后的补传 / 清理必须通过产品真正会发出的请求证明，不能用额外的可变请求替代只读重开。环境修复、夹具、真实验收和付费请求分别记账，按[验收闭环](../../templates/zh_CN/skills/leader/multica-verification/references/acceptance-continuation.md)复用证据及执行修复族预算。

技术 FAIL / 待验、人工接受 / 关闭、逐操作授权和真实交付分列。用户在知悉剩余风险后明确批准当前版本提交推送合并，执行获准交付及真实远端硬门禁，保留原 FAIL；明确要求 Done 时回写读回，不再用相同 G2 结论或旧返修预算要求重复批准。正常完成单一路由，独立监督优先故障 / 一次性超时兜底，控制回执也计预算；纯回执或旧 BLOCKED 不得重开终态任务。

### 验收失败后的自动接续

验收闭环由 Leader 持续负责：在既有范围与授权内，逐项维护真实证据、缺口、Owner 与下一步。明确 FAIL 自动交原作者；跨层新根因交最小合适实现者，核实交接已入队 / 已覆盖或实际运行，保留结果通知与接续责任，不以“需要修复”的总结代替派发。有客观进展的技术修复继续推进；只有真实高风险、范围冲突、无法自动补齐的必要输入、同一缺口无进展超限或证据矛盾才升级。reviewed 保留自身 Required 门禁和明确升级阈值。具体按 `multica-verification` 执行。

验收前置优先自主补齐：在同账号和既有授权内核实产品入口、创建或复用正确类型的私有隔离数据，并确认目标能力可用；不得把可自行获取的草稿链接交给用户准备。付费前核算数据准备与全部场景预算，记录稳定请求身份并对账，结果不明先读回。夹具、真实执行、真实历史恢复和普通接口读回分别记证据，修复后只重验受影响部分，不能用旁路缓存、辅助替换或单次余额 GET 宣称整体验收通过。

### 交付阻断与完成去重

交付接续与收尾：部署门禁失败先取原始日志、复现父基线并核对最新目标分支，已有可验证修复时复用新部署，不重复派修；可在授权内修复的阻断实际交接返修。失去进展由已有权限的上层监督者核实并保存恢复点后接管，不凭在线状态或日志时间判定仍在执行。完成回写先核对终态与触发来源，避免结果回执重新启动交付；最后回读状态、证据、活动运行、等待及自建服务清理。具体按 `multica-verification` 的部署接续规则执行。

### 长任务止损与恢复

控制面断连恢复：Multica CLI 超时 / 连接失败只表示检查未完成，不证明技能缺失或权限被拒。先保存失败命令、时间、脱敏错误和下一步；在当前任务身份下最多做两次最小只读探测，区分网络故障与明确的认证 / 权限 / 配额错误，不改 Token、代理、权限或任务身份。写入结果未知时先回读工单、运行、评论与既有等待；同一逻辑写入复用原幂等键，已有活动 / 已完成的交接不重复派发。连接恢复后核实缺口并自动续行，不重新索要继续确认。暂时故障仍未恢复时，由 Leader 按当前平台技能登记并回读一个恢复周期（每 5 分钟一次、含截止探测最多 3 次，首次故障起 15 分钟绝对截止，不因重跑延长）。周期规则过期可能静默停止，不能代替截止处理；若平台不支持周期超时唤醒，另登记同一绝对截止时刻的一次性兜底，计入总探测预算并与周期等待一起清理。调度可能延迟：记录计划与实际启动时间，恢复运行先按原绝对截止判定，已过期不再重试，不承诺准点触发；单一 Owner、同一故障周期去重，恢复 / 取消 / 到期即关闭等待。无变化静默 checkin；恢复时先查归属、活动运行与已过证据，仅续做缺口。真实认证 / 权限 / 配额错误不自动重试。若断连连等待也无法登记或回读，保存本地恢复点并明确报告“自动恢复未登记，需恢复连接后重跑原 Leader”；不得承诺自动继续、把运行 completed 当作修复完成或无声遗留 todo。能够写入时同步真实工单状态；仍在有界恢复中保持进行中，无恢复机制或到期才 BLOCKED。此恢复检查是禁止无输入轮询的有界例外，不得绕过必需技能、门禁或 reviewed 两层评审。

验证辅助必须连同受测版本、入口与运行参数一起列出。可用标准配置隔离临时目录或日志，但须保持真实解析、路由及默认错误处理不变。未包含在交付差异中的 shim / monkeypatch 若改变清理或异常语义、掩盖失败，只能作为诊断证据，不能证明默认应用路径 PASS；须移除后独立复跑，或交付最小修复并验证该版本。

先核查现有配置再考虑平台改造：对没有新增决策 / 实施 / 验收输入的跨渠道同步回执，可用原单 metadata 留审计与防重游标，避免专为回执新增 / 编辑评论或 @Leader。先确认该单没有会响应 metadata 变化的 wakeup；保留历史回执并复用既有话题，单键更新短字符串，不用整份 metadata 覆盖、不把回执自身算新业务活动。真正的新裁决、交付与解阻证据仍正常派发；不要为止损直接取消全部订阅或关闭业务巡检。

通过 `multica runtime concurrency <runtime-id> <limit|none>` 可限制本人 runtime 的并发；只改本人资源，先保存旧值、核对当前任务并读回，保留所需并行能力。上限要依据额度与吞吐选择，不设全项目统一数值；它只能减缓消耗爆发，可能增加排队，不能增加配额或改变服务端重试 / usage。未暴露的 429 退避与历史计量修正不能凭配置键臆造；巡检指令只能约束主动重派。

派发时列出最小验收矩阵：每项 AC、代表样本、需要的断言 / 截图和独立验证来源。实现分为诊断、编码、定向测试、浏览器验收；单阶段超过 15 分钟保存检查点后，只继续有明确增量的工作。检查点保存版本、任务 diff、已过项、失败点与下一步到确认可保留的本地证据目录，日志脱敏；不得为检查点自行 commit / push，也不追加进度评论。若只剩会被清理的临时 worktree，明确交接恢复风险，不宣称可无损续跑。

浏览器先通过登录、版本与一个最小操作，再扩到 AC 所需代表场景。脚本按阶段保存结果；同一阻塞最多两次针对性修正，失败则交回缺口，不能无限改脚本、全路线重放。相关回归与必需检查保留，无新变化不重跑通过项；诊断充分后不默认扫描所有存量内容或扩跑无关全套。恢复优先检查已有产物，只重验失效部分。

配额 / 429 / 权限错误停止盲重试；恢复后只派一个 Owner。Leader 对纯同步回执 / 重复批准先短路，不读全历史。提示词只能缩短已触发的空转；要消除运行本身，需要 Multica 平台在调用模型前做事件过滤、去重和配额退避。本仓库的模板不实现这些平台调度能力。实际业务语义分歧仍升级 G0，独立验收、必需 CI 与 reviewed 两层门禁不削弱。

统计时检查不同 run 是否上报完全相同的 usage，尤其复用会话的失败运行；保留平台原值并标记可疑累计值，未经计量口径确认不擅自扣除或当作独立增量计费。缓存读取单列，`cost_usd_ticks=0` 不能证明免费。工具时间戳可能批量回填，不能据此精确拆分浏览器 / 推理耗时。常见失败是只加更多提示词，却把平台重复触发、累计计量和恢复丢失误当作已经修复；收益须用同条件真实任务验证。

普通任务以一次实现交付、一次独立核验收敛；先检查登录、测试数据和对照起点，跨端诊断由一个 Owner 汇总，初诊后最多一轮针对性补采，无新证据则停止升级。派发/阻塞后结束运行，按平台通知恢复；只读增量上下文，短摘要引用完整证据。这样减少重复交接与重复读写；常见失败是把少请求误当提速，或为预算跳过验收。完整执行约束见默认 Starter；目标耗时/Token 减半需实测，不是已验证收益。

成本实测由宿主一次汇总 `issue runs --output json`，按运行 ID 去重，保留触发来源、角色、状态、开始 / 结束时间及 `usage` 的输入、输出、缓存读写字段；缺记录写未知，不当零，不混成计费金额。区分创建至完成的端到端耗时、派发后的执行耗时和故障恢复时间；并行运行时长相加不是墙钟耗时。回读非产出者验证与交付引用后才记成功；无代码模拟不代表业务修改、PR 或部署已验证。成本由宿主采集，角色不为统计重复贴完整历史。优化前后使用同范围、门禁、模型与环境的可比任务；只读延迟采样或一次空转成本不等于端到端节省比例。接入分配小队并回读成功后直接结束，正文 / metadata 已保留依据，不追加「已分配」评论再次唤醒 Leader。

`software-development` 与 `bug-fix` 默认非必要不打断人类，一路到底推进：G0 默认确认（仅遇真实高风险改动、范围冲突或关键信息缺失时暂停请人类确认）→ 最少实现者一次完成方案 / 实现 / 自测（Bug 先复现与根因）→ Leader 独立验证 → 推送非保护分支并创建 PR / MR → 核对当前 HEAD 远端必需 CI 全绿无冲突（优先短超时有界等待；异步等待仅在平台已同步 PR 时用 PR 事件唤醒，未同步 PR 时改用短间隔定时唤醒直查远端 PR）→ 非高风险非生产集成分支（如 `dev`）由 Leader 直接自动合入 PR 并核对远端 merge commit SHA（不得以手动交互 PR 指南或合入后才可做的下游部署复验阻塞合入 `dev`）→ G4（全部 AC 闭环自动放行 Done；有合入后下游部署复验则先合入再推进复验；仅真实高风险改动、生产主分支如 `main`、远端分支保护/权限阻断或修复本身存在不确定性时进入 `in_review` 请人类确认）。G2 与 G3 可同次核对，不为标签另开派发；不默认填全量工作包表或逐个产物判门。有代码变更的内部任务不得直接 push 保护分支、不得未经授权自动合入生产分支，也不得仅本地提交、在 CI 运行中/失败或 PR 未合入时就标为 Done。

合入前验证只对明确列出的合入前范围判 PASS：代码、相关回归及必需评审必须有独立证据。仅对必须在合入后集成版本上验证的 AC（默认同步后的本地 dev 快照），逐项保留为待验并记录依赖原因、Owner、目标环境 / 版本与恢复触发条件，不记 PASS 或 N/A；其他证据缺口仍为 FAIL / BLOCKED，不得借此推迟。合入前范围 PASS 不等于全单验收 PASS，G4 / Done 仍须全部 AC 闭环。

验收确认规则：Tester 用实际执行证据逐项确认其验收范围 PASS 后，自动回报 Leader 并推进后续必需步骤，不向人类索要“是否通过 / 是否继续”的重复确认。Leader 核验可复用的独立证据，reviewed 自动继续 Required 专业评审；全部 AC、必需门禁与交付条件齐备即自动 G4 / Done，不因 G4 标签停等人类。明确 FAIL 自动退原作者修复并复验；暂时环境阻塞按有界恢复继续。只有证据不足、结果矛盾、主观验收无法判断或缺少无法自动补齐的关键输入，导致无法确认通过时，才暂停并一次列出具体疑点与待人类裁决项，未获明确回复不视为通过。本条针对验收确认；合入 / 发布权限等独立授权仍须满足，已有适用批准直接复用，不再额外索要验收确认。

默认在本地 dev 快照验收：本地修改与自测 → 合入前独立核验 → 提交 / 推送非保护分支并提 PR → 必需 CI 全绿 → 合入 `dev` → 线上 dev 已部署包含 merge SHA 的版本 → 立即 fetch 并同步本地 dev、固定验收 SHA → 非产出者在本地执行 AC → G4 / Done。线上 dev 只提供版本就绪信号，不作为默认验收环境，不等待它持续健康或停止合入；不得因线上随后更新而反复重启本地验收。同步使用干净目录与 fast-forward，遇脏目录 / 分叉保留现场并使用隔离快照，禁止 reset / clean / 强推；记录 merge SHA、线上部署 SHA 与本地验收 SHA，确认本地快照包含修复。合入后 Leader 登记并回读可恢复等待：可信部署通知优先，否则每 5 分钟最多 12 次、1 小时到期的版本检查及截止兜底；正常等待进行中，无变化静默 checkin，版本就绪即关闭等待并自动同步验收，可在既有授权内修复的部署失败先实际交接返修并继续，缺必需证据 / 权限、无法自动解阻的失败或等待到期才 BLOCKED。只有用户 / 产品明确要求时另做线上 dev / test / sit 或部署型 T3 验收；本地结果不冒充线上部署型证据，reviewed 保留 Required 产物两层门禁。具体同步、固定版本与恢复遵循 `multica-verification`。

设计、契约、专门测试与业务评审按实际依赖 / 风险启用：跨系统、重大约束、难回滚决策需必要设计；API 行为变化才更新契约；测试缺口才派 Tester。安全 / 权限、资金、数据迁移 / 丢失、破坏兼容性、生产事故 / 发布或重大架构风险先升级人类，再补独立评审及必要回归。缺必需能力 BLOCKED。已有适用 G0 批准可引用；高风险升级后的 G0 与人类 G4 Agent 不代签。

验证独立核对同版本、范围与环境的可信 CI / 非产出者执行证据，缺口独立复跑，不重复已覆盖检查；修改只重验受影响部分并保留未受影响证据的版本依据。短说明在当前 Issue，完整日志只传稳定引用。部署验收才启用 G2.5 / 部署型 T3；缺环境不能用 mock 替代。

下文两层闭环、工作包表和完整图面向显式选择的 `software-development-reviewed`，保留其 Required 交付物专业评审；不是默认两队的必经路线。新短流程的真实成本与质量验收仍见 ROADMAP。

## 0. 读本文前先分清两层


| 层次                       | 回答什么                                                                                          | 本文位置         |
| ------------------------ | --------------------------------------------------------------------------------------------- | ------------ |
| **方法层**                  | 交付物与风险决定**工作包**；治理规则决定评审与人类门禁                                                                 | §1–§8        |
| **Reviewed Starter 配置层** | 已启用的**常规交付物**默认走「通用验证 + 专属 Reviewer」两层；DevOps **例外**（仅 Leader 验证）；G0 / G4 均默认自动放行（仅真实高风险或无法确定时**人类**）；失败升级 **3 次** | §0.1、§4、附录 A |


**本次文档重点：** 纠正「所有产出角色必须依次出场」的误解 — **不是**删除 Starter 已配置的质量门禁。

默认短流程见本文开头；以下继续说明 reviewed 内部工作包和两层门禁，外部模式仍按开头显式分支处理。

## 0.1 Reviewed Starter 固定配置（相对方法层的默认值）

```text
● 已启用常规交付物 → Leader multica-verification → 专属 multica-review-*（DevOps 无 Reviewer 层）
● G0 → 默认确认；仅遇真实高风险改动、范围冲突或关键信息缺失时人类确认
● G4 → 独立验证客观达标且无真实高风险时自动放行；仅高风险或无法确定验收时人类确认
● 通用验证 FAIL 与专业评审 FAIL → 独立计数，共用 3 次上限 → 升级人类
● 角色裁剪 ≠ 门禁裁剪：不启用 Designer 可跳过 UI 工作包；已启用 UI 交付物仍须 DesignReviewer
```

---

## 1. 核心模型：交付物驱动，Leader 串联

**流程由交付物决定，不由角色名单决定。**

- 有 UI 变更 → 才需要 UI / 交互设计交付物 → 才派 @Designer  
- 有 API / 数据契约变更 → 才需要契约设计 → 才派 @BackendDev（契约阶段）  
- 需要**新的**部署链路或环境 → 才需要 DevOps 工作包  
- T3 硬前置是 **「可访问的验证环境证据」（G2.5）**，不是「DevOps 角色必须出场」— 已有 URL 则看证据，不看角色是否在名单里

**@Leader**（Squad 注入）：读 Issue → **填工作包表（§6）** → 只派 **Required** 工作包 → 收交付 → 验证 → 派 Reviewer → 汇合门禁 → 升级。**产出角色不互相派活。**

### 1.1 单交付物闭环（每个 Required 工作包重复）

```mermaid
flowchart LR
  L0["@Leader<br/>派活"] --> PROD["交付 Owner<br/>产出交付物"]
  PROD --> L1["Leader 收交付"]
  L1 --> VER["multica-verification"]
  VER -->|FAIL| L0
  VER -->|PASS| L2["Leader 派 Reviewer"]
  L2 --> REV["multica-review-*"]
  REV -->|FAIL| FIX["Owner 修订"]
  FIX --> REVER["Leader 重跑验证<br/>⚠ 不可用旧证据"]
  REVER --> VER
  VER -->|PASS| L2B["Leader 派同一 Reviewer 复审"]
  L2B --> REV
  REV -->|PASS| NEXT["放行 / 汇合"]

  classDef leader fill:#d1ecf1,stroke:#0c5460,stroke-width:2px
  class REVER leader
```



> **关键修正：** Reviewer 驳回后，交付物已变 → **必须先重跑通用验证**，再进入同一 Reviewer 复审；不得用修改前的验证证据背书。

### 1.2 动态主流程（仅 Required 工作包入场）

```mermaid
flowchart TB
  ISSUE(["Issue"]) --> L0["🎯 @Leader<br/>读 Issue · 填工作包表 §6<br/>标 Required / N/A"]

  L0 --> G0W["工作包：范围就绪"]
  G0W --> G0H["G0 默认确认（高风险/冲突/缺关键信息时 👤 人类确认）<br/>AC · Owner · 风险 · deploy branch"]

  G0H --> L1["Leader 按 Required 派活<br/>（可并行多个工作包）"]

  L1 --> WP1{"需求澄清<br/>Required?"}
  L1 --> WP2{"技术方案<br/>Required?"}
  L1 --> WP3{"UI/交互<br/>Required?"}
  L1 --> WP4{"API 契约<br/>Required?"}
  L1 --> WP5{"测试设计<br/>Required?"}
  L1 --> WP6{"实现<br/>Required?"}
  L1 --> WP7{"环境/发布<br/>Required?"}
  L1 --> WP8{"验收测试执行<br/>Required?"}

  WP1 -->|是| D1["PRD / Issue+AC"] --> LOOP1["§1.1 两层闭环"]
  WP2 -->|是| D2["design / ADR"] --> LOOP2["§1.1"]
  WP3 -->|是| D3["Figma / 交互"] --> LOOP3["§1.1"]
  WP4 -->|是| D4["API 契约"] --> LOOP4["§1.1"]
  WP5 -->|是| D5["用例 / 场景"] --> LOOP5["§1.1"]
  WP6 -->|是| D6["代码 / 配置"] --> LOOP6["§1.1"]
  WP7 -->|是| D7["部署 URL / pipeline"] --> LOOP7["Leader 验证 only"]
  WP8 -->|是| D8["T3 报告"] --> LOOP8["§1.1"]

  WP1 -->|N/A| SKIP1["跳过"]
  WP2 -->|N/A| SKIP2["跳过"]
  WP3 -->|N/A| SKIP3["跳过"]

  LOOP1 --> MERGE["汇合门禁<br/>只等 Required 分支 PASS"]
  LOOP2 --> MERGE
  LOOP3 --> MERGE
  LOOP4 --> MERGE
  LOOP5 --> MERGE
  LOOP6 --> MERGE
  LOOP7 --> MERGE
  LOOP8 --> MERGE
  SKIP1 --> MERGE
  SKIP2 --> MERGE
  SKIP3 --> MERGE

  MERGE --> LEND["Leader 确认证据覆盖 AC"]
  LEND --> G4H["👤 G4 达标自动放行 / 高风险人类验收 · Done"]

  classDef leader fill:#d1ecf1,stroke:#0c5460,stroke-width:2px
  classDef human fill:#fff3cd,stroke:#856404
  classDef na fill:#f8f9fa,stroke:#6c757d,stroke-dasharray: 5 5
  class L0,L1,LEND,LOOP7 leader
  class G0H,G4H human
  class SKIP1,SKIP2,SKIP3 na
```



**汇合规则：** 门禁只等 **Required** 交付物两层 PASS；**N/A** 分支不得把流程永久卡住。

---

## 2. 底线 vs 可选项


| 类型       | 内容                                  | 说明                             |
| -------- | ----------------------------------- | ------------------------------ |
| **必须**   | 范围与验收标准                             | 做什么、不做什么、如何判定完成                |
| **必须**   | 明确交付 Owner                          | 每个工作包唯一负责人                     |
| **必须**   | 基于证据的验证                             | 不能只听「已完成」                      |
| **必须**   | 失败返工或升级路径                           | 阈值由规则设定（Starter：**3 次**）       |
| **按需**   | PRD、技术设计、UI、API 契约                  | 能降低不确定性或满足治理时才创建               |
| **按需**   | PM、Architect、Designer、Tester、DevOps | **角色是能力承接方，不是流程节点**            |
| **按工作包** | 独立 Reviewer                         | 方法层看风险；Starter：**已启用常规交付物默认要** |
| **按治理**  | 人类签字                                | G0 / G4 客观达标默认自动放行；仅真实高风险、范围冲突、缺关键输入或验收不确定时人类确认 |


---

## 3. 角色何时启用


| 角色 / 能力            | 何时启用                      | 可不启用                 |
| ------------------ | ------------------------- | -------------------- |
| **Leader**         | Reviewed Starter 所有 Issue | Starter 配置不跳过        |
| **ProductManager** | 需求边界不清、需正式 PRD、多方统一 AC    | Issue 已有完整范围与 AC     |
| **Architect**      | 跨系统、NFR、长期架构、难回滚决策        | 局部可逆、沿用现有架构          |
| **Designer**       | 新界面、关键交互、设计系统变更           | 无 UI 变更              |
| **FrontendDev**    | 范围含前端实现                   | 无前端改动                |
| **BackendDev**     | 范围含服务端 / 数据 / API         | 无后端改动                |
| **Tester**         | 需独立测试设计、回归、自动化执行          | 低风险且治理允许产出者自测 + 门禁验证 |
| **DevOps**         | CI/CD、环境、发布策略需变更          | 现有部署链路可复用且本次不改发布     |
| **Reviewer**       | 工作包规则要求独立审查               | 工作包未启用或治理仅要通用门禁      |


**三条规则：**

1. **先问缺什么交付物，再问谁来做。**
2. 可一人承担多能力，**不能伪造独立性** — Reviewer 不得与产出者同一执行主体。
3. **角色未启用 ≠ 证据自动缺失** — 无 DevOps 也可能已有部署 URL；Leader 看前置证据。

---

## 4. 两层门禁与子循环（Reviewed Starter）


| 层         | 执行者                              | 问什么            | FAIL 后                                      |
| --------- | -------------------------------- | -------------- | ------------------------------------------- |
| **第 1 层** | @Leader · `multica-verification` | 对不对？证据齐？AC 对照？ | 退回 Owner → **重验证**（≤3）                      |
| **第 2 层** | 专属 Reviewer · `multica-review-*` | 专不专业？风险够吗？     | Owner 修订 → **重验证** → **同一 Reviewer 复审**（≤3） |


**BLOCKED ≠ FAIL：** 缺上游、权限、环境 → BLOCKED，**不消耗**质量返工次数。

### 4.1 Leader 验证子循环

```mermaid
flowchart TB
  START(["Owner 声明完成"]) --> L_RECV["Leader 收交付"]
  L_RECV --> L_RUN["multica-verification"]
  L_RUN --> L_CHK{PASS?}
  L_CHK -->|FAIL| L_CNT{"< 3 次?"}
  L_CNT -->|是| L_BACK["退回 Owner"]
  L_BACK --> L_RECV
  L_CNT -->|否| H1["👤 人类"]
  L_CHK -->|PASS| L_PASS["可派 Reviewer 或放行<br/>（DevOps 仅到此层）"]

  classDef leader fill:#d1ecf1,stroke:#0c5460
  classDef human fill:#fff3cd,stroke:#856404
  class L_RUN,L_RECV,L_PASS leader
  class H1 human
```



### 4.2 Reviewer 评审子循环（含修订后重验证）

```mermaid
flowchart TB
  ENTRY(["Leader 验证 PASS"]) --> L_DISP["Leader 派 Reviewer"]
  L_DISP --> R_RUN["multica-review-*"]
  R_RUN --> R_CHK{结论?}
  R_CHK -->|PASS| OUT["汇报 Leader · 放行"]
  R_CHK -->|BLOCKED| BLK["Leader 协调 / 👤 人类"]
  R_CHK -->|FAIL| R_CNT{"< 3 轮?"}
  R_CNT -->|是| ASSIGN["Leader 指派 Owner 修改"]
  ASSIGN --> REVISE["Owner 修订"]
  REVISE --> REVER["Leader 重跑 multica-verification"]
  REVER --> R_CHK2{验证 PASS?}
  R_CHK2 -->|否| ASSIGN
  R_CHK2 -->|是| REDISP["Leader 派同一 Reviewer 复审"]
  REDISP --> R_RUN
  R_CNT -->|否| H2["👤 人类"]

  classDef leader fill:#d1ecf1,stroke:#0c5460
  classDef human fill:#fff3cd,stroke:#856404
  class REVER,REDISP,L_DISP leader
  class H2,BLK human
```



### 4.3 时序图

```mermaid
sequenceDiagram
  autonumber
  participant L as @Leader
  participant O as 交付 Owner
  participant V as multica-verification
  participant R as Reviewer

  L->>O: 派活（仅 Required 工作包）
  O->>L: 交付物 + 链接
  L->>V: 通用验证
  alt 验证 FAIL
    V-->>L: FAIL
    L->>O: 退回
    O->>L: 重交
  end
  V-->>L: PASS
  L->>R: 派评审
  alt 评审 FAIL
    R-->>L: FAIL + 修改清单
    L->>O: 指派修改
    O->>L: 修订版
    L->>V: 重跑验证（必须）
    V-->>L: PASS
    L->>R: 同一 Reviewer 复审
  end
  R-->>L: PASS
  L->>L: 汇合 / 推进
```



---

## 5. 门禁：等「需要的证据」，不等「所有角色」


| 门禁          | 何时存在                 | 放行条件                     | 可跳过 / 轻量化             |
| ----------- | -------------------- | ------------------------ | --------------------- |
| **G0 范围**   | 所有任务                 | 范围、AC、Owner、工作包表明确       | 不可跳过；默认确认，仅高风险/冲突/缺关键信息时人类确认 |
| **G1 方案**   | 需要 PRD / 技术 / UI 交付物 | **Required** 方案证据两层 PASS | 无新方案的工作包标 N/A         |
| **G2 实现**   | 有实现变更                | 受影响实现 + 必要用例 Ready       | 纯文档任务无实现              |
| **G2.5 环境** | 需部署后验证               | **可访问环境 + 版本标识**         | 不需要部署验证则 N/A          |
| **G3 验收证据** | 需要测试 / 运行证据          | Required 证据类型齐备          | 跳过不适用的证据类型，不跳过完成判定    |
| **G4 决策**   | 需业务验收 / 发布           | 非高风险非生产集成分支（如 `dev`）在独立验证 PASS 且 PR 远端必需 CI 全绿无冲突后由 Leader 直接自动合入并核对 merge commit SHA（不以手动 PR 指南或合入后才可做的下游部署复验阻塞合入）：全部 AC 闭环即自动放行 Done，有下游部署复验则先合入再推进复验；高风险、生产主分支（如 `main`）、远端分支保护/权限阻断或修复本身不确定时 👤 进 `in_review` 由人类决策 | 非必要不打断人类；达标且 CI 全绿时非生产集成分支自动合入（严禁在 CI 运行中/失败或 PR 未合入时静默 Done）；升级人类 G4 不可由 Agent 代签 |


---

## 6. 工作包表（Issue 开始时 Leader 填写）

不必每个 Issue 都跑满 S0–S6；小任务可以只有「范围 → 实现 → 验证 → 交付」。


| 工作包     | 是否需要    | 交付物             | Owner（能力/角色）   | 验证证据       | 独立评审（Starter）   | 前置            |
| ------- | ------- | --------------- | -------------- | ---------- | --------------- | ------------- |
| 需求澄清    | 是/否/N/A | PRD 或完整 Issue   | PM 或 Leader 收敛 | AC 对照      | ProductReviewer | —             |
| 技术方案    | 是/否/N/A | design.md / ADR | Architect      | 约束与可行性     | ArchReviewer    | 需求可读          |
| UI / 交互 | 是/否/N/A | Figma / 规则      | Designer       | 状态、响应式     | DesignReviewer  | 需求可读          |
| API 契约  | 是/否/N/A | openapi + 契约 md | BackendDev     | 契约自检       | BackendReviewer | 需求/方案         |
| 测试设计    | 是/否/N/A | 用例 JSON / 场景    | Tester         | AC 覆盖      | TestReviewer    | 范围可读          |
| 实现      | 是/否/N/A | 代码 / 配置         | FE / BE        | 构建、测试、diff | FE/BE Reviewer  | 必要方案 Ready    |
| 环境与发布   | 是/否/N/A | URL / pipeline  | DevOps         | 部署日志       | **仅 Leader 验证** | 实现可部署         |
| 验收测试执行  | 是/否/N/A | T3 报告           | Tester         | AC 报告      | TestReviewer    | **G2.5 环境证据** |


---

## 7. 三种典型裁剪

### 7.1 轻量：局部、低风险

```text
Issue 已有 AC → Owner 改代码 → 自测 + Leader 验证 → （Starter）Reviewer → 交付
```

不必为「流程完整」强行加 PM、Architect、Designer、Tester、DevOps。

### 7.2 标准：普通产品功能

```text
G0 → 按需 UI/API 方案 → 并行实现 → 集成验证 → 有 URL 则 T3 → G4
```

只启用与实际交付物对应的角色。

### 7.3 强治理：高风险 / 受控发布

```text
👤 G0 → 正式方案 → 两层评审 → 实现与测试 → G2.5 证据 → 👤 G4
```

环节多是因为**风险高**，不是因为角色名单长。

---

## 8. Leader 检查清单

**开始前**

- [ ] 范围、不做项、AC 清楚？  
- [ ] 本次 **Required** 交付物有哪些？哪些 **N/A**？  
- [ ] 每工作包 Owner、前置条件明确？  
- [ ] 哪些靠自动证据？哪些要 Reviewer / 人类？  

**执行中**

- [ ] 只派 **Required** 工作包，不为空角色造空任务  
- [ ] 交付物修改后 **重跑受影响验证**  
- [ ] 汇合只等 Required 分支  
- [ ] 缺信息 / 权限 / 环境 → **BLOCKED**，不伪装成 FAIL  

**结束前**

- [ ] 证据覆盖本次实际 AC？  
- [ ] N/A 有理由？  
- [ ] 发布 / 安全 / 业务决策已交 👤 G4？  

---

## 9. 演示话术（30 秒）

1. **不是全员流水线** — 先填工作包表，Required 才派活。
2. **Leader 串联** — 派活、验证、派 Reviewer、汇合；产出者不互相指挥。
3. **Reviewer 驳回后先重验证** — 再复审；BLOCKED 不算 FAIL 次数。
4. **G2.5 看环境证据** — 不只看 DevOps 是否在名单里。
5. **Starter 默认两层门禁** — 已启用交付物不能省 Reviewer；DevOps 例外。

---

## 附录 A. Reviewed Starter 全量参考路径（非默认必经）

> 完整产品功能、**所有工作包均 Required** 时的「满配」编排；与 [`squad.md`](../../templates/zh_CN/squad/software-development-reviewed/squad.md) S0–S6 标签对应。**多数 Issue 应裁剪 §6 表，而非默认跑满本附录。**

```mermaid
flowchart TB
  ISSUE(["Issue"]) --> L_START["Leader 起手"]
  L_START --> S0["S0 PRD · 若 Required"]
  S0 --> L_S0["🔄 两层闭环"]
  L_S0 --> G0H["👤 G0"]
  G0H --> S1["S1 设计并行 · 若 Required"]
  S1 --> L_S1["🔄"]
  L_S1 --> G1["G1 汇合"]
  G1 --> S2["S2 契约+T1 · 若 Required"]
  S2 --> L_S2["🔄"]
  L_S2 --> G2PRE["G2-prep"]
  G2PRE --> S3["S3 实现 · 若 Required"]
  S3 --> L_S3["🔄"]
  L_S3 --> G2["G2"]
  G2 --> S45["S4 DevOps / S5 T2 · 若 Required"]
  S45 --> L_S45["🔄 / G2.5"]
  L_S45 --> S6["S6 T3 · 若 Required"]
  S6 --> L_S6["🔄"]
  L_S6 --> G3["G3"]
  G3 --> G4H["👤 G4"]

  classDef human fill:#fff3cd,stroke:#856404
  class G0H,G4H human
```



🔄 = §4 两层子循环（含修订后重验证）。

---

## 附录 B. 角色 · Skill · Reviewer 映射


| 参考阶段   | 产出角色            | Skills（按序）                                                         | Reviewer         | 评审 Skill                   |
| ------ | --------------- | ------------------------------------------------------------------ | ---------------- | -------------------------- |
| 需求     | @ProductManager | `multica-pm-requirement-spec` → `multica-pm-artifact-publish`      | ProductReviewer  | `multica-review-product`   |
| 技术设计   | @Architect      | `multica-technical-design` → `multica-artifact-architect`          | ArchReviewer     | `multica-review-architect` |
| UI     | @Designer       | `multica-design-ui-impl`                                         | DesignReviewer   | `multica-review-designer`  |
| API 契约 | @BackendDev     | `multica-artifact-backend`                                         | BackendReviewer  | `multica-review-backend`   |
| T1 用例  | @Tester         | `multica-test-orchestration` → `multica-test-t1-design`            | TestReviewer     | `multica-review-test`      |
| 前端实现   | @FrontendDev    | `multica-frontend-impl` → `multica-artifact-frontend`              | FrontendReviewer | `multica-review-frontend`  |
| 后端实现   | @BackendDev     | `multica-backend-impl` → `multica-artifact-backend`                | BackendReviewer  | `multica-review-backend`   |
| DevOps | @DevOps         | `multica-platform-jenkins` → `multica-artifact-cicd-sync`          | **无**            | —                          |
| T2     | @Tester         | `multica-test-t2-coverage`                                         | TestReviewer     | `multica-review-test`      |
| T3     | @Tester         | `multica-test-t3-ui-automation` + `multica-test-t3-api-automation` | TestReviewer     | `multica-review-test`      |


PM Review FAIL → Workflow B 更新（不重复建 Story），同样遵循 §4.2「修订 → 重验证 → 复审」。

---

## 附录 C. 分支 · 产物 · 命令

**Deploy branch（G0）：** 默认 `dev`；仅产品明确使用独立发布分支时采用 `release/<ISSUE-KEY>-<slug>`。合入前范围先核验，通过 PR / 必需 CI 合入，再等待线上部署包含各仓 merge SHA 并同步本地固定快照验收；DevOps 只打声明的 deploy branch。

**汇合（满配参考）：** G2-prep = 契约 + T1；G2 = 实现；G3 = T2 + T3（T3 需 G2.5 环境证据）。

**T1 导入：** 用例正文维护在团队平台（默认 Confluence）；**人工口令** 后才导出 / 导入到测试管理平台，且每批只导入一次。

**验证 Skill：** [`multica-verification`](../../templates/zh_CN/skills/leader/multica-verification/SKILL.md) · **评审 Skill：** `templates/zh_CN/skills/reviewer/multica-review-*/`

---

## 附录 D. 延伸阅读


| 文档 | 内容 |
| --- | --- |
| [software-development-reviewed/squad.md](../../templates/zh_CN/squad/software-development-reviewed/squad.md) | Squad Instructions 原文 |
| [gates-and-evidence.md](gates-and-evidence.md) | 门禁与证据 |
| [cicd-and-test-pipeline.md](cicd-and-test-pipeline.md) | G2 / G2.5 / T1–T3 |
| [role-skills-architecture.md](role-skills-architecture.md) | Skill 四层架构 |
| [templates/zh_CN/skills/README.md](../../templates/zh_CN/skills/README.md) | Skill 索引 |


