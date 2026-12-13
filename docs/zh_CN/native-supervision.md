# 小队内自包含监督

已在一例本人同机私有 Leader 的受控停滞中实测自然事件到期、一次性确认、Tester 取消、既有接续复用和自动 Done，并回读规则 / 运行 / 故障进程清理。原生调度曾迟到数分钟，回执也产生过未启动队列并由平台 / Leader 收尾；不宣称零额外模型唤醒或完整故障矩阵通过。其他环境仍须独立实测，规则登记成功不是验收通过。

默认只依赖 Multica 本身：Leader 开工时登记原生终态事件及一次性超时兜底，由已有的同小队非产出者 Tester 接收 `stage: RECOVERY_SUPERVISION`，必要时确认停滞并按检查点接管。无需 Windows 定时任务、常驻 Python 或额外宿主程序；普通业务等待仍优先平台条件 / 事件，不用模型持续巡检。

复制新版 Leader、Tester 和 Squad Instructions，以及完整 `multica-verification` 技能包。Leader 使用实际 run / 监督 Agent 身份登记并读回规则，Tester 从唤醒指令得到完整协议，不要求额外挂载一个新技能。详见可复制技能包内的[原生监督协议](../../templates/zh_CN/skills/leader/multica-verification/references/native-supervision.md)。

这能让监督在被观察的 Leader 回合之外启动，但诊断仍由模型执行并消耗资源。正常命令、人工取消、终态和权限边界受保护，未知写入先对账，不重放付费操作。登记前卡住、平台整体离线、运行容量不足或监督者自身卡住，仍是明确能力边界。

实际验证范围见 [ROADMAP](../../ROADMAP.md)；复制或更新模板不等于远端规则已登记。本仓库仅维护此原生监督方案。
