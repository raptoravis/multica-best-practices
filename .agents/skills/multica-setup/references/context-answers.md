# 上下文候选交接 / Context answer handoff

仅在静态探测仍有缺口、而调查或用户答案已提供依据时读取。适配器离线复用本库 `project_setup.py`，不执行产品代码，也不负责认证。认证与目标身份已校验后才能写入；输入默认只预览，分析请求不切换到 `run`。

Read this only when investigation or user answers resolve gaps left by static detection. The offline adapter reuses this repository's `project_setup.py`, never executes product code and does not authenticate. Validate authentication and target identity before writes. Preview is the default; analysis requests do not switch to `run`.

## 首次接入顺序 / First-run ordering

统一入口 `dry-run` 在必需上下文缺失时会提前退出 `2`，此时还未查询工作区 / runtime，不能作为身份已校验的证据。遇到这种情况，先使用用户已授权的普通 `--mode run --repo ...`：已有认证与明确 selector 的非终端运行不会问答，会先校验身份，再创建保留 `PENDING` 的上下文并建队。首次缺认证 / selector 时，按主流程补齐后继续，不向预览伪装已填满的上下文。

Unified `dry-run` returns `2` before workspace/runtime queries when required context is missing, so this does not establish identity validation. In that case, first perform the user's authorized ordinary `--mode run --repo ...`: with existing authentication and explicit selectors, nonterminal execution does not prompt, validates identities before writing, and initializes pending context and Squads. Resolve missing authentication/selectors through the main workflow first; do not fake complete context to bypass the preview.

普通 `run` 成功后再应用查明的答案；适配器确有写入时，再自动重跑统一入口刷新预检。这个分支会重复一次幂等同步，不让用户重复操作。若首次 `run` 失败，先处理失败并核对已完成阶段，不把缓存存在或退出 `2` 当作认证通过，也不绕过前置校验写入产品文件。

After ordinary `run` succeeds, apply investigated answers. If the adapter writes changes, rerun unified setup automatically to refresh preflight. This branch repeats idempotent synchronization once without repeating user actions. On initial run failure, resolve the failure and inspect completed stages first; neither a cache nor exit `2` establishes authentication, and neither permits bypassing validation to write product files.

## 输入 / Input

Agent 生成被 Git 忽略的 `*.local.json` 答案文件，不让用户手填。每仓一条记录，路径为实际绝对路径；每个 `values` 字段都需同名 `evidence`，标明配置键 / 文件位置或用户明确决定。只包含已确认的非密答案，未知字段省略。下例的 `N/A` 仅演示结构，不可直接采纳：必须有真实的责任声明。

The Agent creates a Git-ignored `*.local.json` answer file rather than asking the user to fill one. Each repo record uses its actual absolute path; every `values` key needs matching `evidence` naming a config key/file location or explicit user decision. Include confirmed non-secret answers only; omit unknown fields. The example's `N/A` demonstrates the shape and requires actual ownership evidence before use.

```json
{
  "repos": [
    {
      "path": "<ABSOLUTE_PRODUCT_REPO>",
      "language": "zh_CN",
      "values": {
        "unit_test": "python -m unittest discover -s checks",
        "ui_test_path": "N/A: UI automation is owned by the separate frontend repo"
      },
      "evidence": {
        "unit_test": ".github/workflows/check.yml: unit job run step",
        "ui_test_path": "User confirmed separate frontend ownership in this session"
      }
    }
  ]
}
```

键名来自当前 `project_setup.CONTEXT_FIELDS`，语言默认 `zh_CN`；多仓逐条指定。已存在且一致的值接受为无变化；已有具体值、检测事实与答案冲突时拒绝覆盖。路径须存在并通过本库安全校验；单测不接受 `N/A`，凭据字段仅接受环境变量名。

Keys come from current `project_setup.CONTEXT_FIELDS`; language defaults to `zh_CN` and is per repo. Identical existing values are unchanged; conflicts with concrete declarations or detected facts are rejected. Paths must exist and pass the existing safety checks; unit tests reject `N/A`, credential fields accept only environment variable names.

## 调用 / Invocation

在模板库根目录执行，替换实际解释器与已生成文件的路径，按当前 shell 引用。`<SKILL_DIR>` 为本 skill 的实际目录；先预览候选，认证与身份已校验后用同一文件执行 `run`。

Run from the template repository root, substituting the interpreter and generated answer-file path, quoted for the current shell. `<SKILL_DIR>` is this skill's actual directory. Preview candidates first, then apply the same file after authentication and identity validation.

```sh
python '<SKILL_DIR>/scripts/align_context.py' --answers-file '<ANSWERS.local.json>'
python '<SKILL_DIR>/scripts/align_context.py' --answers-file '<ANSWERS.local.json>' --mode run
```

写入前全部仓库先做完整校验，每仓原子写入并复查 revision；跨仓不是整体事务。退出 `1` 时查看 `repos` 中已完成的 `index/written`，保留已完成内容，重新读取失败仓库再判断；不要回滚或覆盖并发修改。输出不含候选值、证据正文或凭据；`context_status` 与 `required_pending` 描述静态事实，`execution_ready` 始终为 false。确有写入后按上述顺序刷新统一入口的预检。

All repos validate before writes; each publication is atomic and revision checked, but the group is not a transaction. On exit `1`, inspect completed `index/written` entries in `repos`, retain completed changes and reread the failed repo before deciding what to do; do not roll back or overwrite concurrent edits. Output omits candidate values, evidence text and credentials. `context_status` and `required_pending` describe static facts; `execution_ready` is always false. After actual writes, refresh unified preflight in the order above.
