# MULTICA — 本仓库 Squad 上下文

> **复制到产品仓库根目录**（前后端分仓时 **各仓一份**）。
> 统一入口默认扫描项目标识与配置，自动补齐可靠事实；只对仍无法确定的必需项提问，无需额外开关。明确暂缓的事实保留 `PENDING`，不等于不适用或开工核验通过。
> @Tester / @FrontendDev / @BackendDev / Leader 开工前 **必读**；路径以本文件为准，**禁止猜测**。
> **宿主预检与必需技能**：宿主预检只读，保留所有现有技能与日常配置，不限制任务使用其他技能；缺少必需 `multica-*` 技能时保持 BLOCKED。G0 与 G4 在客观达标且无高风险时自动放行，仅遇真实高风险改动、范围冲突、缺关键输入或无法确定验收时暂停请人类确认。

---

## 1. 仓库身份

| 字段 | 填写 |
| --- | --- |
| **layout** | `monorepo`（多包 / 应用 / 服务同仓）\| `frontend` \| `backend` \| `fullstack` \| `other` |
| **服务名**（CI `--service`） | <!-- 如 acme-web；纯库 / 无部署填 N/A: 本项目不单独部署 --> |
| **关联仓库**（分仓时） | <!-- frontend: acme-frontend → backend: acme-api --> |

---

## 2. 测试自动化路径（Tester 写脚本 / T3 执行前必读）

### 2.1 本仓路径（只填本 repo 实际存在的）

| 类型 | 路径 | 说明 |
| --- | --- | --- |
| **UI E2E（Playwright）** | `tests/e2e/` | pytest + playwright；1 CASE = 1 `test_*.py` |
| **API manifest** | `tests/api/` | 每 Issue 子目录 `tests/api/<ISSUE-KEY>/manifest.json` |
| **单元测试** | <!-- 如 `npm test` / `pytest tests/unit` --> | Backend / Frontend 自测；G2 必绿 |
| **本地用例草稿**（可选） | `docs/test/<ISSUE-KEY>/` | 发布到团队平台前的草稿；非必须 |

**同仓（monorepo / fullstack）**：上表须 **完整** 填写 UI + API + 单测命令，Tester 只读本文件即可。

**分仓**：

- **前端仓** MULTICA.md：填 `tests/e2e/`（有则填路径）；API manifest 若无则写 `N/A（见 backend 仓 MULTICA.md）`
- **后端仓** MULTICA.md：填 `tests/api/`、单元测试命令；UI E2E 若无则写 `N/A（见 frontend 仓 MULTICA.md）`
- Issue **仓库矩阵** 须列出各仓 repo 名；Tester **按矩阵逐个读** 对应 MULTICA.md

### 2.2 API 测试平台（可选）

Git 里**不存步骤，只存索引**。

| 字段 | 值 |
| --- | --- |
| 默认 projectId | <!-- 或写「见团队 registry」 --> |
| manifest 路径 | 见上表 `tests/api/` |

场景步骤在 API 平台的分支上；manifest 记录 branch / scenarioIds。

---

## 3. 构建与验证命令（Leader G2 / CI 可选）

```text
install:   <!-- pnpm install / pip install -r ... -->
lint:      <!-- 可选 -->
unit_test: <!-- 必填；G2 证据 -->
build:     <!-- 可选 -->
e2e:       <!-- cd tests/e2e && pytest . -->
```

仓库已配 CI 时，Leader G2 **引用 CI 结论**，不重复跑（见 `multica-verification`）。

---

## 4. 分支约定（与 Issue deploy branch 对齐）

| 类型 | 命名 |
| --- | --- |
| integration branch | `dev` / `develop`（非生产集成分支；非高风险 PR 在合入前范围独立验证 PASS + 必需 CI 绿灯无冲突后自动合入，在合入后同步的本地 dev 快照验收） |
| production branch | `main` / `master`（生产主分支；合入与上线须进 `in_review` 由人类 G4 授权，严禁自动合入） |
| deploy branch | `dev`（默认，与 integration branch 一致；仅产品明确采用独立发布分支时用 `release/<ISSUE-KEY>-<slug>`） |
| feature branch | `feature/<ISSUE-KEY>-<端>-<slug>` |

默认通过 PR 合入 `dev` 后，以线上 dev 部署包含修复的版本为恢复信号，立即同步本地 dev 并固定 SHA，在本地执行独立验收；不依赖共享线上环境持续稳定。线上验收 / 部署型 T3 仅按明确范围启用，不以本地证据替代显式线上 AC。

### 4.1 dev 版本就绪、本地验收与自动恢复

| 字段 | 填写 |
| --- | --- |
| 验收环境 / 版本信号来源 | 默认本地 dev；线上 dev 部署版本仅作为恢复信号，来源分支 `dev` |
| 线上 dev 版本探针 | 对应 `multica-platform-*` 配置的引用；须取得实际部署 commit SHA，不能只看版本号 |
| 本地启动 / 配置 / 验证命令 | 本地 dev 的真实启动与健康检查、隔离数据 / 依赖配置及逐项 AC 命令；凭据只写环境变量名 |
| 本地同步与验收快照 | fetch 后固定 `origin/dev` SHA；仅快进等于或落后目标的干净 dev，领先 / 分叉 / 脏目录用隔离快照；同步后及执行前后实际 HEAD 须完全等于固定 SHA，不丢弃已有工作 |
| 部署触发方式 | 合入后自动部署，或已授权部署命令 / 流水线的配置引用；不得猜测或重复触发 |
| 部署完成信号 | 可回写原单的可信通知及来源；没有通知或通知先到但版本仍旧时转有界定时检查，沿用原绝对期限 |
| 等待间隔 / 次数 / 期限 | 默认 5 分钟 / 12 次 / 1 小时；按实际部署时长调整，禁止无限续期 |
| 验收 Owner / 必需检查 | 原单 Leader 与非产出者验证方式、逐项 AC / 命令引用 |

Leader 合入后保存完整 merge SHA 并按 `multica-verification` 登记、回读和去重等待；线上部署版本包含该提交即关闭等待并同步本地 dev、固定验收 SHA；验收期间不追逐线上后续提交。等待期间保持进行中，实际失败 / 缺必需证据 / 到期才 BLOCKED；G4 / Done 仍须全部 AC 闭环。缺 URL / 版本探针等必需配置时写 `PENDING`，不得假装自动恢复已启用。

---

## 5. 凭据（禁止写入 Git）

| 用途 | 环境变量名 |
| --- | --- |
| UI 登录 | <!-- 如 APP_UI_USERNAME / APP_UI_PASSWORD --> |
| API 测试平台 | `API_TEST_TOKEN`（Agent Secret） |

`.env` 已 gitignore；MULTICA.md **只写变量名**，不写值。

---

## 为什么要有这个文件

- 自动化路径因项目而异；**Issue 矩阵只说 repo 名，路径以 MULTICA.md 为准**。
- 分仓时各读各仓，避免 Tester 把 e2e 写进后端仓、或把 manifest 放错位置。
- 缺这个文件或执行必需事实为 `PENDING` = **BLOCKED**；初始化可先完成，开工前再通过统一入口的编号引导确认并独立核验。
