"""Small, presentation-only setup console. No configuration or network access."""
import shutil
import sys
import unicodedata
import re


def display_width(value):
    return sum(0 if unicodedata.combining(c) else
               2 if unicodedata.east_asian_width(c) in ('W', 'F') else 1 for c in value)


def wrap(value, width):
    """Wrap even long CJK words and paths, without splitting combining sequences."""
    result = []
    for line in str(value).split('\n'):
        current = ''
        for word in re.findall(r'[\x21-\x7e]+|[^\x21-\x7e]', line):
            if display_width(word) > width - 2:
                units = list(word)
            else:
                units = [word]
            for char in units:
                if current and display_width(current + char) > width:
                    result.append(current.rstrip())
                    current = '  '
                current += char
        result.append(current.rstrip())
    return '\n'.join(result)


class Console:
    def __init__(self, language='chs', width=None):
        self.language = language
        self.width = max(24, min(width or shutil.get_terminal_size((88, 24)).columns, 88))

    def text(self, chinese, english):
        return chinese if self.language == 'chs' else english

    def print(self, value='', file=None):
        print(wrap(value, self.width), file=file or sys.stdout, flush=True)

    def say(self, chinese, english, file=None):
        self.print(self.text(chinese, english), file=file)

    def command(self, value):
        """Keep copyable commands on one line, even in narrow terminals."""
        print(value, flush=True)

    def section(self, chinese, english):
        self.print('\n' + self.text(chinese, english))

    def item(self, label, value):
        self.print('  ' + label + ':')
        self.print('    ' + str(value))

    def prompt(self, chinese, english):
        return input(wrap(self.text(chinese, english), self.width).rstrip() + ' ')

    def error(self, message):
        """Only trusted fixed exception strings reach this method."""
        if self.language == 'en':
            return message
        return ERRORS.get(message, '设置校验失败；请检查所选项目、配置与权限后重试。')


ERRORS = {
    '--repo-url requires setup dry-run/run without cleanup or task flags.': '--repo-url 仅用于不含清理或任务参数的 setup dry-run/run。',
    'Supply one --repo-url per --repo, in the same order.': '--repo-url 与 --repo 必须按顺序逐仓一一对应。',
    'Repository directory requires a verified same-device runtime; select the local runtime.': '关联本地目录需要核验同机 runtime；请选择本机运行时。',
    'Repository URL missing or unsupported; pass one credential-free GitHub --repo-url per --repo.': '缺少有效仓库 URL；请为每个 --repo 指定一个无凭据 GitHub --repo-url。',
    'Repository URL differs from the local Git origin; reconcile the URL/directory mapping.': '仓库 URL 与本地 Git origin 不符；请核对 URL 和目录的对应关系。',
    'Repository URLs differ from Project recovery; reconcile before setup.': '仓库 URL 与 Project 恢复记录不符；请先核对，避免改变产品绑定。',
    'Another Project setup holds the provisioning lock; retry after it finishes.': '另一轮 Project 设置正在执行；请等待结束后重试。',
    'Project title must be printable and at most 200 characters.': 'Project 名称须为非空可打印文本，且不超过 200 个字符。',
    '--project requires setup dry-run/run without cleanup or task flags.': '--project 仅用于不含清理或任务参数的 setup dry-run/run。',
    'Project identity/workspace changed or Project is archived.': 'Project 身份或工作区不符，或项目已归档；请核对后重试。',
    'Project selector is ambiguous; supply an exact --project UUID.': 'Project 同名候选有歧义；请用 --project 指定精确 UUID。',
    'Saved/explicit Project was not found; no replacement was created.': '缓存或指定的 Project 已失效；未创建替代项目，请核对身份。',
    'Local repository requires a verified same-device runtime; use a GitHub origin or select the local runtime.': '本地仓库需要经同机核验的 runtime；请配置 GitHub origin 或选择本机 runtime。',
    'Stop the bridge with --mode stop before adding/changing its Project binding.': '新增或更改 Project 绑定前，请先用 --mode stop 停止桥接。',
    'Stop the bridge with --mode stop before switching provider or runtime.': '切换 provider 或 runtime 前，请先用 --mode stop 停止桥接。',
    'Existing bridge mappings require explicit Project reconciliation; no silent retargeting.': '已有桥接映射需要明确核对 Project 归属；不会自动移动旧任务。',
    'Project recovery identity changed; reconcile before setup.': 'Project 恢复身份发生变化；请先核对原记录。',
    'Project recovery ID differs; no silent retargeting is allowed.': 'Project ID 与恢复记录不符；不会自动改派，请先核对。',
    'Project creation outcome is uncertain; verify server persistence before retrying.': 'Project 创建结果未知；请核对服务端是否已创建，不要盲目重试。',
    'Uncertain Project creation has no matching ownership marker; reconcile before retrying.': '未知创建结果缺少匹配的归属标记；请先核对服务端记录。',
    'Project resource creation outcome is uncertain; verify server persistence before retrying.': '仓库资源关联结果未知；请先核对服务端是否已关联。',
    'Project repository resource read-back failed; setup stopped.': 'Project 仓库资源回读不符；设置已停止，恢复原操作后继续。',
    'Duplicate matching Project resources; reconcile before setup.': 'Project 存在重复匹配的仓库资源；请先核对，不会自动删改。',
    'API credentials are missing; use --mode auth in a local terminal.': '缺少 API 凭据；请在本机终端运行 --mode auth。',
    'Auth/discover accept connection options only; discover also accepts --workspace.': 'auth/discover 仅接受连接选项；discover 还接受 --workspace。',
    '--non-interactive requires setup dry-run/run without cleanup.': '--non-interactive 仅用于不含清理参数的设置 dry-run/run。',
    'Local state must remain inside the template repository.': '本地配置与状态必须留在模板库内。',
    'Linked local state paths are refused.': '本地配置与状态路径不能是链接或目录联接。',
    'Both current and legacy state directories exist; reconcile them first.': '新旧状态目录同时存在；请先核对，避免覆盖恢复记录。',
    'Current and legacy local configurations conflict; reconcile them first.': '新旧本地配置存在冲突；请先核对。',
    'Legacy local configuration changed during migration; data was retained.': '旧配置在迁移时被并发修改；数据已保留。',
    'Stop the legacy bridge before migrating local configuration.': '请先停止旧桥接，再迁移本地配置和映射。',
    'Wait for active Issue intake before migrating recovery data.': '请等待正在进行的建单结束，再迁移恢复记录。',
    'Current and legacy setup caches differ; reconcile them or use --cleancache.': '新旧位置的选择缓存不同；请核对，或使用 --cleancache 重置。',
    'Legacy cache changed concurrently; existing data was preserved.': '旧缓存被并发修改；已有数据已保留。',
    'Invalid ownership journal; existing data was preserved.': '创建清单无效；原有数据已保留。',
    'Invalid creation receipt; no resource was created.': '创建记录无效；未创建资源。',
    'Creation identity mismatch; pending receipt retained.': '创建结果身份不匹配；保留待核对记录。',
    'Cleanup requires confirmation; inspect the preview then use --mode run --yes.': '清理需要确认；请先核对预览，再使用 --mode run --yes。',
    'Cache changed concurrently; cleanup stopped.': '本地配置或缓存已被并发修改；清理已停止。',
    'Stop the bridge with --mode stop before resetting local configuration.': '请先通过 --mode stop 停止桥接，再重置本地配置。',
    'Cleanup resource identity changed; no further deletion was attempted.': '待清理资源身份已变化；未继续删除。',
    'Cleanup discovery workspace mismatch.': '清理查询的工作区身份不匹配。',
    'Owned resources are used by unrelated resources; cleanup stopped.': '本入口创建的资源已被无关对象引用；清理已停止。',
    'Cleanup requires the configured API URL and Token.': '资源清理需要已配置的 API 地址与 Token。',
    'Cleanup needs a configured workspace or an explicit --workspace selector.': '清理需要已配置工作区，或使用 --workspace 明确选择。',
    'Cleanup API differs from existing receipts; verify the configured API origin.': '清理 API 与已有创建记录不同；请核对配置的 API 来源。',
    'Legacy cleanup evidence changed; inspect a fresh preview before retrying.': '旧资源的清理依据已变化；请核查最新预览后重试。',
    'Ambiguous legacy resource identity; cleanup stopped.': '旧资源身份重复或有歧义；清理已停止。',
    'Uncertain creation receipts remain; verify remote outcomes before cleanup.': '存在创建结果未知的记录；请先核查远端实际结果再清理。',
    'Stop the bridge with --mode stop before resource cleanup.': '请先通过 --mode stop 停止桥接，再清理资源。',
    'Cleanup read-back still shows an active resource; cleanup stopped.': '清理后回读仍显示资源活动；清理已停止。',
    'Cleanup accepts dry-run/run and connection selectors only; omit setup/lifecycle flags.': '清理仅接受 dry-run/run 与连接选择参数；请移除初始化或生命周期参数。',
    'Cache cleanup is local and rejects connection selectors.': '缓存清理仅在本地执行，不接受连接选择参数。',
    '--yes requires cleanup with --mode run.': '--yes 仅可与清理参数及 --mode run 同用。',
    'Invalid arguments; use --help for supported options.': '参数无效；请使用 --help 查看支持的选项。',
    'Invalid --output-lang; choose chs or en.': '--output-lang 无效；请选择 chs 或 en。',
    'Invalid local JSON; existing data was preserved.': '本地 JSON 无效；原有数据已保留。',
    'Local settings must be a JSON object; existing data was preserved.': '本地设置必须是 JSON 对象；原有数据已保留。',
    'Invalid API Token; no credential value was displayed.': 'API Token 无效；未显示凭据值。',
    'API URL must be an http(s) URL without userinfo, query or fragment.': 'API 地址须为不含用户凭据、query 或 fragment 的 http(s) URL。',
    'Missing requirements; no setup writes started.': '缺少必要信息；尚未开始任何设置写入。',
    'Multica CLI >=0.14.0 is required. Upgrade the CLI or specify --cli-path.': '需要 Multica CLI >=0.14.0。请升级 CLI 或通过 --cli-path 指定可执行文件。',
    'Python 3.9+ is required.': '需要 Python 3.9+。',
    'Lifecycle/opt-in modes reject setup flags; run setup separately.': '生命周期和 opt-in 模式不接受设置参数；请单独运行初始化。',
    'Status/stop/flush accept only local lifecycle settings.': 'status/stop/flush 仅接受本地生命周期设置。',
    'Start flags require explicit --mode run or --mode start.': '启动参数需要显式指定 --mode run 或 --mode start。',
    'StartBridge conflicts with explicit --no-bridge.': '--start-bridge 与 --no-bridge 冲突。',
    'Issue is required for opt-in and supported only by opt-in/dry-run.': 'opt-in 必须指定 --issue；仅 opt-in/dry-run 支持此参数。',
    'Task preview accepts Issue and connection options only; omit setup flags.': '任务预览仅接受 Issue 和连接选项；请移除设置参数。',
    'TeamWorkspace conflicts with explicit --no-bridge.': '--team-workspace 与 --no-bridge 冲突。',
    'Agent intake requires --bridge or a saved bridge choice.': 'Agent 接单需要 --bridge 或已保存的桥接选择。',
    '--intake-runtime requires Agent intake enabled.': '--intake-runtime 需要先启用 Agent 接单。',
    'Agent intake options require setup dry-run/run without cleanup or task flags.': 'Agent 接单参数仅用于不含清理或任务参数的 setup dry-run/run。',
    'Agent intake conflicts with --no-bridge.': 'Agent 接单与 --no-bridge 冲突。',
    '--intake-runtime conflicts with --no-agent-intake.': '--intake-runtime 与 --no-agent-intake 冲突。',
    'Intake assignment read-back failed; partial changes retained.': '接单 Agent 指派回读失败；保留已有进度供恢复。',
    '--apply requires --mode bridge-config.': '--apply 仅用于 --mode bridge-config。',
    'Bridge-config accepts existing-intake and connection options only; no product/route/Project selectors.': 'bridge-config 仅接受现有接单及连接选项，不接受产品仓库、路线或 Project 选择参数。',
    'Bridge-config requires an existing bridge; run initial setup first.': 'bridge-config 需要现有桥接；请先完成初次设置。',
    'Finish pending bridge mappings before changing bridge-config; no resources changed.': '请先完成未处理的桥接映射，再修改接单配置；尚未修改资源。',
    'Selected runtime provider does not match --provider.': '所选运行时的 provider 与 --provider 不匹配；请更换 --runtime 或调整 --provider。',
    'No runtime matches the requested --provider.': '当前工作区没有匹配所选 --provider 的可用运行时；请先准备并授权对应 runtime。',
}

ERRORS.update({
    'Expected a nonzero full UUID.': '需要非零的完整 UUID。',
    'Local settings must remain inside the template repository.': '本地设置必须位于模板库内。',
    'Symlink or junction settings targets are refused.': '本地设置目标不能是符号链接或目录联接。',
    'Local settings target must be a regular file.': '本地设置目标必须是普通文件。',
    'Cannot verify Git-ignore protection for local settings.': '无法验证本地设置的 Git 忽略保护。',
    'Local settings must be Git-ignored and untracked; fix ignore rules first.': '本地设置必须被 Git 忽略且未被跟踪；请先修正忽略规则。',
    'Local settings changed concurrently; retry without resetting existing data.': '本地设置已被并发修改；请重试，勿重置现有数据。',
    'Local settings changed concurrently; no replacement was made.': '本地设置已被并发修改；未替换文件。',
    'Target commands require an explicit workspace UUID.': '目标命令需要显式工作区 UUID。',
    'Malformed discovery list; raw output suppressed.': '发现列表格式无效；原始输出已隐藏。',
    'Invalid setup cache schema; existing selections were not reset.': '初始化缓存结构无效；未重置现有选择。',
    'Invalid cached bridge workspace pair.': '缓存的桥接工作区组合无效。',
    'Invalid local connection setting; existing data was preserved.': '本地连接设置无效；原有数据已保留。',
    'Bridge config is missing; existing state was preserved. Run explicit setup first.': '缺少桥接配置；原有状态已保留。请先显式初始化。',
    'Bridge-config requires an existing single-task bridge.': 'bridge-config 需要现有单任务桥接。',
    'Invalid local bridge status; no service was started.': '本地桥接状态无效；未启动服务。',
    'Malformed daemon status; daemon start was refused.': 'daemon 状态格式无效；未启动 daemon。',
    'Daemon start read-back was not running; outcome remains unverified.': 'daemon 启动后回读未显示运行；结果仍未验证。',
    'API Token/URL missing; use --mode run in a terminal or connection environment variables.': '缺少 API Token 或 URL；请在终端使用 --mode run，或配置连接环境变量。',
    'API Token missing; use --mode run in a terminal or MULTICA_API_TOKEN.': '缺少 API Token；请在终端使用 --mode run，或配置 MULTICA_API_TOKEN。',
    'Workspace identity changed; opt-in stopped.': '工作区身份发生变化；已停止 opt-in。',
    'Current member differs from configured bridge member.': '当前成员与桥接配置成员不同。',
    'Initial task lookup identity mismatch; no task write was attempted.': '初始任务查询身份不匹配；未尝试写入任务。',
    'Bridge routing changed concurrently; opt-in stopped.': '桥接路由被并发修改；已停止 opt-in。',
    'Task status is terminal, unsupported or changed; status was not reset.': '任务已终结、状态不受支持或已改变；未重置状态。',
    'Task belongs to another owner; no task was stolen.': '任务属于其他所有者；未接管任务。',
    'Duplicate opt-in label names; resolve ambiguity manually.': 'opt-in 标签重名；请手动消除歧义。',
    'Opt-in label belongs to another workspace.': 'opt-in 标签属于其他工作区。',
    'Label creation read-back failed; task was not assigned.': '标签创建回读失败；未分配任务。',
    'Task assignment read-back failed; opt-in label was not added.': '任务分配回读失败；未添加 opt-in 标签。',
    'Opt-in label identity changed; later writes stopped.': 'opt-in 标签身份已改变；已停止后续写入。',
    'Task opt-in read-back failed; partial changes retained for safe retry.': '任务 opt-in 回读失败；保留部分变更以便安全重试。',
    'StartBridge requires a saved bridge choice or explicit --bridge.': '--start-bridge 需要已保存的桥接选择或显式 --bridge。',
    'TeamWorkspace requires --bridge or a saved bridge choice.': '--team-workspace 需要 --bridge 或已保存的桥接选择。',
    'Repo must be an existing product directory, not this template library.': '仓库必须是已有产品目录，不能是此模板库。',
    'Product MULTICA.md must be a regular file; no changes were made.': '产品 MULTICA.md 必须是普通文件；未作修改。',
    'Selected workspace read-back mismatch; no setup writes started.': '所选工作区回读不匹配；未开始设置写入。',
    'Team workspace read-back mismatch.': '团队工作区回读不匹配。',
    'Existing bridge route differs; no silent retarget or migration was attempted.': '已有桥接路由不同；未切换目标或迁移。',
    'Current member differs from the saved bridge member.': '当前成员与已保存的桥接成员不同。',
    'Duplicate configured Agent names across selected stems; no setup writes started.': '所选角色的 Agent 配置重名；未开始设置写入。',
    'Bootstrap target workspace mismatch; no setup writes started.': '建队目标工作区不匹配；未开始设置写入。',
    'Required existing setup entry point is missing.': '缺少必需的初始化入口文件。',
    'Required interface setup entry point is missing.': '缺少必需的接口设置入口文件。',
    'Workspace read-back changed after bootstrap; later stages stopped.': '建队后工作区回读已变化；后续阶段已停止。',
    'Required Starter Squad name is ambiguous; interface preview stopped.': '必需 Starter 小队名称有歧义；已停止接口预览。',
    'Supply a concrete value without pending or Markdown control markup.': '请填写具体值，不含待定标记或 Markdown 控制标记。',
    'Layout must be monorepo, frontend, backend, fullstack or other.': '结构须为 monorepo、frontend、backend、fullstack 或 other。',
    'Use a concrete relative draft directory, or N/A with a reason.': '请填写具体相对草稿目录，或含原因的 N/A。',
    'An automation path must be an existing directory, or N/A with a reason.': '自动化路径必须是已有目录，或含原因的 N/A。',
    'A real unit-test command is required for G2; N/A is not sufficient.': 'G2 需要真实单元测试命令；不接受 N/A。',
    'A concrete branch convention is required.': '需要具体的分支约定。',
    'Credentials accept uppercase environment variable names only, never values.': '凭据仅接受大写环境变量名，不接受实际值。',
    'Invalid cached Agent intake choice.': '缓存的 Agent 接单选项无效。',
    'Invalid cached repository URLs; existing selections were preserved.': '缓存的仓库 URL 无效；已保留现有选择。',
    'Bridge is already running; run --mode stop before starting with --foreground.': '桥接已在运行；改用 --foreground 前请先运行 --mode stop。',
    '--foreground requires --start-bridge in --mode run.': '--mode run 中使用 --foreground 必须同时指定 --start-bridge。',
    '--foreground requires starting the bridge.': '--foreground 仅在启动桥接时可用。',
    'Shared intake cleanup binding differs; no resource was archived.': '共享接单 Agent 的绑定与当前配置不符；未归档任何资源。',
    'Project resource identity/workspace mismatch.': 'Project 仓库资源身份或工作区不匹配。',
    'Invalid existing local repository execution mode.': '已有本地仓库资源的执行模式无效。',
    'Invalid Project recovery journal; existing data was preserved.': 'Project 恢复记录格式无效；原有数据已保留。',
    'Project resource recovery differs from selected repositories; reconcile before setup.': 'Project 资源恢复记录与所选仓库不符；请先核对后再设置。',
    'Project title became ambiguous; no creation performed.': 'Project 名称出现重名歧义；未创建新项目。',
    'Project title changed during setup; no resources attached.': '设置过程中 Project 名称已变更；未附加仓库资源。',
    'Invalid refresh receipt; existing files retained.': '配置刷新恢复记录无效；现有文件已保留。',
    'Finish pending executions before refreshing bridge configuration.': '请先完成未处理的桥接任务，再刷新桥接配置。',
    'Fixed execution identity changed; explicit fresh setup required.': '固定执行身份已变更；请使用显式新配置重新初始化。',
    'Expected a relative path contained in the product repo.': '路径必须是产品仓库内的相对路径。',
    'Symbolic links and reparse points are not supported for scanned paths.': '扫描路径不支持符号链接或目录联接。',
    'A scanned path escapes the product repo.': '扫描路径超出了产品仓库范围。',
    'A scanned configuration must be a regular file under 2 MiB.': '被扫描配置文件必须是小于 2 MiB 的普通文件。',
    'A scanned configuration is not valid UTF-8.': '被扫描配置文件不是有效的 UTF-8 文本。',
    'Explicit values must be nonempty, single-line text.': '显式值必须为非空单行文本。',
    'Do not record absolute paths, platform URLs or credential assignments.': '请勿写入本机绝对路径、平台 URL 或凭据赋值。',
    'N/A requires an explicit reason.': 'N/A 必须附带明确原因。',
    'Unsafe configured test directory.': '配置中的测试目录路径不安全。',
    'package.json is not valid JSON.': 'package.json 不是有效的 JSON。',
    'package.json must contain an object and an object-valued scripts field.': 'package.json 必须为 JSON 对象，且 scripts 字段须为对象。',
    'package.json script values must be strings.': 'package.json 中 scripts 的值必须为字符串。',
    'packageManager must be a string.': 'packageManager 字段必须为字符串。',
    'A pytest configuration has invalid INI syntax.': 'pytest 配置文件的 INI 语法无效。',
    'pyproject.toml is not valid TOML.': 'pyproject.toml 不是有效的 TOML。',
    'An explicit automation path must be an existing directory, or N/A with a reason.': '显式自动化路径必须是已有目录，或附带原因的 N/A。',
    'A unit-test command is required for G2; N/A is not sufficient.': 'G2 需要真实单元测试命令；不接受 N/A。',
    'Duplicate standard context definitions; no context changes were made.': '存在重复的标准上下文定义；未修改项目上下文。',
    'Product repo links and reparse points are not supported.': '产品仓库路径不支持符号链接或目录联接。',
    'Repo must be an existing directory.': '仓库路径必须是已存在的目录。',
    'Conflicting standard context representations; no context changes were made.': '标准上下文字段存在冲突定义；未修改项目上下文。',
    'Conflicting API path representations; no context changes were made.': 'API 路径存在冲突定义；未修改项目上下文。',
    'Missing required product context; run setup in a terminal before any setup writes.': '缺少必需的产品上下文；请先在终端完成补齐后再写入。',
    'Product context changed concurrently; no overwrite was attempted.': '产品上下文已被并发修改；未覆盖文件。',
    'The language context template is missing.': '缺少对应语言的上下文模板文件。',
})
for _label, _translated in (('Workspace', '执行工作区'), ('Runtime', '运行时'), ('Team workspace', '团队工作区'), ('Shared intake workspace', '共享接单工作区')):
    ERRORS[_label + ' selector is stale or ambiguous; use an exact name, slug or full UUID.'] = _translated + '选择已失效或有歧义；请使用精确名称、slug 或完整 UUID。'
    ERRORS[_label + ' requires an exact selector for unattended use; query --mode discover and pass the selected target.'] = _translated + '在无头运行时需要精确选择；请用 --mode discover 查询候选并传入所选目标。'
    ERRORS[_label + ' has no available records; configure it separately.'] = _translated + '无可用记录；请另行配置。'
for _kind in ('agent', 'squad'):
    ERRORS['Duplicate target ' + _kind + ' names; no bootstrap or connection-settings writes started.'] = '目标 ' + _kind + ' 重名；未开始建队或连接设置写入。'
for _label in ('Python', 'Native Multica CLI'):
    ERRORS[_label + ' executable not found; supply its explicit path.'] = _label + ' 可执行文件不存在；请显式指定路径。'
