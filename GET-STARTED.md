# 使用 multica-setup 开始设置

[English](./GET-STARTED.en.md) | 中文

> **语言资源状态**：两种语言各含 29 个共享技能，英文脚本、配置和参考附件已齐全，Markdown 已翻译。`--output-lang en` 仅改变终端显示；`--language en_US` 才切换导入资源，不跨语言合并。脚本和配置沿用中文源，资源齐全不代表真实平台验证；验证待办见 [ROADMAP](./ROADMAP.md)。

**最简单的用法**：在支持项目级 skills 的 Agent 工具中打开本模板库，把 `<PRODUCT_REPO>` 换成你的产品仓库路径（若本地仓没有指向 GitHub 的 `origin` remote，一并把 `<REPO_URL>` 换成无凭据 GitHub 仓库地址），然后在对话中发送：

```text
用 multica-setup 帮我完成 <PRODUCT_REPO>（GitHub 仓库：<REPO_URL>）的 Multica 设置，自动分析和配置，只问必须由我决定的事项。
```

例如：

```text
用 multica-setup 帮我完成 <path/to/product-repo>（GitHub 仓库：https://github.com/org/product-repo）的 Multica 设置，自动分析和配置，只问必须由我决定的事项。
```

随后按提示完成必要的授权和选择。以下章节是详细说明，需要时再看。

让 `multica-setup` 帮你分析产品仓库、补齐有依据的配置并执行设置。你通常只需提供仓库位置，完成必要的账号授权，并回答无法从仓库判断的问题。

统一 setup 会在目标工作区直接创建或复用一个 Multica Project，并关联产品仓库；同时直接创建带 `<用户>[<机器名>]-` 前缀的小队和 bots，不再区分共享工作区与个人工作区，也无需桥接。多个 `--repo` 归入同一产品 Project。`--project` 接受精确名称或 UUID，省略时优先缓存，否则使用首个产品目录名（去掉末尾 `.git`）。同名歧义、归档或失效 ID 会阻塞，不自动创建替代项目。告诉 Agent 已有 Project 的名称即可，由它核对身份后传入 `--project`；详见[Project 与仓库关联](./QUICK-START.md#产品-project-与仓库关联)。

简短任务由 Agent 先推断并补齐模板：结合标题、标签、可访问上下文与已有回复，整理最小范围、可观察验收及推断依据，不要求用户逐项填表。目标明确但细节不足时先做有边界的只读调查。仅对改变范围、路由、权限或验收的关键歧义问一个问题，不把推断当作 G0/G4 或验证通过。

## 1. 在 Agent 中打开本模板库

用 Git 克隆本模板库，并在支持项目级 skills 的 Agent 工具中打开它。保留完整源码和 `.git` 元数据：skill 需要调用本库脚本，保存本地配置时还会核验 Git 忽略规则，不适合单独复制 `SKILL.md` 使用。

产品仓库可以放在其他目录。下面提示词中的 `<PRODUCT_REPO>` 要替换为实际产品仓库路径，不能填本模板库；优先提供绝对路径，避免工作目录歧义。每仓同时需要关联无凭据 GitHub 仓库地址（`<REPO_URL>` / `--repo-url`）；若本地仓库已配置指向 GitHub 的 `origin`，Agent 和脚本会自动读取，缺失或非 GitHub 时需一并提供。

Agent 会先检查这些前提，已有配置会复用：

- Python 3.9+、Git、原生 Multica CLI >=0.14.0；CLI 也可由 Desktop 附带。
- 可访问的 Multica 工作区和有权限的个人 API Token。
- 已完成模型账号授权、在目标工作区可见的 Desktop / daemon runtime。

如果工具没有识别 skill，请先让 Agent 发现并读取本项目的 `multica-setup` skill。工具不支持加载项目级 skills 时，可改用[脚本快速上手](./QUICK-START.md)。

## 2. 复制这段请求

在 **Agent 对话**中发送，下面是提示词，不是终端命令：

```text
使用 multica-setup，按照本项目 QUICK-START 帮我完成 <PRODUCT_REPO>（GitHub 仓库：<REPO_URL>）的 Multica 设置。
先分析仓库，自动补齐有依据的配置，只问必须由我决定的事项，并执行设置。
保留已有有效配置；完成后告诉我还有哪些缺口，以及下一步最少需要做什么。
```

Agent 会读取仓库说明、项目与测试配置，整理必要事实；默认建立开发队和修复队，并创建或补齐产品仓库的 `MULTICA.md`。你不需要先手填 JSON、查 UUID 或自行运行一串脚本。

只有 Agent 无法确定时才需要你在对话中选择工作区、runtime 或测试责任归属；其余设置由 Agent 通过参数执行，不在终端逐项选择。不知道的项目事实可以回答“稍后补齐”，它会保留为 `PENDING`；缺少测试不会被伪装成测试通过。

**Token 只在本机隐藏输入或本机秘密配置中提供，不发到对话里。** 初始化 API Token、原生 CLI profile 登录、模型账号授权是不同前提；Agent 会定位缺的是哪一项。已有可用 runtime 时，无需为了设置再启动一个本机 daemon。

缺少 API Token 时，Agent 只会引导你在模板库根目录执行 `python multica-setup.py --mode auth`（也可用 `uv run multica-setup.py --mode auth`）。按隐藏提示输入后立即退出，返回对话继续即可。Agent 随后用 `--mode discover` 查询工作区 / runtime，在对话中引导必要选择，再以 `--mode run --non-interactive` 完成配置；不会让你为了输入 Token 而运行完整设置菜单。

## 3. 看完成结果

Agent 应说明实际使用的产品仓库、目标工作区、命名前缀（`<用户>[<机器名>]`）和 runtime，创建或复用了哪些小队，哪些 `MULTICA.md` 字段仍待补齐，以及是否还有开工阻塞。路径、选择和凭据按流程保存在被 Git 忽略的本地文件中；产品仓库的 `MULTICA.md` 不写密钥。

`--provider` 支持 `codex`、`antigravity`、`claude`、`grok` 和 `omp`。建队按角色设置默认模型和推理强度，并回读确认。切换 provider 直接运行 `--mode run --provider <provider>` 即可原地更新小队与 bots，保留已有 ID 与手工设置。完整配置见[模型与推理强度](./scripts/multica-sync/README.md#各角色的模型与推理强度--role-models-and-effort)。

初始化成功不代表模型已执行真实业务任务，也不代签任何门禁。实际执行中，**G0 范围**与 **G4 交付验收**在客观达标且无真实高风险时自动放行，仅遇到真实高风险、范围冲突、缺关键输入或验收不确定时暂停请你确认。

## 其他常用请求

建单可使用下一节介绍的 `multica-create-issue`；下面仍是设置与检查请求。

把占位符换成真实信息，直接发给 Agent：

| 场景               | 提示词                                                                                                         |
| ------------------ | -------------------------------------------------------------------------------------------------------------- |
| 只看缺口，不改配置 | 使用 multica-setup 分析 `<PRODUCT_REPO>` 的接入缺口，只读预览，不写文件或同步小队。                            |
| 前后端分仓         | 使用 multica-setup 设置前端仓 `<FRONTEND_REPO>` 和后端仓 `<BACKEND_REPO>`，分别维护 MULTICA.md，并核对测试责任。 |
| 继续上次设置       | 使用 multica-setup 继续 `<PRODUCT_REPO>` 的设置，复用已确认的选择，只处理剩余缺口。                            |
| 自建服务           | 使用 multica-setup 设置 `<PRODUCT_REPO>`，API 服务为 `<API_URL>`；引导我在本机安全提供凭据。                   |
| 自定义命名前缀     | 使用 multica-setup 设置 `<PRODUCT_REPO>`，并将 bots 与小队命名前缀设为 `<NAME_PREFIX>`。                       |

若需要另启本机原生 daemon，对应 CLI profile 还须完成匹配 API 的原生登录，初始化 Token 不能替代它。具体命令与排障见[快速上手](./QUICK-START.md)。

先读仓库再问问题能减少反复填写，统一入口复用缓存和已有配置。常见卡点是打开了产品仓而非模板库、误把模板库当产品、工具未加载 skill，或把“初始化完成”当作“可以跳过授权和验收”。此 skill 仍为实验性，真实接入验证范围见 [ROADMAP](./ROADMAP.md)。

## 清理已创建资源或缓存

本机连接配置、选择缓存、创建记录和建单恢复数据均保存在模板库根目录 `.cache/`；旧位置只读兼容，执行配置时迁移并保留任务身份。

在 Agent 对话中使用 `multica-setup cleanup` 清理目标工作区中本入口创建的 Agent、Squad 和 Skill（仅限本人前缀或旧未加前缀资源，不触碰其他成员的 bots / Squad），或使用 `multica-setup cleancache` 重置本地连接凭据与选择 / 预检缓存，供下次从头设置，可组合使用。旧设置没有创建记录也能清理：入口核对模板、绑定和成员关系，展示 `[legacy]` 候选；历史创建 / 复用无法完全还原，正常确认即授权清理这些 ID，无需手工补写记录。重置保留创建记录（如有历史旧桥接映射也会转存备份），不修改原生 CLI 登录或终端环境变量。终端命令与完整边界见[清理说明](./QUICK-START.md#清理设置资源与缓存)。

## 设置完成后，日常还要运行什么

不用每天重新运行设置，日常通常不需任何终端命令：保持选定 runtime 已授权、在线，直接在目标工作区创建 Issue 并分配给自己带前缀的小队（如 `alice[pc-work]-DevSquad` / `alice[pc-work]-BugfixSquad`）即可。只有另启原生 CLI daemon 才需要对应 profile 原生登录；已有 Desktop / daemon runtime 时直接复用。检查 / 更新命令和可复制清单见 [QUICK-START 日常使用](./QUICK-START.md#设置完成后日常怎么用)，Agent 在设置结束时也应交付这份说明，不自动执行。

## 4. 描述需求，自动创建任务

完成设置后，在本模板库的 Agent 对话中发送：

```text
用 multica-create-issue 为 <PRODUCT_REPO> 创建任务并分配给合适小队：
<直接描述你想实现的功能，或遇到的问题；有截图、日志或需求链接也可以一起提供>
自动选择对应 Issue 模板，只问必须由我决定的事项。
```

Agent 会根据需求选择普通开发、评审开发或 Bug 模板，读取已有产品上下文，整理范围和可测试的验收标准，然后创建真实 Issue 并核对分配。已有工作区、命名前缀、小队与语言会复用；存在歧义时只让你选名称或回答关键业务问题，不让你填 JSON、查 UUID。只想整理时，补充“只生成草稿，不创建任务”。

默认在当前产品的目标工作区创建并分配给本人带前缀的小队，不直接启动模型；实际执行遵守 G0/G4（客观达标且无真实高风险时自动放行；高风险、范围冲突、缺关键输入或验收不确定时暂停由人类确认）。分配失败或创建响应丢失时保留原请求恢复，不重复建单。此 skill 仍为实验性，真实建单验证见 [ROADMAP](./ROADMAP.md)。
