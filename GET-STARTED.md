# 使用 multica-setup 开始设置 / Get started with multica-setup

**最简单的用法**：在支持项目级 skills 的 Agent 工具中打开本模板库，把 `<PRODUCT_REPO>` 换成你的产品仓库路径，然后在对话中发送：

```text
用 multica-setup 帮我完成 <PRODUCT_REPO> 的 Multica 设置，自动分析和配置，只问必须由我决定的事项。
```

随后按提示完成必要的授权和选择。以下章节是详细说明，需要时再看。

**Simplest usage**: open this template repository in an Agent tool supporting project-local skills, replace `<PRODUCT_REPO>` with your product repository path, and send:

```text
Use multica-setup to complete Multica setup for <PRODUCT_REPO>. Analyze and configure it for me, asking only for decisions I must make.
```

Follow the prompts for required authorization and choices. The remaining sections provide details to consult when needed.

[中文](#中文) | [English](#english)

## 中文

让 `multica-setup` 帮你分析产品仓库、补齐有依据的配置并执行设置。你通常只需提供仓库位置，完成必要的账号授权，并回答无法从仓库判断的问题。

### 1. 在 Agent 中打开本模板库

用 Git 克隆本模板库，并在支持项目级 skills 的 Agent 工具中打开它。保留完整源码和 `.git` 元数据：skill 需要调用本库脚本，保存本地配置时还会核验 Git 忽略规则，不适合单独复制 `SKILL.md` 使用。

产品仓库可以放在其他目录。下面提示词中的 `<PRODUCT_REPO>` 要替换为实际产品仓库路径，不能填本模板库；优先提供绝对路径，避免工作目录歧义。

Agent 会先检查这些前提，已有配置会复用：

- Python 3.9+、Git、原生 Multica CLI >=0.14.0；CLI 也可由 Desktop 附带。
- 可访问的 Multica 工作区和有权限的个人 API Token。
- 已完成模型账号授权、在目标工作区可见的 Desktop / daemon runtime。

如果工具没有识别 skill，请先让 Agent 发现并读取本项目的 `multica-setup` skill。工具不支持加载项目级 skills 时，可改用[脚本快速上手](./quick-start.md)。

### 2. 复制这段请求

在 **Agent 对话**中发送，下面是提示词，不是终端命令：

```text
使用 multica-setup，按照本项目 quick-start 帮我完成 <PRODUCT_REPO> 的 Multica 设置。
先分析仓库，自动补齐有依据的配置，只问必须由我决定的事项，并执行设置。
保留已有有效配置；完成后告诉我还有哪些缺口，以及下一步最少需要做什么。
```

Agent 会读取仓库说明、项目与测试配置，整理必要事实；默认建立开发队和修复队，并创建或补齐产品仓库的 `MULTICA.md`。你不需要先手填 JSON、查 UUID 或自行运行一串脚本。

只有 Agent 无法确定时才需要你选择工作区、runtime 或测试责任归属。不知道的项目事实可以回答“稍后补齐”，它会保留为 `PENDING`；缺少测试不会被伪装成测试通过。

**Token 只在本机隐藏输入或本机秘密配置中提供，不发到对话里。** 初始化 API Token、原生 CLI profile 登录、模型账号授权是不同前提；Agent 会定位缺的是哪一项。已有可用 runtime 时，无需为了设置再启动一个本机 daemon。

### 3. 看完成结果

Agent 应说明实际使用的产品仓库、工作区和 runtime，创建或复用了哪些小队，哪些 `MULTICA.md` 字段仍待补齐，以及是否还有开工阻塞。路径、选择和凭据按流程保存在被 Git 忽略的本地文件中；产品仓库的 `MULTICA.md` 不写密钥。

初始化成功不代表模型已执行真实业务任务。实际开发前由你确认 **G0 范围**，独立验证和评审后再做 **G4 交付验收**。后台服务和任务接入按需明确请求，初始化默认不会替你启动。

### 其他常用请求

把占位符换成真实信息，直接发给 Agent：

| 场景 | 提示词 |
| --- | --- |
| 只看缺口，不改配置 | 使用 multica-setup 分析 `<PRODUCT_REPO>` 的接入缺口，只读预览，不写文件或同步小队。 |
| 前后端分仓 | 使用 multica-setup 设置前端仓 `<FRONTEND_REPO>` 和后端仓 `<BACKEND_REPO>`，分别维护 MULTICA.md，并核对测试责任。 |
| 继续上次设置 | 使用 multica-setup 继续 `<PRODUCT_REPO>` 的设置，复用已确认的选择，只处理剩余缺口。 |
| 自建服务 | 使用 multica-setup 设置 `<PRODUCT_REPO>`，API 服务为 `<API_URL>`；引导我在本机安全提供凭据。 |
| 共享区桥接 | 使用 multica-setup 配置团队区 `<TEAM_WORKSPACE>` 到个人执行区 `<EXECUTION_WORKSPACE>` 的桥接；核验并复用已有可用 runtime，仅启动桥接，不另启本机 daemon。 |
| 接入指定任务 | 使用 multica-setup 将共享区任务 `<TEAM-ISSUE-ID>` 显式 opt-in，并报告桥接状态。 |

桥接任务需逐条 opt-in；opt-in 只分配成员和添加标签，保留任务状态，不直接启动模型。若需要另启本机原生 daemon，对应 CLI profile 还须完成匹配 API 的原生登录，初始化 Token 不能替代它。具体命令与排障见[快速上手](./quick-start.md)。

先读仓库再问问题能减少反复填写，统一入口复用缓存和已有配置。常见卡点是打开了产品仓而非模板库、误把模板库当产品、工具未加载 skill，或把“初始化完成”当作“可以跳过授权和验收”。此 skill 仍为实验性，真实接入验证范围见 [ROADMAP](./ROADMAP.md)。

## English

Let `multica-setup` investigate product repositories, fill evidenced configuration and perform setup. You normally provide the repository location, complete required account authorization and answer questions the repository cannot resolve.

### 1. Open this template repository in your Agent

Clone this template repository with Git and open it in an Agent tool supporting project-local skills. Keep its full source and `.git` metadata: the skill calls repository scripts, and local configuration persistence verifies Git ignore rules. Copying only `SKILL.md` is insufficient.

Your product repository can live elsewhere. Replace `<PRODUCT_REPO>` below with the actual product repository path, not this template repository. Prefer an absolute path to avoid working-directory ambiguity.

The Agent checks these prerequisites and reuses existing configuration:

- Python 3.9+, Git and native Multica CLI >=0.14.0, which may come with Desktop.
- An accessible Multica workspace and an authorized personal API Token.
- A Desktop/daemon runtime with model account authorization, visible in the target workspace.

If the tool does not recognize the skill, ask the Agent to discover and read this project's `multica-setup` skill first. If project-local skills are unsupported, use the [script quick start](./quick-start.en.md).

### 2. Copy this request

Send this in the **Agent conversation**. It is a prompt, not a terminal command:

```text
Use multica-setup to complete Multica setup for <PRODUCT_REPO> following this project's quick-start.
Investigate the repo, fill evidenced settings, ask only for decisions I must make, and perform setup.
Preserve valid existing configuration. Report remaining gaps and the smallest next action when finished.
```

The Agent reads repository documentation, project/test configuration and required facts. By default it installs development and fix Squads and creates or completes each product repository's `MULTICA.md`. You do not need to fill JSON, find UUIDs or run a chain of scripts yourself.

Choose workspaces, runtimes or test ownership only when the Agent cannot determine them. Answer “defer” for unknown project facts; these remain `PENDING`. Missing tests do not become passing tests.

**Provide Tokens only through local masked input or local secret configuration, never in chat.** Setup API credentials, saved native CLI-profile login and model account authorization are separate prerequisites; the Agent identifies the missing one. An existing usable runtime avoids starting another local daemon just for setup.

### 3. Read the outcome

The Agent should identify the actual product repositories, workspace and runtime; Squads created or reused; remaining `MULTICA.md` gaps; and execution blockers. Paths, selections and credentials are persisted in Git-ignored local files as appropriate. Product `MULTICA.md` files contain no secret values.

Successful initialization does not establish actual model business execution. Humans confirm **G0 scope** before implementation and **G4 delivery acceptance** after independent verification/review. Request services and task enrollment explicitly when needed; initialization does not start them by default.

### Other useful requests

Replace placeholders with actual information and send directly to the Agent:

| Scenario | Prompt |
| --- | --- |
| Preview only | Use multica-setup to inspect onboarding gaps for `<PRODUCT_REPO>` in read-only mode, without writing files or synchronizing Squads. |
| Separate frontend/backend | Use multica-setup for frontend `<FRONTEND_REPO>` and backend `<BACKEND_REPO>`, maintaining separate MULTICA.md files and checking test ownership. |
| Resume | Use multica-setup to continue setup for `<PRODUCT_REPO>`, reusing confirmed selections and addressing only remaining gaps. |
| Self-hosted API | Use multica-setup for `<PRODUCT_REPO>` with API `<API_URL>`; guide me to provide credentials securely on this machine. |
| Shared-workspace bridge | Use multica-setup to bridge team workspace `<TEAM_WORKSPACE>` to private execution workspace `<EXECUTION_WORKSPACE>`; verify and reuse an existing usable runtime, starting only the bridge without another local daemon. |
| Enroll a named task | Use multica-setup to explicitly opt in shared task `<TEAM-ISSUE-ID>` and report bridge status. |

Each bridged task needs explicit opt-in. Opt-in assigns membership and adds a label while preserving task status; it does not directly start a model. Starting a separate native daemon also requires saved native login for the matching CLI profile/API, which setup credentials do not replace. See the [quick start](./quick-start.en.md) for commands and troubleshooting.

Repository evidence reduces repeated questions, and unified setup reuses caches and valid configuration. Common failures include opening the product instead of the template repository, using the template as the product, an unloaded skill, or treating initialization as permission to skip authorization/acceptance. This skill remains experimental; see [ROADMAP](./ROADMAP.md) for real onboarding validation scope.
