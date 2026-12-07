# software-development-reviewed

**可选外部实施（实验性）**：加 `external`（成员入口保留 `hand-off`；Agent 入口先加 `external` 再指派），复制需求给外部，内部 blocked 等待。负责人明确说“外部已完成”即 G4，无需 PR、commit hash 或额外验收回复；其他工作全部由外部负责。内部环节 `SKIPPED_EXTERNAL`，未选择的任务保持以下原流程。见[人工交接协议](../../skills/leader/multica-verification/references/external-implementation.md)，真实联调待验证。

> **宿主预检与必需技能**：初始化只读核对角色必需 `multica-*` 技能绑定与宿主证据，保留所有已启用技能和日常配置，不限制任务使用其他技能；缺少必需 `multica-*` 技能时报告 BLOCKED。G0 与 G4 均遵循「能客观确认则自动放行，仅遇真实高风险改动或无法确定时请人类确认」。见[预检说明](../../../../docs/zh_CN/role-skills-architecture.md#宿主预检与必需技能)。

在 `software-development` 基础上，为**除 Leader、DevOps 外的每个常规产出角色**配备**专属 Reviewer**，形成「通用门禁 + 专业产出物评审」两层质量保证。

## 什么时候用

首次可用[统一入口](../../../../QUICK-START.md#推荐统一入口) `python multica-setup.py --mode run --starter software-development-reviewed`，自动发现工具、复用认证与选择、建立评审开发队及修复队并初始化产品上下文；可选 `--bridge` 配置共享工作区同步接口，成功后按终端提示继续。以下保留独立脚本操作。

需要 Agent 代办首次配置时，在模板库调用实验性 `multica-setup` 宿主 skill，并说明使用本评审 Starter；它不加入本小队绑定。见[使用入门](../../../../GET-STARTED.md)。

自动化首次配置与重复运行验收的范围见[统一入口验证](../../../../docs/zh_CN/onboarding-validation.md)。

自动建队：在仓库根目录运行 `python scripts/multica-sync/launch.py --starter software-development-reviewed`，默认预览 15 人组合；加 `--mode run` 执行。参见[同步说明](../../../../scripts/multica-sync/README.md)。

可选共享区 → 个人区使用单任务桥接：一条共享 Issue 对应一张带源编号前缀的个人执行任务，后台直接分配固定小队，保留独立核验、自动放行（仅高风险或无法确定时人工 G0/G4）与幂等回传，不创建接口父镜像或执行子任务。见[单任务指南](../../../../docs/zh_CN/single-task-bridge.md)。

默认初始化会扫描项目标识与测试配置，自动补齐可靠事实；只有剩余必需项无法确定时才询问。完整仓库重跑不重复提问；明确暂缓的事实保留 PENDING。见[统一入口](../../../../QUICK-START.md#推荐统一入口)。

默认小队名：`DevReviewSquad`。

内置 `squad-bootstrap.example.json` 同样配套本 Starter 的指令和 15 人名单；直接调用 Python 入口且未使用本地配置时也会使用这套组合。

- 你需要的不只是「流程走完了」，还要「产物本身专业、经得起推敲」。
- 团队对架构设计、UI、需求、前端/后端实现、测试产物有较高的专业把关要求。
- 希望专业评审意见**独立于实现者**，并由 Leader 统一收敛、指派修改、循环复审。

如果你只想要轻量流程，用 `software-development`（仅 Leader 触发 multica-verification 通用门禁即可）。

## 与 software-development 的差异

| 维度 | software-development | software-development-reviewed |
| --- | --- | --- |
| 门禁层数 | 1 层：Leader 通用门禁（multica-verification） | 2 层：通用门禁 + 专属 Reviewer 专业评审 |
| Reviewer 定位 | 仅 G1 业务评审（单点） | 每角色专属 Reviewer，做 per-artifact 专业评审 |
| 评审触发 | Leader 触发 | Leader 在通用门禁 PASS 后派发 |
| 评审结论去向 | 直接进设计判门 | 汇报 Leader → Leader 指派作者修改 → 复审（≤3 轮） |
| 适用场景 | 通用协作 | 高专业把关要求 |

## 角色与专属 Reviewer 映射

| 产出角色 | 专属 Reviewer | 评审 Skill | 评审关注点 |
| --- | --- | --- | --- |
| @ProductManager（PRD） | @ProductReviewer | multica-review-product | 范围/目标/验收标准是否清晰可测、是否遗漏关键约束 |
| @Architect（设计） | @ArchReviewer | multica-review-architect | 架构合理性、扩展性、与验收对齐、技术风险 |
| @Designer（UI） | @DesignReviewer | multica-review-designer | 交互合理性、可访问性、与设计系统/验收一致 |
| @FrontendDev（前端实现） | @FrontendReviewer | multica-review-frontend | 与 UI/API 契约吻合度、组件质量、单测是否合理充分 |
| @BackendDev（后端实现 + API 契约） | @BackendReviewer | multica-review-backend | 契约质量、与设计吻合度、错误处理、单测是否合理充分 |
| @Tester（用例 / 测试报告） | @TestReviewer | multica-review-test | 用例覆盖深度、覆盖率文档合理性、与验收逐条对应 |

> Leader 与 DevOps **不配**专属 Reviewer：Leader 是编排者（既判门又评审会同源）；DevOps 产出是部署 URL，已由 CI 硬门禁覆盖。

## 两层门禁怎么走

```
产出角色完成产物
   → Leader 通用门禁：multica-verification skill 复跑验收标准/流程（只管对不对）
   → 若 PASS：派对应专属 Reviewer 用 multica-review-* skill 做专业分析（只管专不专业）
       → 若评审 PASS：产物放行，推进下一阶段
       → 若评审 FAIL：专属 Reviewer 输出结论+修改清单，汇报 Leader
            → Leader 指派对应产出角色修改
            → 修改完再审专属 Reviewer（同一人）
            → 最多 3 轮；第 3 轮仍不通过 → 升级人类判定
   → 若 FAIL：退回作者，按通用门禁 FAIL 计数（连续 3 次升级人类）
```

两层任一 FAIL 都退回，**轮次独立计数但共用「3 次上限」阈值**。

## 关键约束

- 专属 Reviewer **不代替作者修改**，只输出结论与修改清单，并汇报给 Leader。
- Leader **不得用自己的评审结论替代通用门禁**，也不得代替专属 Reviewer 批准。
- 专属 Reviewer 与产出角色**不同源**；同一产物复审必须由同一专属 Reviewer 执行。
- 其余路由 / 阶段门禁 / 证据 / 失败处理 / 升级人类规则，与 `software-development` 完全一致。

## 配套文件

可用实验性宿主 skill `multica-create-issue` 描述需求并指定本评审 Starter，自动创建和分配任务；默认不启动模型，保留 G0/G4。见[需求建单](../../../../GET-STARTED.md#4-描述需求自动创建任务)。

- `squad.md`：完整 Squad 指令（含两层门禁与专业评审子循环）。
- `issue.md`：Issue 模板（同 software-development，无需为评审额外增填字段）。
- 专属 Reviewer Agent：`arch-reviewer` / `design-reviewer` / `product-reviewer` / `frontend-reviewer` / `backend-reviewer` / `test-reviewer`。
- 专属评审 Skill：`multica-review-architect` / `multica-review-designer` / `multica-review-product` / `multica-review-frontend` / `multica-review-backend` / `multica-review-test`。
