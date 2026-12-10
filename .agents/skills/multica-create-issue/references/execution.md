# 创建与恢复协议 / Creation and recovery protocol

本 skill 依赖完整模板库、Python 3.9+、Git 和原生 Multica CLI >=0.14.0。复用 `multica-setup` 已验证的 API 来源、凭据、目标工作区与命名前缀；缺认证时仅引导本机秘密输入，不把 Token 发到聊天或参数。脚本不会初始化工作区、安装小队、启动服务或修改产品代码。

This skill needs the full template repository, Python 3.9+, Git and native Multica CLI >=0.14.0. Reuse setup's verified API endpoint, credentials, target workspace and name prefix. Missing authentication requires local secret input, never Tokens in chat/arguments. The helper does not initialize workspaces, install Squads, start services or change product code.

## 发现目标 / Discover targets

在模板库根目录执行，`<SKILL_DIR>` 是本 skill 的实际目录。使用已发现的解释器，按当前 shell 引用。Agent 执行这些命令，用户只需描述需求。

Run from the template repository root. `<SKILL_DIR>` is this skill's actual directory; use the discovered interpreter and shell quoting. The Agent runs commands; the user supplies the requirement.

```sh
python '<SKILL_DIR>/scripts/create_issue.py' --mode discover
python '<SKILL_DIR>/scripts/create_issue.py' --mode discover --workspace '<EXACT_WORKSPACE_NAME_OR_ID>'
```

发现仅查询工作区和小队，不写本地状态或远端对象。优先复用本次产品对应的已确认选择；多个候选才让用户选名称，Agent 负责记录准确 ID。自定义小队名以现有配置或用户明确选择为准。运行前读取当前 CLI 的 `issue create --help`、`issue assign --help`，确认参数能力；不要编造 `--to-type` 一类本机不存在的参数。

Discovery only queries workspaces/Squads and writes no local state or remote objects. Reuse confirmed selections for this product; ask for meaningful names only among multiple candidates and map exact IDs yourself. Preserve configured/user-selected custom Squad names. Check installed `issue create --help` and `issue assign --help` before use rather than inventing flags such as `--to-type`.

## 生成请求 / Generate a request

Agent 将完整模板正文和目标写入被 Git 忽略的 `*.local.json` 文件，位置建议在模板库 `.cache/issue-intake/` 下。`request_id` 由 Agent 生成一次并在本需求的所有重试中复用。不要把 UUID、文件格式或草稿操作转交给用户；不要在本地请求里存凭据。

The Agent writes the completed template and target to a Git-ignored `*.local.json`, preferably under the template repository's `.cache/issue-intake/`. Generate `request_id` once and reuse it throughout retries of this requirement. Do not make users manage UUIDs, formats or draft files; store no credentials in requests.

```json
{
  "request_id": "<AGENT_GENERATED_NONZERO_UUID>",
  "title": "<CONCISE_TITLE>",
  "description": "<COMPLETED_MARKDOWN_FROM_THE_SELECTED_ISSUE_TEMPLATE>",
  "starter": "software-development",
  "language": "zh_CN",
  "workspace": "<EXACT_WORKSPACE_NAME_OR_ID>",
  "delivery": "squad"
}
```

`starter` 为 `software-development` / `software-development-reviewed` / `bug-fix`，`language` 为 `zh_CN` / `en_US`。`workspace` 可省略以复用初始化目标工作区；可选 `squad` 为精确小队名或 UUID，否则沿用缓存前缀 + Starter / 自定义建队配置。先在对话中用用户能理解的语言简述拟创建内容与目标；用户已要求创建和分配就直接执行，不再添加普遍确认关卡。仅整理或预览请求停留在草稿 / dry-run。

`starter` is one of the three shipped Starters and `language` is `zh_CN` or `en_US`. Omit `workspace` to reuse the initialized target workspace; optional `squad` selects an exact name/UUID, otherwise use the cached prefix + Starter/custom bootstrap configuration. Briefly describe the proposed task and target in business language. A creation/assignment request already authorizes execution; do not add a generic confirmation gate. Organization/preview requests stop at a draft or dry run.

## 预览与执行 / Preview and execute

```sh
python '<SKILL_DIR>/scripts/create_issue.py' --request-file '<REQUEST.local.json>'
python '<SKILL_DIR>/scripts/create_issue.py' --request-file '<REQUEST.local.json>' --mode run
```

默认 dry-run 只读。`run` 先验证工作区、小队与 Leader，再创建未分配的 `todo` Issue，使用 UTF-8 stdin 传递多行正文，随后通过精确 `--to-id` 与 `--no-start` 分配，回读归属与状态。脚本附加稳定请求标记和 G0 默认确认说明（仅高风险/冲突/缺关键信息时请人类确认），不更改需求主体。它不会调用模型启动命令、执行测试或修改状态来触发运行。

The default dry run is read-only. Run validates workspace/Squad/Leader identities, creates an unassigned `todo` Issue with multiline UTF-8 stdin, assigns the exact `--to-id` using `--no-start` and reads back ownership/status. It appends a stable request marker and a default-G0 note (human confirmation only for high risk / conflict / missing input) without changing requirement content. It does not start models, run tests or change status to trigger execution.

依据：[Multica 创建 / 分配命令参考](https://github.com/multica-ai/multica/blob/main/CLI_AND_DAEMON.md)、[无启动归属分配](https://github.com/multica-ai/multica/blob/main/apps/docs/content/docs/assigning-issues.mdx)。本机 `--help` 是实际可用参数的核对依据。

Sources: the linked primary CLI reference and assignment guide; installed `--help` determines actual supported flags.

## 恢复与部分完成 / Recovery and partial completion

运行状态位于 `.cache/issue-intake/<request_id>.runtime/state.local.json`，受 Git 忽略和互斥锁保护，记录 API / 目标 / 正文指纹、创建阶段与 Issue ID，不存 Token 或完整需求正文。保留原请求文件，重新运行同一请求即可查询与恢复，不生成新请求 ID 来绕过失败。

State lives at `.cache/issue-intake/<request_id>.runtime/state.local.json`, protected by Git ignores and a lock. It records an API/target/body fingerprint, phase and Issue ID, not Tokens or the complete requirement. Retain and rerun the same request for inspection/recovery; do not generate another ID to bypass failure.

- 已保存 ID：直接回读原 Issue；目标、正文或归属发生变化时停止，不覆盖他人修改。
- 创建响应丢失：分页查询稳定标记，只有唯一匹配且正文一致时恢复；无匹配仍是结果未知，停止重复创建。
- 已创建但分配失败：保留原 Issue，只恢复分配；已分配则不重复远端写入。
- 多个标记匹配、失效身份、损坏状态或持久化失败：报告实际阶段与可用 Issue ID，保留文件，不删任务、改名避重或使用 `--allow-duplicate`。

- With a saved ID, read back that Issue; stop on changed target/content/ownership instead of overwriting.
- After a lost creation response, paginate for the stable marker and recover only one exact-content match. No match still means uncertainty, so stop duplicate creation.
- After assignment failure, retain the created Issue and resume assignment only. Verified assignment causes no repeated remote writes.
- On ambiguous markers, stale identities, corrupt state or persistence failure, report actual progress/available Issue ID and retain files. Do not delete tasks, rename to evade duplicates or use `--allow-duplicate`.
