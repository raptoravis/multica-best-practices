# 日常使用与原生 Daemon 管理 / Daily use and native daemon management

仅在需要给出安装后的下一步、用户要求启动原生 CLI daemon，或出现 `not logged in` 时读取。以当前[快速上手](../../../../QUICK-START.md) / [English quick start](../../../../QUICK-START.en.md) 和入口 `--help` 为准。提供下一步命令不等于执行授权；本次只要求初始化时，不启动后台、不登录其他 profile。

Read this when giving post-installation next steps, starting the native CLI daemon at the user's request, or diagnosing `not logged in`. Follow the current quick start and entry-point help linked above. Providing commands does not authorize execution: initialization alone does not authorize daemon startup or login to another profile.

## 设置完成后的日常交付 / Post-setup daily handoff

设置成功后，不能只说“安装完成”。先说明目标工作区、命名前缀（`<用户>[<机器名>]`）与安装的小队名，再给出最少日常步骤：保持已授权 runtime 在线，在目标工作区直接创建 Issue 并分配给本人带前缀的小队（或调用 `multica-create-issue`），无需跨工作区桥接。`--mode run` 仅用于模板或产品事实更新，不是每日启动命令。

After successful setup, do not stop at “installation complete”. State the target workspace, name prefix (`<user>[<host>]`) and installed Squad names, then give minimal daily steps: keep the authenticated runtime online and create/assign Issues directly in that workspace (or invoke `multica-create-issue`), without workspace bridging. Run mode synchronizes changed templates/product facts; it is not a daily startup command.

| 场景 / Scenario | 命令 / Command |
| --- | --- |
| 仅需另启原生 daemon / Separate native daemon needed | `python multica-setup.py --mode start --start-daemon` |
| 只读检查 / Read-only inspection | `python multica-setup.py --mode dry-run` |
| 更新模板 / 产品事实 / Update templates/product facts | `python multica-setup.py --mode run` |
| 切换 runtime provider / Switch runtime provider | `python multica-setup.py --mode run --provider <provider>` |

命令在模板库根目录执行；英文终端可加 `--output-lang en`。已有 Desktop / daemon runtime 时优先复用；原生 daemon 仅为可选分支，先核对下方原生登录与模型授权。完整说明见[中文日常使用](../../../../QUICK-START.md#设置完成后日常怎么用) / [English daily use](../../../../QUICK-START.en.md#after-setup-daily-use)。

Run from the template-library root and add `--output-lang en` for English output. Prefer an existing Desktop/daemon runtime; the separate native daemon is optional and requires the native login/model authorization below. See the linked daily guides.

## 先区分认证范围 / Distinguish authentication scopes

| 范围 / Scope | 能证明什么 / What it establishes | 仍需核实 / Still verify |
| --- | --- | --- |
| 初始化 API Token / Setup API Token | 所选 API 的连接与工作区权限 / Access to the selected API and workspace | 不会写入原生 CLI 登录 profile / Does not save native CLI-profile login |
| 原生 CLI profile 登录 / Saved native CLI-profile login | 当前原生 daemon 启动所需的已保存登录 / Saved login required by the current native daemon | API / profile 必须匹配；环境凭据不能替代 / Matching API/profile; environment credentials are not a substitute |
| 模型 runtime 授权 / Model runtime authorization | 选中 runtime 的模型账号授权 / Model account authorization for the selected runtime | 目标工作区可见性、监视范围与真实执行记录 / Target workspace visibility, watch scope and actual execution records |

只处理当前缺失的一项；不要因原生 daemon 未登录而要求用户重建双队、重填产品上下文或重置初始化 API Token。原生登录会保存 Multica CLI profile，不能把它当只读预检自动执行；保留日常 Codex / Antigravity 配置。

Address only the missing prerequisite. Native daemon login failure does not require recreating Squads, repeating product context or resetting setup API credentials. Native login saves the Multica CLI profile, so do not perform it automatically as read-only preflight; preserve daily Codex/Antigravity configuration.

## 启动原生 CLI daemon（可选） / Start native CLI daemon (optional)

只有用户需要另启本机原生 CLI daemon 时才使用本节。若对应 CLI profile 尚未登录，先让用户在本机交互式终端对匹配 API 完成以下登录；`--token` 是启用隐藏输入的开关，后面不追加 Token 值。使用已发现的同一原生 CLI 和 profile，不把初始化凭据直接复制到 profile 文件，也不在聊天或命令日志中传递秘密。

Use this section only when the user needs a separate local native CLI daemon. If the matching CLI profile is not logged in, have the user complete the following login for the matching API in a local interactive terminal. `--token` enables masked input; do not append a Token value. Use the same discovered native CLI/profile rather than copying setup credentials into profile files or exposing secrets in chat/command logs.

```sh
multica --server-url '<API_URL>' login --token
```

原生登录完成后再执行已授权的启动；不要把此登录当模型账号授权：

After native login, perform the authorized startup; this login does not authorize the model account:

```sh
python multica-setup.py --mode start --start-daemon
```

进程已运行只证明进程状态，不证明工作区监视或模型执行通过。

A running process establishes process state, not workspace monitoring or successful model execution.
