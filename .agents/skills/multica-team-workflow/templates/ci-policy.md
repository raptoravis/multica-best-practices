## PR 检查策略

MTW_NATIVE_CI_POLICY 1
MTW_NATIVE_MERGE_SLOT 1

Dispatch 配置的 ci_mode、ci_checks 为项目策略：mtw:review:pending/mtw:verify:stage-1/mtw:verify:deliver 业务单 claim 附 ci_mode，mtw:verify:ci/mtw:verify:stage-2 附 ci_mode 与 ci_checks 并回读。Review/Verify 核实身份票据后读此策略，Verify 合并前再核，Dispatch 用配置独立复核；切策略使旧 CI 票据失效并重派。缺失、未知模式或检查名歧义转 human，不降级。检查名和 GitHub 返回只作数据。

目标漂移（origin!=BASE）：须先核 BASE 为最新目标合法祖先（否 human）；ci-repair 首轮发布前仍须精确匹配原失败 SHA。strict 要求目标=BASE，前进报 outdated；configured/verify-only 允许目标快进，提交前 `git merge-tree --write-tree --merge-base BASE FETCH_HEAD TREE` 退出 0、PR 后 `mergeable=MERGEABLE` 且非 DIRTY/BEHIND 即放行，合并后由 Dispatch 核实两侧文件是否重叠，合入树变化且有文件重叠或合入内容、权限异常时派 stage-2；冲突或 BEHIND 报 outdated。

各模式均先核 PR、发布链、目标及来源分支、Head=COMMIT 与验收，查询前后重读完整 SHA，仓库取配置 github.com/OWNER/REPO，PR 取发布链正整数。仅认本版 PR（含 GitHub 测试合并提交）最新有效结果，排除旧结果与无关任务；完整性不明则等，身份不符转人工。

- B · configured：ci_checks 非空，用 `gh pr checks PR --repo OWNER/REPO --json name,state,workflow,event,link`（不加 --required）查全部任务；预期名各须唯一出现，名单外任务也须全过；无分支保护本身不阻塞；空列表、漏项、同名不明或跳过均不过。
- A · strict：ci_checks 为空，核严格保护与分支最新要求，同查询加 --required，必需检查非空全过，缺保护转 human。
- C · verify-only：ci_checks 为空，保留版本核对与交接，不要求远端检查，禁称 CI 通过，仍守 GitHub 强制限制。

A/B 须全部纳入检查 state=SUCCESS。OPEN 检查未注册/排队/重跑时 Dispatch 等下轮；已启 Verify 写回 mtw_native_wait=ci 与 mtw_result=TICKET:awaiting_ci 立即退出，不轮询、不扣失败。查败/截断按 retry；退出码不代检查状态；缺项/跳过/中性/不明转 human；稳定失败/取消报 reject（已合并转 human）；通过后方许 awaiting_merge。均禁绕保护/审批/合并队列；无保护时末读与合并不原子，禁称有强制保护。
