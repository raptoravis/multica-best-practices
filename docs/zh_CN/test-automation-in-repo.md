# 测试自动化资产入仓约定

> T1/T2 用例正文在 **Confluence**；可执行自动化入 **Git**。**路径不猜**——读目标仓库根目录 **`MULTICA.md`**（分仓则读 Issue 矩阵中 **每个相关 repo** 各一份）。

模板：[`templates/zh_CN/MULTICA.md`](../../templates/zh_CN/MULTICA.md)（统一入口可在产品仓库生成并补齐）。

在本模板库根目录运行 `python multica-setup.py --mode run`，入口按项目标识与配置发现根目录和子项目，自动补齐可靠事实，只对仍无法确定的必需项提问。扫描不限定目录名称，跳过依赖、构建产物与链接；不执行产品代码或测试。未知可以明确暂缓为 `PENDING`，不编造命令。已有有效值与说明保留，必需项齐全后重跑不提问，无新事实时字节不变；以后新增配置仍能补齐占位项，无需额外开关。独立项目辅助保持只读探测 / 默认仅创建缺失文件。

初始化可以产生待确认草稿，**实际开工不能把 PENDING 当成可用配置**：测试目录、命令或必要项目事实未确认时，Tester / Leader 保持 BLOCKED，补齐并独立验证后再执行。项目标识与分支默认约定也不代表已有 CI / 部署映射验证通过。见[统一入口](../../QUICK-START.md#推荐统一入口)与[完整参数](../../scripts/multica-sync/README.md#项目初始化与开工检查--project-setup-and-readiness)。

---

实际运行的沙盒可写根也必须覆盖产品目录；路径存在或已有绑定不证明可写。隔离联调可在当前任务的允许工作目录内创建同一基线副本，再通过任务上下文明确切换；保留原件、核对文件哈希与角色权限，不修改宿主沙盒、Agent 参数或日常配置来解阻。

## 0. 路径解析（强制）

| 场景 | Tester / T3 怎么做 |
| --- | --- |
| **同仓** | 读该 repo 的 MULTICA.md §2 — 须含 UI e2e、API manifest、单测命令 |
| **前后端分仓** | Issue 矩阵列出 frontend repo + backend repo → **分别 Read MULTICA.md**；UI 路径只在前端仓，manifest/单测以后端仓为准（除非前端仓 MULTICA 写明另有 manifest） |
| **MULTICA.md 缺失或必要事实为 PENDING** | 执行 **BLOCKED**；默认统一入口自动扫描并询问剩余必需项，不能猜命令或把缺目录当不适用 |
| **路径与 skill 默认不一致** | **以 MULTICA.md 为准**（skill 里 `tests/e2e/` 仅为推荐默认值） |

---

## 1. 分工

| 资产 | 主存储 | Git（路径见 MULTICA.md） |
| --- | --- | --- |
| T1/T2 **功能用例正文** | Confluence | 可选 `docs/test/<ISSUE-KEY>/` 草稿 |
| **JIRA** | JIRA | 👤 口令后 XMind → import |
| **接口自动化** | Apifox AI 分支 | `tests/api/<ISSUE-KEY>/manifest.json`（或 MULTICA 指定路径） |
| **UI 自动化** | Git Playwright | MULTICA §2 `UI E2E` 路径（通常 `tests/e2e/`） |

---

## 2. 目录示例（同仓 · 须在 MULTICA.md 中写死）

```text
<product-repo>/
├── MULTICA.md                 # 路径事实来源
├── tests/
│   ├── e2e/                   # Playwright（MULTICA §2）
│   └── api/<ISSUE-KEY>/manifest.json
└── docs/test/<ISSUE-KEY>/     # 可选草稿
```

分仓时：前端仓通常只有 `tests/e2e/`；后端仓通常有 `tests/api/` + 单元测试。

---

## 3. 阶段与入仓时机

| 阶段 | Confluence | Apifox | Git（路径 = MULTICA.md） |
| --- | --- | --- | --- |
| **T1** | 全文 t1-cases；不 XMind | 契约后补场景 | 可选 manifest 占位 |
| **T2** | 增量 t2-coverage | 按清单补场景 | e2e 骨架 + manifest → commit |
| **T3** | 报告贴评论 | run_apifox | deploy 环境跑 MULTICA 中 e2e 命令；修则 commit |

---

## 4. manifest.json 示例

见 [`multica-test-orchestration/references/automation-assets-lifecycle.md`](../../templates/zh_CN/skills/tester/multica-test-orchestration/references/automation-assets-lifecycle.md)。

---

## 5. 与门禁

- **G2**：Leader `multica-verification` 对照 AC + 单测证据（可引用 CI，见 gates-and-evidence.md）
默认集成验收：线上 dev 已部署包含修复的提交后，立即同步本地 dev 并固定验收 SHA，按本仓命令启动真实本地应用 / 依赖并由非产出者验收。验收中不自动 pull、不等待共享线上 dev 稳定；本地证据不冒充显式部署型 T3。

- **G3**：默认核验本次相关回归与逐项 AC，可与 G2 同次收敛；不因未启用 Tester 就缺省跳过验收证据。只有明确需要部署型 T3 时才在 G2.5 后跑 MULTICA 中的相关 **e2e** / 接口自动化；reviewed 已启用工作包保留 **TestReviewer** 专业评审。

---

## 6. 常见错误

| Bad | Better |
| --- | --- |
| 硬编码 `tests/e2e/` 不读 MULTICA | 先 Read 各 repo MULTICA.md §2 |
| 分仓只读一个 MULTICA | 矩阵中每个 repo 各读一份 |
| 路径只写在 Issue 评论 | 写入 MULTICA.md 可持续复用 |
