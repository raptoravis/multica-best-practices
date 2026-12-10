# 命名规范：用户机器前缀 + 角色 / 小队

> 目的：不再区分共享团队工作区和个人独立工作区后，多名成员与多台机器的小队和 bots 会直接创建在同一个工作区内。统一使用 `<登录用户>[<机器名>]-` 前缀区分实例、不改写模板指令——流程因此保持可复用且零重名冲突。

## 自动建队命名规则（默认）

1. **Bot（Agent）名** = `<用户>[<机器名>]-<角色>`
   - `<用户>`：自动读取当前登录用户的 Multica 账号 `username`（若无则取 `name`）。
   - `<机器名>`：自动读取本机 `socket.gethostname()`，适合同一账号在多台机器上各自运行独立 bots。
   - `<角色>`：固定角色词表：`Intake`（独立个人接单入口，工作区可见/可用，不加入小队成员），以及小队成员角色 `Leader / ProductManager / Architect / Designer / FrontendDev / BackendDev / Tester / DevOps / Reviewer`（启用专职评审版时另含 `ProductReviewer / ArchReviewer / DesignReviewer / FrontendReviewer / BackendReviewer / TestReviewer`，小队 bots 均为 Only for me / `private`）。
2. **小队（Squad）名** = `<用户>[<机器名>]-<小队基础名>`
   - 默认三个 Starter 分别为 `<用户>[<机器名>]-DevSquad`、`<用户>[<机器名>]-DevReviewSquad`、`<用户>[<机器名>]-BugfixSquad`。
3. **显式覆盖**：`multica-setup.py`、`scripts/multica-sync/launch.py`、`scripts/multica-sync/bootstrap_squad.py` 均支持通过 `--name-prefix <前缀>` 覆盖默认前缀；独立调用 `bootstrap_squad.py` 如需使用配置文件原名，可传 `--no-name-prefix`。
4. **名字只区分实例，不承载职责**；职责永远来自 Agent Instructions / Squad Instructions。
5. `Architect` 是技术架构设计（改动方案 / 文件 / 验证），`Designer` 是 UI / 交互设计（设计平台由 `multica-design-ui-impl` skill 决定）；二者专业与产物不同，不要合并。

## 示例

| 类型 / 角色 | 示例名 | 说明 |
| --- | --- | --- |
| Intake（个人接单） | `alice[pc-work]-Intake` | alice 在 pc-work 上的工作区可见接单入口，原位整理并转派给本人的开发/修复小队 |
| Squad（常规开发） | `alice[pc-work]-DevSquad` | alice 在 pc-work 上的开发小队 |
| Squad（Bug 修复） | `alice[pc-work]-BugfixSquad` | alice 在 pc-work 上的修复小队 |
| Leader | `alice[pc-work]-Leader` | alice 在 pc-work 上的小队 Leader |
| BackendDev | `alice[pc-work]-BackendDev` | alice 在 pc-work 上的后端实现 |
| FrontendDev | `alice[pc-work]-FrontendDev` | alice 在 pc-work 上的前端实现 |
| Tester | `bob[mac-studio]-Tester` | bob 在 mac-studio 上的测试 |

## 角色前缀解析（多实例共存）

Squad Instructions 里用 `@Architect` / `@FrontendDev` 等逻辑角色名指代成员，而非写死某个人的前缀——这样 `squad.md` 才能原样复制。同一 workspace 内常驻多名成员的同角色实例（如 `alice[pc-work]-FrontendDev`、`bob[mac-studio]-FrontendDev`），指挥必须锁定「本小队」那一个：

1. 本小队与所有成员统一使用同一个 `<用户>[<机器名>]-` 前缀（自动建队时写入，不写进 `squad.md`）。
2. Squad Instructions 中凡写 `@角色` 处，Leader 一律按本小队实际带前缀名称精确 `@mention`（如前缀为 `alice[pc-work]` 时，`@FrontendDev` → `alice[pc-work]-FrontendDev`）。
3. 若某角色不在本小队范围（Issue【范围】不含该层），按既有规则跳过对应产物，不解析、不派活。

> 手工在团队里按项目 / 服务细分多个同角色实例时，也可沿用 `<角色>-<项目>-<成员标识>`（如 `BackendDev-user-service-u1024`），原则相同：名字只区分实例，模板原样复用。完整参数见[同步说明](../../scripts/multica-sync/README.md)。

## 为什么

- Multica 里 Agent 名必须唯一；同一角色开多个实例是常态（多服务 / 多领域），所以名字要能区分。
- 名字含角色，路由时 `@mention` 可读、不歧义——`@BackendDev-user-service` 一眼知道是谁。
- **名字变化不改变行为，行为变化改 Instructions 不改名字**：换成员只改 `<成员标识>`、换项目只改 `<项目>`，模板原样复用。
- 命名是约束「流程可复用」的最后一块拼图：同一份 `squad.md`，换一组实例名就是一支新小队。
- **前缀通配解决「多实例共存」**：Squad 指令只写角色前缀（可复制），小队配置提供 suffix（可定位），二者分离既不破坏复用，又能在 workspace 里精确派活到本小队成员。
