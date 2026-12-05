# CI/CD 与测试流水线（方法论）

> 本文件描述 Squad 流水线里 **G2.5（CI/CD 部署）** 与 **Tester 三阶段（T1 / T2 / T3）** 的方法论框架。所有具体平台地址、Job 名、凭据都不在此出现——它们收敛在 `multica-platform-*` 与 `multica-artifact-*` 的占位壳里，团队按自己的内网填。

本文下列阶段描述被明确要求的部署验收 / 正式测试工作包，不是默认开发与修复队的必经流程。普通任务是 G0 → 实现与相关自测 → Leader 独立验证 → G4；G2/G3 可一次核验，Tester 仅补实际缺口，不强制 T1/T2/T3 或外部用例平台。项目必需检查不因精简而跳过。

## 一、阶段总览

```text
G2 实现验收 PASS
  │ 各端 merge 到 deploy branch 并 push
  ▼
G2.5 CI/CD 部署（@DevOps，multica-artifact-cicd-sync）
  │ 构建部署到测试环境，回传环境 URL
  ▼
G3 测试验收（@Tester T3，multica-test-t3-ui-automation + multica-test-orchestration）
  │ 在部署环境跑自动化，出测试报告
  ▼
人类验收（G4）
```

**关键衔接**：G2.5 是部署型 T3 的前置硬门禁；G3 本地回归不依赖部署。没有部署环境 URL，T3 不得开始（不得用本地 mock 替代部署环境验证）。@DevOps 与 @Tester 解耦——部署只产生环境，执行测试只消费环境。

## 二、Tester 三阶段

| 阶段 | 触发时机 | 产出 | 门禁 |
| --- | --- | --- | --- |
| **T1** 功能用例 | 设计定稿后，与 API 契约并行 | 功能用例 + 设计研读（落到团队用例平台） | Leader 判门 |
| **并行** 接口用例 | API 契约就绪后，与前后端实现并行 | 接口测试用例（供 T3 使用） | Leader 判门 |
| **T2** 补充 + 覆盖率 | G2 PASS 后、T3 前 | 用例补充清单 + 覆盖率评估（非测试报告） | Leader 判门 |
| **T3** 自动化执行 | **G2.5 PASS 后** | 自动化执行日志 + 测试报告（G3 输入） | G3（Leader 复核） |

正式 T1/T2 产出用例与评估，部署型 T3 执行真实环境自动化；默认针对性本地回归独立于这套阶段，可直接执行真实命令。reviewed 已要求阶段及其专业评审保留。

## 三、deploy branch 模型

- 仅需要新部署时，Squad 在 G0 声明一个 **deploy branch**（默认 `release/<ISSUE-KEY>-<slug>`），所有实现端 merge 到它再 push。
- @DevOps 的 CI/CD **只认 deploy branch**，不认 feature 分支。
- 分仓多服务时，各 service 共用同一条 deploy branch（不要为前后端各猜一条 feature 分支）。

## 四、角色分工

| 角色 | 在流水线中的职责 |
| --- | --- |
| @Leader | 声明 deploy branch；G2 后确认各端已 merge 并 push；判 G2.5 与 G3 |
| @DevOps | G2 PASS + push 后，用 `multica-artifact-cicd-sync` 触发构建部署，回传环境 URL（不写业务代码） |
| @Tester | T1/T2 写用例与评估；G2.5 后 T3 在部署环境跑自动化 |
| @FrontendDev / @BackendDev | 实现并 merge 到 deploy branch，提供变更文件列表供 T2 评估 |

## 五、无 @DevOps / 无 CI 系统的退化路径

已有可访问且与本次版本一致的环境证据可复用，由 Leader 判 G2.5，不因 DevOps 缺席重复部署。新构建 / 部署只在 G2 PASS 且取得必要 merge / push / 发布授权后执行。

- G0 明确无需部署的纯库 / CLI 范围，可把 G2.5 与部署型 T3 标为有理由的 N/A，由 Leader 独立验证或按缺口派 Tester 执行本地回归并报告命令、输出和未覆盖范围；本地回归不等于部署型 T3 PASS。范围要求真实部署却没有可用 CI / 部署环境时保持 BLOCKED，不能仅因缺少 DevOps 就跳过，也不能用本地 mock 替代。
- 门禁按已批准范围裁剪；没有 CI 不等于无需部署，也不自动构成 N/A。仍保留独立验证、所需评审与人类 G4，见 `gates-and-evidence.md`。

## 六、为什么有效

1. **部署与测试解耦**：DevOps 只生产环境，Tester 只消费环境，避免「自测自部署自宣称成功」。
2. **T1/T2 左移**：用例在设计 / 代码阶段就准备，实现完成即可执行，不等代码写完才开始想怎么测。
3. **G2.5 硬性衔接 T3**：测试必须基于真实部署环境，避免「开发机测过就当验收」。
4. **平台可替换**：所有内网细节在 `multica-platform-*` 层，本方法论与公开角色提示词零内网绑定。

## 七、与 skill 三层架构的关系

```text
角色提示词（内容层）──「用 multica-artifact-cicd-sync 触发 CI/CD」
        │
编排层 multica-artifact-cicd-sync ── 调用 ──┐
        │                                   │
平台层 multica-platform-jenkins ───────────┘ （唯一含 CI 地址 / Job 名 / 凭据的地方）
```

团队接入自己内网时，只填平台层壳子里的 `config.yaml` 与 `scripts/`，上层零改动。
