---
name: multica-frontend-impl
description: 前端实现：读 JIRA/Confluence/架构/UI/API，注重交互与体验完成界面开发。用于 @FrontendDev 组件实现、状态与对接验证。
---

# Frontend Implementation

## 本次范围与最小交付

software-development / bug-fix 默认先读产品 MULTICA.md、真实 Issue 与相关代码，在一次派发内完成简短方案、实现和相关测试。自包含 Issue 不要求新建外部工单；读取已提供的相关上游与关联 Issue，不制造不存在的 PRD / 设计 / UI / API 文档。沿用现有设计与接口时引用代码或既有约定即可；只有关键输入不明才 BLOCKED。

@FrontendDev 不修改或发布 API 契约；API 行为变化时由 @BackendDev 更新并通过 `multica-artifact-backend` 发布必要契约，前端读取其稳定引用。前端正式说明被明确要求时才通过 `multica-artifact-frontend` 发布。普通交付说明与日志引用放当前 Issue，不强制外部平台。只调用本次必需技能，不按绑定清单逐个执行。正式产物或 reviewed 工作包已要求时保留对应落地与独立专业评审。

测试采用 MULTICA.md 的相关命令与项目必需检查；项目要求的全套测试仍须通过，可复用同版本可信 CI，缺口不能跳过。交付实际命令、关键输出、版本与完整日志引用，不重复调用验证 skill 重跑自测。最终由 Leader 独立核验 CI / 非产出者证据或复跑缺口，G0/G4 在客观达标且无高风险时自动放行，仅高风险、冲突或无法确定验收时升级人类确认。无授权不 merge / commit / push / 发布。

## Purpose

在已确认的设计与 Issue 范围内，把 **UI / 交互 / 体验** 落地为可用界面，并正确对接 API。

> 与 `multica-artifact-frontend` 分工：**frontend-impl 管怎么读上游、怎么写组件与体验；artifact-frontend 管实现说明文档规范与 Confluence 落地**。

## Platform 协作

| Platform skill | 本 skill 用途 |
| --- | --- |
| `multica-platform-jira` | 读 Issue / AC |
| `multica-platform-confluence` | 读 PRD / 设计 / API 契约 |
| `multica-platform-figma` | 读 UI 设计（Issue / Designer 链接） |

发布 impl-spec 走 `multica-artifact-frontend`；本 skill 不重复 REST 细节。

## 开工前：按本次范围读上游

必读真实 Issue / AC、产品 MULTICA.md 与相关代码。已提供且与本次范围相关的上游和关联 Issue 必须读取；下表中的外部来源按条件读取，不要求为自包含 Issue 新建 JIRA、PRD、设计或契约文档。

| 顺序 | 来源 / 条件 | 方式 |
| --- | --- | --- |
| 1 | Issue / 验收标准（必读） | 自包含时直接读当前 Issue；链接型用 `multica-platform-jira` → `jira_cli.py get-issue <KEY>` |
| 2 | PRD（已提供且相关时） | 按 Issue 引用读取；Confluence 用 `fetch_page.py` |
| 3 | 架构设计（已提供且相关，或本次明确要求时） | 读取 Leader / Issue 的设计引用；沿用架构可读现有代码与约定 |
| 4 | UI 设计（已提供且相关，或本次明确要求时） | 读 @Designer 经 `multica-design-ui-impl` 回传的引用；局部改动可沿用现有界面 |
| 5 | API 契约（涉及接口对接时） | 读现有契约；本次有变化时读 @BackendDev 经 `multica-artifact-backend` 回传的稳定引用 |
| 6 | 现有前端代码（必读） | 局部阅读 / codegraph |

仅本次必需的输入缺失、不可访问或语义不明时 → **BLOCKED**；没有新 PRD / 设计 / 契约文档本身不构成阻塞。reviewed 已启用工作包的必需输入仍须齐备。

已有 UI / API 可直接复用，不因缺新文档制造 mock。仅真实依赖未就绪且语义已明确时 mock 先行并说明替换验证计划；关键接口语义不明 → BLOCKED，不发明 API。

## 体验优先流程（核心）

```text
1. 读 AC-、必要 UI / 架构设计或现有实现 → 列出页面与状态机
2. 简短方案留当前 Issue；仅明确要求正式说明时发布 impl-spec（multica-artifact-frontend）
3. 按状态实现：默认态 → 加载 → 空态 → 异常 → 无权限
4. 交互：即时反馈、防重复提交、错误可理解文案
5. 对接 API：严格按契约；错误分支与重试 UX 留当前 Issue，明确要求正式说明时写入 impl-spec
6. 组件/交互测试 + 手动走查关键路径
7. 贴可复跑验证证据
```

**规则**：

- **交互与体验**与功能同等优先级：不能只做 happy path。
- 不改 API 契约；问题回 @BackendDev。
- 响应式 / 无障碍按项目基线；至少覆盖主流程键盘可操作。
- 不无关重构；判门由 Leader 用 `multica-verification` 核验独立证据或复跑缺口。

## 编码规则

1. 先读 UI 与契约再写组件。
2. 组件职责单一；复用设计系统。
3. 仅真实后端依赖未就绪且契约语义明确时用 mock；对接可用后切换并验证，不因本次未派后端角色引入 mock。
4. 报告变更文件 + 命令 + 结果。

## 完成证据

- 前端实现说明 Confluence 链接（若已发布）
- 页面/组件代码 + 测试
- Mock 说明（若用过）
- 与 AC- / API-ID 追溯
- 已知问题

## 挂载顺序（@FrontendDev）

```text
multica-frontend-impl → multica-artifact-frontend
```

## 为什么有效

体验与状态完整度在前端最容易漏；impl-spec 挂 Confluence 需求树下，评审与测试可对照同一份说明。
