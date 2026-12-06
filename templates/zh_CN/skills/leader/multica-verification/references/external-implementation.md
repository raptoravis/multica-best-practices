# 外部实施：人工完成确认（实验性）

EXTERNAL_IMPLEMENTATION_V1

本分支把整个执行 Issue 交给用户选择的外部流程。用户手工复制需求并负责外部实施；内部只做 **人类 G0 → blocked 等待 → 人类明确确认外部已完成（即 G4）→ Done**。无需 PR、commit hash 或其他产物链接，提交了也仅作可选备注；不读取远端或核验代码版本。不派内部设计、实现、Tester、Reviewer、DevOps，不运行 Leader 独立验证或 G1/G2/G3/G2.5；统一记 `SKIPPED_EXTERNAL`，不能伪称 PASS。未选择外部模式的任务保留原流程，包括 reviewed 的内部两层门禁。

## 触发与交接

- 精确 label `external` 选择本任务的 `external` 模式，成员入口保留接入 label（`hand-off`）；可选 Agent 入口保持指派接单者，不需要 `hand-off`；桥接可转交源 label 请求，无需复制跨区 label UUID。普通内部任务不因收到 hash、链接或“完成”字样改变模式。
- 人类 G0 确认范围和 AC，已有适用批准直接引用，不为交接重复确认。用户复制原 Issue 的需求到外部流程；必要时 Leader 只给可复制的目标/范围/AC/参考摘要，不另开方案阶段，不夹带私有身份、凭据或桥接配置。
- 先停止并记录已有内部派发，保留同一执行任务、Project、开发/修复路由及 Squad/Leader 所有权；不能内外同时实施。外部 Owner 默认任务负责人，不要求填 PR、分支、版本或技术表单。
- 外部如何实现、测试、commit、push、合并和部署均由用户与外部流程负责，遵守各自仓库规则和实际授权。Multica 不执行或证明这些操作，不以缺少 PR/hash/仓库权限/测试部署环境阻塞本分支的人类完成确认。
- 原执行任务置 `blocked`，结束本轮模型运行，不启动模型或产物轮询。删除 label 不自动恢复内部流程；撤销/改范围由人类明确决定并保留历史。

## 用户操作：复制需求，回来确认完成

| 用户操作或评论 | 内部处理 |
| --- | --- |
| 给原 Issue 加 `external`，复制需求到外部流程 | G0 后 `blocked` 等待外部完成 |
| “外部还在处理”或“请继续修改：……” | 保留等待，修改仍在外部完成，不派内部角色 |
| 负责人明确说“外部已完成”或“该任务已在外部处理完成，可以关闭” | 本条即 G4，无需另回“验收通过”；记录后完成原执行任务 |
| 自愿附 commit hash、PR 或其他说明 | 按原文作为备注保存；不要求补齐、访问远端或校验存在/版本 |

完成确认无需任何附件、hash、链接、专用前缀或第二轮验收。可以一句话同时确认完成并附可选 commit，但 commit 本身不代替人类完成决定。仅报告“交付待验收”“已提交 PR”“commit: ...”而未确认任务完成时，保留未完成，不自动推断 G4。

只接受任务负责人/获授权人的明确整体完成确认，范围不明或部分完成时只澄清真正缺口。“收到”“好”“继续”、代码块/引用中的示例、外部 Agent 自述及工具结束不算人类确认；bridge 的外层引用包装仅是传输格式，仍识别已核验成员的真实回复。共享区仍只转配置成员的回复到原执行任务/Leader，不要求用户操作私有任务。只有已确认的新范围才重新 G0。

## 持久化与恢复

Leader 在原执行任务的 string metadata `external_execution` 保存一个 JSON，用户不填写。最少记录：

```json
{"version":2,"mode":"external","phase":"awaiting_external","g0_ref":"<approval-comment-id>","completion_ref":null,"commit":null,"processed_events":[],"history":[]}
```

`phase` 仅 awaiting_external / accepted。处理获授权人类完成确认时保存 `completion_ref`、`phase=accepted` 和事件历史；有 commit 才记录，没有就保持 null。先读最新记录、持久化事件与目标阶段、再更新状态并回读；重复评论 ID 不重复推进。写入未知先恢复原记录，损坏/身份冲突保持 BLOCKED，不清空重建。

兼容旧记录：旧 `mode=external_pr`、PR/head/分支及旧阶段只作历史，不再构成完成门槛。首次按新协议写 version=2 前，把旧记录保存在 history，保留原 Issue、桥接事件、授权和来源引用；不自动重新派发或要求补 PR/hash。旧 EXTERNAL_PR/EXTERNAL_REWORK 评论仅作进度/修改信息；获授权人类的明确 EXTERNAL_ACCEPT 可作为完成决定，仍无需链接。

完成同一执行任务时核验 G0 引用、`mode=external`/`phase=accepted` 与有权人类的 `completion_ref`；不核验 PR、hash、合并、测试或部署。v3 桥接由 Leader 记录一次 bridge_delivery（ready_ref、g0_ref、g4_ref），其中 external_execution 的 g0_ref/completion_ref 必须分别匹配 g0_ref/g4_ref；发布新的 `BRIDGE_RESULT:` 并完成同一任务。后台验证真实批准引用、执行任务 done 和有效摘要后回传并关闭源，无接口父镜像/子任务。新增成员意见使旧验收失效，须处理并重新确认。公开结果如实写“人类确认外部已完成；内部环节 SKIPPED_EXTERNAL”，可选 commit 不代表独立验证或合并证明。

## 为什么有效与常见失败

固定原任务与人类确认记录，允许用户选择任何外部流程，不把产物格式变成门禁。常见失败是仍索要 PR/hash、把 commit 当验收、重复要求确认、内部同时实施，或把外部人类确认冒充内部测试/合并通过。本版是 Agent 执行的人工交接协议，bridge 只负责搬运/去重/唤醒，不解析或代签人类决定；真实模型联调仍待 ROADMAP。
