# Roadmap / 路线图

## v0.1（当前 / Current）

```text
Software Development Starter
├── 7 角色（Leader / Architect / Designer / FrontendDev / BackendDev / Tester / Reviewer）
├── 1 Squad（条件路由：任意角色可缺失）
├── 6 Skills
├── 1 Issue 模板（含「涉及端」范围声明）
└── 1 Workflow
```

## 内部版回流迁移 / Internal-edition back-migration

> 本仓库与一份内部版（CORP）同源分叉。以下为把内部版已验证能力回流到公开版的批次计划 / Batched plan for back-porting validated capabilities from the internal fork.

| 批次 | 内容 | i18n |
| --- | --- | --- |
| **B1** | 5 篇方法论文档（`FLOW` / `role-skills-architecture` / `test-automation-in-repo` / `multi-repo-and-issue-links` / `platform-collaboration`）+ `templates/MULTICA.md` | 双语同步 |
| **B2** | 新增 9 个 skill：`multica-backend-impl`、`multica-frontend-impl`、`multica-test-orchestration`、`multica-test-t1-design`、`multica-test-t2-coverage`、`multica-test-t3-ui-automation`、`multica-test-t3-api-automation`、`multica-platform-apifox`、`multica-platform-figma` | zh_CN 先行 |
| **B3** | 升级现有 skill（6 个 `multica-review-*`、`multica-technical-design`、`multica-pm-requirement-spec`、3 个 `multica-artifact-*-sync`、`multica-platform-jira` / `-confluence` 脚本增强、`multica-manage-skills`） | zh_CN 先行 |
| **B4** | agents / squad 同步；移除被取代的 `multica-test-design` / `multica-test-automation` / `multica-artifact-test-sync`；README / AGENTS / CHANGELOG 收尾 | 双语同步 |

### 迁移红线 / Migration red lines

- 不引入内部域名 / IP / 账号体系变量，一律占位化 / no internal hosts, IPs, or account-system env vars — placeholders only
- 不迁移绑定公司内部系统的实现（`multica-design-ui-impl` 的 BOSS / AngelAlign、`multica-platform-knowledge-base` 的 138 Bridge、`import_to_jira.py` 的 SynapseRT）/ skip company-coupled implementations
- 保留公开版既有 skill 名，只做内容升级、不做重命名 / keep public skill names; upgrade in place, no renames
- Skill 英文版可滞后，但 `docs/` 与根目录文档必须中英同步 / skill `en_US` may lag, but `docs/` and root docs stay in sync

## 近期 / Near term

- [x] 提供中英同页 [GET-STARTED](./GET-STARTED.md)，说明 `multica-setup` skill 的调用与必要人类步骤；真实接入验证仍单独跟踪 / provide a bilingual guide to invoking the host skill and required human actions; real onboarding validation remains separate

- [ ] 实验性宿主引导 skill `multica-setup` 的真实接入验证：单仓 / 多仓、探测器未识别的配置、缺认证 / 非终端、失败恢复与完整上下文零提问重跑；已提供中英文指令，验证前不纳入产品小队或宣称 Copy. Paste. Run. / Validate the experimental host onboarding skill on real single/multi-repo setup, detector gaps, missing auth/nonterminal operation, failure recovery and prompt-free complete repeats; bilingual instructions exist, but promotion into product Squads or proven Copy. Paste. Run. awaits evidence.

- [x] 默认初始化统一补齐必需项目事实与宿主只读预检：按项目标识发现多种目录布局，只询问无法确定的必需项；保留全部 Codex 技能及日常配置，分层报告证据并保留人工 G0/G4 / integrate manifest-driven required-context completion and read-only host preflight, preserve all Codex skills/configuration, and keep evidence distinctions and human G0/G4

- [x] 统一入口终端默认中文、output-lang独立选择语言，分阶段和窄终端排版；定位原生CLI认证失败，提供脱敏分类诊断与终端原位重输Token恢复 / localized readable console independent of template language, safe native failure categories and in-place masked token recovery

- [x] 项目初始化采用建议确认与编号引导，未知事实保留 PENDING 不妨碍先建队，重复运行不反复提问；开工前通过统一入口完善，避免用户填写内部字段或编造测试配置 / recommendation-based onboarding and numbered completion defer unknowns without blocking initial Squad setup, preserve prompt-free repeats and require execution facts before real work

- [x] 统一入口交互提问解释用途并给出示例、缺省 / 回车 / N/A 规则；`--help` 完整说明参数、实际缺省和缓存回退，并提供命令示例及字段参考 / explain interactive inputs with examples and default/Enter/N/A rules; provide complete option meanings, effective defaults/cache fallbacks, commands and field reference in help

- [x] macOS ARM64 真实验证：100 项初始化及 164 项桥接测试通过，官方 CLI 与隔离 API 的真实终端首次配置 / 零输入重跑通过；修复目录别名误报，保留手动工作流与双语证据说明 / actual macOS ARM64 regression and native-CLI cold/repeat terminal acceptance passed; fix ancestor-alias containment errors and retain the manual workflow and bilingual evidence guide ([validation](docs/en_US/onboarding-validation.md))

- [x] 统一入口与建队、登录辅助迁为跨平台 Python，直接复用项目与桥接 Python CLI；无需 PowerShell，保持首次交互补齐、缓存重跑与配置/状态兼容，同步双语文档和跨平台离线测试 / migrate unified onboarding and bootstrap/login helpers to Python, reuse project/bridge CLIs without PowerShell, preserve terminal completion, cached repeats and config/state compatibility, with bilingual docs and portable offline tests

- [x] 统一入口交互补齐 `MULTICA.md` 未知字段并保存，已知事实与用户说明保留，可选项集中声明不适用，完整上下文重复运行零提问；预览与无人值守缺项保持无写入 / complete unknown project facts through terminal prompts, preserve declared context and notes, group optional N/A choices and reuse complete files without questions; keep preview and incomplete unattended paths write-free

- [x] 快速上手仅说明当前统一入口用法，移除旧步骤对照与旧分步参考，详细辅助脚本说明通过专门文档链接访问 / keep quick starts focused on current unified usage, removing legacy comparisons and step references in favor of detailed guide links

- [x] 根目录只保留统一 Python 入口 `multica-setup.py`，其余辅助脚本进入 `scripts/`，同步调用链、测试夹具和双语高级参考；保持本地配置与桥接状态路径 / keep one root Python entry point, relocate helpers under scripts and align invocations, fixtures and bilingual references without moving config/state

- [x] 快速上手逐步自动化：统一入口发现工具、复用认证与目标选择、串联双队和产品初始化、接口配置、桥接启停与本人任务接入；默认只读，不把进程在线视为模型授权/工作区监视/宿主隔离通过 / unified onboarding, cached auth/selection, Squad and repo setup, interface, lifecycle and explicit task enrollment; read-only by default, with execution capabilities still unverified

- [x] Step 5 项目初始化脚本：只读探测与缺失 `MULTICA.md` 草稿创建，保留已有文件，报告选定平台与实际宿主的待核验项；本地检查不替代平台连通性、技能隔离或业务验收 / Step 5 project setup with read-only inspection, create-only context drafts and platform/host gaps; static checks do not establish connectivity, skill isolation or acceptance

- [x] 统一默认与推荐 Starter 为 `software-development`，同步双语入口、快速上手与桥接示例；专职评审版按需显式选择 / align the default and recommended Starter as `software-development` across bilingual entry points, quick start and bridge examples; dedicated review is an explicit option

- [x] 脚本分步快速上手：登录、一次性 API 配置、自动建队、可选 Codex 参数与 v2 后台桥接，附双语检查与排障；不代表 v2 真实联调已通过 / bilingual script quick start covering login, one-time API settings, bootstrap, optional Codex arguments and v2 background bridging, with checks and troubleshooting; this does not establish live v2 validation (quick-start.md / quick-start.en.md)

- [x] 接口 Agent v2 真实双路联调（2026-12-04）：开发 pretty 功能与参数大小写缺陷分别进入正确小队，实际实现、独立测试/评审及共享区 G4 回复后由接口汇总自动回传；主仓桥接 197 项通过，两次均核验唯一父子任务/最终回传、全部成员回复无回声、重复单轮去重与专用后台停止。仅验证本地 CLI 范围，业务与部署试点仍待完成 / real v2 development/fix integrations passed with distinct roles, shared-source acceptance and interface return; 197 bridge tests passed in main, with unique parents/children/final returns, full member-reply delivery, no echoes, deduplication and worker stop; local CLI scope only, business/deployment pilot remains pending

- [x] 旧版 v1 桥接配置交互选择两区与 Squad，内置只读列表查询，无需复制 UUID；保留参数方式 / legacy v1 interactive bridge workspace and Squad selection with built-in read-only discovery and unattended parameters

- [x] 独立跨工作区桥接入口：只读配置、预览、单次/持续/后台、显式公开摘要回传与离线恢复测试 / separate workspace bridge with read-only setup, preview, once/polling/background, explicit public results and offline recovery tests
- [x] 旧版 v1 桥接 setup 只需两区 UUID：识别当前成员与本仓库 Squad，实际指派 Squad，由平台路由 Leader 并注入小队指令；共享建队命名，支持 `--starter` / `--squad` / `--member`，旧 `--agent` 兼容，固定 ID 且不静默改派。保留 G0/G4、`in_review`，仅父 Issue done + Leader 公开摘要后回传 / legacy v1 bridge setup needs only two workspace UUIDs, resolves the current member and repository Squad, assigns that Squad for platform Leader routing with Squad Instructions, shares bootstrap naming and supports optional selectors plus legacy direct mode; fixed routing and normal gates remain, with return only after parent done and the Leader's public summary
- [x] 旧版 v1 跨工作区桥接真实隔离冒烟：在线 Squad Leader 接单与只读执行、in_review 门禁、独立核验后自动回传、重复单轮去重；发现并修复 Windows 换行问题 / legacy v1 real isolated bridge smoke test with live Squad Leader execution, review hold, independent acceptance, automatic return and repeat-cycle deduplication; Windows newline issue found and fixed (see docs/zh_CN/workspace-bridge.md / docs/en_US/workspace-bridge.md)
- [x] 旧版 v1 跨工作区真实小功能开发联调：Leader、实现者、独立 Tester、独立 Reviewer 实际协作，交付 status JSON、32项新增测试及评审证据；按范围裁剪设计/部署阶段，发起方独立核验集成后由 Leader 完成并自动回传 / legacy v1 real small-feature round trip with distinct coordination, implementation, test and review runs, status JSON, 32 new tests, scoped gates, independent integration acceptance and automatic completion return
- [ ] 真实业务需求交付试点：跨端接口、CI/CD部署和人类业务验收；本地CLI小功能按范围将这些阶段标为N/A / business-delivery pilot with cross-service contracts, CI/CD deployment and human business acceptance; those stages were N/A for the local CLI feature
- [x] 启动脚本按 Starter 同步选择小队指令和 9 / 15 / 5 人成员组合 / launcher selects matching instructions and 9 / 15 / 5--agent squads by Starter
- [x] 默认示例配置对齐专职评审指令与 15 人名单 / align the default example's reviewed instructions with its 15--agent roster
- [x] 启动入口通过 `--agent codex` 合并 Codex Agent 参数预检查、备份和验证 / consolidate Codex argument preflight, backup and verification in the launcher
- [x] 启动入口复用 CLI 默认工作区，建队与参数设置使用同一 UUID / reuse the current CLI workspace consistently across bootstrap and argument setup
- [x] 按 Starter 使用英文小队名 `DevSquad` / `DevReviewSquad` / `BugfixSquad`，保留 Starter 后缀，仅按当前名称创建或复用 / use English Starter display names with Starter suffixes and create or reuse by current names only
- [x] Starter-first 结构：`templates/` 为唯一入口 / Starter-first structure with `templates/` as the only entry
- [x] Bug Fix Starter（跳过 Architect 的最小组合示范）/ minimal combo that skips Architect
- [x] 前后端拆分 + 条件路由（任意角色可缺失，Issue 声明「涉及端」）/ frontend/backend split with conditional routing
- [x] 国际化布局：README 双语切换 + `templates/`、`docs/` 按 `zh_CN/` / `en_US/` 双目录存放 / i18n layout with bilingual README and zh_CN/en_US template trees
- [ ] 产品流程编排验证：完整流程 / 无设计 / 无前端 / 无后端 四种小队跑真实需求 / validate four squad variants on real requirements
- [ ] Technical Research Starter（Researcher → Leader 判门（multica-verification skill）→ Human）
- [ ] 更多技术栈验证命令对照表（Java、Rust、monorepo）/ more stack-specific verification command tables
- [ ] 填好假数据的真实试点复盘示例 / real pilot retro example with sample data

## 更远 / Later

- [ ] 更多真实案例与社区反馈 / more real cases and community feedback
- [ ] 模型适配指南（弱模型 vs 强推理模型的分工建议）/ model-fit guide (weak vs strong models)
- [ ] 可选 Multica Skill 包发布到 Skill Registry / optional Skill pack on the Skill Registry

## 什么时候才算 Stable / When is it Stable

不是模板写完了，而是**不同项目、不同 Agent、不同模型跑过足够多真实 Issue**。
Not "templates are written," but enough real Issues run across different projects, agents, and models.

## 与相关项目的关系 / Relationship to related projects

- 与 **oh-my-multica**（确定性交付 Loop / DAG）互补 / complements oh-my-multica (deterministic delivery Loop / DAG)
- 与 **multica-agent-workflow-template**（Agent 数量与 Skill 路由设计）互补 / complements multica-agent-workflow-template (agent count & skill routing design)
- 本仓库聚焦：Squad Instructions、门禁约定、Starter 模板、团队推广 / this repo focuses on Squad Instructions, gate conventions, Starter templates, and team rollout

## 非目标 / Non-goals

- 不在本仓库内构建编排引擎 / no orchestration engine inside this repo
- 不绑定单一 CLI 或模型供应商 / no single CLI or model-vendor lock-in
