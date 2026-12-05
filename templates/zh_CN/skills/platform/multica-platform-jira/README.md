# multica-platform-jira 使用说明

JIRA 平台外壳：读写 issue、评论、状态流转、DingTalk 通知。所有 URL 与凭据均为占位，使用方在 `.env` 填入自己的 JIRA 地址。

> 配置中的空间、项目、pageId / 字段 ID 仅为示例，不表示当前可用的团队设置；首次使用前按目标实例核验并替换。平台配置是事实源，编排 skill 的历史兼容配置不替代它。

## 1. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env，填入：
#   JIRA_URL=http://your-jira.example.com:8080
#   JIRA_USER=<your-user>
#   JIRA_PASS=<your-pass>
#   JIRA_USERNAME=<your-domain-user>      # 可选，优先
#   JIRA_PASSWORD=<your-domain-pass>
#   DINGTALK_WEBHOOK=<webhook-token>       # 可选，通知用
```

凭据优先 `JIRA_USERNAME` / `JIRA_PASSWORD`，回退 `JIRA_USER` / `JIRA_PASS`。shell 入口加载本平台 `.env`；Python CLI 直接读取进程变量，不自动加载 `.env`。

## 2. 主要入口

跨平台优先 `scripts/jira_cli.py` / `scripts/get_issue.py`；Unix 可用 `scripts/jira.sh`。先安装 `scripts/requirements.txt`，在 Python 入口运行前导出凭据。常用只读示例：

```bash
bash scripts/jira.sh --help
python scripts/get_issue.py --url "https://jira.example.com/browse/<ISSUE-KEY>" --output data/jira.json
bash scripts/jira.sh get-issue <ISSUE-KEY>
bash scripts/jira.sh search "project = <PROJECT-KEY>" 20
```

字段 ID（如 `<JIRA_CUSTOM_FIELD_XXX>`）在 `config.yaml` 中以占位形式给出，请按你的 JIRA 实例替换为真实 customId。

## 3. 校验

```bash
bash scripts/validate.sh   # 检查 credentials / 必填字段
```

## 4. 注意事项

- `config.yaml` 中的 `customId`、`pageId`、项目 `id` 均为占位，**请按你的 JIRA 实例填写**。
- 不要在 `.env` 或 `config.yaml` 提交真实 token / 密码。
