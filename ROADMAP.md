# Roadmap / 路线图

- [x] 桥接 `flush`：统一与独立入口唤醒既有 worker；离线真实进程验证空闲唤醒、忙时串行追加及停止保护。真实平台联调待验证。/ Bridge `flush`: unified and standalone entry points wake the existing worker; offline real-process tests cover idle wake-up, serialized follow-up and stop guards. Live-platform integration remains pending.

- [ ] 默认短流程成本对照：记录可比任务的总历时、人工/环境等待、Agent 活跃时长、运行/交接次数、输入/输出 Token 和返工；以耗时及 Token 各降低 50% 为目标，同时核对 AC 与独立验证质量。环境等待单独列出，缺用量数据不估算为已达标；尚未实测。/ Compare default short-flow cost on comparable tasks: elapsed time, human/environment waits, active agent time, runs/handoffs, input/output tokens and rework. Target 50% less time and tokens while preserving ACs and independent verification quality. Separate waiting time; do not claim savings without usage measurements. Not yet live-validated.

- [ ] 静默评论 API 去除公开 `/note` 前缀：离线验证后，补充真实平台防唤醒、回读与重试联调。/ Validate prefix-free silent comment API delivery, wakeup suppression, read-back and retries on the live platform after offline checks.

## 可选共享区 Agent 接单（实验性）/ Optional shared Agent intake (experimental)

- [x] 2026-12-06 原生 CLI/API 真实无代码联调：既有桥接从成员入口切换到共享接单 Agent，保留历史映射与原路线；共享入口创建及回读、运行中相同配置复用、无接入标签的真实指派、一次校验回包转交、Tester 实际检查及 Leader 独立复跑、人类 G4 后源与执行任务均 done、最终摘要一次均已核对。曾因缺少任务作用域宿主预检保持 blocked，补充只读证据并核对适用性后恢复；未绕过门禁。真实身份与原始证据仅保存在 Git 忽略的本地恢复目录。/ Live native-CLI/API no-code integration on 2026-12-06 verified a member-to-Agent transition, preserved history/routes, intake creation/read-back, unchanged running-setup reuse, label-free assignment, one probe relay, actual Tester execution and independent Leader reruns, human G4 followed by done source/execution, and one final summary. Missing task-scoped host preflight correctly blocked execution until read-only evidence was supplied and assessed. Keep real identities/raw evidence only in ignored local recovery data.

本条仅证明上述控制面路径；浏览器 UI、业务交付、真实丢响应恢复、停用/清理矩阵与完整宿主隔离仍按下方待办验证。宿主清单/边界声明不等于所有实际调用均已隔离，通用采集器的 UNOBSERVED/UNVERIFIED 字段未被改写为 PASS。/ This proves only the stated control-plane path. Browser UI, business delivery, real lost-response recovery, disable/cleanup matrices and complete host isolation remain pending below. Inventory/declarations do not prove every invocation is isolated; generic UNOBSERVED/UNVERIFIED fields were not relabeled PASS.

- [ ] 真实 Multica UI 验证 新桥接 Agent 接单默认开启及缓存/旧桥接兼容、用户名[机器名]接单 命名、首次/重复/失败恢复、默认同机 runtime 解析、仅指派 Agent 即接入、接单者不实现/不改状态，以及评论转交、G0/G4、唯一个人区镜像任务（无父子任务）与公开回传；同时验证停用/重新启用及只清理关联共享入口。离线及原生 CLI 隔离回归不替代真实模型行为验收。/ Validate default-on new unified bridges and saved/legacy compatibility, username[hostname] naming and legacy in-place rename, first/repeated/recovered setup, same-machine runtime selection, assignment-only enrollment, passive intake behavior, reply forwarding, human gates, unique private mirror Issue (no parent/child tasks) and public return in the real UI. Validate disable/re-enable and scoped shared-entry cleanup; offline/native-CLI fixtures do not establish live model behavior.

## 接单优化验证 / Intake optimization validation

- [x] 单任务桥接实现与离线核验：后台唯一映射，经个人区接入 Agent 整理后交固定小队，无父镜像/子任务；标题带共享源编号。保留人类 G0/G4、真实非产出者核验与门禁引用，检查旧验收失效、伪/引用/条件式批准、身份/范围/索引变化、创建未决、丢响应重试和公开隐私。/ Implemented single-task background mapping with private mirror intake and fixed-Squad dispatch without parent/child tasks. Source-prefixed titles, human G0/G4, independent verification and real gate references; regress stale/false/quoted/conditional approvals, identity/scope/index changes, uncertain creation, retry deduplication and privacy.
- [ ] 单任务桥接真实无代码联调：无标签指派、一张个人任务且无父子关联、一次回执、一次零工具静默接单已观察；执行者实际检查、Leader 独立复跑及明确 BRIDGE_VERIFIED: PASS 已完成，当前 in_review。待本次 G4、同一任务/源完成及最终摘要去重后记录完整结果。UI、业务/部署、真实故障注入不冒充通过。/ Live single-task no-code validation observed label-free intake, one parentless execution, one receipt and one zero-tool silent intake run. Actual executor checks, independent Leader reruns and explicit BRIDGE_VERIFIED: PASS are complete, now in_review. Fresh G4/completion/deduplication remain pending. No UI/business/deployment/fault-injection claims.

- [x] 新版原生 CLI/API 联调已完成验收前独立核验并进入 in_review：自动预检随父/子首次正文下发，无需手工补交预检；确定性回执一次，完整观测列表无机器 /note 触发的额外接单运行；普通顶层评论新增一次零工具静默运行，回执未重复。源侧原始计数与投递记录由宿主采集，Tester/Leader 实际复算，不冒充私有任务可访问共享区。初次 Windows helper 启动取消保留为失败，改为无工具共享身份，未扩大角色权限。统一 bridge-config 预览/应用/重复复用保留旧空 Project、配置字节、路线与已完成历史，桥接持续运行。/ Pre-acceptance native CLI/API verification reached in_review: automatic initial parent/child preflight without manual preflight uploads, one deterministic receipt, no extra intake runs linked to machine /note messages in complete observed lists, and one zero-tool silent run on an ordinary root comment without duplicate receipt. Host source records were actually recomputed by Tester/Leader without claiming private source access. Preserve the initial Windows helper cancellation as failure; use a tool-free identity without expanded privileges. Unified bridge-config preview/apply/reuse preserved legacy null Project, config bytes, routes and completed history while bridging stayed running.
- [x] 本次用户明确 G4 后沿原消息链完成回传，父/子/源均回读为 done、映射 synced、待处理为 0；最终中性摘要一次、回执一次。验收评论正常新增一次静默运行，最终 /note 无额外接单运行；重复观测无重复摘要或回执，历史映射保留且桥接持续运行。缺少逐机器通知即时快照，不声称未来永不新增运行或完整隔离已通过。/ Explicit human G4 completed the original return chain: read-back confirmed done parent/child/source, synced mapping and zero pending. One neutral summary and one receipt; the acceptance comment added one normal silent run, the final /note added none, and repeated observation produced no duplicate summary/receipt. History remained intact and bridging stayed running. No per-notification instantaneous snapshots or guarantees about future runs/full isolation are claimed.


## 当前状态 / Current state

当前条目版本见 [CHANGELOG](./CHANGELOG.md)；`v0.1` 是待验证的里程碑，不是当前已发布版本。数量以共享模板和 `starter_names.py` 为准，初始化完成不代表真实交付验证通过。/ See CHANGELOG for the current entry version. `v0.1` is a validation milestone, not the current released version. Counts follow shared templates and `starter_names.py`; setup completion does not establish live delivery validation.

2026-12-05 已在真实服务核对宿主清单的 32 位 UUID 请求与原值轮询，读取 8 项 provider/universal 范围内技能；该观察不证明仓库 / 插件技能全量覆盖或实际任务隔离，宿主初始化 skill 与业务执行验证仍保持原有实验性边界。/ Live service validation on 2026-12-05 confirmed compact UUID requests and exact-key polling, observing eight provider/universal skills without establishing repository/plugin coverage, actual-task isolation or broader onboarding maturity.

```text
Shared templates
├── 29 Skills / language (host skills excluded)
├── 15 Squad roles + optional bridge-private-intake / bridge-intake / language
├── 3 Starters, each with squad.md / issue.md / README.md
└── 2 experimental host skills: multica-setup / multica-create-issue
    (create-issue also has a mirror-intake branch for bridge mirrors)
```

| Starter | 默认小队名 / Default Squad | 角色数（含 Leader）/ Roles including Leader |
| --- | --- | --- |
| `software-development` | `DevSquad` | 9 |
| `software-development-reviewed` | `DevReviewSquad` | 15 |
| `bug-fix` | `BugfixSquad` | 5 |

统一入口默认建立开发队与修复队；独立 `launch.py` 每次选择一个 Starter。`bootstrap_squad.py` 不带 `--starter` 则原样使用配置，内置示例仍为 15 人评审版；不要将它当作统一入口的默认配置。/ Unified setup installs development and fix Squads; standalone launch selects one Starter. Bootstrap without `--starter` uses its configuration unchanged; the bundled example remains the 15-role reviewed workflow and is not the unified-entry default.

## 内部版回流迁移记录 / Internal-edition back-migration record

> 本仓库与一份内部版（CORP）同源分叉。下表保留迁移批次背景，现有能力与名称以当前模板索引为准，剩余英文资源差异见下方待办；表内旧名称仅为历史记录。/ This table records migration batches from the internal fork. Current capabilities and names follow the template inventory; remaining English asset gaps are tracked below. Old names in this table are historical only.

| 批次 | 内容 | i18n |
| --- | --- | --- |
| **B1** | 5 篇方法论文档（`FLOW` / `role-skills-architecture` / `test-automation-in-repo` / `multi-repo-and-issue-links` / `platform-collaboration`）+ `templates/<lang>/MULTICA.md` | 双语同步 |
| **B2** | 新增 9 个 skill：`multica-backend-impl`、`multica-frontend-impl`、`multica-test-orchestration`、`multica-test-t1-design`、`multica-test-t2-coverage`、`multica-test-t3-ui-automation`、`multica-test-t3-api-automation`、`multica-platform-apifox`、`multica-platform-figma` | zh_CN 先行 |
| **B3** | 升级现有 skill（6 个 `multica-review-*`、`multica-technical-design`、`multica-pm-requirement-spec`、3 个 `multica-artifact-*-sync`、`multica-platform-jira` / `-confluence` 脚本增强、`multica-manage-skills`） | zh_CN 先行 |
| **B4** | agents / squad 同步；移除被取代的 `multica-test-design` / `multica-test-automation` / `multica-artifact-test-sync`；README / AGENTS / CHANGELOG 收尾 | 双语同步 |

### 迁移红线 / Migration red lines

- 不引入内部域名 / IP / 账号体系变量，一律占位化 / no internal hosts, IPs, or account-system env vars — placeholders only
- 不迁移绑定公司内部系统的实现（`multica-design-ui-impl` 的内部设计系统、`multica-platform-knowledge-base` 的内网 Bridge、`import_to_jira.py` 的内部测试管理工具）/ skip company-coupled implementations
- 保留公开版既有 skill 名，只做内容升级、不做重命名 / keep public skill names; upgrade in place, no renames
- Skill 英文版可滞后，但 `docs/` 与根目录文档必须中英同步 / skill `en_US` may lag, but `docs/` and root docs stay in sync

## 近期 / Near term

- [x] 2026-12-09 优化后无代码复测：相同需求正文、产品版本、小队和模型，完整交付及独立验收通过；4 次运行且无接入评论引起的 Leader 空转，源 / 镜像 done、映射 synced，回执 / 摘要各一次。端到端 542 秒（首轮 585 秒），模型区间 295 秒（首轮 336 秒）；输入 175,970、输出 13,746、缓存读 1,613,952、缓存写 0 token，分别较首轮减少 8.84%、13.24%、21.60%（缓存写不变）。复测保留一次网络失败与原单恢复；两轮各一例，含不同恢复 / 缓存 / 执行波动，只记录观察差异，不声称稳定因果收益；无代码结论不外推至业务实现 / PR / 部署，宿主助手用量未知。下条保留首轮基线及当时未复测的状态。/ Post-optimization no-code run on 2026-12-09 used identical request text, product revision, Squad and model and passed full delivery/independent acceptance: four runs, no intake-comment Leader wake-up, source/mirror done, mapping synced and one receipt/summary. End-to-end elapsed time was 542 seconds versus 585; the model interval was 295 versus 336. Raw usage was 175,970 input, 13,746 output, 1,613,952 cache-read and zero cache-write tokens, reductions of 8.84%, 13.24% and 21.60%, with cache writes unchanged. Preserve the transient network failure and same-Issue recovery. One sample per version with differing recovery/cache/execution variation records an observation, not stable causal savings; no-code results do not validate business changes, PRs or deployment, and host-assistant usage is unknown. The following item preserves the initial baseline and its then-unverified comparison status.

- [x] 2026-12-09 真实共享区无代码交付基线：唯一无父子关系镜像，经接入、单一执行者、Leader 独立 PASS、自动 G4 和最终回传，源 / 镜像 done、映射 synced；源侧零模型运行，回执与最终摘要各一次。创建至源完成 585 秒，首轮模型开始至最后一轮结束 336 秒；5 次私有运行（含 1 次接入评论引起的 8 秒空转），平台字段合计输入 193,031、输出 15,843、缓存读 2,058,624、缓存写 0 token，不含宿主助手消耗。修复建单末尾换行误判，移除写入边界重复身份查询，并同步派发后不再通知的双语接入规则到受管接入角色 / 技能。只验证无代码协议链路，未验证业务实现、PR、部署或优化后的可比 A/B，不声称整体节省比例。/ Live shared-workspace no-code baseline on 2026-12-09: one parentless/childless mirror passed intake, one executor, independent Leader PASS, automatic G4 and final return; source/mirror done and mapping synced, zero source model runs and one receipt/final summary each. Creation-to-source completion took 585 seconds; first model start to last completion took 336 seconds. Five private runs included one 8-second redundant intake-comment wake-up; raw platform totals were 193,031 input, 15,843 output, 2,058,624 cache-read and zero cache-write tokens, excluding host-assistant usage. Fix terminal-newline intake conflicts, remove duplicate identity reads at write boundaries and synchronize bilingual no-post-dispatch-notification rules to the owned intake role/skill. Validates the no-code protocol only, not business implementation, PRs, deployment or comparable post-optimization A/B savings.

- [ ] 真实验证默认短流程：普通功能、单端 Bug、跨端接口变化及高风险升级，确认独立验证、G0/G4、reviewed 两层门禁无回退；同类任务记录实际唤起次数、输入 / 输出 token、耗时与返工率，建立基线后再声称节省比例。角色池数量保持不变，不等于每单全员执行。/ Validate the short default flow on ordinary features, single-end bugs, cross-end API changes and high-risk escalation, retaining independent verification, G0/G4 and reviewed two-layer gates. Measure actual dispatches, input/output tokens, elapsed time and rework on comparable tasks before claiming savings; roster sizes remain capability pools.

- [ ] 真实验证简短标题推断与最少澄清：桥接测试、明确异常修复、缺少关键业务决定及只读调查，确认事实 / 推断分离、不重复提问且保留 G0/G4；附件安装与文本断言不替代真实模型行为验收 / validate live short-title inference/minimal clarification, bridge tests, clear failures, essential business decisions and bounded investigation, with explicit evidence and human gates; package/text checks do not establish model behavior

- [ ] 在真实执行工作区验证 Project 创建 / 手工项目复用、GitHub / 本地多仓关联、未知写入恢复、旧桥接空映射升级，以及单任务桥接镜像的 Project 归属；隔离回归不替代实际模型调用与 G0/G4 验收 / validate live Project provisioning/manual reuse, GitHub/local multi-repository resources, uncertain-write recovery, empty-map bridge upgrades and single-task mirror Project identity; offline regressions do not establish model execution or human acceptance

- [ ] 真实 coding agent 引导验证认证与设置分离：终端 `--mode auth` 仅隐藏输入 Token 后退出，`--mode discover` 查询候选，工作区 / runtime / 桥接等选择留在对话内，由宿主以 `--non-interactive` 执行；离线回归不替代真实 skill 接入 / validate live coding-agent guidance with auth-only masked terminal input, read-only candidate discovery, in-chat workspace/runtime/bridge choices and host-executed noninteractive setup; offline regressions do not establish live skill onboarding

- [ ] 在真实旧配置上验证全部本地数据迁移到根目录 `.cache/`：连接 / 桥接配置、创建记录、建单进度、映射 / 日志、只读预览、活动操作阻塞、冲突保护与新旧配置重置；离线与隔离终端回归不替代真实环境迁移验收 / validate moving all local connection/bridge configuration, creation receipts, intake progress and mappings/logs into root .cache on real older setups, with read-only preview, active-operation blocking, conflict protection and both-location reset; isolated regressions do not establish live migration acceptance

- [ ] 真实个人执行区验证 `multica-setup` 的 `cleanup` / `cleancache`：新建归属、旧资源候选恢复、无关引用保护、归档 / 删除回读与失败恢复，以及本地凭据 / 配置重置、桥接映射转存与首次配置重入。已提供自动核验、进程锁保护和隔离测试；离线与原生 CLI 隔离 API 证据不替代真实工作区验收 / validate cleanup/cleancache in a real private workspace, including creation/legacy candidate recovery, unrelated-reference protection, archive/delete read-back and failure recovery, local credential/config reset, bridge mapping archival and fresh setup reentry; automatic corroboration, process locks and isolated tests do not establish live acceptance

- [ ] 验证个人区接入 Agent 实际调用 `multica-create-issue` 镜像接入分支（模板整理、原位更新与固定路由）的开发 / 修复两路与 G0/G4；离线安装、绑定、预检和协议检查不替代真实模型调用证据 / validate live development/fix runs invoking the private mirror-intake branch for formatting/in-place fixed-route dispatch with human gates; offline provisioning/binding/preflight/protocol checks do not establish actual model invocation


已勾选条目保留交付当时的范围与测试数量，不表示当前总量；现状以上方状态表及最新检查为准。/ Completed items retain their delivery-time scope and test counts, not current totals; use the state table above and current checks for present behavior.

- [x] 补齐英文技能附件与翻译：2026-12-08 为 10 个技能补入 79 个缺失文件，翻译 27 份既有中文参考文档及新增说明/模板；两种语言 29 个技能包的全部附件路径对应，非 Markdown 文件字节一致。文档校验覆盖缺附件、机器文件漂移和英文正文漏译；精确口令/枚举保留协议原值。仅完成资源与离线验证，不代表真实平台验收。/ Complete English skill assets and translations: add 79 missing files across 10 skills and translate 27 existing Chinese reference documents plus new guides/templates. All 29 packages have matching asset paths and byte-identical non-Markdown files. Checks reject missing assets, machine-file drift and untranslated prose while preserving protocol literals. Resource/offline validation does not establish live platform acceptance.

- [ ] 实验性宿主 skill `multica-create-issue` 的真实建单验证：自然语言功能 / Bug、最少必要提问、普通 / 评审 / 修复队路由、创建结果未知后的恢复、并发接手保护，以及团队桥接接入与真实小队派发的证据区分。已提供中英文指令、配套脚本和隔离测试；真实模型 / 工作区未验证前不纳入默认小队绑定 / validate natural-language feature/Bug intake, minimal questions, regular/reviewed/fix routing, uncertain creation recovery, concurrent-owner protection and bridge enrollment versus actual Squad dispatch; bilingual instructions/helper and isolated tests exist, with default Squad binding deferred until real validation

- [x] 提供独立的 [GET-STARTED 中文版](./GET-STARTED.md)与[英文版](./GET-STARTED.en.md)，说明宿主 skills 的调用与必要人类步骤；真实接入验证仍单独跟踪 / provide separate Chinese and English guides to invoking host skills and required human actions; real onboarding validation remains separate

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

- [x] 脚本分步快速上手：登录、一次性 API 配置、自动建队、可选 Codex 参数与后台桥接，附双语检查与排障 / bilingual script quick start covering login, one-time API settings, bootstrap, optional Codex arguments and background bridging, with checks and troubleshooting (QUICK-START.md / QUICK-START.en.md)

- [x] 独立跨工作区桥接入口：只读配置、预览、单次/持续/后台、显式公开摘要回传与离线恢复测试 / separate workspace bridge with read-only setup, preview, once/polling/background, explicit public results and offline recovery tests
- [ ] 真实业务需求交付试点：跨端接口、CI/CD部署和人类业务验收；本地CLI小功能按范围将这些阶段标为N/A / business-delivery pilot with cross-service contracts, CI/CD deployment and human business acceptance; those stages were N/A for the local CLI feature
- [x] 启动脚本按 Starter 同步选择小队指令和 9 / 15 / 5 人成员组合 / launcher selects matching instructions and 9 / 15 / 5-agent squads by Starter
- [x] 默认示例配置对齐专职评审指令与 15 人名单 / align the default example's reviewed instructions with its 15-agent roster
- [x] 建队直接设置新建 / 空参数 Codex Agent 的 custom_args 并回读；保留非空自定义参数与其他 Agent，不再依赖 --agent 开关或工作区批量覆盖 / bootstrap directly writes and verifies new/empty target Codex custom_args while preserving nonempty values and unrelated Agents; no flag or workspace sweep needed
- [x] 启动入口复用 CLI 默认工作区，建队与参数设置使用同一 UUID / reuse the current CLI workspace consistently across bootstrap and argument setup
- [x] 按 Starter 使用英文小队名 `DevSquad` / `DevReviewSquad` / `BugfixSquad`，不再自动追加 Starter 后缀，仅按当前名称创建或复用 / use English Starter display names without automatic Starter suffixes and create or reuse by current names only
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
