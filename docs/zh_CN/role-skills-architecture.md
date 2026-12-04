# Skill 分层架构

> 回答一个问题：**一条能力该写成 Skill、写进 Agent Instructions，还是写进 Squad？**
> 以及：为什么平台 URL、凭据、REST 细节**永远不出现在角色提示词里**。

本文是 [artifact-conventions](./artifact-conventions.md) 中「三层架构」的完整论证，也是 `templates/zh_CN/skills/README.md` 索引的设计依据。

---

## 小队流程隔离

本仓库的小队仅允许使用名称以 `multica-` 开头的 skills（`multica-*`）。Squad / Agent Instructions 决定阶段、角色分工、任务状态和门禁；技能是否可用统一按名称前缀判断。正常使用 CLI、MCP、编译器和测试工具，以及遵守产品仓库的安全约束、代码规范与验证命令，不受此技能边界影响。

**提示词约束与运行时隔离必须同时配置。** Squad Instructions 只注入 Leader，不能替代每个成员自己的边界。全部共享角色（含专职 Reviewer、可选接口 Agent）都在可复制代码块中声明同一限制；Leader 派发时也须携带该限制。缺少所需 `multica-*` skill 时报告 BLOCKED，不得自行安装技能或切换框架。

严格模式的部署检查：

1. 同步 Squad **及全部成员** Instructions；平台绑定只保留本任务所需的 `multica-*` skills。同步脚本默认的 `ensure` 是增量绑定，不会清除已有的其他 skills；经人工核对后才能使用 `--bind-mode replace` 替换选定 Agent 的绑定。
2. 检查实际执行进程使用的用户、配置、技能目录及插件。只修改 Multica 的绑定不能隔离宿主读取的个人或仓库技能；每个 Leader、成员及可选接口 Agent 都须在专用运行环境中只启用所需 `multica-*` skills。保留个人日常环境供小队外使用，不在小队任务中修改全局配置。
3. Codex 可在其实际读取的配置中逐项禁用其他 skills，例如下面的单技能示例。按实际技能清单列全；`multica-*` 表示允许的名称前缀，不代表配置支持通配符选择器。仅设置 `allow_implicit_invocation: false` 仍允许显式调用，不满足「仅使用 `multica-*`」的要求。参见 [Codex 官方技能配置](https://learn.chatgpt.com/docs/build-skills#enable-or-disable-local-codex-skills)。

```toml
# 仅为一个技能的示例；不是完整隔离配置。
[[skills.config]]
name = "example-other-skill"
enabled = false
```

4. 配置完成后启动新执行会话，核对实际可用技能清单、全部角色 Instructions 和执行记录，确认没有其他框架的加载、初始化或执行。未完成检查时明确标注「运行时隔离未验证」，Leader 保持 BLOCKED，不派发实现；若宿主更高优先级指令强制另一技能，报告冲突，不尝试绕过。

**为什么有效**：Leader 和成员各自持有边界，运行时再限制可用技能，避免实现者因任务匹配而自动启动另一套流程。阶段、产物与验收继续使用同一来源。

**常见失败**：只改 Squad、不改成员；只替换平台绑定、遗漏宿主全局技能；只关闭隐式调用、仍允许显式进入；把模板已更新当成现有小队已隔离。更新本仓库不会自动修改已部署的小队或宿主配置。

## 1. 为什么要分层

没有分层时，一个 Squad 会长成这样：

| 症状 | 后果 |
| --- | --- |
| JIRA / Confluence 的 REST 脚本在每个角色 skill 里各写一份 | 认证方式一变，全库改一遍 |
| 角色提示词里写着 Confluence 空间名、JIRA 项目 KEY | 换团队 / 换公司，整套模板失效 |
| 「产出什么」与「发到哪」写在同一份文档里 | 想换平台就得重读全部内容 |
| 评审标准和产出标准混在一起 | 完成者自审自放行，门禁形同虚设 |

分层只有一条原则：**变化频率不同的东西，不要写在一起。**

- 内容（怎么写一个好设计）几乎不变 → 内容层
- 平台（发到哪、怎么认证）每个团队都不一样 → 平台层
- 把两者接起来 → 编排层

---

## 2. 四层模型

```text
┌─ 内容层  content ──────────── 写什么、怎么算好 ────────────┐
│  multica-pm-requirement-spec / multica-technical-design   │
│  multica-backend-impl / multica-frontend-impl              │
│  multica-test-t1-design / -t2-coverage / -t3-*             │
└────────────────────────┬──────────────────────────────────┘
                         │ 按 skill 名调用
┌─ 编排层  orchestration ─┴── 产物落到团队平台并回传稳定链接 ─┐
│  multica-pm-artifact-publish / -design-sync / -api-sync      │
│  multica-design-ui-impl / -frontend / -cicd-sync         │
│  multica-test-orchestration（测试跨阶段路由）               │
└────────────────────────┬──────────────────────────────────┘
                         │ 按 skill 名调用
┌─ 平台层  platform ──────┴── 唯一连外部系统的一层 ──────────┐
│  multica-platform-confluence / -jira / -jenkins            │
│  multica-platform-apifox / -figma                          │
│  只在这里出现 URL、凭据、REST 细节                          │
└────────────────────────────────────────────────────────────┘

┌─ 评审层  review ───────── 由「非产出者」执行 ──────────────┐
│  multica-review-product / -architect / -designer           │
│  multica-review-frontend / -backend / -test                │
│  + multica-verification（Leader 判门，独立于评审）          │
└────────────────────────────────────────────────────────────┘
```

**判断该放哪层的方法**：问「这段内容会不会因为换个公司 / 换个平台而改写？」

- 会 → 平台层（或编排层的配置项）
- 不会 → 内容层
- 只是把两者连起来 → 编排层
- 是「别人来挑毛病」→ 评审层

---

## 3. Skill 清单（29 个）

### 内容层

| Skill | 挂载角色 | 职责 |
| --- | --- | --- |
| `multica-pm-requirement-spec` | ProductManager | 把需求结构化成编号 PRD |
| `multica-technical-design` | Architect | 技术设计草稿（含元数据与修订记录） |
| `multica-backend-impl` | BackendDev | 契约先行 + TDD 的后端实现 |
| `multica-frontend-impl` | FrontendDev | 体验与状态完整的前端实现 |
| `multica-test-t1-design` | Tester | T1 用例：追溯矩阵 + 覆盖维度 |
| `multica-test-t2-coverage` | Tester | T2 覆盖率评估（对照 T1 与实现 diff） |
| `multica-test-t3-ui-automation` | Tester | T3 UI 自动化（1 CASE = 1 test） |
| `multica-test-t3-api-automation` | Tester | T3 接口自动化跑批 |
| `multica-verification` | Leader | 门禁判定：证据齐不齐、AC 对不对 |


### 编排层

| Skill | 挂载角色 | 落地目标（可替换） |
| --- | --- | --- |
| `multica-pm-artifact-publish` | ProductManager | 需求平台（默认 Confluence + Issue） |
| `multica-artifact-architect` | Architect | 文档平台 / Git |
| `multica-artifact-backend` | BackendDev | API 平台（默认 Apifox） |
| `multica-design-ui-impl` | Designer | 设计平台（默认 Figma） |
| `multica-artifact-frontend` | FrontendDev | 文档平台 |
| `multica-artifact-cicd-sync` | DevOps | CI（默认 Jenkins）→ 回传部署 URL |
| `multica-test-orchestration` | Tester | 跨 T1/T2/T3 的路由与裁决 |

### 平台层

| Skill | 读 | 写 |
| --- | --- | --- |
| `multica-platform-jira` | issue、关联 issue、Confluence 链接 | 建 Story、流转、追加描述 / 链接 |
| `multica-platform-confluence` | 页面（URL / pageId → Markdown + 图片） | 创建 / 更新页面（Markdown / HTML） |
| `multica-platform-figma` | 文件元数据、设计摘要 | — |
| `multica-platform-apifox` | 场景 / 契约 | OpenAPI 同步、场景补充、跑批 |
| `multica-platform-jenkins` | 构建状态、日志 | 触发构建 / 发布 / 晋级 |
| `multica-platform-knowledge-base` | 知识库问答 | — |

> 平台层**只放占位外壳**：`config.yaml` 与 `.env.example` 里全是 `<JIRA_URL>`、`<JENKINS_URL>` 这类占位符，团队填自己的值即可。详见 [platform-collaboration](./platform-collaboration.md)。

### 评审层

| Skill | 评审者 | 评什么 |
| --- | --- | --- |
| `multica-review-product` | ProductReviewer | 价值 / 逻辑 / 清晰度 |
| `multica-review-architect` | ArchReviewer | 设计维度覆盖与阻断项 |
| `multica-review-designer` | DesignReviewer | UI 与需求对齐 |
| `multica-review-frontend` | FrontendReviewer | 边界态、影响面、8 个维度 |
| `multica-review-backend` | BackendReviewer | 契约、错误处理、兼容性 |
| `multica-review-test` | TestReviewer | 用例可执行性与覆盖真实性 |

### 工具

| Skill | 用途 |
| --- | --- |
| `multica-manage-skills` | 通过 Multica API 做运营统计 |

---

## 4. 角色 → Skill 挂载矩阵

| 角色 | 内容 | 编排 | 平台（仅编排层调用） |
| --- | --- | --- | --- |
| ProductManager | `multica-pm-requirement-spec` | `multica-pm-artifact-publish` | 经编排层 |
| Architect | `multica-technical-design` | `multica-artifact-architect` | 经编排层 |
| Designer | — | `multica-design-ui-impl` | 经编排层 |
| BackendDev | `multica-backend-impl` | `multica-artifact-backend` | 经编排层 |
| FrontendDev | `multica-frontend-impl` | `multica-artifact-frontend` | 经编排层 |
| Tester | `multica-test-orchestration` → T1/T2/T3 | 用例正文由 T1/T2 自发布 | 经编排层 |
| DevOps | — | `multica-artifact-cicd-sync` | `multica-platform-jenkins` |
| Leader | `multica-verification` | — | — |
| Reviewer | `multica-review-*` | — | — |

**注意最后两列**：只有 DevOps 直接挂平台 skill（因为它的工作就是操作 CI），其余角色一律**只挂内容 / 编排 skill**，平台由编排层按名调用。

---

## 5. 挂载约定

1. **按名挂载，不写路径**：Agent Instructions 里只写 `` `multica-xxx` ``，不写 `templates/...`。
2. **平台名不进角色提示词**：写「用 `multica-artifact-backend` 落地并回传稳定链接」，不写「发布到 Apifox」。
3. **凭据不进任何提示词**：一律走环境变量或平台 skill 的 `.env`，见 [SECURITY](../../SECURITY.md)。
4. **编排层不重复平台实现**：平台有的 REST 脚本，编排层只调不抄。

---

## 6. 常见错误

| Bad | Better |
| --- | --- |
| 在 Agent Instructions 里写「把设计文档发到 `<空间名>` 的 `<页面>` 下」 | 写「用 `multica-artifact-architect` 落地并回传链接」，父页配置留在平台 skill |
| 角色 skill 里自带一份 JIRA Basic 认证代码 | 删掉，改声明 `metadata.orchestrates: multica-platform-jira` |
| 让完成者自己评审自己的产物 | 评审由 `multica-review-*` + 非产出者执行，见 [gates-and-evidence](./gates-and-evidence.md) |
| 一个 skill 又写「用例该怎么写」又写「怎么连 JIRA 导入」 | 拆开：内容留 T1，连接留 platform；绑定具体测试工具的导入脚本留在团队自己的 T1 里 |

---

## 7. 延伸阅读

| 文档 | 内容 |
| --- | --- |
| [artifact-conventions](./artifact-conventions.md) | 产物内容规范 + 编排 skill 用法 |
| [platform-collaboration](./platform-collaboration.md) | 平台能力只写一份的具体约定 |
| [FLOW](./FLOW.md) | 交付物驱动的完整流程与门禁 |
| [where-to-put-things](./where-to-put-things.md) | 指令该放哪的速查表 |
