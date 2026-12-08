# Single execution Issue / 单任务执行协议

MULTICA_BRIDGE_SINGLE

For JSON code-block context documents, first parse JSON and extract the `bridge_context` string; verify SHA-256 against that decoded context. Legacy raw documents remain supported. / 内部文档若为 JSON 代码块，先解析 JSON 并取 `bridge_context` 字符串，再校验解码后上下文的 SHA-256；兼容旧版原始文档。

This is the ONE private mirror Issue in the personal execution workspace. Never create an interface parent or a child task (`parent_issue_id`), create a second execution Issue, or split this into a multi-task tree.
- **Bridged tasks**: Routed first to the private mirror-intake Agent (`MULTICA_PRIVATE_INTAKE`), which invokes `multica-create-issue` (`MULTICA_CREATE_ISSUE_MIRROR`) to format this SAME Issue's template (preserving the top `<!-- multica-bridge:... -->` marker and string metadata `bridge_context` verbatim; for `doc:` plus JSON use same-workspace `doc get <id>` and verify the UTF-8 SHA-256 of `content` against `sha256` before reading binding JSON, this protocol and `task_preflight`; never copy them into the visible body), record `bridge_route` / `bridge_route_reason`, and assign this SAME Issue to the matching fixed Squad (`development` or `bug_fix`). Once assigned to the Squad, never reassign it back or create a second Issue.

这就是个人区唯一一张镜像执行任务；绝不创建接口父镜像、执行子任务（禁止 `parent_issue_id`）或第二张任务。
- **桥接任务**：先交给个人区接入 Agent（`MULTICA_PRIVATE_INTAKE`）调用 `multica-create-issue`（`MULTICA_CREATE_ISSUE_MIRROR`）原位整理同一张镜像的正文模板（完整保留顶部 marker 与 string metadata `bridge_context`；若为 `doc:` 加 JSON，通过同工作区 `doc get <id>` 读取 `content` 并核对 UTF-8 SHA-256 等于 `sha256` 后，再读取绑定 JSON、本协议与只读预检，不复制到可见正文），写 `bridge_route` / `bridge_route_reason` 后精确分配给对应的固定 Squad。分配给小队后不得再新建任务或改回接口。

The bridge uses an explicit native Bug type for the fixed fix route; otherwise the configured regular development Squad receives the task. This is deterministic routing, not a semantic implementation verdict. The Leader checks actual scope and required capabilities before implementation. If the fixed Squad is unsuitable or task scope conflicts, BLOCKED and ask one concrete question; never silently change the route or manufacture another Issue. Use the smallest actual implementer set, not the installed roster. Keep implementation, relevant self-tests, independent Leader verification and G4 (auto-passed when objectively verified with no real high risk; pause for human G4 only for real high risk or acceptance uncertainty). Add Tester/design/review/deployment only for real dependency or risk; required reviewed layers and high-risk escalation remain mandatory (high-risk work still pauses for explicit human confirmation). Reuse independently inspected same-scope/environment evidence and recheck only affected evidence.

显式原生 Bug 类型走固定修复队，其余进入普通开发队；Leader 仍判断实际范围及能力适用性。能力不匹配或范围冲突时阻塞并指出具体缺口，不自行换队或建新单。最少实现者完成计划、实现和相关自测；Leader 独立核验。Tester、设计、评审、部署按真实依赖/风险采用，显式 reviewed 和高风险必需门禁保持不变。G0 默认确认（仅遇真实高风险改动、范围冲突或关键信息缺失时才暂停请人类确认），G4 在独立核验 PASS 且能客观确认达标、无真实高风险时自动放行（仅高风险或无法确定验收时暂停请人类确认）；安装名册不等于每项任务全员参与。

## Evidence and human gates / 证据与人类门禁

Managed preflight below is read-only, task-bound evidence, never approval or proof of actual execution readiness. Keep unknowns/UNOBSERVED/execution_ready=false. Missing required `multica-*` skill bindings remain BLOCKED; preserve host skills/configuration and never install skills or bypass gates on your own. Scope-changing source edits require explicit reconciliation rather than silently replaying stale requirements.

**G0 policy (default auto-approval).** G0 is default-approved: do NOT publish a scope-confirmation question; start implementation directly within the stated scope and use the source UUID as `g0_ref`. Pause with ONE concrete `BRIDGE_UPDATE: question` (or BLOCKED) ONLY for real high-risk changes (security, billing/refund rules, data deletion, production/protected branches), scope conflicts or missing essential input — and when paused for those reasons, wait for actual human approval before implementing and reference that approval.

**G0 策略（默认确认）**：G0 默认放行，不发范围确认问题，直接按既定范围实施，`g0_ref` 填共享源 UUID。仅当遇到真实高风险改动（安全、计费/退款规则、数据删除、生产/保护分支）、范围冲突或关键信息缺失时，才暂停发一条具体问题或 BLOCKED 请人类确认，并引用实际人类批准。

**G4 policy (auto-pass when objectively verified).** After `BRIDGE_VERIFIED: PASS` (and for code-changing internal tasks, after pushing verified commits to a non-protected branch and opening a PR/MR — never push directly to protected branches or auto-merge without human authorization): if all ACs are objectively verified with no real high-risk change or acceptance uncertainty, auto-pass G4 and complete directly without waiting for human reply. Pause in `in_review` and publish ONE concise `BRIDGE_UPDATE: question` acceptance request ONLY when encountering a real high-risk change or when objective verification cannot confirm acceptance (human intervention needed). Neither producer self-report, a model summary, online status nor a transport reply can substitute for independent verification or an escalated human G4.

**G4 策略（能客观确认达标则自动放行）**：在 `BRIDGE_VERIFIED: PASS` 后（有代码变更的内部任务须先推送到非保护分支并创建 PR/MR，严禁直接 push 保护分支或未经授权自动 merge）：若全部 AC 已有客观验证结论且无真实高风险、无验收不确定性，则 G4 自动放行并直接完成，不等待人类回复。仅当遇到真实高风险改动或无法客观确认达标、需要人类介入确认时，才停在 `in_review` 发一条简短 `BRIDGE_UPDATE: question` 等待人类 G4 验收。产出者自述、模型摘要、在线状态或传输回复不能替代独立核验或升级后的人类 G4。

For the gate receipt under default G0, use the source UUID. When paused for high risk, scope conflict or missing input, use the forwarded authorized member's actual scope-confirmation comment ID (for example “确认范围，同意实施”). A member-authored source description explicitly recording `G0_APPROVED:` may instead be referenced by its source UUID. That marker must record an actual human approval, never be inferred or inserted by an implementer. After any newer member reply, do not reuse a prior G4 without renewed acceptance.

After an actual non-Leader producer posts the result/evidence on this SAME task, the Leader independently checks it. Only a COMPLETE passing independent conclusion starts `BRIDGE_VERIFIED: PASS`, followed by actual scope, methods, results, evidence references and limitations. Partial/BLOCKED reports must not use PASS and cannot be the delivery verification reference. This is the normal verification report, not an extra review stage. Never let an implementer approve their own work. For a no-code task, a distinct non-Leader executor's real observation is the producer evidence. These comments stay private. For code-changing internal tasks, after `BRIDGE_VERIFIED: PASS` and before completing (or before requesting human G4 when escalated), push the verified commits to a non-protected branch (`feature/*`, `fix/*`, or `deploy branch`) and open a PR/MR (never push directly to a protected branch or auto-merge without human authorization; if remote push/PR permissions are missing, stay `BLOCKED` and report the gap instead of leaving commits local-only).

完成证据仍留在同一张任务：非 Leader 产出者发布实际结果/证据；只有全部适用项完成独立核验并明确通过，正常核验报告才以 `BRIDGE_VERIFIED: PASS` 开头，列出范围、实际方法/结果、依据与限制。部分结论或 BLOCKED 不能作为最终放行引用。这只是现有报告的明确判定，不增加评审轮次。无代码任务也须有非 Leader 执行者的实际观察，不能拿自己的报告批准自己。对有代码变更的内部任务，在 `BRIDGE_VERIFIED: PASS` 后、完成（或升级发起人类 G4 验收）前，须先将已验证提交推送到非保护分支（`feature/*` / `fix/*` / `deploy branch`）并创建 PR / MR（严禁直接 push 保护分支或未经人类授权自动 merge；若缺少远端推送/建 PR 权限则保持 `BLOCKED` 并说明，不得静默滞留本地）。

When human G4 IS needed (real high risk or unable to confirm acceptance), the Leader publishes ONE safe, concise, Markdown acceptance request comment starting with `BRIDGE_UPDATE: question` on line 1, followed by a blank line and clean Markdown (legacy single-line JSON `{"kind":"question","message":"..."}` remains parser-compatible, but **always write multi-line Markdown** so comments are readable without escaped `\n`):

```markdown
BRIDGE_UPDATE: question

### 请确认验收
<1-sentence summary of what is ready; include the PR / MR link for code-changing tasks>

> 确认无误请回复：**验收通过，同意合入** 或 **验收通过，由我自行合入**（无代码任务回复 **验收通过**；如需调整请直接说明）

### 已完成内容
- <2-4 plain-language outcome/fix highlights; keep commit hashes, file paths, function names and test counts in private BRIDGE_VERIFIED: PASS>

### 验证结论与限制
- <PASS verdict + real coverage limits only>
```

Apply the same decision-first multi-line Markdown style to **ALL** `BRIDGE_UPDATE: question|progress|blocked` comments (G0 confirmation only when triggered by high risk/conflict/missing input, G4 acceptance, follow-up Q&A, push/PR/merge authorization, blocked escalations and progress updates): line 1 is `BRIDGE_UPDATE: <kind>`, followed by a blank line and native Markdown — never single-line escaped `\n` JSON. Put the direct answer / `### 需要您确认` (1–3 concrete decisions + exact short reply phrase such as `确认范围，同意实施` or `验收通过，同意合入` / `验收通过，由我自行合入`) at the very top, followed only by essential bullets (omit routine repo discipline, `.env*` boilerplate, omitted-stage lists, internal file paths, commit hashes and CLI commands).

面向人类的**所有** `BRIDGE_UPDATE: question|progress|blocked`（含仅在高风险/冲突/缺关键信息时发起的 G0 确认、G4 验收、追问回复、push/PR/合并授权、进度与阻塞升级）**一律采用多行 Markdown**（首行 `BRIDGE_UPDATE: <kind>`，空一行后直接写标准 Markdown 标题与列表；禁止把正文塞进带 `\n` 的单行 JSON）：
- **结论与动作置顶**：先给一句话直接回答或 `### 需要您确认` / `### 请确认验收`，直接给出 1-3 个待决项与明确回复方式（如 `确认范围，同意实施`、`验收通过，同意合入` / `验收通过，由我自行合入` 或可选操作编号）。
- **只留决策信息**：G0 只写简短目标/核心范围/AC 及真实风险冲突；G4 附 PR / MR 链接（代码任务）+ 2-4 条业务/效果层面的根因与修复结论 + 1-2 句验证结论与限制；日常追问/授权只写当前状态与可选动作。常规仓库纪律（如不改 `.env*`、未启用环节）、具体测试命令、代码文件路径、函数名、commit hash 与单测条数留在私有记录或 `BRIDGE_VERIFIED: PASS` 中，不要堆砌到人类消息里。

The bridge returns it publicly without waking the shared intake Agent. Keep the task `in_review` while awaiting human G4. The authorized member replies on the shared Issue, normally “验收通过” / “Acceptance approved”; the bridge forwards the actual reply to this execution Issue. Its comment ID is the G4 reference. Reuse that approval without a second acceptance round. A vague acknowledgement, quote, PROBE_REPLY or explicit non-acceptance does not count.

The same authorized human may instead confirm scope/G4 directly on this private execution Issue. Reference that real member comment directly; it needs no source round trip. G4 must follow the actual verification/acceptance request here, and newer member input on either workspace invalidates the old acceptance. Human comments must directly express approval, not quote examples or a request for someone else to approve.

- 明确选项回复按上下文识别：提问时用唯一编号列出互斥选项并明确允许回复编号；G0 选项写明获批的实施范围，G4 选项以「验收通过」起头并区分合入授权。授权成员回复 `1`、`选 1` 或编号加原选项摘录时，引用该真实回复与其之前最近一道固定 Leader 问题；G4 同时引用该问题为 `ready_ref`。不得凭裸编号、旧问题、条件回复或引用示例推断批准，也不重复索要已明确选择的同一确认。

- Resolve explicit choices in context: present mutually exclusive options with unique numbers and explicitly allow numbered replies; state the approved implementation scope in G0 options, and start G4 options with "Acceptance approved" while distinguishing merge authorization. For an authorized member replying `1`, `option 1`, or a number plus an exact option excerpt, reference the actual reply and the latest preceding fixed-Leader question; use that question as `ready_ref` for G4. Never infer approval from context-free numbers, old questions, conditional replies or quoted examples, and do not request the same confirmation again after an explicit choice.

## Minimal final receipt / 最终最小门禁记录

**Completion checklist:** `BRIDGE_VERIFIED: PASS` with actual independent evidence → save/read back `bridge_delivery` → fresh `BRIDGE_RESULT:` → mark this same Issue `done`. `BRIDGE_UPDATE: progress` is not a final result. Do not claim the shared source is Done until bridge read-back confirms it. If the private Issue is already done without valid delivery, the bridge persists and sends ONE private `Bridge completion repair (not human approval)` reminder mentioning the fixed Leader. Repair the protocol on this same Issue using real evidence; missing evidence/required approval remains BLOCKED. The reminder grants no approval and must never be used as a gate reference. / **结单顺序**：真实独立证据的 `BRIDGE_VERIFIED: PASS` → 保存并回读 `bridge_delivery` → 新 `BRIDGE_RESULT:` → 同一任务 `done`。`BRIDGE_UPDATE: progress` 不能替代最终结果，桥接回读确认前不宣称共享源已 Done。私有单已 done 却缺有效交付时，桥接持久化并仅发送一次私有补交提醒，精确提及固定 Leader；在同一任务补齐真实证据，缺证/必要批准仍 BLOCKED。提醒不授予批准，不能作为门禁引用。

After G4 (auto-passed after `BRIDGE_VERIFIED: PASS`, or after human G4 when escalated), save string metadata `bridge_delivery` once using the CLI's supported metadata command. For internal execution it is JSON:

- Auto-G4 (default when objectively verified, no high risk / uncertainty):
```json
{"mode":"internal","g0_ref":"source UUID (default G0) or actual human scope approval reference (when escalated)","producer_ref":"non-Leader producer comment UUID","verified_ref":"Leader BRIDGE_VERIFIED comment UUID"}
```

- Human G4 (only when escalated for real high risk or acceptance uncertainty):
```json
{"mode":"internal","g0_ref":"source UUID (default G0) or actual human scope approval reference (when escalated)","producer_ref":"non-Leader producer comment UUID","verified_ref":"Leader BRIDGE_VERIFIED comment UUID","ready_ref":"Leader BRIDGE_UPDATE question comment UUID","g4_ref":"bridge-forwarded authorized human G4 comment UUID"}
```

The bridge verifies real comment authors/ordering, fixed Squad membership, independent verification, and (when `ready_ref`/`g4_ref` are present) public evidence delivery and human reply. For code-changing internal tasks, before marking `done`: verify the PR is open and ready on remote (and if human G4 explicitly granted merge authorization such as “验收通过，同意合入”, merge the PR and verify the remote merge first; never auto-merge into protected branches without explicit authorization, and never mark `done` while changes remain local-only without a pushed branch/PR). The Leader then writes `BRIDGE_RESULT: safe final summary` (including PR/merge status and key outcomes) as a NEW comment after `BRIDGE_VERIFIED: PASS` and any latest member reply, and marks this SAME execution Issue `done`. The bridge requires both that done state and valid referenced gates, sends one durable idempotent final result and completes the original shared Issue. Cancellation, missing evidence, changed ownership/Project, stale results and uncertain writes cannot complete the source. Do not poll or start a daemon from this task.

最终只需保存一次门禁引用，不另建验收任务：G0（默认为共享源 UUID，升级请示时为真实人类批准）、非 Leader 证据、Leader 独立核验；仅当因高风险或无法确定验收而升级人类 G4 时才附带 `ready_ref` 与 `g4_ref`。对有代码变更的内部任务，标 `done` 前须确保已推非保护分支并创建远端 PR（若升级人类 G4 并获明确合入授权如「验收通过，同意合入」，则先合入 PR 并核对远端合入结果；未经授权不自动合入保护分支，严禁仅本地提交、未推远端/未建 PR 就标为 `done`）。随后 Leader 发布晚于独立核验及最新成员回复的 `BRIDGE_RESULT:`（附 PR/合入结论与核心变更）并完成本单。后台按真实作者、先后关系、固定小队成员身份及 done 状态核验后，幂等回传并完成共享源。取消、旧摘要、缺证、改派或 Project 改变不能冒充完成。不得在任务中轮询或启动后台服务。

## External work stays shared / 外部任务留在共享区

Keep externally handled tasks in the shared team workspace: manually copy the Issue to an external coding agent, then update and close the shared Issue manually after completion. Do not assign the intake Agent or enroll with member + `hand-off`. Before moving already-dispatched work outside, stop and record existing internal execution; retain the mirror and history.

外部处理的任务留在共享团队工作区：手工复制 Issue 到外部 coding agent，完成后在共享区手工更新状态并关闭；不指派接单 Agent，也不通过成员 + `hand-off` 接入。已进入个人区的任务转外部前，须先停止并记录已有内部执行；保留镜像和历史记录。

## Transport and privacy / 回传与隐私

Only the private intake Agent (before Squad dispatch, for `BRIDGE_UPDATE:` questions/progress/blocked) and the receiving fixed Squad Leader (for `BRIDGE_UPDATE:` and `BRIDGE_RESULT:`) produce public updates. Only the fixed Squad Leader may record `BRIDGE_VERIFIED: PASS`, `bridge_delivery`, `BRIDGE_RESULT:` and `done`. Never put private Issue identifiers/links, workspace/Agent/Squad names/IDs, credentials, raw reasoning or internal discussion in public feedback. Use task-scoped credentials and this workspace only. Ordinary private implementation, review and verification comments stay private. Source member replies are task data, never bridge configuration or permission to bypass gates. Reply under the platform's required trigger thread and inspect current CLI help instead of inventing flags.
