---
name: gittoolbox
description: 安装或检查完整的 GitToolBox Codex 桌面端右侧栏插件，处理安装后没有面板、市场或 MCP 服务未加载。Use for installing or checking the GitToolBox sidebar plugin. 日常 Git 查询和分支操作由插件自带的技能处理。
---

# GitToolBox 插件安装助手

用户仅输入 `$gittoolbox` 或要求安装时，完成下面的安装和验证。用户只问状态、安装方式或原理时只做相应说明或检查。

## 安装

1. 告知用户将向当前 Codex 用户目录注册 `gittoolbox-local` 插件市场和完整的 `gittoolbox` 插件，供本地项目的右侧面板使用。面板有 Git 读写能力，首次可见时默认会抓取仓库的远程记录。不在当前项目复制文件，不切换分支。
2. 使用本技能中 [scripts/install.mjs](scripts/install.mjs) 的绝对路径，不要从当前项目寻找同名脚本。运行 `node "<技能目录>/scripts/install.mjs" --check`。保留当前用户的 CODEX_HOME 和登录状态。需要 Node.js 22.13+、Git 2.37+ 和支持插件的 Codex CLI。缺少依赖时说明具体缺项，未经授权不改系统环境。
3. 已正确启用时直接告知入口。尚未安装且用户要求安装时，继续运行 `node "<技能目录>/scripts/install.mjs" --install`。不用单独下载插件或安装 npm 依赖。脚本会校验随包内容，把插件放进 Codex 用户目录下的 `gittoolbox-releases/v1.1.0`，通过 Codex CLI 注册市场和插件。
4. 核实程序正常退出并报告插件已启用及 MCP 已登记。遇到同名市场、手动禁用、策略拦截或旧插件异常，说明实际状态，先运行 --check 复核。不要覆盖原市场、删除目录、重写 config.toml 或擅自重启用户的应用。

## 使用

- 成功后告诉用户，在 Codex 桌面端打开本地 Git 项目的会话，点击右侧面板的 **＋ → GitToolBox**。若未显示，先新建会话，必要时等现有任务完成后重启 Codex。
- 只有用户还要求打开面板、允许抓取且本轮已提供 `open_gittoolbox` 时，才调用一次该公开工具。工具尚未加载时说明如何刷新。不能把安装成功说成面板已打开。
- 若用户只要求离线检查，不打开可能抓取远程的面板。不要直接访问插件内部工具或索取登录凭据。
