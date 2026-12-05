# multica-artifact-cicd-sync 使用说明

CICD 落地编排 skill：把代码评审结论转为 Jenkins 触发参数，调用 **`multica-platform-jenkins`** 跑构建 / 发布。

## 1. 前置依赖

- 已挂载 `multica-platform-jenkins`（提供 Jenkins URL 与凭据）。
- 本 Skill 的 `config.yaml` 中 `issue_service_map` 为占位示例，请按你的「Issue 前缀 → 触发服务」映射填写。

## 2. 配置

```bash
cp .env.example .env
# 通常无需额外变量；Jenkins 凭据由 multica-platform-jenkins/.env 提供
```

## 3. 安装依赖

```bash
pip install -r scripts/requirements.txt   # PyYAML；平台依赖另按平台说明安装
```

## 4. 主要脚本

| 脚本 | 作用 | 示例 |
|---|---|---|
| `trigger_cicd.py` | 根据评审结论触发对应 service 的 CICD | `python scripts/trigger_cicd.py --issue <ISSUE-KEY> --env sit --service <service> --branch release/<ISSUE-KEY>-<slug> --discover-only --json` |
| `resolve_skills.py` | 内部模块：解析平铺或按角色分组的 platform skill 路径 | 由编排脚本导入，无独立 CLI |
| `validate.py` | 校验入参 / 配置 | `python scripts/validate.py` |

## 5. 注意事项

- `config.yaml` 的 `issue_service_map` 前缀（`<ISSUE_PREFIX_A>` 等）为占位，请按你的团队习惯替换。
- 真实 Jenkins 地址 / job 名请放在 `multica-platform-jenkins` 中，本 Skill 不持有基建信息。
