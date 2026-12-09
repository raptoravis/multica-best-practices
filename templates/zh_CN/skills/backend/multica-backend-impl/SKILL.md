---
name: multica-backend-impl
description: 后端实现：读 JIRA/Confluence/架构设计，TDD 驱动 API 与服务端编码。用于 @BackendDev 契约先行、单元测试、集成验证。
---

# Backend Implementation

## 本次范围与最小交付

software-development / bug-fix 默认先读产品 MULTICA.md、真实 Issue 与相关代码，在一次派发内完成简短方案、实现和相关测试。自包含 Issue 不要求新建外部工单；读取已提供的相关上游与关联 Issue，不制造不存在的 PRD / 设计 / UI / API 文档。沿用现有设计与接口时引用代码或既有约定即可；只有关键输入不明才 BLOCKED。

@BackendDev 仅在 API 行为变化时更新并通过 `multica-artifact-backend` 发布必要契约，回传稳定引用供前端与测试读取。普通交付说明与日志引用放当前 Issue，不强制外部平台。只调用本次必需技能，不按绑定清单逐个执行。正式产物或 reviewed 工作包已要求时保留对应落地与独立专业评审。

测试采用 MULTICA.md 的相关命令与项目必需检查；项目要求的全套测试仍须通过，可复用同版本可信 CI，缺口不能跳过。交付实际命令、关键输出、版本与完整日志引用，不重复调用验证 skill 重跑自测。最终由 Leader 独立核验 CI / 非产出者证据或复跑缺口，G0/G4 在客观达标且无高风险时自动放行，仅高风险、冲突或无法确定验收时升级人类确认。无授权不 merge / commit / push / 发布。

## Purpose

在已批准的 Issue 范围内，沿用必要设计，完成最小实现与相关测试；API 行为变化时契约先行。

> 与 `multica-artifact-backend` 分工：**backend-impl 管怎么读上游、怎么写代码与测试；artifact-backend 管 API 契约文档规范与 Confluence 落地**。

## Platform 协作

| Platform skill | 本 skill 用途 |
| --- | --- |
| `multica-platform-jira` | 读 Issue / AC（经 Issue Hub 或 JIRA URL） |
| `multica-platform-confluence` | 读 PRD / 架构设计（`fetch_page.py`） |

发布契约走 `multica-artifact-backend` → platform skill；本 skill 不直接写 REST。

## 开工前：按本次范围读上游

必读真实 Issue / AC、产品 MULTICA.md 与相关代码。已提供且与本次范围相关的上游和关联 Issue 必须读取；下表中的外部来源按条件读取，不要求为自包含 Issue 新建 JIRA、PRD 或设计文档。

| 顺序 | 来源 / 条件 | 方式 |
| --- | --- | --- |
| 1 | Issue / 验收标准（必读） | 自包含时直接读当前 Issue；链接型用 `multica-platform-jira` → `get-issue`，含 **`linked_issues`** |
| 2 | 关联 JIRA（已提供且相关时） | `get_issue.py --with-linked` → 读取相关 Confluence/Figma（见 `upstream-read.md`） |
| 3 | PRD / 外部需求正文（已提供且相关时） | 按 Issue 引用读取；Confluence 用 `fetch_page.py` |
| 4 | 架构设计（已提供且相关，或本次明确要求时） | 读取 Leader / Issue 的设计引用；沿用架构可读现有代码与约定 |
| 5 | 现有代码（必读） | codegraph / 局部阅读，遵循项目约定 |

仅本次必需的输入缺失、不可访问或语义不明时 → **BLOCKED**，写入待确认项，不猜接口形状；没有新 PRD / 架构文档本身不构成阻塞。reviewed 已启用工作包的必需输入仍须齐备。

## G2 前：相关测试与项目必需检查

执行 MULTICA.md 声明的相关测试与必需检查；本次新增 / 变化的行为须有回归证据。可信同版本 CI 覆盖的全套检查可直接核验，未覆盖部分运行真实命令。不得为通过而删测 / skip；必需检查失败或环境缺口如实 FAIL / BLOCKED，不以等待 CI 代替未知结论。

## TDD 流程（核心）

```text
1. 读 AC-、必要设计或现有实现 → 列出相关 API-ID 与行为
2. 仅 API 行为变化时更新契约（交 multica-artifact-backend 发布，供依赖方使用）
3. Red   — 写失败单元测试（业务逻辑、边界、异常）
4. Green — 最小实现使测试通过
5. Refactor — 保持测试绿，不扩 scope
6. 集成验证 — 跑项目约定命令，贴证据
```

**规则**：

- 业务逻辑须有**单元测试**；纯 CRUD 也需覆盖异常分支与边界。
- API 行为变化时先改契约文档再改实现；Breaking change 须升版本并知会 Leader / @FrontendDev。
- 不静默改字段名/语义；与 Architect 设计偏离须说明。

## 编码规则

1. 先读再改；遵循现有分层与命名。
2. 范围聚焦；不无关重构。
3. 错误处理：超时、幂等、并发按设计实现。
4. 报告**可复跑**的命令与结果。

## 完成证据

- API 契约引用（仅新增 / 变更 API，`multica-artifact-backend`）
- 变更文件列表
- 相关测试与项目必需检查：命令 / CI + 实际结果、版本与日志引用；无测试退步
- 集成测试（若项目要求）命令 + 结果
- 与 API-ID / AC- 的追溯说明
- 已知限制

## 挂载顺序（@BackendDev）

```text
multica-backend-impl → multica-artifact-backend
```

## 为什么有效

契约 + Confluence 文档让前端/T1 并行；TDD 把验收标准提前锁死在测试里，减少 G2 汇合返工。
