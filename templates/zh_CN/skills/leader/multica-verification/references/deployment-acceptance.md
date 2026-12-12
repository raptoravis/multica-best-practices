# dev 部署后同步本地自动验收

默认路径是本地实现与自测 → 独立核验合入前范围 → push 非保护分支、建 PR、核对当前 HEAD 必需 CI → 合入 `dev` → 等待 dev 实际部署包含修改的版本 → 立即同步本地 dev 并固定验收 SHA → 非产出者在本地做独立验收 → G4 / Done。`test` / `sit` / 生产验收仅在用户或产品 `MULTICA.md` 明确要求时追加；不能因 Bug 最早在 test 发现就默认等待 test 发布。

## 先确定验收目标

验收确认规则：Tester 用实际执行证据逐项确认其验收范围 PASS 后，自动回报 Leader 并推进后续必需步骤，不向人类索要“是否通过 / 是否继续”的重复确认。Leader 核验可复用的独立证据，reviewed 自动继续 Required 专业评审；全部 AC、必需门禁与交付条件齐备即自动 G4 / Done，不因 G4 标签停等人类。明确 FAIL 自动退原作者修复并复验；暂时环境阻塞按有界恢复继续。只有证据不足、结果矛盾、主观验收无法判断或缺少无法自动补齐的关键输入，导致无法确认通过时，才暂停并一次列出具体疑点与待人类裁决项，未获明确回复不视为通过。本条针对验收确认；合入 / 发布权限等独立授权仍须满足，已有适用批准直接复用，不再额外索要验收确认。

在 G0 记录 integration / deploy branch、验收环境、访问地址与版本探针的配置引用、部署触发方式、Owner 和待验 AC。默认 integration / deploy branch 为 `dev`，验收环境为本地 dev；线上 dev 部署版本只用于触发同步。线上版本探针、本地启动 / 数据隔离 / 验证命令与凭据变量名从产品 `MULTICA.md` 及对应平台配置读取，不猜 URL，不要求共享线上 dev 持续健康。已有明确不同环境的 AC 不静默改写，先按范围变更处理。

合入后保存 PR、完整 merge commit SHA、环境、待验 AC 与恢复点。等待部署只是未完成的进行中阶段；正常部署延迟不直接升级人类或标 BLOCKED。缺 URL / 探针 / 权限、部署失败或等待期限耗尽才 BLOCKED，并给出具体解阻动作。

## 恢复机制

1. 先查原单现有 wakeup 与活动运行。以 Issue + 环境 + merge SHA 识别本次等待，复用同一 Owner 与原线程，只保留一组有效等待（单条通知或定时检查，以及必要的截止兜底），不与正在执行的验收重复派活。
2. 优先复用已核实会回写原单的部署完成通知。用 `multica issue wakeup events` 核对宿主支持的事件，再绑定已知部署任务，或仅绑定可信部署 Agent 的原单评论事件。设置绝对期限与 `--on-timeout wake`，登记后立即读取规则确认目标、过滤条件、enabled 与期限；通知到达却仍读到旧版本时按下文转有界定时检查，原期限不重置。PR merged / checks finished 只证明合入 / CI，不证明部署完成。
3. 平台不能监听任意 URL，也没有通用的 `deployment.completed` 或 `--until-deployed` 条件。没有可靠通知时，使用下面的有界定时规则，由 Leader 每次只做一次短部署探测。该规则是“无新输入不轮询”的明确例外；不得在模型运行内 sleep 保活、自循环或无期限重复登记。
4. 定时规则的次数耗尽 / 到期会自行停用，不保证产生最后一次回报；因此定时兜底同时登记一条同一 Owner、同一线程的截止时刻 `at` 唤醒，使用相同恢复指令。读取定时规则的 `expires_at` 作为截止时间，并保存两条规则 ID；任一恢复运行就绪、失败或取消时停用整组规则。不得到期后自动续期。
5. 登记后马上再探测一次，消除通知早于登记的竞态；如果已就绪，先停用本次等待规则再继续验收。读取规则失败、登记失败或回读未启用，不得宣称自动恢复已生效；部分登记成功时先停用已建规则，再报告 BLOCKED 与恢复点。

### 通知先到但版本仍旧：转有界定时检查

原单恢复点必须保存 Issue / 环境 / merge SHA、Owner、原线程、首次登记时确定的绝对等待截止时间、当前等待类型、通知规则 ID、检查规则 ID 与截止兜底 ID（未建的项留空）。通知模式不要求已有 timer 的 fire_count；按实际存在的规则读取，不能因不存在 timer 而中断。

通知规则使用 `once` 与明确的 `--on-timeout wake`。例如已确认可信部署 Agent 会在原单回写通知时，用下列规则；先将 `<WAIT-DEADLINE-UTC>` 定为本次等待开始后 1 小时的绝对时间，回读保存，后续切换不得重新从 1 小时起算：

```text
multica issue wakeup create "<ISSUE-KEY>" --kind event --mode once --event comment.created --filter-actor-type agent --filter-actor-id "<DEPLOY-AGENT-ID>" --expires-at "<WAIT-DEADLINE-UTC>" --on-timeout wake --agent-id "<LEADER-ID>" --parent "<THREAD-ID>" --instruction-file "<UTF8-INSTRUCTION-FILE>" --output json
multica issue wakeup list "<ISSUE-KEY>" --output json
```

通知触发后的单次版本核验若仍是旧版本，或因暂时网络问题无法判定，且未到原截止时间，不能直接结束交接或对 event 调用 checkin。先停用已消费的通知规则，复用或登记一条检查规则与一条截止兜底，继续使用同一 Owner / 线程 / merge SHA / 原绝对截止时间；读回并更新原恢复点后结束本轮。已有匹配规则时不重复创建，部分失败先停用已建规则再报告 BLOCKED。通知回调已到期限、部署明确失败或缺必需权限 / 配置时，直接按失败路径收尾，不再建新规则。

```text
multica issue wakeup create "<ISSUE-KEY>" --kind every --every 5m --max-fires 12 --expires-at "<WAIT-DEADLINE-UTC>" --agent-id "<LEADER-ID>" --parent "<THREAD-ID>" --instruction-file "<UTF8-INSTRUCTION-FILE>" --output json
multica issue wakeup create "<ISSUE-KEY>" --kind at --at "<WAIT-DEADLINE-UTC>" --agent-id "<LEADER-ID>" --parent "<THREAD-ID>" --instruction-file "<UTF8-INSTRUCTION-FILE>" --output json
multica issue wakeup list "<ISSUE-KEY>" --output json
```

该转换仅补齐一次性通知已消耗后的恢复路径，不续期、不重复消费相同通知，也不依赖人类再发“继续”。

### 无部署通知时的 CLI 模板

先将下一段指令保存为 UTF-8 文件，替换所有占位符，确认当前工作区与 Leader 的调用权限，再执行。已有匹配规则时复用它，不重复创建。默认每 5 分钟检查一次、最多 12 次、1 小时到期；这些是可按产品部署时长调整的上限，不是部署 SLA。所有命令均针对原单；本模板不创建部署子单。

```text
multica issue wakeup create "<ISSUE-KEY>" --kind every --every 5m --max-fires 12 --expires-in 1h --agent-id "<LEADER-ID>" --parent "<THREAD-ID>" --instruction-file "<UTF8-INSTRUCTION-FILE>" --output json
multica issue wakeup list "<ISSUE-KEY>" --output json
multica issue wakeup create "<ISSUE-KEY>" --kind at --at "<READ-BACK-EXPIRES-AT>" --agent-id "<LEADER-ID>" --parent "<THREAD-ID>" --instruction-file "<UTF8-INSTRUCTION-FILE>" --output json
multica issue wakeup list "<ISSUE-KEY>" --output json
```

指令文件内容：

```text
恢复原单 <ISSUE-KEY> 的本地 dev 集成验收。Owner=<LEADER-ID>，验收环境=本地 dev，版本就绪信号=线上 dev 部署，目标 merge SHA=<FULL-MERGE-SHA>，PR=<PR-URL>。线上版本探针、本地启动 / 验证与隔离配置从 <MULTICA-CONTEXT-REFERENCE> 读取；待验 AC 与合入前证据见 <EVIDENCE-REFERENCE>。不要求未纳入范围的 test / sit 发布，不触发未授权部署或生产发布。
从原单恢复点读取当前等待类型、原绝对截止时间与已存在的通知 / 检查 / 截止兜底规则 ID；仅在 timer 已登记时回读其 fire_count、max_fires 与 expires_at，不为通知模式强求 timer 字段，并核对原单状态、目标 SHA 及活动运行；原单已结束、本次目标已被替代，或本组规则已停用 / 已对同一 merge SHA 报告过到期或失败 BLOCKED 时，停用剩余规则并直接退出，不重复验收或重复发 BLOCKED。已有其他运行正在验收则停用本组等待并交接，避免重叠。
每次只做一次有超时的线上 dev 部署版本探测。版本必须等于目标 merge SHA 或经 Git 祖先关系证实包含它，全部受影响服务均须匹配；探针缺失、SHA 无法核实不得当作就绪。仅线上业务入口不稳定不是等待它恢复健康的理由；已有可信部署版本证据即可同步本地，不对线上做默认业务验收。
通知触发后仍是旧版本或暂时无法判定且期限未到时，按“通知先到但版本仍旧”分支转有界定时检查并回读，不对 event 调用 checkin。仅 every / cron 触发且仍是旧版本或暂时无法判定、未到次数 / 原期限上限时，调用 multica issue wakeup checkin <ISSUE-KEY> <WAKEUP-ID> --note "dev 尚未包含目标提交，等待下次检查" 后结束，不新增评论、不再登记另一个规则。此命令仅用于 every / cron 唤醒启动的运行。
确认线上部署版本包含修复后，先停用本组全部等待规则并保存部署 SHA / 探针来源 / 时间，立即 fetch origin dev，以本次读到的 origin/dev SHA 同步干净本地 dev 或建立隔离快照，确认它包含目标 merge SHA 并固定为本地验收 SHA；同步后、执行前和执行后都必须核对实际 HEAD 完全等于该 SHA，记录结果与非预期目录改动。按本节同步规则启动本地真实应用 / 依赖，由非产出者执行待验 AC；reviewed 保留本地测试报告两层门禁。只在显式要求线上部署型 T3 时另做 G2.5；本地结果不记为线上 T3 PASS。验收期间不自动 pull，也不因线上新合入而重跑已固定快照；本地版本 / 配置 / 依赖实际变化才使受影响证据失效。全部 AC 闭环后 G4 / Done。
部署明确失败、缺必需访问权限 / 版本证据，或本轮已是最后一次 / 已到期限仍未就绪时，停用本组全部等待规则，原单 BLOCKED，发一次缺口与具体解阻动作并保存恢复点，不自动创建新一轮等待。业务验收 FAIL 退回原作者；修订合入后按新的 merge SHA 恢复此流程。
```

就绪 / 失败 / 最后一次检查由普通结果回报落原线程；不要在这些路径调用静默 `checkin`。就绪 / 失败 / 取消后对本组每个规则 ID 执行停用：

```text
multica issue wakeup disable "<ISSUE-KEY>" "<WAKEUP-ID>"
```

## 就绪证据与验收记录

- 对每个受影响服务，核对部署记录的目标分支 / 环境与实际运行探针。Git 记录完整时，用 `git merge-base --is-ancestor <MERGE-SHA> <DEPLOYED-SHA>` 核验包含关系；仅版本号更大、时间较晚、HTTP 200、PR 合并或 CI 绿灯都不够。缺提交对象先补齐只读来源，不能把查询失败当成包含。
- Leader 独立验证或派非产出者在本地执行真实应用的浏览器 / API AC，分别记录 merge SHA、线上部署 SHA、本地验收 SHA、本地配置 / 依赖、时间、动作、结果与日志引用。无需部署的文档 / 纯本地任务不制造这段等待。
- 多次部署合并到较新的 dev SHA 时，只要证明包含本次修复即可验收，不要求 deployed SHA 与本次 merge SHA 完全相等。完成、失败、取消或目标被替代后关闭对应等待规则，保留原证据。

## 同步本地 dev 并固定版本

线上版本包含修复后立即 fetch，捕获这次读取的 `origin/dev` SHA 为本地验收 SHA，核对它也包含目标 merge SHA。它可以比线上部署 SHA 更新，须分别记录两者，不能宣称本地结果证明了线上环境行为。开始验收后不再跟随 `origin/dev` 或线上后续合入，除非本次修复 / AC 范围改变。

```text
git fetch origin dev
git rev-parse origin/dev
git merge-base --is-ancestor <MERGE-SHA> <OBSERVED-DEPLOYED-SHA>
git merge-base --is-ancestor <MERGE-SHA> <LOCAL-ACCEPTANCE-SHA>
```

所有 SHA 占位符先解析为完整提交对象；`merge-base` 返回 0 才表示包含，非 0 要区分未包含与查询失败。仅在目录干净、未被其他运行占用，且本地已存在 dev 分支并经 `git show-ref --verify --quiet refs/heads/dev` 与 `git merge-base --is-ancestor refs/heads/dev <LOCAL-ACCEPTANCE-SHA>` 确认等于或落后于固定目标时，才切换到本地 dev 并执行 `git merge --ff-only <LOCAL-ACCEPTANCE-SHA>`（先核验再切分支，避免在未建本地 dev 或已分叉时改动当前检出分支）。本地无 dev、领先、分叉、脏目录或被占用时保留现场并用位于仓库目录外（或已 Git 忽略路径）的隔离快照，不尝试强行回退；merge 命令成功（包括 Already up to date）不能证明实际 HEAD 已等于目标。不要在验收中执行无固定目标的 pull。隔离目录的创建方式：

```text
git worktree add --detach "<LOCAL-ACCEPTANCE-DIR>" "<LOCAL-ACCEPTANCE-SHA>"
```

同步完成后，在实际验收目录执行下列核对；现有 dev 与新 worktree 都必须执行，不能只验证目标提交的祖先关系：

```text
git rev-parse HEAD
git status --porcelain
```

`git rev-parse HEAD` 必须与记录的完整 `<LOCAL-ACCEPTANCE-SHA>` 完全相等。执行 AC / 启动应用前及完成后再次核对 HEAD；三次结果与目录变更一并进入报告。HEAD 不等或出现非预期源码改动时不得沿用旧 PASS，也不能把实际运行版本标成目标 SHA；保留现场，切换到未被占用的隔离快照重新核验受影响项。预期生成的日志 / 缓存可按产品约定记录，不作为丢弃源码改动的理由。

不自动 reset / clean / stash / 强推来整理现场。按产品 MULTICA.md 安装 / 启动本地真实依赖、使用隔离测试数据并执行 AC；缺本地凭据 / 数据 / 依赖则 BLOCKED，不能转而要求等待线上稳定或使用 mock 代替真实 AC。其他人的合入造成无关失败时，保留该快照证据并独立归因，不把它直接算作本次修复 FAIL，也不忽略未通过的必需检查。验收收尾并保存证据后，关闭本次启动的本地应用进程，并用 `git worktree remove` 清理本次新建的临时隔离 worktree（保留原有主工作区）。

## 为什么有效与常见失败

将线上版本信号与本地固定快照验收分开：既允许先合入触发部署，也防止共享 dev 持续合入污染验收版本。通知优先、有界定时兜底和静默 checkin 避免依赖人类回填与评论空转。常见失败是把 PR CI 当部署信号、等待无关 test 分支、只比较版本字符串、登记多条计时规则或到期后无限续期。

本机制是模板约定，需目标宿主支持 wakeup / checkin 且具备环境版本证据；未接入或未实测不能宣称自动验收已上线。真实验证状态见 ROADMAP。
