# multica-manage-skills 使用说明

只读 Multica API 工具：查询用户、工作区、Agent 与运行统计，不提供技能上传、更新或删除。通过环境变量或显式 CLI 参数提供实例地址与 token。

## 1. 配置环境变量

```bash
export MULTICA_API_URL="https://your-multica.example.com"   # 占位地址
export MULTICA_API_TOKEN="mul_xxxxxxxxxxxxxxxx"             # 你的 API token
```

`scripts/multica_api.py` 读取 `--url` / `--token` 或环境变量，不读取本地连接配置。

## 2. 安装依赖

客户端仅使用 Python 标准库，无需额外安装依赖。

## 3. 主要用法

```bash
python scripts/multica_api.py me
python scripts/multica_api.py workspaces
python scripts/multica_api.py agents --workspace <workspace-slug>
python scripts/multica_api.py run-counts --workspace <workspace-slug>
python scripts/multica_api.py activity --workspace <workspace-slug>
```

API 字段与响应结构见 `references/api_reference.md`。

## 4. 注意事项

- `MULTICA_API_TOKEN` 为敏感凭据，**不要提交**，建议放 shell 环境或 secrets 管理。
- `MULTICA_API_URL` 不要写真实生产地址进仓库。
