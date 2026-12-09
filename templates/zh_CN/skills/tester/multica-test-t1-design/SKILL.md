---
name: multica-test-t1-design
description: T1 测试设计：AC↔设计追溯、用例模板与覆盖自检、Confluence 主副本、口令后 XMind/JIRA、Apifox 场景与 e2e 规划。整合 ac-design-trace + test-case-generator-squad。 控制面只读检查支持任务内完整附件交付。
version: 3.3.1
metadata:
  orchestrates:
    - multica-platform-jira
    - multica-platform-confluence
    - multica-platform-figma
    - multica-platform-apifox
  origin:
    - ac-design-trace-squad
    - test-case-generator-squad
---

# Test Design（T1 测试设计 · 内容 + 落地）


## 控制面只读检查的任务内交付

CONTROL_PLANE_READONLY

仅当用户明确限定为桥接 / 派发 / 任务记录等控制面只读检查，排除业务实现、产品自动化、配置修改与部署，且 Leader 已记录范围和适用门禁时，使用此分支；它优先于下文及附件中针对产品测试的外部发布示例。

- 完整用例 Markdown / JSON、步骤与预期、AC 追溯、版本号及真实 CLI --help 依据可作为当前 Issue 附件交付，以任务 / 评论 / 附件的稳定引用定位。不要求为此额外开通 Confluence、JIRA、Apifox 或生成 XMind，不进行未授权的外部发布；完整内容与独立评审不能省略。
- 只读命令依据可来自当前已安装 CLI 的 --help；不执行产品命令时，不把产品测试路径、产品部署或不存在的产品变更作为本控制面检查的前置。产品上下文存在则读取可访问证据；不能把运行目录缺少文件说成产品没有该文件。
- 非产出者仍须独立评审用例及检查证据，必要时 Block / Revise；生产者不能批准自己。T1 审核不是实际执行通过。控制面 CLI 检查不冒充产品 T3 自动化、G2.5 PASS、完整宿主隔离验证或业务验收。
- 只核验当前任务凭据允许读取的记录。权限、可见性或审计覆盖不足的项保持 UNOBSERVED / BLOCKED 并说明限制，不能靠放宽范围或自述判 PASS。G0/G4 与既有派发 / 恢复身份保留，不能提前完成源任务。

其他业务任务继续遵循下文产品测试、团队平台及导入授权规则；此分支不是通用跳门禁开关。

## 定位

**T1 唯一 skill**：追溯 → 用例 → **Confluence 全文** → 审核 →（👤 口令后）XMind/JIRA；并行 Apifox + 自动化规划。  
**不用于 T2/T3**——T2 见 `multica-test-t2-coverage`；T3 见 `-t3` + `multica-test-orchestration`。

| 层 | Skill | 职责 |
| --- | --- | --- |
| 编排 | `multica-test-orchestration` | 跨阶段路由；自动化入仓见该编排 skill 内的 `references/automation-assets-lifecycle.md` |
| **T1** | **本 skill** | 内容 + Confluence + 口令后 XMind/JIRA |
| 平台 | `multica-platform-*` | 读上游；Apifox 写场景 |
| 审核 | `multica-review-test` | 审 Confluence；只审不 import |

> **三阶段交付**：阶段 A **仅 Confluence**（**不生成 XMind**）；👤 口令后阶段 C 才 XMind + JIRA。详见 [`references/generation-workflow.md`](references/generation-workflow.md)。

## Platform 协作

| Platform skill | 本 skill 用途 |
| --- | --- |
| `multica-platform-jira` | `fetch_all` → `get_issue.py`；口令后 `import_to_tracker.py`（团队自备，见 references/import-contract.md） |
| `multica-platform-confluence` | 采集 `fetch_page`；**发布** `t1-cases.md`（见 § Confluence 落地） |
| `multica-platform-figma` | `fetch_all` → `fetch_file.py` |
| `multica-platform-apifox` | T1 并行写接口场景 |
| `multica-platform-knowledge-base` | Step 0.5 术语/入口（可选，用法二分） |

凭据与连接参数只查对应 `multica-platform-*` skill（采集编排说明见 [`data-sources.md`](references/data-sources.md)）。

## references/ 索引

| 文件 | 用途 |
| --- | --- |
| [`generation-workflow.md`](references/generation-workflow.md) | **两阶段、口令、测试管理平台 命名/校验、步骤/优先级、去重/合并** |
| [`executability-and-permissions.md`](references/executability-and-permissions.md) | **权限识别顺序、双目标、模块命名、生成后自检** |
| [`output-format.md`](references/output-format.md) | **JSON 1:1、generated_summary、覆盖自查表、Output Delivery** |
| [`multimodal-content.md`](references/multimodal-content.md) | HTML/图片 Read 与融合理解 |
| [`agent-instructions.md`](references/agent-instructions.md) | 可复制 Agent 指令 |
| [`design-trace.md`](references/design-trace.md) | AC ↔ 设计追溯 |
| [`test-case-template.md`](references/test-case-template.md) | 功能用例字段 |
| [`coverage-dimensions.md`](references/coverage-dimensions.md) | 维度选择、规模缩放、覆盖矩阵、XMind |
| [`coverage-checklist.md`](references/coverage-checklist.md) | 生成前自检清单 |
| [`web-ui-checkpoints.md`](references/web-ui-checkpoints.md) | Figma → UI 测试点 |
| [`api-testing-guide.md`](references/api-testing-guide.md) | 接口场景模式 |
| [`data-sources.md`](references/data-sources.md) | 采集编排与凭据 |

## T1 流程

### Step 0 — 读 MULTICA.md（自动化路径）

Issue 仓库矩阵 → 每个 repo Read 根目录 **MULTICA.md §2**（分仓各一份；同仓一份须完整）。缺则 BLOCKED。

### Step 0.5 — 知识库（Step 0.5）

`multica-platform-knowledge-base`（可选）→ `kb_ask.py --health` + 问答。**用法二分**：操作桶进步骤，规则桶不当 AC。见 `generation-workflow.md`。

### Step 1 — 设计追溯

[`design-trace.md`](references/design-trace.md) → 追溯表写入覆盖报告。

### Step 2 — 采集

```bash
python scripts/fetch_all.py --jira-url "http://jira.../browse/PROJ-123" -o ./data
```

多模态：[`multimodal-content.md`](references/multimodal-content.md)。

### Step 3–4 — 用例 + 自检

按 `test-case-template.md` + `generation-workflow.md` + `output-format.md` → 本地 JSON（工作文件）；`coverage-checklist.md` 自检。**不写 XMind**。

### Step 5 — 阶段 A：Confluence + Apifox 并行

- 将 **完整用例正文** 写入 `docs/test/<ISSUE-KEY>/t1-cases.md`（模板见 platform-confluence `test-t1-template.md`）
- **Confluence 落地**（见下 §）→ 回传链接
- API 契约就绪 → `multica-platform-apifox` 按契约补场景（AI 分支；写 manifest 规划节）
- → `multica-review-test`（审 **Confluence**）
- 交付语：`状态：待人工审核（Confluence 已更新，未 XMind/未导入 JIRA）`

### Step 6 — 阶段 C：XMind + JIRA（👤 明确口令后）

1. `generate_xmind.py` ← 最新 JSON（与 Confluence 一致）
2. `import_to_tracker.py`（团队自备，接口见 `references/import-contract.md`）
3. republish Confluence 状态「已导入 JIRA」+ 用例集链接

## Confluence 落地（T1 · 主副本）

**父页面**：JIRA Issue Hub（PRD 需求页）**子页面**。

**本地草稿**：`docs/test/<ISSUE-KEY>/t1-cases.md`  
**基线**：`multica-platform-confluence/scripts/templates/test-t1-template.md`

须含 **每条 CASE 步骤/预期正文**、Apifox 节、UI e2e 规划（路径写 **MULTICA.md §2**，非硬编码）。T1/T2 **不生成 XMind**。

**发布**：

```bash
python multica-platform-confluence/scripts/publish_design.py \
  <ISSUE-KEY> docs/test/<ISSUE-KEY>/t1-cases.md \
  --append-jira --json
```

JIRA 块：`h3. T1 测试用例 (Test Cases T1)`。

## Apifox（T1 并行）

契约发布后：读 API 契约 → `multica-platform-apifox` 补场景（AI 分支）→ Confluence 记录 branch/scenario → manifest 路径见 **MULTICA.md §2**。

## Files

```text
multica-test-t1-design/
├── SKILL.md
├── config.local.env.example
├── references/
└── scripts/
```

## 为什么有效

T1 内容与脚本合一；**generation-workflow** + **output-format** 保留原版 generator 硬规则；platform 统一采集 REST。
