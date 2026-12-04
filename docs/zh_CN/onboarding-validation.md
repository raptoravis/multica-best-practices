# 统一入口验证

[English](../en_US/onboarding-validation.md) | 中文

统一入口的常规用法见[快速上手](../../quick-start.md)。本页说明维护者如何验证首次配置和重复运行，不增加用户的安装或配置步骤。

## macOS 自动验收

仓库提供 [macOS onboarding acceptance](../../.github/workflows/macos-onboarding.yml) 工作流，仅手动触发，不会在每次推送时运行。可在 GitHub Actions 中点击 Run workflow，或使用：

```sh
gh workflow run macos-onboarding.yml --ref main
```

任务先检查实际系统必须为 Darwin，然后在 macOS runner 上使用 Python 3.13 执行初始化与桥接两套回归测试。接着下载官方 Multica CLI 0.14.0，按系统架构选择归档并核验固定的 SHA-256，再运行[终端验收程序](../../scripts/tests/verify_onboarding.py)。

验收程序使用全新临时仓库、包含中文和空格的路径、独立 HOME / CLI profile、虚构身份和一次性本机 API，分别验证普通开发与可选桥接：

1. 冷启动预览返回 `2`，不提问、不写文件、不调用 API。
2. 真实 POSIX 伪终端中执行 `python multica-setup.py --mode run`，按提示提供产品目录、采用项目建议、隐藏 Token 与工作区 / runtime 选择；桥接模式另加 `--bridge`。
3. 已知项目检查必要元信息为 `STATIC_OK`；未知项目允许保留 PENDING，但必须检查上下文仍为 `BLOCKED`，没有伪造单测命令或自动 N/A；两者均应生成所需本地配置及小队。可选缺项如实记录。
4. 清除用于首次发现的 API 地址和 CLI 路径环境变量，只执行 `--mode run`；不给任何输入，确认复用已保存的全部设置。
5. 比较重复运行前后的配置 / 上下文字节摘要、远端身份与技能绑定，并确认随后预览的远端写入量为零。

隐藏 Token 不得出现在终端输出。临时 API 与子进程在结束或失败时关闭，临时文件自动清理。成功后上传 `macos-onboarding-evidence`，内容仅含实际平台、Python / CLI 版本、被验证的提交、计数和文件摘要，不包含凭据、真实身份或本机绝对路径。

## 验证记录与边界

以下 macOS 记录对应提交 `1715013` 的当时流程；推荐式初始化新增的待确认项目用例，以运行该版本代码的验收结果为准。

2026-12-04 已在真实 GitHub macOS runner 通过[本次任务](https://github.com/raptoravis/multica-best-practices/actions/runs/47343224882)，验证代码提交为 `1715013`，证据位于任务附件 `macos-onboarding-evidence`。

| 项目 | 实测结果 |
| --- | --- |
| 环境 | macOS 26.7.2 / ARM64，Python 3.13.17，官方 CLI 0.14.0 darwin/arm64 |
| 回归测试 | 初始化 100 项、桥接 164 项，全部通过，无跳过 |
| 普通模式 | 首次配置通过，重跑零提问，3 个配置 / 上下文文件字节不变 |
| 桥接模式 | 首次配置通过，重跑零提问，4 个配置 / 上下文文件字节不变 |
| 上下文与身份 | 两种模式均为 `STATIC_OK`、可选缺项为零；Agent / Squad 身份及技能绑定保持 |
| 预览与连接 | 远端写入为零；未发现外部连接尝试 |

本轮修复了 `/var` 与 `/private/var` 别名导致的上下文辅助检查误报，并通过目录别名下的探测、补齐、检查与重复运行回归；仓库自身 / 子路径链接与越界路径继续拒绝。Windows 与 Ubuntu 的 Python 迁移回归已分别通过 100 项初始化及 164 项桥接测试。

这里验证的是实际 macOS 进程、终端、文件系统与原生 CLI 到隔离 API 的配置流程。它不连接真实团队账号、不执行产品构建 / 测试命令、不启动模型或 daemon，也不替代模型授权、逐角色宿主技能隔离、平台连通性与独立 G0/G4 验收。本轮覆盖 ARM64，Intel Mac 未实测；Python 3.9 的最低版本兼容性仍只有语法检查记录。

维护者也可在已有 macOS 或 Linux 环境运行同一程序，默认下载校验后的原生 CLI：

```sh
python -B scripts/tests/verify_onboarding.py --require-system Darwin --output '/tmp/macos-onboarding.local.json'
```

Linux 使用 `--require-system Linux`。如已有 CLI >=0.14.0，可传 `--cli-path '<NATIVE_CLI>'`。`--require-system` 会拒绝不匹配的实际系统，不能用 Linux 结果代替 macOS 结果。

当前生产入口与桥接只检查 `>=0.14.0` 的版本下限，不使用版本白名单。验收下载资产固定校验哈希：默认测试 0.14.0，可用 `--cli-version 0.14.1` 测试另一组已校验资产；这不是生产版本限制。终端输出语言由 `--output-lang chs/en` 独立选择，默认中文。认证用例还覆盖首次 Token 被拒绝后的隐藏重输、取消不写入、无头不提问、已验证地址 / Token 配对保存及稳定重跑；建立身份后不会换账号继续使用旧预检结果。
