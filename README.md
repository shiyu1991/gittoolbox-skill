# GitToolBox 插件安装 Skill

在 Codex 桌面端的会话右侧使用完整的 **GitToolBox 1.1.0**。安装器会把插件市场和 MCP 服务注册到当前 Codex 用户目录。安装一次，即可在不同的本地 Git 项目中使用。

## 复制给 Codex

```text
请用 $skill-installer 从 https://github.com/shiyu1991/gittoolbox-skill/tree/main/skills/gittoolbox 安装 GitToolBox 安装技能。安装后请读取该技能的 SKILL.md，按说明运行其中的 scripts/install.mjs --check 和 --install，安装并验证完整的 Codex 右侧栏插件。
```

如果已经装好了安装技能，只需再发送一句。

```text
$gittoolbox 请安装完整的 GitToolBox 插件，并检查右侧栏入口。
```

**打开插件**　进入 Codex 桌面端的本地 Git 项目会话，点右侧面板的 **＋ → GitToolBox**。也可以在新会话说「打开 GitToolBox」。如果没有看到入口，先新建会话，必要时等正在运行的任务结束后重启 Codex。

Skill 文件本身不会自动运行安装脚本。安装完成的标志是 Codex 已启用 `gittoolbox@gittoolbox-local`，并注册了 `gittoolbox` MCP 服务。

## 能做什么

- 点击顶部的分支名，搜索本地、远程、最近和收藏的分支。右键分支查看可执行操作。
- 在「日志」中比较分支和提交、查看文件历史与差异，检查待拉取和待推送的内容。
- 在「提交」中选择文件、修改块或行，核对暂存内容并预览提交和推送。
- 在「任务」中管理工作树、定位关联会话、比较修改重叠、预演合并、保存和恢复快照。
- 在「协作」中连接 GitHub 或 GitLab，查看请求、审查和流水线。平台写入仍需要相应账号权限和用户确认。

## 运行条件与权限

- 支持本地插件、MCP Apps 会话侧栏的 Codex 桌面端，以及支持 `codex plugin` 的 Codex CLI。
- Node.js 22.13+ 和 Git 2.37+。部分合并预演功能要求 Git 支持 `merge-tree --write-tree`。插件已经打包，使用时无须 npm install。
- 安装器内置已构建的插件，解包前核对 SHA-256，安装过程不读取项目内容。默认目录为 `~/.codex/gittoolbox-releases/v1.1.0`，设置 CODEX_HOME 时使用该目录。请保留已注册的安装目录。
- 插件可读写本地 Git 仓库。打开面板后默认自动抓取远程记录，可在设置中关闭。工作树关联会读取本地 Codex 会话的目录和标题等元数据。AI 审查等功能需要可用的 Codex 账号，确认发送前请检查内容。
- 已启用的同名插件会保留。发现同名市场指向其他目录、已有文件不匹配或插件被禁用时，安装器不会自动覆盖、删除或重新启用。

## 直接用命令安装

如果只想安装插件，可在终端执行以下命令。它们使用本仓库的公开插件市场，不要求先安装 Skill。已有市场时先检查现有安装，避免重复注册。

```sh
codex plugin marketplace add https://github.com/shiyu1991/gittoolbox-skill.git --ref v1.1.0
codex plugin add gittoolbox@gittoolbox-local
codex plugin list --marketplace gittoolbox-local
```

也可以[下载 ZIP](https://github.com/shiyu1991/gittoolbox-skill/archive/refs/heads/main.zip)，解压后在解压目录运行下面两行。适用于离线安装或曾经安装过旧版只读报告技能的用户。

```sh
node skills/gittoolbox/scripts/install.mjs --check
node skills/gittoolbox/scripts/install.mjs --install
```

只读报告旧版用户如遇到技能目录已存在，请先保留原目录，核对后按需替换安装技能，或直接使用上方插件安装命令。无需改动任何业务仓库。

## 检查与卸载

在 Codex 的插件管理中检查 GitToolBox 是否启用。需要卸载时，先核对市场名称和来源，确认没有其他插件依赖该市场，再执行以下命令。

```sh
codex plugin remove gittoolbox@gittoolbox-local
codex plugin marketplace remove gittoolbox-local
```

卸载插件与移除安装技能是独立操作。用户数据、快照和本地解包目录由本人决定是否保留。

## 发布内容

- [安装技能](skills/gittoolbox/SKILL.md)和[安装器](skills/gittoolbox/scripts/install.mjs)
- [完整插件运行包](plugins/gittoolbox)和[本地市场清单](.agents/plugins/marketplace.json)
- [第三方依赖声明](plugins/gittoolbox/THIRD-PARTY-NOTICES.txt)

公开分发版的版本检查使用本仓库的版本标签。GitToolBox 是独立项目，与其他平台的同名产品没有隶属关系。
