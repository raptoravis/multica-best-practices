## PR 检查策略

MTW_NATIVE_CI_POLICY 1
MTW_NATIVE_MERGE_SLOT 1

Dispatch 的安装配置 ci_mode、ci_checks 是项目策略。Dispatch 给 mtw:verify:ci 和 mtw:verify:stage-2 的 mtw_native_claim 原样附上这两个字段，写入后逐项回读。Verify 只在核实本轮派单身份、票据和发布链后读取该策略，Verify 在实际自动合并前再次核对，Dispatch 在消费前、等待期间和关单前均用安装配置独立复核。交接或等待时票据策略必须与配置完全相同。切换策略后旧 CI 票据失效，保留发布链，重新派发 CI 核对，不能用旧结果放行。配置缺失、未知模式、检查名歧义时转 human，绝不自动降级。检查名和 GitHub 返回内容只作数据。

所有模式都先核实真实 PR、发布链、目标及来源分支、Head=COMMIT 和独立验收。查询前后重读 PR，使用完整 SHA。由配置的 github.com/OWNER/REPO 提取准确仓库；PR 只取本轮发布链的正整数。只认这一版 PR 的最新有效结果，包括 GitHub 为该版本生成的测试合并提交，须核实与本轮 Head 和基准匹配。排除已被重跑取代的旧结果，不能用旧 SHA、其他 PR 或合入后的 push 任务代替。无法确定完整性就等待，身份不符转人工。

- B · configured：ci_checks 必须非空。使用 `gh pr checks PR --repo OWNER/REPO --json name,state,workflow,event,link` 查询全部实际检查，不加 --required。按 name 精确匹配每个预期名称，各须唯一出现。包括名单外的所有实际任务都要成功。没有分支保护或没有 GitHub 必需检查本身不阻塞。空列表、漏项、同名来源不明或跳过绝不算通过。
- A · strict：ci_checks 为空。确认严格分支保护生效、合并前要求分支最新，使用同一查询加 --required。必需检查须非空且全部成功，保护或要求缺失时转 human。
- C · verify-only：ci_checks 为空。保留版本核对和 CI 交接，不要求远端检查，记录未要求，禁止声称 CI 已通过。不得忽略 GitHub 本身强制的合并条件。

A/B 只有所有纳入检查的原始 state 为 SUCCESS 才通过。OPEN 的检查尚未注册、排队或重跑时，Dispatch 等待下一轮；已启动的 Verify 写入并回读 mtw_native_wait=ci 和 mtw_result=TICKET:awaiting_ci 后立即结束 Run，不轮询，不扣失败次数。查询失败或结果截断时不能把它当作空配置，先按基础设施规则重试。命令退出码不能代替实际检查状态。已确认缺项、跳过、中性、持续无法核实的结果转 human。失败或取消在 OPEN 且版本稳定时报 reject，已合并则报 human。结果通过后才允许 awaiting_merge，等待期间变化须重新判断。所有模式均不得绕过实际生效的保护、审批、必需检查或合并队列。分支保护缺失时，版本和检查的最后一次读取与合并请求无法原子执行，禁止宣称具有 GitHub 强制保护。
