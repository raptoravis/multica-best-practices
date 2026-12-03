---
title: '启动脚本选择 Starter'
type: feature
ticket: ''
created: '2026-12-03'
status: built
baseline_revision: 'ffb23f686a5a2123af653d68991407d9f842b02a'
route: oneshot
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** `launch.ps1` 固定使用示例配置，其普通开发指令与包含专职 Reviewer 的 15 人名单不一致。用户需要在普通开发、专职评审开发和 Bug 修复三种 Starter 之间选择。

**Approach:** 为启动脚本增加 `-Starter` 参数，默认 `software-development`，保留 `-Mode dry-run|run`。将 Starter 传给 bootstrap，在读取配置之后、访问服务之前同步选择指令、成员及其技能。三种组合分别包含 9、15、5 个 Agent。按 Starter 区分小队名称，避免三种编排互相覆盖；保留已有 Agent 按名称复用和旧成员不自动删除的行为。成功信号是各选择在离线验证中产生匹配的指令路径、成员集合和启动参数。

</frozen-after-approval>

## Implementation Notes

- 采用 oneshot：生产代码预计少于 100 行，仅涉及入口参数与配置筛选。此次为独立小变更，不建立 initiative。
- 初始化前工作区干净；当前未跟踪的 `_bmad/` 是本次用户已授权的初始化结果，允许继续，不覆盖已有修改。
- `launch.ps1` 继续使用显式示例配置；`bootstrap_squad.py` 未指定 `--starter` 时保留原有配置行为。选定 Starter 时通过配置已有成员定义保留名字、角色和技能绑定，缺少成员或模板应在网络请求前失败。
- 三种 Starter 使用带 `[starter]` 后缀的小队名称，避免复用此前含错误成员的小队，也避免切换 Starter 改写另一组合。此操作不移除任何既有 Agent 或成员。
- 最小增量修改 `launch.ps1`、`scripts/multica-sync/bootstrap_squad.py`；同步根 README 中英文、脚本双语 README、ROADMAP、三个 Starter 的双语 README 使用说明，以及 CHANGELOG。
- 只做离线验证：模拟 Python 入口检查 PowerShell 参数和目录恢复；单元验证三种成员集合、无 Starter 兼容性及缺失配置报错；语法解析、相对链接与 `git diff --check`。不执行外部同步，不提交或推送。
- 已实现：PowerShell 传递标准化 Starter，Python 在创建客户端前选择配置；所有文档与日志已同步。
- 验证通过：PowerShell 5.1 和 7.6 各 11 个场景，Python 3 个测试方法（包含四种 CLI 预览与三种成员集合），新增 11 个文档相对链接，Python/PowerShell 语法解析和空白检查。最初一次 PowerShell 测试探针因函数作用域未记录参数而失败，修正隔离测试探针后全部通过，产品代码无需调整。

## Plan Change Log

## Review Triage Log

- quick：1 项 finding，判定 medium / patch。Starter 前置检查没有覆盖 Agent 模板缺失；`ensure_agents` 会在技能同步后跳过缺失文件，可能留下不完整小队。已在创建 API 客户端前验证全部所需 Agent 模板，并扩展失败路径测试覆盖成员定义、小队指令、Agent 模板三种缺失情况。
- 修复后 Python 测试、语法检查和 `git diff --check` 再次通过；同一独立检查者静态复核确认原问题已解决，无遗留发现或延期项。
## Verification

- `python -m unittest discover -s scripts/multica-sync/tests`：三种配置与失败路径通过。
- PowerShell AST 解析和隔离的 `python` 函数替身：三种 Starter × dry-run/run、默认值、无效值、异常后目录恢复。
- Python AST 解析与 `git diff --check`：无语法或空白错误；没有可用 `read_lints` 工具，以解析器检查补充。
- 检查新增文档相对链接和旧路径引用，确认本次变更不存在失效引用。
