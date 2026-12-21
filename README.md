# GitToolBox Skill

在 Codex 里查看 Git 分支、比较提交、找出占用分支的工作树。自带可搜索的离线 HTML 面板，无需安装 GitToolBox 插件、Node.js 或第三方 Python 包。

## 在 Codex 里安装

复制下面一行发给 Codex。

```text
$skill-installer 请安装 https://github.com/shiyu1991/gittoolbox-skill/tree/main/skills/gittoolbox
```

安装完成后，在本地 Git 项目的下一轮对话中输入下面任意一句。如果技能列表尚未刷新，重新打开会话。

```text
$gittoolbox 生成当前仓库的离线分支面板。
$gittoolbox 我还有哪些提交没有推送？先不要联网。
$gittoolbox 对比 main 和当前分支，告诉我两边分别多了哪些提交。
$gittoolbox 哪个工作树占用了这个分支？不要切换。
```

也可以[下载 ZIP](https://github.com/shiyu1991/gittoolbox-skill/archive/refs/heads/main.zip)，解压后仅将 `skills/gittoolbox` 整个目录复制到 `~/.codex/skills/`。如果设置了 `CODEX_HOME`，则复制到它的 `skills` 子目录。最终应有 `skills/gittoolbox/SKILL.md`，保留同级的 `agents`、`scripts` 和 `assets`。

![本地示例仓库的分支、提交和工作树](docs/branches.png)

## 面板使用

- 按 `/` 搜索分支名、提交标题或提交 ID，按 `Esc` 清空。点选分支查看完整引用、上游和检出目录。点击不会切换当前分支。
- “本地独有”和“上游独有”对比当前 HEAD 与本地上次抓取的上游记录。数值显示为横线时请先检查有无上游。想核对服务器时可以明确请 Codex 查询。
- 工作区按暂存、未暂存和未跟踪项分别统计。同一文件可能同时有两种修改，未跟踪目录按一项计。另行提示合并冲突和正在进行的 Git 操作。
- 离线报告是只读快照，保存在本机临时目录。它包含工作树路径、分支和提交信息，请勿直接对外分享。Git 状态变化后重新生成即可。
- 切换、提交、推送等写操作由用户在对话中明确提出，Codex 按项目规则用本机 Git 执行。独立版不安装 MCP 服务。已经安装原版插件的用户也可请求打开其原生侧栏。

## 命令行

基本诊断需要 Git。运行辅助脚本和生成面板还需要 Python 3.9+，建议 Git 2.37+。下面的命令从本仓库根目录运行，Windows 可将 `python3` 换成 `py -3` 或 `python`。

```sh
python3 skills/gittoolbox/scripts/gittoolbox.py --repo "/path/to/project"
python3 skills/gittoolbox/scripts/gittoolbox.py --repo "/path/to/project" --compare main HEAD --html
python3 skills/gittoolbox/scripts/gittoolbox.py --repo "/path/to/project" --json
```

打开 `--html` 输出的本地文件即可。比较时会分别列出两端独有的提交数，文件统计从共同祖先算到目标。重名分支请使用完整的 `refs/heads/...` 或 `refs/remotes/...` 引用。脚本只读本地仓库，不会推送、抓取或启动后台服务。

在本仓库执行 `python3 -m unittest discover -s tests -v` 可验证离线行为。测试使用临时仓库，覆盖空仓库、游离 HEAD、工作树、分支分叉、冲突、混合暂存和报告内容转义。
