#!/usr/bin/env node
// 安装已经构建的 GitToolBox 插件。不修改项目、用户的 Git 配置或 Codex 配置文件。
import { spawnSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { existsSync, lstatSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, realpathSync,
  renameSync, writeFileSync } from 'node:fs'
import { homedir } from 'node:os'
import { delimiter, dirname, isAbsolute, join, resolve, relative, sep } from 'node:path'
import { gunzipSync } from 'node:zlib'

const version = '1.1.0'
const digest = 'cc2d46713ede973cd691cf4f6f623a3d74956db056af5a6f41e33a514b209aa2'
const market = 'gittoolbox-local'
const id = 'gittoolbox@' + market
const home = resolve(process.env.CODEX_HOME || join(homedir(), '.codex'))
const destination = join(home, 'gittoolbox-releases', 'v' + version)
const windows = process.platform === 'win32'
const requireOk = (ok, msg) => { if (!ok) throw Error(msg) }

function command(name) {
  if (name === 'codex' && process.env.CODEX_EXE) {
    const cli = process.env.CODEX_EXE
    requireOk(isAbsolute(cli) && existsSync(cli), '请检查 CODEX_EXE 指定的 Codex CLI 绝对路径。')
    return [cli]
  }
  for (const dir of (process.env.PATH || '').split(delimiter).filter(isAbsolute)) {
    const program = join(dir, name + (windows ? '.exe' : ''))
    if (existsSync(program)) return [program]
    if (windows && name === 'codex' && existsSync(join(dir, 'codex.cmd'))) {
      const js = join(dir, 'node_modules', '@openai', 'codex', 'bin', 'codex.js')
      if (existsSync(js)) return [process.execPath, js]
    }
  }
  throw Error('找不到 ' + name + '，请先安装并加入 PATH。')
}

function run([program, ...prefix], ...args) {
  const result = spawnSync(program, [...prefix, ...args], {
    env: { ...process.env, CODEX_HOME: home, GIT_TERMINAL_PROMPT: '0' },
    cwd: homedir(), encoding: 'utf8', windowsHide: true, timeout: 60000, maxBuffer: 8 * 1024 * 1024,
    stdio: ['ignore', 'pipe', 'pipe']
  })
  // 不输出 CLI 的完整响应，其中可能有其他 MCP 服务的环境变量。
  requireOk(!result.error && result.status === 0,
    '执行 ' + args.slice(0, 2).join(' ') + ' 失败。请核对 CLI 版本与本机策略，重新运行 --check 检查状态。')
  return result.stdout.trim()
}

function loadPackage() {
  const bytes = readFileSync(new URL('../assets/gittoolbox.json.gz', import.meta.url))
  requireOk(createHash('sha256').update(bytes).digest('hex') === digest,
    '安装包摘要不匹配，未执行安装。请从官方发布仓库重新下载。')
  const files = JSON.parse(gunzipSync(bytes, { maxOutputLength: 4 * 1024 * 1024 }).toString('utf8'))
  const plugin = JSON.parse(files['plugins/gittoolbox/plugin.json'])
  const catalog = JSON.parse(files['.agents/plugins/marketplace.json'])
  requireOk(plugin.name === 'gittoolbox' && plugin.version === version && catalog.name === market &&
    catalog.plugins.length === 1 && catalog.plugins[0].source.path === './plugins/gittoolbox', '插件清单不匹配。')
  for (const [name, value] of Object.entries(files)) {
    requireOk(typeof value === 'string' &&
      (name === '.agents/plugins/marketplace.json' || name.startsWith('plugins/gittoolbox/')) &&
      name.split('/').every(x => /^[a-z0-9_.-]+$/i.test(x) && x !== '.' && x !== '..'), '安装包路径不合法。')
  }
  return files
}

function matches(root, files) {
  const seen = new Set()
  function visit(dir) {
    requireOk(lstatSync(dir).isDirectory(), '安装目录必须为普通目录。')
    for (const item of readdirSync(dir, { withFileTypes:true })) {
      const path = join(dir, item.name)
      if (item.isDirectory()) visit(path)
      else {
        const name = relative(root, path).split(sep).join('/')
        requireOk(item.isFile() && Object.hasOwn(files, name) && readFileSync(path, 'utf8') === files[name],
          '已有安装文件与发布包不一致，未覆盖。请核对 ' + root)
        seen.add(name)
      }
    }
  }
  visit(root)
  requireOk(seen.size === Object.keys(files).length, '安装文件不完整，未覆盖。请核对 ' + root)
}

function unpack(files) {
  if (!existsSync(destination)) {
    const parent = dirname(destination)
    mkdirSync(parent, { recursive: true })
    const stage = mkdtempSync(join(parent, '.install-'))
    for (const [name, value] of Object.entries(files)) {
      const path = join(stage, name)
      mkdirSync(dirname(path), {recursive:true})
      writeFileSync(path, value, {flag:'wx'})
    }
    matches(stage, files)
    renameSync(stage, destination)
  }
  matches(destination, files)
}

function main() {
  const args = process.argv.slice(2)
  if (args.length !== 1 || !['--check', '--install'].includes(args[0])) {
    console.log('node install.mjs --check     检查依赖、发布包与现有插件')
    console.log('node install.mjs --install   安装完整的 GitToolBox 侧栏插件')
    if (args.length && args[0] !== '--help') process.exitCode = 2
    return
  }
  const [major, minor] = process.versions.node.split('.').map(Number)
  requireOk(major > 22 || (major === 22 && minor >= 13), '需要 Node.js 22.13 或更高版本。')
  const files = loadPackage()
  const git = run(command('git'), '--version')
  const g = /^git version (\d+)\.(\d+)/.exec(git)
  requireOk(g && (+g[1] > 2 || (+g[1] === 2 && +g[2] >= 37)), '需要 Git 2.37 或更高版本。')
  const cli = command('codex')
  const query = (...args) => JSON.parse(run(cli, ...args, '--json'))
  console.log('GitToolBox ' + version + ' · Node ' + process.versions.node + ' · ' + git + ' · ' + run(cli, '--version'))
  const list = () => query('plugin', 'list').installed.find(p => p.pluginId === id)
  const findServer = () => query('mcp', 'list').find(s => s.name === 'gittoolbox')
  const installed = list()
  const source = query('plugin', 'marketplace', 'list').marketplaces.find(m => m.name === market)
  function verify(plugin) {
    requireOk(plugin?.enabled, '插件未启用。请在 Codex 的插件管理中核对，不自动更改已有禁用设置。')
    const mcp = findServer()
    requireOk(mcp?.enabled && mcp.transport?.type === 'stdio' &&
      mcp.transport.args?.some(p => typeof p === 'string' && p.endsWith('server.mjs') && existsSync(p)),
      '插件已登记，但 MCP 服务未就绪。请检查插件状态和 Node.js 路径。')
    console.log('已启用 ' + plugin.pluginId + ' ' + plugin.version + '，MCP 服务已登记。')
    console.log('在 Codex 桌面端打开本地 Git 项目会话，点击右侧面板的「＋」→ GitToolBox。')
    console.log('若当前会话尚未刷新，先新建会话，必要时在任务结束后重启桌面端。')
  }
  if (installed) {
    console.log('保留已安装的版本与市场，未覆盖原配置。')
    return verify(installed)
  }
  requireOk(!findServer(), '已有同名 MCP 服务，未修改。请核对当前 Codex 配置。')
  if (source) {
    requireOk(existsSync(source.root) && existsSync(destination) &&
      realpathSync(source.root) === realpathSync(destination),
      '已注册来自其他目录的同名市场，未替换。请先核对来源。')
  }
  if (existsSync(destination)) matches(destination, files)
  if (args[0] === '--check') {
    console.log('依赖与安装包检查通过，尚未安装插件。目标目录 ' + destination)
    return
  }
  unpack(files)
  if (!source) {
    const added = query('plugin', 'marketplace', 'add', destination)
    requireOk(added.marketplaceName === market && realpathSync(added.installedRoot) === realpathSync(destination),
      '市场路径不匹配，已停止。')
  }
  const result = query('plugin', 'add', id)
  requireOk(result.pluginId === id && result.version === version, '请核实 Codex 返回的安装版本。')
  verify(list())
}

try { main() } catch (e) {
  console.error(e instanceof SyntaxError ? '无法读取配置，请确认 Codex CLI 支持插件与 JSON 输出。' : e.message)
  process.exitCode = 1
}
