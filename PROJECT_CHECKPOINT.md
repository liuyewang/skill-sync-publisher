# Skill Sync Publisher 项目主记录

> 复核日期：2026-12-12（Asia/Singapore）
> 适用范围：`skill-sync-publisher` 仓库

## 目标与边界

维护一个可恢复的 skill 多平台同步工具。GitHub 是唯一源仓库；支持
Awesome Codex Plugins、HOL Registry、skills.sh、SkillsMP、LobeHub、ClawHub
和 Cursor Directory。项目不自动保存凭据，不把人工登记误报为发布成功，
也不包含 OpenAI 官方平台同步。

本记录是本项目“自动进化”检查的主记录。规则入口是
[AGENTS.md](AGENTS.md)，平台细节仍以
`README.md`、`references/` 和实现为准。

## 当前实物与机制

- 工作目录为仓库根目录。
- Git：`main`，远端 `git@github.com:liuyewang/skill-sync-publisher.git`
- 当前已知未跟踪文件：`.DS_Store`；属于本机临时文件，不纳入项目提交。
- canonical skill：`skills/skill-sync-publisher/`
- 根目录 `SKILL.md` 与 `agents/openai.yaml` 是生成镜像，由
  `./bin/skill-sync layout --write` 更新，并由 `layout --check` 验证。
- 自动检查：GitHub Actions 在 `main/master` push 或 pull request 时运行镜像
  检查、单元测试和 HOL scanner。
- 未发现项目级 cron、watcher 或常驻后台任务。

## 本轮检查与结论

触发原因：用户要求将项目纳入符合实际情况的“自动进化模式”。

检查结果：

1. 已读取项目规则和 README；原有规则只有同步流程，没有自动进化闭环。
2. 已核对 Git、工作流和项目文件；没有发现既有主记录，因此建立本记录。
3. 已读取 `agent-workflow-maintenance`；按其要求区分规则、状态和受管记忆，未修改全局记忆或插件缓存。
4. 现有 GitHub Actions 是事件触发的验证机制，不是定时任务；本轮不新增调度或常驻进程。

最小调整：

- 在 `AGENTS.md` 增加项目自动进化规则、触发点、授权边界和实际自动机制。
- 在 `README.md` 增加规则与主记录入口。
- 新建本文件作为单一项目主记录。

## 后续触发与动作

| 触发 | 自动动作 | 仍需明确授权 |
|---|---|---|
| 新会话接续 | 读取本记录、规则、Git 和必要外部回执，比较实际与记录 | 外部写入、发布、合并、付费 |
| 新需求或用户纠正 | 记录决定，执行检查→诊断→最小调整→验证→复审 | 改变平台、账号、数据范围 |
| 代码/配置/依赖/数据变化 | 更新受影响规则、测试或状态；验证契约 | 使用真实数据或新增依赖 |
| 故障修复、测试或发布复验 | 记录直接原因、根因、修复、回归证据和恢复办法 | 凭据轮换、第三方提交、合并 |
| GitHub push/PR | Actions 自动运行镜像、单测和 scanner | Actions 不自动发布平台内容 |
| `skill-sync` CLI 调用 | 按已保存平台选择执行 preflight、dry-run 或同步 | 首次平台选择、登录确认、GitHub push 等确认门禁 |

## 验证、遗留与下一步

本轮验证结果（2026-12-06）：

- `./bin/skill-sync layout --check` 通过，canonical 与根目录镜像一致。
- `python3 -m unittest discover -s tests -v` 通过，13/13 项通过。
- `git diff --check` 通过；工作流检查命令可运行且无输出错误。
- 当前分支为 `main`，相对 `origin/main` 为 0 ahead / 0 behind；本轮规则与记录尚未提交。

已知遗留：

- `.DS_Store` 未跟踪，保留在本机，不提交；如需统一清理，另行授权后处理。
- 目录型平台和 HOL 的外部状态仍遵循既有认证/人工登记门禁，不因本机制自动改变。
- 下次接续先检查本记录、`git status --short --untracked-files=all`、镜像一致性、单元测试和必要的线上回执。

## 恢复办法

- 规则误改：依据 Git 中本文件和 `AGENTS.md` 的上一版恢复，并重新运行镜像检查和测试。
- 记录误改：以最近一次已验证提交中的本文件为基线，保留实际 Git/平台回执，不凭记忆覆盖。
- 同步中断：使用 `./bin/skill-sync status <skill-dir> --refresh` 和
  `./bin/skill-sync sync <skill-dir> --resume`，不重复提交已完成的平台。

## 2026-12-12 自动进化复核

触发原因：用户要求按“土豆姐提示词”对技能同步流程做一次有证据的实际改造，重点检查重复同步、部分失败、目标限制和私有文件排除。

复核发现并修复：

1. 仓库根目录作为 skill 目标时，GitHub 适配器原先会暂存整个目录；现在按 preflight 生成的 `gitFiles` 清单暂存，避免把排除文件带入提交。
2. `.DS_Store` 原先会进入 skill 文件清单和 source hash；现在作为本机临时元数据排除，并通过 `excludedFiles` 可见地记录。
3. `scripts.sync` 原先只能作为脚本直接运行，模块化导入会失败；现在同时支持包导入和 CLI 直接运行。

脱敏临时目录验证：

- `.DS_Store` 不进入 `files`，加入前后 source hash 不变。
- 重复 source hash 不调用平台适配器。
- 第一个平台成功、第二个平台失败时，成功状态立即保留，失败平台记录 `failureClass`。
- 未知平台返回退出码 2，且不写状态文件。
- 没有调用真实发布、登录、浏览器或外部平台。

验证结果：18/18 项单元测试通过；镜像检查通过；代码格式差异检查通过。测试曾先因本机临时目录不可写而失败，改用受管 `/private/tmp` 后通过；该环境限制不属于业务缺陷。

恢复办法：本轮代码与测试改动可通过 Git 回退到本记录上一份已验证提交；不需要恢复用户状态文件或平台远端状态。

## 2026-12-12 主分支同步

用户确认推送到 GitHub main。两笔本地改动已在 main，合并整理时移除本机路径。
本地 18 项测试、镜像和差异检查通过。以远端 main 和对应 Actions 运行结果复核。
如需撤回，针对本次合并整理后的提交执行 git revert，保留后续改动。
