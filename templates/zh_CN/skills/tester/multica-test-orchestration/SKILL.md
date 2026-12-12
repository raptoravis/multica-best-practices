---
name: multica-test-orchestration
description: Tester T1/T2/T3 编排与门禁：子 skill 路由、Issue 评论拼接材料、BLOCKED 中断名单。整合 acceptance-verifier-squad；@Tester 首选挂载。
version: 1.0.1
metadata:
  orchestrates:
    - multica-test-t1-design
    - multica-test-t2-coverage
    - multica-test-t3-ui-automation
    - multica-test-t3-api-automation
    - multica-platform-jira
    - multica-platform-knowledge-base
    - multica-platform-apifox
---

# Test Orchestration（验收标准验证者 · 编排）

你对实际行为验证负责。默认按下文针对性回归分支补验证缺口；正式阶段明确启用时再分 T1/T2/T3。部署型 T3 仍必须等待 G2.5 PASS，已有真实环境证据可复用，不要求 DevOps 每单出场。

> **本 skill 不属于 T1/T2/T3 任一阶段**，是跨阶段编排入口：路由、评论拼接、BLOCKED、T3 合并裁决。整合自 `acceptance-verifier-squad`；方法细节在各 `-t1`/`-t2`/`-t3` 子 skill。


## 控制面只读检查的任务内交付

CONTROL_PLANE_READONLY

仅当用户明确限定为桥接 / 派发 / 任务记录等控制面只读检查，排除业务实现、产品自动化、配置修改与部署，且 Leader 已记录范围和适用门禁时，使用此分支；它优先于下文及附件中针对产品测试的外部发布示例。

- 完整用例 Markdown / JSON、步骤与预期、AC 追溯、版本号及真实 CLI --help 依据可作为当前 Issue 附件交付，以任务 / 评论 / 附件的稳定引用定位。不要求为此额外开通 Confluence、JIRA、Apifox 或生成 XMind，不进行未授权的外部发布；完整内容与独立评审不能省略。
- 只读命令依据可来自当前已安装 CLI 的 --help；不执行产品命令时，不把产品测试路径、产品部署或不存在的产品变更作为本控制面检查的前置。产品上下文存在则读取可访问证据；不能把运行目录缺少文件说成产品没有该文件。
- 非产出者仍须独立评审用例及检查证据，必要时 Block / Revise；生产者不能批准自己。T1 审核不是实际执行通过。控制面 CLI 检查不冒充产品 T3 自动化、G2.5 PASS、完整宿主隔离验证或业务验收。
- 只核验当前任务凭据允许读取的记录。权限、可见性或审计覆盖不足的项保持 UNOBSERVED / BLOCKED 并说明限制，不能靠放宽范围或自述判 PASS。G0/G4 与既有派发 / 恢复身份保留，不能提前完成源任务。

除下方已批准的普通针对性回归外，其他业务任务继续遵循下文产品测试、团队平台及导入授权规则；此分支不是通用跳门禁开关。

## 普通任务的针对性回归（默认）

本节适用于 software-development / bug-fix 已在 G0 确认的针对性验证，优先于下文及附件中的完整 T1/T2/T3 示例；CONTROL_PLANE_READONLY 的特定范围约束保持不变。reviewed 的 Required 阶段与专业评审不得通过本节跳过。

1. 从当前 Issue / 稳定引用读取 AC、diff / 版本、产品 MULTICA.md 与已有测试证据；只补具体缺口，不强制创造 PRD、T1/T2 文档或外部用例平台。
2. 按 MULTICA.md 运行相关真实回归与必需检查；回传命令、版本 / 环境、关键输出、完整日志引用、逐项 AC 和限制。短报告放当前 Issue；作者自测不作为独立证据。Leader 核验非产出者实际执行记录与覆盖，可信已覆盖部分不重复跑。
3. 正式设计用例、覆盖评估或部署型自动化被明确要求时，才进入下文对应 T1 / T2 / T3 子 skill。只进入必需分支，不自动补齐所有阶段或外部发布 / 导入。已明确要求的正式产物仍遵循其落地、评审与授权规则。
4. 无部署范围执行真实本地回归，不宣称部署型 T3 PASS；部署型 T3 仍硬依赖同版本 G2.5 环境证据，不以 mock 替代。保留独立验证及高风险或不确定时的 G0/G4 人类升级确认（常规任务客观达标且无高风险时自动放行）；缺必需输入 / 能力 / 环境为 BLOCKED。

## 验收结论与自动推进

验收确认规则：Tester 用实际执行证据逐项确认其验收范围 PASS 后，自动回报 Leader 并推进后续必需步骤，不向人类索要“是否通过 / 是否继续”的重复确认。Leader 核验可复用的独立证据，reviewed 自动继续 Required 专业评审；全部 AC、必需门禁与交付条件齐备即自动 G4 / Done，不因 G4 标签停等人类。明确 FAIL 自动退原作者修复并复验；暂时环境阻塞按有界恢复继续。只有证据不足、结果矛盾、主观验收无法判断或缺少无法自动补齐的关键输入，导致无法确认通过时，才暂停并一次列出具体疑点与待人类裁决项，未获明确回复不视为通过。本条针对验收确认；合入 / 发布权限等独立授权仍须满足，已有适用批准直接复用，不再额外索要验收确认。

## 本地 dev 集成验收（含 reviewed）

LOCAL_DEV_ACCEPTANCE

Leader 派发 `stage: LOCAL_DEV_ACCEPTANCE` 时使用本分支，适用于 software-development / bug-fix / software-development-reviewed 的合入后本地 dev 固定快照验收。本分支优先于下文与附件中的 T3 任务卡、部署 URL / G2.5 及外部平台材料要求；不是部署型 T3，不替代明确要求的线上 AC。CONTROL_PLANE_READONLY 的范围不变。

1. 读取原单 AC、产品 MULTICA.md、merge SHA、线上部署版本信号及固定的本地验收 SHA。按 `multica-verification` 的同步规则，核对实际 HEAD 在同步后、执行前及执行后均等于本地验收 SHA，且验收目录没有非预期改动；仅祖先包含或 merge 命令成功不够。
2. 在该快照启动真实本地应用 / 依赖，使用隔离测试数据，执行逐项 AC 与相关回归。不得用 mock、自测自述或旧版本结果顶替；缺真实本地输入 / 权限 / 依赖为 BLOCKED。线上 dev 后续合入不改变本次验收目标。
3. 回传 `stage: LOCAL_DEV_ACCEPTANCE`、三类 SHA、实际 HEAD 核对、本地配置 / 依赖、逐项 AC → 命令 / 动作 / 结果、完整日志稳定引用及限制；PASS 时写明自动下一步、人类待决项为无，无法确认通过时才列具体疑点与需裁决内容。报告可落原 Issue 附件或产品约定位置；不为该本地报告强制新增 Confluence、Apifox ID、G2.5 或 deploy_url。确实使用的平台材料仍须可核验。
4. reviewed 保留全部已启用 Required 用例 / 覆盖评估与两层评审：Leader 通用门禁先过，再由非报告产出者 TestReviewer 按 `multica-review-test` 的同名分支评审本地报告。报告 PASS 不等于专属评审 PASS，Reviewer 不改报告、不自审；返工与复审按原门禁处理。不得借本分支省略已明确要求的 T1 / T2 或线上 T3。

## Platform 协作

| Platform skill | 本 skill 用途 |
| --- | --- |
| `multica-platform-jira` | T2/T3 前读 Issue 全评论（`get-issue` / 等价） |
| `multica-platform-knowledge-base` | T1 Step 0（经 `multica-test-t1-design`） |
| `multica-platform-apifox` | T1 并行场景 + T3 跑批（经 t1-design / t3-api-automation） |

T1 采集（JIRA / Confluence / Figma）经 `multica-test-t1-design` → platform-jira / confluence / figma。凭据与 CLI **只查 platform skill**。

## 子 skill 路由（必须 Read 后再做）

| 阶段 | Skill | 产出 |
| --- | --- | --- |
| 编排/门禁 | 本文件 | 阶段卡、BLOCKED 原因 |
| 本地 dev 集成验收 | 本文件的 LOCAL_DEV_ACCEPTANCE 分支 | 固定 SHA 本地报告；reviewed 保留两层门禁 |
| T1 测试设计 | `multica-test-t1-design` | Confluence 用例全文 + Apifox 场景 + e2e 规划 |
| T1 质检 | `multica-review-test` | 审 Confluence；👤 口令后 XMind/JIRA |
| 并行接口场景 | `multica-platform-apifox` | 按 API 契约补场景（AI 分支） |
| T2 | `multica-test-t2-coverage` | Confluence 增量 + Apifox + MULTICA §2 e2e 入库 |
| T3 接口 | `multica-test-t3-api-automation` → `multica-platform-apifox` | Apifox 日志 + 参与总报告 |
| T3 UI | `multica-test-t3-ui-automation` | pytest+Playwright 1:1 执行 |
| T3 裁决 | 编排合并两侧证据 | 唯一 PASS/FAIL/BLOCKED |

智能体可复制指令见 [`references/agent-instructions.md`](references/agent-instructions.md)。  
Skill 交叉引用见 [`references/skill-inventory.md`](references/skill-inventory.md)；T3 合并报告见 [`references/t3-merge-report.md`](references/t3-merge-report.md)；**自动化入仓**见 [`references/automation-assets-lifecycle.md`](references/automation-assets-lifecycle.md)。

## 任务卡（缺则停止）

```text
stage: LOCAL_DEV_ACCEPTANCE | T1 | T2 | T3 | parallel-api
issue:                  # Multica 与/或 Jira Key
ac_source:              # Issue/PRD 带编号 AC- 原文位置
```

T2 / T3 材料：**只从本 Issue 描述 + 全部评论（含附件名）拼接**。拼不齐 → **中断**，输出缺失名单，等人类在评论补齐后再继续。禁止臆造，禁止用本机 mock / 未在评论出现的 URL 顶替。

## 从评论拼接（强制）

进入 T2 / T3 / parallel-api 前，必须 `jira_cli.py get-issue --comments`（或等价读全评论），按下面识别并填任务卡。

| 字段 | 评论里出现任一即可 |
| --- | --- |
| `g2_pass` | Leader 明确写 G2 PASS / G2 汇合判门 PASS |
| `g2_sha` / 变更 | 合入 SHA、前后端 commit、变更文件表、或 MR/PR 链接 |
| `api_contract` | Apifox/OAS 链接，或明文 **N/A + 复用哪条接口/链路** |
| `g25_pass` | Leader/DevOps 明确 **G2.5 PASS**；仅「G2.5 N/A」→ 自动化缺 deploy 证据（除非同时有 deploy_url 且 Leader 书面允跑） |
| `page_url` | 被测页 URL；未写则可与 deploy_url 相同（评论须写明） |
| `ui_auth` | 仅跑 UI 时：`auth_mode=none` 或「账号走 Secret 变量名」。**禁止采用评论里的明文密码** |
| `apifox_project_id` / `environment_id` / `scenario_ids` | 数字 ID 或场景链接；契约 N/A 且本迭代无接口自动化 → 三项标 **N/A（非缺失）** |

冲突时：**较晚的 Leader 评论优先**。只出现分支名、没有 SHA/文件表/MR 链接 → 变更项仍算缺失。

### 缺失则中断（输出给人类）

```markdown
## 中断：待人类在 Issue 评论补充

阶段: T2 | T3
Issue: {id}

### 已从评论拼接
- {字段}: {摘录来源评论摘要}

### 缺失名单（请按右列格式回评论）
| 缺失项 | 请补充 |
|--------|--------|
| g2_sha / 变更文件或 MR 链接 | 例：SHA + 文件列表，或 GitLab MR URL |
| api_contract | Apifox/OAS 链接，或：N/A（复用 xxx） |
| g25_pass | G2.5 PASS 或明确未过 |
| deploy_url | 可访问的环境 URL |
| apifox_project_id | 数字，或 N/A |
| apifox_environment_id | 数字或环境名，或 N/A |
| apifox_scenario_ids | 场景 ID 列表，或 N/A |

补齐后回复「继续 T2」或「继续 T3」。
```

## 门禁（不可协商）

- **不因为**能编译、单测过了、实现者说没问题 **就判通过**
- **不把 BLOCKED 转成 PASS**
- **G2.5 未 PASS 时禁止 T3 自动化**；禁止用本地 mock 替代部署环境
- **G2.5 N/A**：无 deploy_url → T3 自动化 **BLOCKED**；有 deploy_url + Leader 书面允跑 → 可跑，报告注明降级
- **人工附录**（仅 Leader 书面授权）：可列手工结果，标题须「非自动化、不替代 G2.5」；**不得**因此把整单自动化判 PASS（见 `t3-merge-report.md`）
- T1 导入：必须 `multica-review-test` 非 Block，且用户/Leader **明确导入口令**
- T2 结论只允许「评估完成 / 评估 BLOCKED」，**禁止**写成验收 PASS/FAIL
- 接口用例不导入 JIRA

## T1 流程

1. 锁定 Issue + AC- 原文
2. `multica-test-t1-design` — Confluence **全文** t1-cases（**不 XMind**）+ 并行 Apifox（契约就绪后）
3. `multica-review-test` — 审 Confluence
4. 👤 口令后：XMind → 团队自备 `import_to_tracker.py`（阶段 C；先核验 T1 导入契约与适配器）
5. 规划 e2e / API manifest 路径（**MULTICA.md §2**；T2 落库）

Leader 判 T1 门（Confluence 链接 + Apifox 摘要）。

## T2（仅 G2 PASS 之后）

凑齐评论材料 → `multica-test-t2-coverage`：Confluence 增量 + Apifox 补场景 + **Playwright 写入 MULTICA §2 e2e 路径** + manifest 更新 → commit deploy branch。

## T3（仅 G2.5 PASS + URL 之后）

先凑齐 `g25_pass` + `deploy_url`。

| 条件 | 执行 |
| --- | --- |
| 已确认用例 + page_url + **e2e 脚本在 deploy branch**（路径见 MULTICA §2） | `multica-test-t3-ui-automation` |
| 契约非 N/A + manifest 或 Apifox 三 ID 齐 | `multica-test-t3-api-automation` |
| 都齐 | 都跑，再合并一份 AC 报告 |
| 该跑的一侧材料缺 | 该侧中断；另一侧可跑。有 AC 只能靠缺失侧验证 → **整单不得 PASS** |

无 UI 通道时 Apifox 材料仍按契约要求；无接口通道时 Apifox 三 ID 标 N/A **不算缺失**。

**禁止**使用 `xmind-ui-automation`、`playwright.git`、`req-figma-ui-automation` 作为 T3 UI 前置。

合并报告模板：[`references/t3-merge-report.md`](references/t3-merge-report.md)。**FAIL/ERROR 分诊**：[`references/t3-failure-triage.md`](references/t3-failure-triage.md)（**@Tester** 负责；用例问题自修，产品问题派 FE/BE）。报告对应 G3。

## 为什么有效

编排与内容 skill 分离：Tester 只挂载本 skill 即知阶段路由与硬门禁，子 skill 可独立演进。
