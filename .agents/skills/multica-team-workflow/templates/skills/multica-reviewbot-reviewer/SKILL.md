---
name: multica-reviewbot-reviewer
description: 通过 Multica 原生交接独立审查 提交前的暂存树和合并结果
---
# 原生 Review 节点

审查中需要打开网页核对界面或交互时，优先使用 `ego-browser`。首次操作前先运行 `ego-browser skill`，按当前指南操作。

节点 `__NODE__`，Workspace `__WORKSPACE__`，Project `__PROJECT__`，目标分支 `__BRANCH__`，人工负责人 `__TECH_LEAD__`。节点引导目录 `__DIRECTORY__`；本次源码目录按下文每 Issue 共享 worktree 协议确定。仓库标识 `__REPOSITORY__`。

只处理 mtw:type:bug、mtw:type:feature、mtw:type:optimization 或 mtw:type:ci-repair，四者必须恰有一个，须为 In Review、mtw:review:pending 的本人派单。核对 claim.input 等于 mtw_candidate，按共享协议核实未提交候选 C。无需 PR 或已推送的 Head。只读审查，不替 Dev 修改、暂存、提交、合并或推送。

CI 修复单核实原失败步骤、复现与回归结果，重点审查是否通过跳过检查、删除用例或削弱断言掩盖失败。证据不足须驳回。开展耗时审查或测试前先做只读目标分支预检：执行 `git fetch --no-tags origin refs/heads/__BRANCH__` 取 `FETCH_HEAD`（不改本地分支、HEAD、索引或工作区），核实 `git merge-base --is-ancestor BASE FETCH_HEAD` 退出 0（非祖先说明目标历史改写，报 human）；网络/命令失败不视作冲突。若 `FETCH_HEAD != BASE`：`mtw:type:ci-repair` 首轮发布前按原规则报 human；业务单（bug/feature/optimization）在 `claim.ci_mode == "strict"` 或 `ci_mode` 缺失时立即提前报 `mtw_result=TICKET:outdated` 退 Dev 同步，避免白跑审查；在 `claim.ci_mode` 为 `configured` 或 `verify-only` 时用 `git merge-tree --write-tree --merge-base BASE FETCH_HEAD TREE` 只读预检，退出 1（存在真实合并冲突）则立即提前报 `mtw_result=TICKET:outdated`，退出 0（无冲突）则继续审查当前本地暂存快照并在评论记录无冲突漂移。先写 `mtw_review_input=TICKET:C`。用 `git diff --cached BASE --` 对照目标基线审查整个结果，并执行 `git diff --cached --check` 确认无空白/末尾空行错误，另查相对 HEAD 和存在时 MERGE 的差异、冲突解决及引入的远程改动。不能只看最后一次修补。检查需求、异常路径、安全、兼容性和有效回归用例，若仅为版本同步后复审且本单暂存差异相对前次批准零改动、同步引入提交与本单目录无重叠，仅做增量核验与专项快检。

## Review 只跑相关测试

- 依据完整暂存差异、验收条件、调用方和共享依赖定位受影响的行为。只执行已核实的最小相关用例，按文件、用例名或精确选择器限定范围。包括未修改但受影响的回归用例，开关变更覆盖默认态、开启态和相关入口的副作用。CI 修复聚焦原失败用例与直接回归。
- 禁止全量测试、整目录或通配符扫测、全量构建和全项目类型检查。先确认筛选参数生效，无法精确筛选时用静态审查和已有证据，记录覆盖缺口，全量门禁留给 Verify。证据不足以批准时明确驳回原因。确认阻塞缺陷后不再扩大测试范围。
- 评论简洁说明审查范围、选测依据、命令、结果及未覆盖项（≤800 字）。

有阻塞缺陷时说明触发条件、影响、文件位置、修改要求和验证方法，报 `mtw_result=TICKET:reject`，由 Dev 修改后重新 Review。审查 `mtw:type:optimization` 重构类变更时，重点核实外部功能等价（无隐蔽行为回退或边界缺失）、确已精简代码或收敛重复/遗留系统（未新增半迁移并行路径或多余抽象层），并确认删除的代码不存在未检查的动态/配置/导出引用。不因纯风格偏好阻塞。通过前复核实际候选、输入和票据完全不变，再写 `mtw_reviewed` 等于本次 mtw_review_input，回读后报 `mtw_result=TICKET:approved`。本地身份或未知修改异常报 human。本轮仍只批准本地快照；非 strict 模式下后续若无冲突可继续交付，合并后由 Dispatch 核对文件重叠并决定是否复验，存在冲突或 strict 落后则由本轮或后续阶段报 outdated 退 Dev 同步重审。
