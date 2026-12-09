# 跨工作区单任务桥接参考

[English](../en_US/workspace-bridge.md) | 中文

> 完整的架构、接入规则与公开回传协议见 [单任务桥接指南](./single-task-bridge.md)。本页补充共享区接单、自动预检、外部实施、Project 关联与本地状态 JSON 契约。

## 共享区 Agent 接单（默认开启）

统一入口 `--mode run --bridge` 默认开启共享区 Agent 接单，`--agent-intake` 显式开启，`--no-agent-intake` 显式关闭；省略参数优先复用缓存。当前用户 `profile.username` 优先、缺失回退 `name`，创建或复用 `<用户名>[<机器名>]接单`，不使用邮箱拼名。共享 runtime 默认按个人 runtime 的同 daemon/provider 解析，存在歧义时用 `--intake-runtime` 指定精确名称或 UUID。

机器名读取运行设置命令的本机 `socket.gethostname()`。已有桥接保存的旧 `用户名接单Agent` 在停止桥接后重跑设置或应用 `--mode bridge-config --apply` 时按原 Agent ID 改名，保留任务映射；预览不写入，目标名称冲突或已有名称属于其他机器时停止。全新设置只按新名称匹配，不接管无配置关联的旧入口。

| 模式 | 共享区操作 |
| --- | --- |
| Agent 接单（默认） | 活动 Issue 指派 `<用户名>[<机器名>]接单`，不要求 `hand-off` |
| 成员接入（`--no-agent-intake`） | `todo` / `in_progress` Issue 指派配置成员，再加 `hand-off` |

开启 Agent 接单时，桥接配置保存 `intake_agent_id` 与 `intake_runtime_id`（见 [Agent 接单样例](../../scripts/multica-bridge/config.agent-intake.example.json)）。共享接单 Agent 是无工具静默入口，不实现、不改状态、不持有个人区凭据；后台验证源任务与私有镜像映射后，以固定幂等键通过评论 API 的 `suppress_agent_ids` 静默投递一次“已接单”回执。桥接公开进度、问题与最终摘要均只显示正文，通过 API 抑制接单 Agent 唤醒；用户显式以 `/note` 开头的记事不转入私有执行。

新增公开消息正文不再拼接 `/note`；已有评论不会被自动编辑，旧版已落盘的投递意图仍按原正文和幂等键恢复，避免重复。公开投递复用原生 CLI 的默认登录配置（含 `MULTICA_TASK_CONFIG_ROOT`），也支持 `MULTICA_API_URL` / `MULTICA_API_TOKEN`（兼容 CLI 的 `MULTICA_SERVER_URL` / `MULTICA_TOKEN`）；连接或投递失败时保持待重试，不退回会唤醒 Agent 的普通评论。

## 自动只读宿主预检与配置刷新

在首次指派个人镜像前，桥接自动采集只读宿主预检，并与内部绑定、执行协议一并保存到同工作区的内部 JSON 代码块文档中，仅在 string metadata `bridge_context` 中保存文档引用与 UTF-8 SHA-256（`doc:{"id":...,"sha256":...}`），同时将 `evidence_id` 摘要持久化于本地映射。预检保留所有已启用宿主技能与日常配置，仅核对角色身份与必需 `multica-*` 技能绑定；未知项保持 `UNOBSERVED`、`execution_ready=false`，不替代实际执行证据或高风险/不确定时的人类 G0/G4 确认。详见 [宿主预检与必需技能](./role-skills-architecture.md#宿主预检与必需技能)。

已有桥接配置可用 `python multica-setup.py --mode bridge-config` 只读预览、加 `--apply` 刷新配置：相同配置只读复用不重启服务；实际变更要求无未完成映射并自动停启恢复原服务状态。

## 外部任务留在共享区

外部处理的任务留在共享团队工作区：手工复制 Issue 到外部 coding agent，完成后在共享区手工更新状态并关闭；不指派接单 Agent，也不通过成员 + `hand-off` 接入。已进入个人区的任务转外部前，须先停止并记录已有内部执行；保留镜像和历史记录。

## 执行 Project 与操作命令

统一 setup 会在个人执行区创建或复用产品 Project，同时关联并回读 GitHub URL（`--repo-url`）与本地目录（`--repo`），桥接镜像归入该固定 Project。常用命令：

```sh
python scripts/multica-bridge/bridge.py single-setup                   # 只读预览
python scripts/multica-bridge/bridge.py single-setup --setup-mode run  # 写入桥接配置
python scripts/multica-bridge/bridge.py                                # 运行预览（dry-run）
python scripts/multica-bridge/bridge.py once                           # 单轮执行
python scripts/multica-bridge/bridge.py start                          # 后台启动
python scripts/multica-bridge/bridge.py flush
python scripts/multica-bridge/bridge.py status --output json           # 状态 JSON
python scripts/multica-bridge/bridge.py stop                           # 安全停止
```

默认配置为 `.cache/bridge.local.json`（见 [配置样例](../../scripts/multica-bridge/config.example.json)），运行状态、锁与脱敏日志位于 `.cache/bridge.local.runtime/`。

后台 `start` 由实际工作子进程完成一次启动预检，校验通过并确认进程锁与本次启动握手后才返回成功；不再在父进程重复远端预检或预扫描任务。任务扫描与处理进入后台首轮轮询，启动成功不代表首轮任务已同步，可用 `--mode status` 查看心跳与计数。远端校验仍受网络与 CLI 响应速度影响。

### 本地状态 JSON

`status` 默认（或显式 `--output text`）只输出 `running` 或 `stopped`。`--output json` 仅支持 `status`；其他模式使用 JSON 返回非零退出码，错误只写 stderr，不执行该模式。

默认 JSON 保持单行格式；排查时可加 `--pretty`，以两空格缩进输出多行 JSON，键、类型与计数完全一致。`--pretty` 仅支持 `status --output json`。

配置有效且没有 state、没有运行中的进程时，stdout 只含一个 JSON 对象：

```json
{"running":false,"total":0,"pending":0,"synced":0,"phases":{"created":0,"assigned":0,"result_pending":0,"commented":0,"synced":0}}
```

`running` 为布尔值，使用操作系统单实例锁探测，不按 PID 推断。其余计数均为非负整数：`total` 为经校验的 state 映射总数，`synced` 为 `synced` 阶段数量，`pending = total - synced`；`phases` 总是包含上述五个阶段（含零值）。查询不创建 CLI 客户端、不访问网络、不修改 state，也不输出任何工作区、任务、Squad、Agent UUID、路径或凭据；损坏 state 或配置不一致时非零退出且 stdout 为空。

`flush` 请求正在运行的桥接立即同步，不等待轮询间隔；当前轮次结束后串行处理，重复请求可合并。命令返回只表示请求已发出，同步结果查看 `status` 和日志。未启动或正在停止时拒绝；升级前已启动的旧进程需先 `stop` 再 `start`。
