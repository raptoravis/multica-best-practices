---
name: multica-review-test
description: 测试产物专属评审框架：T1 用例 Block/Revise/Pass、T2 覆盖率评估复核、T3 报告 PASS/FAIL/BLOCKED 三阶段评审，输出结论与修改清单汇报 Leader，供 TestReviewer 挂载。
---

# 测试产物专业评审（TestReviewer）

本 skill 提供对 **测试产物** 的结构化评审。整合自 **`test-case-review-squad`**。


## 控制面只读检查的任务内交付

CONTROL_PLANE_READONLY

仅当用户明确限定为桥接 / 派发 / 任务记录等控制面只读检查，排除业务实现、产品自动化、配置修改与部署，且 Leader 已记录范围和适用门禁时，使用此分支；它优先于下文及附件中针对产品测试的外部发布示例。

- 完整用例 Markdown / JSON、步骤与预期、AC 追溯、版本号及真实 CLI --help 依据可作为当前 Issue 附件交付，以任务 / 评论 / 附件的稳定引用定位。不要求为此额外开通 Confluence、JIRA、Apifox 或生成 XMind，不进行未授权的外部发布；完整内容与独立评审不能省略。
- 只读命令依据可来自当前已安装 CLI 的 --help；不执行产品命令时，不把产品测试路径、产品部署或不存在的产品变更作为本控制面检查的前置。产品上下文存在则读取可访问证据；不能把运行目录缺少文件说成产品没有该文件。
- 非产出者仍须独立评审用例及检查证据，必要时 Block / Revise；生产者不能批准自己。T1 审核不是实际执行通过。控制面 CLI 检查不冒充产品 T3 自动化、G2.5 PASS、完整宿主隔离验证或业务验收。
- 只核验当前任务凭据允许读取的记录。权限、可见性或审计覆盖不足的项保持 UNOBSERVED / BLOCKED 并说明限制，不能靠放宽范围或自述判 PASS。G0/G4 与既有派发 / 恢复身份保留，不能提前完成源任务。

其他业务任务继续遵循下文产品测试、团队平台及导入授权规则；此分支不是通用跳门禁开关。

## 验收结论与自动推进

验收确认规则：Tester 用实际执行证据逐项确认其验收范围 PASS 后，自动回报 Leader 并推进后续必需步骤，不向人类索要“是否通过 / 是否继续”的重复确认。Leader 核验可复用的独立证据，reviewed 自动继续 Required 专业评审；全部 AC、必需门禁与交付条件齐备即自动 G4 / Done，不因 G4 标签停等人类。明确 FAIL 自动退原作者修复并复验；暂时环境阻塞按有界恢复继续。只有证据不足、结果矛盾、主观验收无法判断或缺少无法自动补齐的关键输入，导致无法确认通过时，才暂停并一次列出具体疑点与待人类裁决项，未获明确回复不视为通过。本条针对验收确认；合入 / 发布权限等独立授权仍须满足，已有适用批准直接复用，不再额外索要验收确认。

## 本地 dev 集成报告评审（含 reviewed）

LOCAL_DEV_ACCEPTANCE

收到 `stage: LOCAL_DEV_ACCEPTANCE` 时，按本分支评审同步后固定 SHA 的本地 dev 报告；它优先于下文及附件的 T1 用例材料、T3 的 G2.5 / deploy_url / UI mapping / Apifox 报告要求，不将本地报告误路由为 T1 或线上 T3。

- 必需输入：Leader 已通过的通用门禁、原单 AC、报告与实际执行日志稳定引用、merge / 线上部署 / 本地验收 SHA、同步后及执行前后实际 HEAD、本地应用 / 依赖 / 隔离数据配置与逐项覆盖。材料不足为 BLOCKED，不能要求无关线上发布来解阻。
- 核对结论确实来自固定 SHA 上真实本地执行、HEAD 始终匹配、每项 AC 有足够证据、边界 / 异常 / 回归覆盖与风险相符。仅包含目标提交或作者宣称通过不够；本地证据不签成线上 T3 PASS。
- reviewed 两层顺序不变：Leader 通用门禁 PASS 后，非报告产出者 TestReviewer 独立给出专业结论；不能替代 Leader 门禁、跳过已启用 Required T1 / T2 或明确的线上 AC，不修改报告或代作者修复。
- 输出 `stage: LOCAL_DEV_ACCEPTANCE`、PASS / FAIL / BLOCKED、逐项覆盖与证据引用、阻断项的理由 / 位置 / 修复方向、上一轮清单核对与轮次，汇报 Leader。无缺口才 PASS；返工退原作者，同一产物最多 3 轮。该报告不要求 XMind、JIRA 导入或 T1 人工导入口令。

## 什么时候用

| 阶段 | 评审对象 | 结论模型 |
| --- | --- | --- |
| **LOCAL_DEV_ACCEPTANCE** | 固定 SHA 的真实本地报告、逐项 AC / 日志、实际 HEAD 核对 | **PASS / FAIL / BLOCKED**（Leader 通用门禁后独立评审） |
| **T1 阶段 A** | Confluence 全文 `t1-cases.md` + `test_cases.json` + 设计追溯（阶段 A 不要求 XMind） | **Block / Revise / Pass** |
| **T2** | `multica-test-t2-coverage` 输出 | 评估完成 / 评估 BLOCKED |
| **T3** | 合并报告 + UI mapping + Apifox JSON | **PASS / FAIL / BLOCKED**（Leader 门禁） |

**Pass ≠ 导入 JIRA 授权。** 本 role **永不**调用 `import_to_tracker.py`。

智能体指令见 [`references/agent-instructions.md`](references/agent-instructions.md)。

---

## T1 审核（Block / Revise / Pass）

### 输入（缺主交付 → Block）

| 必需 | 说明 |
| --- | --- |
| 用例主交付 | Confluence 全文 `t1-cases.md` 或功能用例 JSON（`jira_key` + `functional[]`） |
| 需求依据 | Jira AC / 已采集 PRD |

> 阶段 A **不要求**生成 `test_cases_{JIRA_KEY}.xmind`（XMind 与 JIRA 导入属于人工口令后的阶段 C）。若在阶段 C 或人工补充场景下提供了 XMind，一并核对 Key 与内容一致性。

**材料源（有其一即可还原 functional，不必要求评论里贴 JSON 路径）：**

- Confluence 全文 `t1-cases.md`，或
- 功能用例 JSON（`jira_key` + `functional`），或
- XMind：`test_cases_{JIRA_KEY}.xmind`（仅阶段 C 或含 Issue 附件时），或
- 已导入的 JIRA/测试管理平台 用例集（步骤 + 预期）

**用例源与需求依据都缺** → Block，列出缺失项后停止。

### 审核顺序（不可跳步）

1. **锁定材料** — Key 与 Confluence 页面 / JSON（及阶段 C 如有 XMind）一致；缺材料 → Block
2. **机械校验** — steps/expected 等长；无 P0；无 wiki/TBD/缺少Figma/XXX；module 用 `/` 分层
3. **需求对齐** — AC 对照表；假覆盖；**用法二分**（操作桶应进步骤，规则桶不得进 expected）
4. **可执行性** — **P1 全审**；P2/P3 **抽样**（至少每模块 1 条 P2 + 1 条 P3，大模块可增抽）；检查入口路径、权限语义、造数、预期可判定、优先级 P1/P2/P3
5. **结论** — Block | Revise | Pass + 强制输出模板

详细勾选项见 [`checklist.md`](checklist.md)。

### 严重级别

| 级别 | 典型 |
| --- | --- |
| **Critical** | 缺交付；结构崩坏；大面积占位；KB 规则当 AC；写死密码 |
| **Major** | AC 缺口；假覆盖；无入口；P0 或优先级错乱 |
| **Minor** | 标题啰嗦；个别预期可更贴文案 |

| 结论 | 条件 |
| --- | --- |
| **Block** | Critical 或材料不足 |
| **Revise** | 无 Critical，有 Major |
| **Pass** | 无 Critical；Major=0（或用户书面接受）；可有 Minor |

Revise 且用户授权修改 → 改 JSON 并更新 Confluence `t1-cases.md`（阶段 A 不生成 XMind；仅已进入阶段 C 时再由 `multica-test-t1-design` 的 `generate_xmind.py` 重生 XMind）→ **再审一轮**；仍不 import。

### T1 输出模板（强制）

```markdown
# 用例审核报告 — {JIRA_KEY}

## 结论
**{Block|Revise|Pass}** — {一句话}

## 材料
- Confluence: {url}
- JSON: {path}
- XMind: {阶段 A 为 N/A；阶段 C 填 path}
- 需求依据: {摘要}
- 功能用例数: {n}

## Critical / Major / Minor
- …

## AC 覆盖对照
| 验收点 | 覆盖用例 | 状态 |
| --- | --- | --- |

## 知识库/历史使用抽查
- 操作桶写入步骤: 是/否/部分
- 规则扩写: 无/有

## 导入建议
- Block/Revise: 禁止导入；先修订 JSON 并更新 Confluence（阶段 A 不生成 XMind）
- Pass: 可提交人工确认；**本 skill 不执行导入**。确认后对 Tester 下达「审核通过，导入 JIRA」（阶段 C 再生成 XMind 并导入）
```

---

## T2 / T3（Leader 门禁风格）

### T2 额外检查

- [ ] 材料 5 项在评论中可追溯
- [ ] 未写成「测试报告 PASS/FAIL」
- [ ] 「实现未交付」与「需补用例」分开列

### T3 额外检查

- [ ] G2.5 + deploy_url 一致
- [ ] UI：`functional` 条数 = pytest 收集数
- [ ] Apifox 报告路径存在
- [ ] 合并报告逐条 AC 有证据

### T2/T3 输出格式

```text
【测试产物评审】<阶段 T2|T3> <链接或路径>
结论：PASS / FAIL / BLOCKED
阻断项：
- ...
建议项：
- ...
轮次：第 N / 3 轮
```

---

## 边界

- 只评测试产物，不评实现代码
- 不替代 Leader `multica-verification`
- 第 3 轮仍 FAIL → 升级人类
- **即使**用户对本 Agent 说「导入 JIRA」，也**禁止**执行 import
