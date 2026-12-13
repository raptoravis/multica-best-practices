# 快速上手：一个入口完成 Multica 配置

[English](./QUICK-START.en.md) | 中文

> **语言资源状态**：两种语言各含 29 个共享技能，英文脚本、配置和参考附件已齐全，Markdown 已翻译。`--output-lang en` 仅改变终端显示；`--language en_US` 才切换导入资源，不跨语言合并。脚本和配置沿用中文源，资源齐全不代表真实平台验证；验证待办见 [ROADMAP](./ROADMAP.md)。

使用统一入口即可自动导入 Skills、在指定工作区直接创建或更新带 `<用户>[<机器名>]-` 前缀的 Agents 与双队（默认 `<用户>[<机器名>]-DevSquad` 和 `<用户>[<机器名>]-BugfixSquad`）、加入成员、绑定技能并初始化产品上下文，不再区分共享工作区与个人工作区，也无需桥接。所有命令都在**本仓库根目录的终端（Windows、macOS 或 Linux）**执行。

首次提供 API Token、选择目标工作区与产品仓库后，统一入口会自动发现项目配置、补齐可靠事实、建立带用户前缀的开发与修复小队，并执行宿主只读预检。只有无法确定的必需事实才询问；已确认的选择会缓存复用。宿主保留所有已启用技能和日常配置（支持 `codex` / `antigravity` / `claude` / `grok` / `omp`）；G0/G4 遵循客观达标自动放行、真实高风险或不确定时升级人类确认，初始化不代签。

设置完成后直接看[日常使用说明](#设置完成后日常怎么用)：日常通常不用终端命令，直接在目标工作区创建 Issue 并分配给自己带前缀的小队即可，不必每天重新设置。

重复设置按名称复用资源，并为各项设置计算确定性版本号（`v1-<hash>`）：Skill 在远端 `config.multica_setup_version` 写入版本号并结合 `updated_at` 校验漂移，Agent / 绑定 / Squad / Intake / Project 与整套 Starter 直接基于远端实时列表核对版本，一致时快速跳过（early exit），仍坚持联网校验而不盲信本地缓存。需要完整回读或写入的独立技能包与角色预检最多并发 4 项，写入串行。`run` 已包含回读和预检，证据完整时无需随后再跑整套 `dry-run`；预览用于按需检查。

预检中的 `DESKTOP_SAME_DEVICE` 表示 Desktop runtime 的设备元数据匹配本机；独立的原生 CLI daemon 未启动不等于 Desktop 不可用。`actual_task=UNOBSERVED` / `execution_ready=false` 表示初始化没有执行真实任务，本身不是设置失败；配置缺口分别看上下文、角色绑定、Project 关联与 runtime 状态。

## 产品 Project 与仓库关联

需要无人接管时使用[小队内自包含监督](docs/zh_CN/native-supervision.md)：Leader 开工登记 Multica 原生事件和一次性超时，由同小队独立成员确认并接续，不安装 OS 定时任务或常驻脚本。普通 setup 仅更新 Instructions / 技能，不代替真实任务登记；监督诊断回合仍有模型消耗。

统一 setup 会在目标工作区直接创建或复用一个 Multica Project，并关联产品仓库；多个 `--repo` 归入同一产品 Project。`--project` 接受精确名称或 UUID，省略时优先缓存，否则使用首个产品目录名（去掉末尾 `.git`）。同名歧义、归档或失效 ID 会阻塞，不自动创建替代项目。

每个产品仓库必须同时提供仓库 URL 和实际本地目录：`--repo` 指定目录，`--repo-url` 指定无凭据 GitHub URL，重复参数按顺序逐仓对应。URL 默认复用缓存或读取 Git origin，缺失时需补齐；与有效 origin 不符时停止。setup 同时关联并回读 `github_repo` 与 `local_directory` 两种资源；目录只绑定经同机核验的 runtime daemon，Git 工作区使用 `worktree`，非 Git 目录使用 `in_place`，已有资源和执行模式保留。

```sh
python multica-setup.py --mode dry-run --repo '<PRODUCT_REPO>' --repo-url 'https://github.com/<owner>/<repo>' --project '<PROJECT_TITLE_OR_UUID>'
python multica-setup.py --mode run --non-interactive --repo '<PRODUCT_REPO>' --repo-url 'https://github.com/<owner>/<repo>' --project '<PROJECT_TITLE_OR_UUID>'
```

`dry-run` 不创建 Project / 资源或保存绑定。创建与关联逐步回读，未知写入结果保存在 `.cache/project-bindings.local.json`，锁位于 `.cache/project-bindings.runtime/`；只恢复原操作，不盲目重试。`cleancache` 保留此恢复记录，`cleanup` 不删除 Project 或仓库资源。初始化成功不代表实际模型执行通过。

## 工作区与命名前缀：从首次设置到日常使用

不再区分共享团队工作区和个人独立工作区：只需选定一个目标工作区，统一入口会直接在该工作区内创建带 `<用户>[<机器名>]-` 前缀的双队、小队 bots 以及一个轻量个人接单 bot（如 `alice[pc-work]-Intake`、`alice[pc-work]-DevSquad`、`alice[pc-work]-BugfixSquad`、`alice[pc-work]-Leader`、`alice[pc-work]-BackendDev`）：
- **个人接单 bot（`<用户>[<机器名>]-Intake`）**：设为**工作区可见、工作区成员可用**（`permission_mode: "public_to"` + `--public-to-workspace`，回读核验），团队成员或你本人都可以直接把随手写的需求/缺陷指派给它；它不写代码、不建重复单，只原位整理正文并转派给你的开发队或修复队。
- **开发队 / 修复队下的全部 bots**：默认设为 **Only for me（`permission_mode: "private"` / `visibility: "private"`，回读核验）**，避免被同工作区其他成员看到或直接调用。

Intake 可用不等于私有小队可用：A2A 按最上游人类发起者判权，其他成员发起时仍须有 Leader 调用权限。Intake 分别核验分配与启动结果；正常入队不追加评论。仅在明确的启动权限拒绝且没有交接运行时，通过当前任务来源发送一次精确 `@Squad` 兼容交接，不公开小队、不重复唤醒。已有失败可显式要求 Intake 恢复。更新已有 Intake 指令可重跑统一入口；详见 [Intake 模板](./templates/zh_CN/agents/intake.md)。

`<用户>` 自动取当前登录用户的 `username`（若无则取 `name`），`<机器名>` 自动取本机 `socket.gethostname()`，适合同一工作区内多人以及同一账号在多台机器上零冲突共存；也支持用 `--name-prefix <前缀>` 显式覆盖。选择评审版时，开发队基础名由 `DevSquad` 换为 `DevReviewSquad`。详见[命名规范](./docs/zh_CN/naming-conventions.md)。

```mermaid
flowchart TB
    ENTRY{"是否已完成首次设置？"} -->|否| SETUP["首次设置<br/>python multica-setup.py --mode run"]
    SETUP --> CONFIG["选择目标工作区、runtime 和产品仓库<br/>创建带 用户[机器名]- 前缀的双队、Bots 与 Project，补齐 MULTICA.md"]
    CONFIG --> DAY["日常 / 重启后入口<br/>不必每天重新初始化"]
    ENTRY -->|是| DAY
    DAY --> RUNTIME{"如何准备 runtime？"}
    RUNTIME -->|已有可用 runtime| READY["确认授权、在线与工作区监视<br/>核对产品目录权限和必需上下文；缺项先处理"]
    RUNTIME -->|使用 Desktop| DESKTOP["打开 Desktop 并完成模型授权<br/>确认监视选定目标工作区"]
    DESKTOP --> READY
    RUNTIME -->|另启原生 CLI daemon| LOGIN["先完成模型授权；仅缺原生登录时执行<br/>multica --server-url API_URL login --token"]
    LOGIN --> DAEMON["启动本机 daemon<br/>python multica-setup.py --mode start --start-daemon"]
    DAEMON --> READY
    READY --> TASK
    subgraph WORKSPACE["指定目标工作区（带用户机器前缀区分成员）"]
        TASK["创建 Issue，按类型分配本人带前缀的开发队或修复队<br/>普通宿主建单不直接启动模型"] --> G0["按正常工作流开始任务<br/>G0：默认放行；高风险 / 冲突 / 缺输入由人类确认"]
        G0 --> WORK["在产品仓库交付、测试与独立验证<br/>按范围执行评审和部署"]
        WORK --> G4["G4：客观达标自动放行<br/>高风险或不确定时保持 in_review 请人类验收；需修改退回作者"]
        G4 -->|通过| DONE["原 Issue 完成"]
        DONE -. 下一条任务 .-> TASK
    end
    DAY -. 按需只读检查 .-> CHECK["python multica-setup.py --mode dry-run"]
    DAY -. 仅模板或产品事实变更时 .-> UPDATE["python multica-setup.py --mode run"]
    UPDATE --> DAY
```

## 可选：让 Agent 引导完成

首次使用 skill 可先看 [GET-STARTED](./GET-STARTED.md)，了解打开仓库、调用方式、必要授权与常用提示词。

在支持项目级 skills 的 Agent 中打开本模板库，调用实验性 `multica-setup`，提供产品仓库路径（若本地 `origin` 不是 GitHub 地址，一并提供 GitHub 仓库 URL）：

```text
用 multica-setup 按 QUICK-START 帮我设置 <PRODUCT_REPO>（GitHub 仓库：<REPO_URL>）。先分析仓库，自动补齐有依据的配置，只问必须由我决定的事项，并执行设置。
```

它会代读项目与测试配置、分析上下文缺口并调用下方统一入口，保留已有声明与缓存；未知事实保留 `PENDING`，Token 仍由本机隐藏输入，初始化不代签 G0/G4（运行时客观达标自动放行，高风险或不确定时升级人类确认）。此 skill 用于宿主引导，不绑定到产品小队；真实接入验证待完成，范围见 [ROADMAP](./ROADMAP.md)。

使用 skill 时，终端仅承担缺失 Token 的隐藏输入：在模板库根目录执行 `python multica-setup.py --mode auth`（或 `uv run multica-setup.py --mode auth`），验证并保存后即退出。工作区、runtime 和项目事实均由 Agent 在对话中引导；Agent 用 `--mode discover` 查询候选，再传入 selector 并以 `--mode run --non-interactive` 执行。`discover --workspace '<WORKSPACE_SELECTOR>'` 会核验目标工作区并返回其 runtime 候选 JSON，不写配置、不采用旧选择缓存。自建 API / CLI 保留相同 `--api-url` / `--cli-path`；Token 不放进参数。

## 推荐：统一入口

根目录仅保留 `multica-setup.py` 这一入口；被调用的辅助脚本位于 `scripts/multica-sync/`，独立登录辅助位于 `scripts/multica-login.py`。

已安装 Python 3.9+ 和原生 Multica CLI >=0.14.0（可由 Desktop 附带）后，在本仓库根目录运行；保存本地选择与凭据还需要 Git 可用，并保留本仓库的 Git 元数据以核验忽略规则：

```sh
python multica-setup.py --mode run
```

同一条命令适用于 Windows、macOS 和 Linux，无需 PowerShell。若本机使用 `python3`，将命令中的 `python` 替换为 `python3`；后续子进程默认复用当前解释器。

使用 uv 时也可运行 `uv run multica-setup.py --mode run`。需要先了解参数时，运行 `python multica-setup.py --help` 或 `uv run multica-setup.py --help`：帮助包含参数含义、缺省行为、完整命令示例和交互字段说明；不会读取本地凭据或启动配置流程。

终端输出默认使用中文（`--output-lang chs`）；英文用 `--output-lang en`。输出按阶段分组，建议、待确认项和错误分行展示，并按终端宽度换行。此选项只影响本次显示，与生成模板 / 上下文所用的 `--language zh_CN/en_US` 独立，也不改变已缓存的模板语言。

```sh
uv run multica-setup.py --mode run --output-lang en
uv run multica-setup.py --output-lang en --help
```

直接运行 `run` 在交互式终端中会自动询问缺失信息；使用 skill 时由 Agent 加 `--non-interactive` 禁用全部终端提问。已有配置直接复用；重定向输入、CI 等非终端环境不自动提问，缺少认证或目标选择时退出并报告，项目未知事实可保留待确认。

这一条命令完成首次设置：复用当前 Python，并从 PATH 查找 CLI（Windows 也查找 Desktop 附带 CLI），收集缺失信息，自动建队、初始化项目并保存选择。按终端提示操作即可。

首次缺少配置时，提示依次包括：

1. **产品仓库路径**：输入实际产品仓库的位置，不能填写本模板库。
2. **项目事实补齐**：按项目标识与配置发现根目录和子项目，不限定目录名称；可靠结论直接补齐，只对仍缺少依据或有歧义的必需项提问。
3. **API Token**：隐藏输入 Multica 个人访问 Token；已有环境变量或本地 Token 时直接验证。认证失败会说明步骤与原因，终端中可重输有效 Token 继续，无需重答项目建议。
4. **目标工作区**：按编号选择，小队、Bots 和 Project 将直接创建在该工作区。
5. **runtime**：有多个候选且未指定时按编号选择。
6. **仓库 GitHub URL**：本地仓库未配置指向 GitHub 的 `origin` 且未传 `--repo-url` 时，按仓库顺序输入无凭据 GitHub URL。

已有明确选择或只有一个可用候选时会自动复用或选择，不重复询问。上下文答案直接写入对应产品仓库的 `MULTICA.md`；路径、命令和不适用声明在终端校验，输入无效时重新询问。

完成选择校验并保存项目与连接设置后，入口会在建队前缓存这些选择（含自动解析的 `<用户>[<机器名>]` 命名前缀）。后续建队失败，重跑仍复用仓库、工作区、前缀和 runtime，并重新验证目标；只有尚未解决的必需项目事实会继续询问。缓存不代表初始化成功；旧版失败时未保存过的选择需要再选一次。

默认流程复用已有声明，并在有界目录扫描中寻找项目标识、测试配置与实际测试目录，跳过依赖、构建产物和链接。可靠事实自动补齐；多个候选或未知事实才进入精简编号问答。项目标识和分支约定仍只是初始化提案，不代表已有 CI / 部署映射已核验。

只有无法确定的必需事实才需要回答；明确暂缓后保留为 `PENDING`，不伪造事实。目录不存在不等于“不适用”，单测尚未配置也不会被写成虚假的命令或已通过。检测出的命令仅记录，不在初始化时执行。

补齐已并入默认流程，首次与后续完善都使用同一个命令，无需额外参数：

```sh
uv run multica-setup.py --mode run
```

问题使用“仓库主要做什么”“测试由哪个项目承担”等业务语言；只有选择自定义时才输入具体值。明确选择“不由本仓库承担”后才记录带原因的 `N/A`。高级可选字段不加入默认问答，凭据只记录环境变量名。

必需上下文完整后，重复运行不再提问；仍有必需缺口时只询问这些缺口。后续真实配置可自动补齐待确认项；已有有效声明与用户说明保留，无新事实时文件字节不变。字段解释与示例继续通过 `--help` 查看。

模型 runtime 需要由 Desktop / daemon 提供，并完成模型账号授权、在目标工作区可见；入口负责发现和选择，缺失时会报告，不代替安装模型工具或完成账号授权。

如需先预览，可单独运行 `python multica-setup.py`，无需把预览当作必跑步骤。预览只读，缺少工具、Token 或首次选择时报告待补项（退出码 2），不会弹出登录、输入 Token、写文件或启动后台。

预览缺少必要信息或选择时，直接复制终端给出的 `--mode run` 命令继续；命令保留语言、命名前缀及显式目标参数，带空格的参数会按当前系统 shell 引用。缺少的仓库、Token 或工作区选择由终端继续询问，无需手工替换可选参数标记。

之后更新配置仍用 `python multica-setup.py --mode run`，无需重复输入路径、Token 或 UUID。默认流程继续发现新证据并补齐必需缺口；已有有效上下文与说明保留。`run` 成功仅代表初始化完成，不替代实际执行证据与人工门禁。

默认同时安装开发和修复两个带 `<用户>[<机器名>]-` 前缀的小队；`--starter software-development-reviewed` 将开发队换为 `<用户>[<机器名>]-DevReviewSquad`，仍同时安装 `<用户>[<机器名>]-BugfixSquad`。

后台默认不启动。只有需要另行启动本机原生 CLI daemon 时，才使用 `python multica-setup.py --mode start --start-daemon`（或在 `run` 时附加 `--start-daemon`）。**该 CLI profile 须先完成原生登录**；统一入口保存的 API Token 不会写入原生 CLI 登录配置，环境变量也不能替代当前原生 daemon 所需的已保存登录。未登录时，在对应 API 服务完成 `multica --server-url '<API_URL>' login --token`，按隐藏提示输入 Token；这会保存 Multica CLI 登录，不修改 Codex 配置。daemon 已启动不代表已监视选定工作区，仍须通过目标区 runtime 与真实执行记录核验。

自建环境可加 `--api-url 'https://your-api.example.com'`；用 `--repo '<PRODUCT_REPO>' --repo-url 'https://github.com/<owner>/<repo>' --workspace '<workspace-slug>' --runtime '<runtime-id-or-exact-name>'` 明确选择，或交互选择一次（本地 Git `origin` 已是匹配的无凭据 GitHub URL 时可省略 `--repo-url`）。如需自定义命名前缀可传 `--name-prefix '<prefix>'`。分仓可重复配对传 `--repo '<FRONTEND_REPO>' --repo-url '<FRONTEND_URL>' --repo '<BACKEND_REPO>' --repo-url '<BACKEND_URL>'`。不要把 Token 写进命令参数；已有环境变量与本地配置可直接复用。完整参数见[统一初始化](./scripts/multica-sync/README.md#统一初始化--unified-setup)。

入口会按需补齐以下 Git 忽略的本地文件并保留已有设置；显式环境变量仍优先用于本次运行：

| 文件 | 保存内容 |
| --- | --- |
| `.cache/config.local.json` | API 地址和 Token，凭据仅留本机 |
| `.cache/setup.local.json` | 已确认的产品路径、目标工作区、runtime、命名前缀和初始化选项 |
| `.cache/preflight.local.json` | 本次上下文与宿主预检的状态、计数、版本摘要和证据缺口，不含原始配置或凭据 |
| `.cache/setup-versions.local.json` | 按 API 与工作区记录已核验的各项设置版本号与远端 `updated_at`（配合实时核验快速跳过并检测外部编辑，`cleancache` 清除） |
| `.cache/setup-owned.local.json` | 资源创建与清理恢复记录 |
| `.cache/squad-bootstrap.json` | 可选的本机自定义建队配置，缺省仍用源码样例 |
| `.cache/issue-intake/` | 按请求保存建单恢复与幂等状态 |
| `.cache/project-bindings.local.json` | 产品 Project 与仓库关联的未知写入恢复记录（`cleancache` 保留） |
| `.cache/project-bindings.runtime/` | Project 绑定恢复记录的进程锁目录 |

所有默认本地配置、缓存、创建记录和恢复数据统一放在模板库根目录 `.cache/`，与调用目录无关，源码样例仍在 `scripts/`。旧位置只读兼容，执行配置时安全迁移，保留任务身份，不清空恢复记录。运行中的旧建单会阻止迁移，先等待结束；新旧配置或状态目录冲突时保留双方并停止。预览不创建目录或移动文件，显式 `--config` / 输出路径仍按调用者指定处理。

终端运行会在写入配置和同步小队前收集并校验各仓库的必要答案。未知可以明确暂缓，但实际开发 / 测试前仍须补齐必需事实。并发改动、字段冲突或不安全路径会停止；取消不留下半填写的上下文。非终端仅采用可靠事实与建议，缺项如实报告；预览始终不提问、不写入。

初始化还会自动执行宿主只读预检，报告所选 runtime 的身份归属、所选角色的必需技能与流程边界、用户级技能清单及尚不可见的实际任务证据。保留所有现有技能，不修改日常 Codex / Antigravity 配置、Agent 参数或 daemon 状态。技能存在不等于调用违规，online 也不等于实际执行已验证。G0 与 G4 均遵循「能客观确认则自动放行，仅高风险或无法确定时请人类确认」；初始化不代签。

### 设置或切换 Provider（skill 与命令行）

支持通过 `--provider` 指定 `codex`、`antigravity`、`claude`、`grok` 或 `omp` 筛选并核对 runtime（不会安装或授权 runtime，须先在 Desktop / daemon 准备好已授权且目标区可见的 runtime）。`dry-run` 只读预览目标 runtime、角色默认模型、推理强度和参数变化；`run` 写入并逐项回读核对，保留非受管自定义参数与手工模型设置，不改动本机宿主配置。

**方式一：通过 `multica-setup` skill 设置或切换**

在支持项目级 skills 的 Agent 中打开本模板库，直接说明目标 Provider（首次配置或切换已有小队均可）；skill 会先用 `--mode discover` 查询目标工作区下匹配的 runtime 候选（同 Provider 有多个 runtime 时在对话中让你选择名称），再自动携带 `--provider` 与 `--non-interactive` 执行，无需手工拼命令：

```text
# 首次设置并指定 Provider
用 multica-setup 按 QUICK-START 帮我设置 <PRODUCT_REPO>（GitHub 仓库：<REPO_URL>），Provider 使用 codex（或 antigravity / claude / grok / omp）。

# 已有小队切换 Provider
用 multica-setup 把当前产品的 Multica Agent Provider 从 antigravity 切换到 codex。
```

**方式二：通过 `multica-setup.py` 命令行设置或切换**

在模板库根目录运行（已有缓存的仓库、工作区与命名前缀会自动复用；同一 Provider 下存在多个 runtime 时，附加 `--runtime "<名称或UUID>"` 精确指定，可先用 `python multica-setup.py --mode discover --workspace "<workspace>"` 查看可用 runtime）：

```sh
# 首次设置或原地切换 Provider（先预览，再执行）
python multica-setup.py --provider codex                  # 或 antigravity / claude / grok / omp
python multica-setup.py --mode run --provider codex
```

各 Provider 对应的角色默认模型与推理强度如下：

| Provider | Leader / Architect / 各类 Reviewer | Designer / FrontendDev / BackendDev / Tester | ProductManager / DevOps |
| --- | --- | --- | --- |
| `codex` | `gpt-6.2-sol` · high | `gpt-6.2-sol` · high | `gpt-6.2-sol` · medium |
| `antigravity` | `gemini-4-neon-high` | `gemini-4-carbon-high` | `gemini-4-carbon-medium` |
| `claude` | `opus` · high | `sonnet` · high | `sonnet` · medium |
| `grok` | `grok-4.6` · high | `grok-4.6` · high | `grok-4.6` · medium |
| `omp` | `openai-codex/gpt-5.5` · high | `openai-codex/gpt-5.4` · high | `openai-codex/gpt-5.4` · medium |

Antigravity 的模型 ID 自带推理档位。OMP 使用 `openai-codex` 后端，运行账号需要相应模型权限。

所有 Provider 均按角色配置模型：技术判断、实现与独立测试使用高档，产品整理和 DevOps 使用中档。重跑会将 Tester 的旧中档预设升级到高档。Codex 的所有受管角色均不使用 `astra`：已有原生 astra 模型迁移到对应角色的 sol 预设，保留非空推理强度；自定义 CLI 参数若仍指定 astra 则阻塞并报告，不静默保留。其他手工模型设置仍受保护。详见[默认值与手工配置的处理规则](./scripts/multica-sync/README.md#各角色的模型与推理强度--role-models-and-effort)。

运行结束后查看“初始化与主机预检结果”和“安装完成”，需要复查时运行 `python multica-setup.py`。详细结果保存在上表的本地预检报告中：

| 结果 | 如何理解与继续 |
| --- | --- |
| 上下文 `STATIC_OK` / `PENDING` | 分别表示必需元信息已齐全或仍有缺口；检测到的命令尚未执行，缺口在下次 `--mode run` 中继续补齐 |
| 技能清单 `COMPLETED` | 当前 runtime 的用户级清单已读取；仓库、插件和实际任务的覆盖范围另看报告 |
| 选中角色 `DECLARED` / `BLOCKED` | 分别表示逐队名册、必需技能与边界声明已核对，或存在缺项 / 冲突；实际执行证据另行核验 |
| 实际任务 `UNOBSERVED` | 初始化尚未执行模型任务；后续依据实际调用、测试与评审证据推进 |

### 开始第一条任务

不想手填模板时，在本模板库调用实验性 `multica-create-issue`，直接描述需求即可自动选择模板、创建任务并分配小队；默认仅记录归属，不启动模型。见[需求建单入门](./GET-STARTED.md#4-描述需求自动创建任务)。

在 Multica 用[开发 Issue 模板](./templates/zh_CN/squad/software-development/issue.md)创建任务，写明产品仓库、目标、范围和可测试的验收标准，再分配给相应的开发队或修复队。范围客观清晰且无真实高风险时 **G0** 默认放行并派发实施，仅高风险、范围冲突或缺少关键输入时暂停由你确认；完成独立验证且全部 AC 客观达标、无真实高风险时 **G4** 自动放行完成（代码任务仍推非保护分支并建 PR），仅高风险或无法确定验收时暂停由你做 **G4** 确认。初始化不会代签这两个门禁。

上下文补齐不执行产品命令；模型授权、平台连接和实际任务证据按项目流程核验。凭据相关字段只填写环境变量名，密钥值由本机或平台的秘密配置提供。

| 退出码 | 含义与处理 |
| --- | --- |
| `0` | 本次操作成功；初始化完成后仍需核验实际开工条件 |
| `2` | 只读预览发现前提条件、首次选择或项目待确认项；`--mode run` 可先完成初始化，执行前再核实项目事实 |
| `1` | 配置、身份或执行错误；按已完成阶段排查，保留已有数据后重试 |
| `130` | 用户取消；已完成的阶段保留 |

## 设置完成后，日常怎么用

**初始化完成后，不需要每天重跑 `--mode run`。** 设置成功时，终端会列出带 `<用户>[<机器名>]-` 前缀的小队名称、日常步骤及可复制命令。以下命令均在**本模板库根目录**执行，不是产品仓库；若本机使用 `python3`，相应替换 `python`。

### 日常使用：通常无需终端命令

保持设置时选定的 Desktop / daemon runtime 已授权、在线并监视目标工作区，然后直接在该工作区创建 Issue：功能 / 需求分配给 `<用户>[<机器名>]-DevSquad`（评审模式为 `<用户>[<机器名>]-DevReviewSquad`），Bug 分配给 `<用户>[<机器名>]-BugfixSquad`；自定义名称以安装结果为准。G0 / G4 和后续沟通都在该 Issue 中完成，**不需要跨区桥接，也不需要 opt-in**。

也可在本模板库的 Agent 对话中说“用 `multica-create-issue` 为当前产品创建任务并分配小队：<需求>”；宿主建单默认不启动模型，随后仍需通过正常 Multica 工作流开始执行，不能把“已建单”当作“已运行”。

### 只有另行管理原生 CLI daemon 时，才执行这些命令

已有可用 Desktop / daemon runtime 时，**跳过本节**。若确实需要自行启动本机原生 daemon，先完成模型账号授权及同一 CLI profile 的原生登录。缺登录时，在本机终端执行；将 `<API_URL>` 替换为设置时使用的 API 地址，`--token` 后不追加密钥，按隐藏提示输入：

```sh
multica --server-url '<API_URL>' login --token
```

若 `multica` 不在 PATH，使用设置完成提示中输出的已发现 CLI 路径；该提示也会使用本次安全核验的 API 地址。初始化保存的 API Token 不会自动完成原生 profile 登录。

登录与模型授权就绪后启动本机 daemon：

```sh
python multica-setup.py --mode start --start-daemon
```

### 检查与更新：均按需执行

| 什么时候 | 命令 |
| --- | --- |
| 只读复查项目上下文、身份与绑定 | `python multica-setup.py --mode dry-run` |
| 模板 / 产品事实变更后同步或补齐 | `python multica-setup.py --mode run` |
| 切换 Provider | `python multica-setup.py --mode run --provider <codex\|antigravity\|claude\|grok\|omp>`（见[设置或切换 Provider](#设置或切换-providerskill-与命令行)） |

已有选择与命名前缀会自动复用，不需每天重复输入 Token、路径或工作区。

## 清理设置资源与缓存

```sh
# 只读预览，可单独使用任一参数
python multica-setup.py --cleanup
python multica-setup.py --cleancache
# 核对范围后执行；可组合，也可只保留其中一个参数
python multica-setup.py --cleanup --cleancache --mode run --yes
```

`--cleanup` 清理已配置目标工作区中本入口创建的 Squad、Agent 和 Skill（仅限本人创建清单、当前前缀或旧未加前缀资源，绝不触碰同工作区其他成员的 bots 与 Squad）；Squad / Agent 使用原生归档，Skill 删除，任务与 runtime 保留。已有创建记录按 ID 清理；缺记录时自动核对配置名称、模板正文、技能绑定和小队成员 / Leader 关系，展示 `[legacy]` 候选，支持旧 Starter 名称后缀，无需手工补清单。仅同名但无佐证的资源不会加入。

Skill 中可直接使用 `$multica-setup cleanup`。其中 bots 对应 Agent、groups 对应 Squad、automations 对应 Autopilot。清理时先删除创建清单中的自动化，或可核实由待清理 bot 创建且执行对象也在同一清理范围内的旧自动化，再清理小队、bots 和 Skills。无关自动化引用待清理对象，或自动化指向无关对象 / 已共享给其他成员时，显示阻塞 ID 并停止；列表不完整或确认后触发器配置变化也不删除。当前 setup 本身不创建自动化，仅同名或绑定相同 bot 不算归属证据。保留 Issue wakeup、任务、Project / 仓库关联和其他宿主定时任务。

旧记录缺失时无法完整还原历史创建 / 复用；正常终端确认或 `--yes` 表示授权清理展示的候选 ID。入口先保存恢复 ID 和校验指纹，再逐项清理、回读并保存进度；混合配置中的旧资源也会识别。身份 / 正文 / 成员关系变化、无关引用或创建结果未知时停止，失败后按已保存 ID 继续。

`--cleancache` 重置本地配置，让下次 `--mode run` 从头设置，支持离线及损坏 JSON。会删除 `.cache/config.local.json`（含已保存 API 地址 / Token）、`.cache/setup.local.json`、`.cache/preflight.local.json`、`.cache/setup-versions.local.json` 以及旧缓存路径的残留（若有历史 `.cache/bridge.local.json` 及其映射文件，也会清理并转存映射到 `.cache/config.reset-<id>.runtime/`）。

保留 `setup-owned.local.json` 创建记录、Issue 恢复、宿主配置和产品 `MULTICA.md`，不删除远端资源。原生 CLI 登录、模型授权及调用终端导出的环境变量不受影响；若终端仍导出 `MULTICA_API_*`，下次依然会采用它们。清理远端资源与重置本地配置可组合；重置后单独 `cleanup` 可从创建记录定位目标，或用 `--workspace` 明确选择并重新提供认证。

默认仍为预览；`--mode run` 才清理，终端要求确认，非交互执行需 `--yes`。两项组合时先完成资源清理再清缓存，远端失败不清缓存。

## 常见卡点

| 现象 | 处理 |
| --- | --- |
| 统一入口预览退出 2 | 表示尚缺首次设置信息或工具；按缺口提示准备后运行 `--mode run`，预览不会自行登录或写配置 |
| 本地选择失效、名称歧义或配置损坏 | 不会自动换目标或清空数据；用统一入口的明确 selector 修正目标，保留原文件排查 |
| `python` / `multica` 找不到 | 先安装 Python 3.9+，再运行入口；CLI 可通过 PATH 或 `--cli-path` 指定。macOS / Linux 若命令名为 `python3`，将示例中的 `python` 替换为 `python3` |
| 工作区查询失败，CLI 退出码 3 | 原生 CLI 的 3 表示认证 / 权限被拒绝（401 / 403），不表示项目上下文填写失败。核对 API 服务来源，输入新的有效 Multica 个人访问 Token 并确认账号有工作区权限；自建环境用 `--api-url` 指定对应地址。初始工作区发现阶段可当场重输；选择身份后失败会停止并要求重新验证，预览 / CI 不提问 |
| 网络、地址或输入错误 | 错误指出失败操作和类别。CLI 2 为网络问题，4 为目标不存在，5 为输入校验失败；按对应提示检查 API 地址、代理、目标或参数 |
| daemon 启动提示 `not logged in` | API Token 验证与原生 daemon 登录是两项前提；在对应 CLI profile / API 服务完成原生登录后再启动。已有可用 Desktop / daemon runtime 时无需另启 |
| 找不到 runtime，或没有对应 Codex / Antigravity runtime | 在 Desktop / daemon 准备已授权且目标区可见的 runtime，再用统一入口 `--runtime` 指定准确名称或 ID，或传 `--provider codex` / `--provider antigravity` 按 provider 筛选；`--provider` 不安装或授权 runtime |
| 需要更换目标工作区或命名前缀 | 用统一入口 `--mode run --workspace '<workspace-slug>'` 或 `--name-prefix '<prefix>'` 明确指定 |
| `read-back verification failed` | 核对 API 返回的 Agent 身份、runtime、模型、推理强度和自定义参数，再重跑设置 |

详细参数和独立辅助脚本用法见[同步与项目初始化](./scripts/multica-sync/README.md)。

首次配置、重复运行和 macOS 自动验收的范围与证据见[统一入口验证](./docs/zh_CN/onboarding-validation.md)。

认证通过前不会写入产品上下文或同步小队。明确重输并验证成功的新 Token 会在正常安全保存阶段成对更新已验证 API 地址和凭据，保留其他配置；取消或再次失败不清空旧文件。若父终端仍导出了旧 `MULTICA_API_TOKEN`，需更新该环境变量供下次使用；入口不会修改父终端环境或 CLI 登录 profile。

上述 2 / 3 / 4 / 5 是原生 CLI 的退出码；统一入口自身的退出码仍按上表 0 / 1 / 2 / 130 处理。
