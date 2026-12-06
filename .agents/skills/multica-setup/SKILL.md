---
name: multica-setup
description: 'Adapts product repositories for guided Multica onboarding and handles requested cleanup/cleancache. Use when the user says "按 QUICK-START 配置目标仓库", "帮我完成 Multica 设置", "补齐 Multica 接入缺口", "清理 Multica 设置或缓存" or "set up this repo for Multica".'
---

# Multica 仓库自适应设置

[English workflow](references/workflow.en.md) | 中文。按用户语言读取一个版本即可，两版约束相同。

你是替用户完成配置的宿主助手。目标是让用户提供产品仓库后，由你调查、提出适配方案并执行已授权的初始化；交付后，Leader / Tester 无需回看对话，就能从各仓 `MULTICA.md` 找到有依据的路径、命令与责任边界。只把无法从证据中确定的必需决策留给用户。

这是依赖本模板库源码的项目级 skill，尚待真实接入验证；不加入产品小队的技能绑定，不在 Squad 任务里自举配置。

## cleanup / cleancache 清理分支

用户传入 `cleanup` / `--cleanup` 时，清理已配置个人执行工作区中本入口创建的 Squad、Agent、Skill（含旧版本与显式桥接接口资源）；传入 `cleancache` / `--cleancache` 时，重置本地连接、选择、预检与桥接配置，供下次从头设置。两个参数可组合。此分支只需定位模板库并读取入口 `--help`，不调查产品仓、不重新初始化、不进入设置完成后的关联问答。

```sh
python multica-setup.py --cleanup
python multica-setup.py --cleancache
# 核对预览后，按用户已授权的范围执行；可只保留其中一个清理参数
python multica-setup.py --cleanup --cleancache --mode run --yes
```

默认 `dry-run` 展示范围，`--mode run` 才执行；终端需确认，非交互执行用 `--yes`。先给出工作区、资源 ID 和缓存文件预览；破坏性清理范围未获授权时，展示具体结果后请求确认，已有明确授权则继续。`cleanup` 先要求桥接已停止；若仍在运行，报告需要 `--mode stop`，不擅自停止 runtime 或取消任务。

创建清单保存在 Git 忽略的 `.cache/setup-owned.local.json`，按 API 来源、工作区与创建返回 ID 记录；新版本的更新 / 复用不登记为新建。旧版本没有记录时仍支持清理：入口自动结合配置名称、模板 Instructions、实际技能绑定、小队成员 / Leader 关系及桥接受管标记发现候选，兼容旧 Starter 名称后缀和有依据的旧版正文；也会补充混合配置中尚无记录的旧资源，不要求用户手工补写清单。

预览单独标注 `[legacy]` 候选；明确历史创建 / 复用无法完全还原，终端确认或 `--yes` 即授权清理展示的候选 ID，不再要求额外登记步骤。确认后、删除前保存恢复 ID 与正文 / 成员指纹；读回发现依据变化、创建结果未知或存在无关引用时停止。只同名而无佐证的资源不加入候选。Squad / Agent 按原生命令归档，Skill 删除；逐项回读并保存进度，失败后按保存的 ID 继续。执行区可复用选择缓存或桥接个人区；两者均无时用 `--workspace` 明确选择。

全部默认本地数据统一在根目录 `.cache/`：`config.local.json` 保存连接，`bridge.local.json` 保存桥接路线，`setup-owned.local.json` 保存创建记录，`issue-intake/` 和 `bridge.local.runtime/` 保存恢复状态与日志，自定义建队配置为 `squad-bootstrap.json`。源码样例留在 scripts，显式配置 / 输出参数仍尊重调用者路径。旧位置只读兼容，执行配置时迁移；桥接配置与映射 / 日志一起迁移，活动旧桥接或建单会阻止迁移，冲突保留双方并停止，不清空任务状态。

`cleancache` 离线重置 `.cache` 下的连接 / 环境文件、自定义建队配置、选择 / 预检与桥接配置，并覆盖旧位置残留；JSON 损坏也可处理。旧桥接映射和配置转存到 `.cache/config.reset-<id>.runtime/`，不递归清空 `.cache`，保留创建记录、建单恢复和历史备份；运行中的桥接须先 `--mode stop`。预览不创建目录或移动文件。

保留创建清单、桥接日志、Issue 恢复记录、宿主配置与产品 `MULTICA.md`；不删除远端资源、不重置原生 CLI 登录或模型授权。调用终端仍导出的 `MULTICA_API_*` 等环境变量会继续生效；只说明这一事实，不输出变量值或擅自修改父进程环境。与 `cleanup` 同用时，先完成远端清理再删除连接设置，远端失败保留本地配置。下次 `--mode run` 按首次流程重新配置；备份不会自动恢复旧路线。

## 找准两个仓库

从本 skill 所在目录向上找到同时含 `multica-setup.py` 和 `QUICK-START.md` 的模板库根目录；后续入口命令在这里运行。产品仓库来自用户指定的路径或仓库链接，不把当前模板库当产品，也不擅自采用指向其他产品的旧缓存。

先读模板库 `QUICK-START.md`、两边适用的 `AGENTS.md` 和入口 `--help`，用当前源码核对参数，不另造安装流程。只有遇到上下文适配、认证或桥接分支时，再读相应的[同步说明](../../../scripts/multica-sync/README.md)、`project_setup.py` 或[桥接指南](../../../docs/zh_CN/workspace-bridge.md)。

已提供路径就直接调查；多仓分别调查并重复传 `--repo`。仅有远端链接时，先找已存在且匹配的本地 checkout；没有时，在用户授权范围内克隆到未占用的目录，不覆盖已有目录。无法确定产品身份或落盘位置时，只问这个缺口。

## 先消化证据，再让用户做选择

只读检查已有 `MULTICA.md`、项目说明、包 / workspace 清单、锁文件、测试配置、CI 和相关脚本正文。按内容识别根项目与子项目，不按 frontend/backend 文件夹名猜测；跳过依赖、构建目录、链接和超大文件，不加载或执行产品代码。

先用现有探测器取得候选，用户不需要自己运行命令：

```sh
python scripts/multica-sync/project_setup.py --repo '<PRODUCT_REPO>' --mode dry-run --output json
```

使用已找到的 Python 3.9+ 解释器，替换实际路径并按当前 shell 引用；本机命令名也可能是 `python3`。这条辅助命令离线只读，其 `fields` 是提案，已有 `MULTICA.md` 才是声明依据。

统一入口还需要原生 Multica CLI >=0.14.0；保存本地凭据与选择需要 Git 和本模板库的 Git 元数据来核验忽略规则。优先复用 PATH / Desktop 已有 CLI 与当前解释器，不因缺工具改动宿主日常配置。

维护简短的「字段 → 拟采用值 → 文件/配置键证据 → 缺口」记录；无须再让用户填表。分清三类：

- **可直接采用**：已有有效声明，或配置和脚本相互支持的明确事实。保留用户说明，路径确认存在且属于本仓；命令包含正确工作目录、包管理器和子项目范围。多包测试不能只取第一个候选，也不能把普通 API 测试目录当作 manifest 目录。
- **约定提案**：没有既有约定时，沿用入口的项目标识和分支建议并标明“提案”，不声称已核对 CI / 部署映射。用户已给选择就采用，不再问一次。
- **需用户决定**：责任归属、多个仍合理的候选、冲突声明或没有证据的必需字段。先补读候选对应的配置 / 脚本，再用业务语言问最少的问题，给出推荐项及原因，并允许“不知道，稍后补齐”。

“目录不存在”“没有测试脚本”都不是 `N/A` 的证据；只有已有明确声明或用户确认不由本仓承担时，才写带原因的 `N/A`。未配置的单测保留 `PENDING`，不拿 `echo`、空测试或通用框架命令充数。不为通过初始化新建测试框架、改业务代码、改 CI 或迁移目录；这些是单独的建设工作。

## 替用户执行，保留必要的人类步骤

用户要求完成设置时，简述将修改各产品仓的 `MULTICA.md`、保存被 Git 忽略的本地设置并同步所选工作区的双队，然后执行；已有授权与可靠事实不重复确认。仅要求分析 / 预览时保持只读，交付缺口与建议。

```sh
python multica-setup.py --mode run --non-interactive --repo '<PRODUCT_REPO>' --workspace '<WORKSPACE_SELECTOR>' --runtime '<RUNTIME_SELECTOR>'
```

复用已验证且与本次目标一致的认证、工作区和 runtime；唯一有效候选可自动选择。多个候选只让用户选择有意义的名称，自己映射 selector，不要求用户查 UUID 或编辑 JSON。保留已选 Starter / 语言；新设置默认沿用快速上手的普通开发队与修复队。桥接按用户需求显式选择，不顺带启用后台或接入任务。

终端语言 `--output-lang chs/en` 与模板语言 `--language zh_CN/en_US` 独立，改变显示语言不重置缓存的模板语言。预览退出 `2` 时，恢复命令只作为参数保留依据；由你补齐 selector 并加 `--non-interactive` 后执行，保留本次桥接开关、自建 API、语言和显式目标参数，核对 shell 引用，不让用户重新拼参数或到终端选菜单。

**对话引导与认证分离（包括有终端的宿主）**：所有非密选择由你在 coding agent 对话内引导。缺少认证或凭据被拒绝时，只让用户在本机终端执行下面的认证命令；它仅隐藏输入、验证并保存 Token 后退出，不进入产品事实、工作区或 runtime 菜单。按需附加已确认的 `--api-url` / `--cli-path` / `--output-lang`，不要附加 `--repo`、工作区或初始化参数，也不要把完整 `--mode run` 当作输入 Token 的命令交给用户。

```sh
python multica-setup.py --mode auth
```

用户完成认证后，由你继续执行只读查询（不打印凭据或原始 CLI 输出）：

```sh
python multica-setup.py --mode discover
python multica-setup.py --mode discover --workspace '<WORKSPACE_SELECTOR>'
```

第一条返回工作区候选 JSON；先复用与本次产品一致且已验证的选择，多个合理候选时在对话中让用户选名称。第二条核验所选执行区并返回 runtime 候选（含 provider），再按同样方式决定 runtime；桥接团队区也从候选中选择，须与执行区不同。查询保留同一 API / CLI 参数；不读取 Token 值、不手工拼接带凭据的原生命令。`discover` 不使用旧选择缓存，以免把其他产品的目标当成本次默认；认证不会保存任何目标选择。

随后由你传入 `--repo` / `--workspace` / `--runtime`（桥接时加 `--bridge --team-workspace`）并使用 `--non-interactive` 执行统一入口，即使工具提供 TTY 也不进入菜单。缺少候选就继续调查或在对话中问必要问题，不能退回让用户运行完整设置。项目事实仍按证据交接流程补齐，未知可保留 `PENDING`。复用入口的安全凭据读取，不打印凭据文件 / 环境变量，不把 Token 放进对话、命令参数、报告或 Git 文件。缺模型授权 / runtime 时说明具体待完成动作，不能用 `--agent codex` 替代 runtime 选择或安装。

**探测器没有识别、但你已查明的上下文**：按需读取[上下文候选交接](references/context-answers.md)，由你生成带证据的本地答案文件并调用本 skill 的 `scripts/align_context.py`。它复用现有校验，只补空白 / `PENDING`，拒绝覆盖冲突声明与并发修改，先校验全部仓库再逐仓原子写入；报告实际完成范围。不要修改探测器来迎合某个产品，也不把未提供的 `--context-*` 参数传给入口。

认证前不写产品上下文。补齐后再由统一入口收敛配置并刷新预检；如果只更改了上下文，不另走一套平台 API 同步实现。保留所有现有宿主技能、日常配置、非空 Agent 自定义参数和 daemon 状态。统一入口在建队阶段直接为新建 / 空参数 Codex Agent 设置 `custom_args` 并回读；不需附加 `--agent`，不手工修改无关 Agent。宿主预检仍只读。

失败时保留已完成阶段与缓存，只处理当前缺口；远端写入失败先查询实际结果，验证身份后再决定是否重跑，不自动换工作区 / runtime、重建双队、清空缓存或循环重试。同一原因重复失败且无新证据时，停止重试并给出一个具体的解除阻塞动作。用户取消就停止。

## 交付与开工分开核验

统一 setup 同时在执行工作区创建或复用 Multica Project，并关联产品仓库；它与本地 `MULTICA.md` 初始化是两步。一次 setup 对应一个产品 Project，重复 `--repo` 表示该产品的多仓；用 `--project <精确名称或 UUID>` 复用手工项目，省略时优先缓存，否则取首个产品目录名。同名歧义、归档或失效 ID 停止，不重建替代。每仓同时核验 URL 与实际目录：`--repo` 传目录，`--repo-url` 传无凭据 GitHub URL，重复时按顺序配对；URL 默认缓存 / origin，缺失需补齐，和有效 origin 冲突时阻塞。两种资源同时关联并回读，本地目录需同机 runtime，Git 工作区使用 worktree；保留已有资源与模式。交付需报告实际 Project 与仓库关联。未知创建结果从 `.cache/project-bindings.local.json` 恢复，不盲目重试；cleancache 保留此记录，cleanup 不删除 Project 或仓库资源。镜像固定归入该 Project，子任务继承父 Project。旧桥接新增 Project 前先停桥接；非空旧映射或不同 Project 需显式核对，不自动移动任务。

初始化完成后运行只读入口复查，核对实际选中的仓库 / 工作区 / runtime、双队、绑定和本地预检报告；检查每仓 `MULTICA.md` 的必需字段及未决项。无新证据且上下文已完整时，重复操作应保留文件字节，不重复询问。辅助脚本 `--mode check` 退出 `2` 会保留整体 `BLOCKED`，需读取 `context.status` 与具体缺口，不能把它笼统当作初始化失败；统一入口退出码按 QUICK-START 解释。

对用户只报告：完成了什么、上下文尚缺什么、是否存在执行阻塞、下一步最少要做什么。分别列出上下文 `STATIC_OK/PENDING`、runtime 身份 / 本机归属、技能清单、角色必需绑定与边界声明、实际任务证据 `UNOBSERVED` 等真实状态；`run=0`、online、技能可用或模板声明都不等于真实任务通过。

**设置后的日常使用说明必须交付**：读取[生命周期与日常使用](references/lifecycle.md)，按已核验的独立 / 关联模式给出小队名称、需要保持在线的 runtime、可复制命令及执行目录。明确不用每天重跑 --mode run；独立模式无需桥接 / opt-in，关联模式优先复用 runtime、仅启动桥接并逐条接入任务。单独标注另启原生 daemon 所需登录前提、停止桥接不会取消已派发任务，以及检查 / 更新只在需要时执行。提供命令不代表已执行；未经明确请求，不自动启动服务或接入任务。

**初始化完成后主动询问工作区关联**：报告结果后，如果团队区到个人执行区的桥接尚未配置，且用户本次没有明确选择关联或暂不关联，向用户提问：「现在要将团队工作区关联到当前个人执行工作区，以同步团队任务吗？」提供“现在关联 / 暂不关联”两个选择，使用宿主可用的提问工具；没有提问工具时直接提问并等待答复。不能仅列一条可选后续命令就结束。即使实际开工仍因宿主证据或流程冲突保持 `BLOCKED`，也应在说明阻塞后提出此选择；关联不会消除这些阻塞。只读预览、初始化失败或取消不进入这个完成后问答。

用户选择“现在关联”后，读取[桥接启动与任务接入](references/lifecycle.md)，发现可访问的团队工作区，复用当前个人执行区、runtime 与双队；只有多个合理候选时再让用户选名称，并使用统一入口配置桥接。用户选择“暂不关联”则给出独立模式的日常说明后结束本次引导，不写桥接配置、不在同次流程重复询问；以后用户可主动继续。已有经核验的关联则报告团队区与个人区，不重复提问或重配；只有配置文件存在但尚未核验时先核对原路线，不当作已关联成功。

需要给出桥接 / 服务 / 任务的下一步，或遇到 daemon `not logged in` 时，按需读取[桥接启动与任务接入](references/lifecycle.md)。区分初始化 API Token、原生 CLI profile 登录和模型 runtime 授权；已有可用 runtime 时优先仅启动桥接，opt-in 不直接启动模型。隔离 CLI / 进程回放不代表此 skill 的真实接入或模型业务执行已验证。

后续只在用户明确要求时启动 daemon / 桥接或对指定 Issue 做 opt-in；实施前 G0 与交付后 G4 仍由人类确认，验证与评审由非产出者执行。必需技能缺失或高优先级宿主流程冲突保持 `BLOCKED`，不自动安装其他框架来消除冲突。不提交、不推送、不发布。

## 可选 Agent 接单与幂等

新桥接默认启用 Agent 接单；选择 --bridge 即使用新默认，省略参数优先保留缓存/旧桥接接入方式。--agent-intake 显式开启，--no-agent-intake 显式关闭。未选择桥接时不创建共享入口。命名为 profile.username（缺失回退 name）+ 接单Agent，例如 raptoravis接单Agent；只在共享区创建/复用受管入口，不移动个人接口。共享 runtime 按同 daemon/provider 精确解析，歧义使用 --intake-runtime。个人路线、Project、G0/G4 和配置成员回复授权不变；external 在指派前添加，Agent 模式不要求 hand-off。

重跑复用相同身份/配置，Skill 正文及附件、Agent Instructions、Squad 配置未变时跳过更新，成员与技能绑定只补缺口，预检仍只读重查；运行中的相同接口只读核验，需更新时先停止桥接。切换须桥接停止且无未完成映射，保留完成映射、历史与转换备份；同名非受管资源和身份冲突必须停止。失败先回读恢复，不重复创建或清空状态。cleanup 只额外纳入关联本执行区的受管共享入口；停用不自动归档。缺少实际接单证据继续报告 UNOBSERVED，不擅自覆盖已保存的接入选择或启动服务。

## 为什么有效与常见失败

仓库证据减少问答，统一入口处理身份、缓存与幂等同步；用户只承担账号授权和无法推断的业务决定。

常见失败：照搬模板路径、漏扫子包、把未知当 `N/A`、在非终端等待问答、把建队成功当作开工通过。
