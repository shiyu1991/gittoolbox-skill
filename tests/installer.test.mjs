import test from 'node:test'
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { existsSync, readFileSync, writeFileSync, mkdirSync, mkdtempSync, rmSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = fileURLToPath(new URL('../', import.meta.url))
const skill = join(root, 'skills/gittoolbox')
const bundle = 'assets/gittoolbox.json.gz'
const temp = join(root, 'test-results')
mkdirSync(temp, { recursive: true })

function fixture(t) {
  const dir = mkdtempSync(join(temp, 'skill-'))
  t.after(() => rmSync(dir, { recursive: true, force: true, maxRetries: 3 }))
  const home = join(dir, '空白 Codex')
  const installedSkill = join(home, 'skills/gittoolbox')
  for (const name of ['SKILL.md','agents/openai.yaml','scripts/install.mjs',bundle]) {
    const file = join(installedSkill, name)
    mkdirSync(dirname(file), {recursive:true})
    writeFileSync(file, readFileSync(join(skill,name)))
  }
  function run(op, ok = true) {
    const res = spawnSync(process.execPath, [join(installedSkill, 'scripts/install.mjs'), op], {
      env: { ...process.env, CODEX_HOME: home, GIT_ALLOW_PROTOCOL: 'file', CODEX_DISABLE_TELEMETRY:'1',
             OPENAI_API_KEY:'', CODEX_API_KEY:'', GH_TOKEN:'', GITHUB_TOKEN:'' },
      cwd: dir, windowsHide: true, encoding: 'utf8', timeout: 90000
    })
    assert.equal(res.status, ok ? 0 : 1, res.stderr || res.stdout)
    return res.stdout + res.stderr
  }
  return { home, installedSkill, run, release: join(home, 'gittoolbox-releases/v1.1.0') }
}

test('随技能提供的内容与公开市场一致，包含完整面板和依赖声明', () => {
  const files = JSON.parse(gunzipSync(readFileSync(join(skill, bundle))))
  for (const [name, text] of Object.entries(files))
    assert.equal(createHash('sha256').update(text).digest('hex'),
      createHash('sha256').update(readFileSync(join(root, name))).digest('hex'), name)
  for (const name of ['panel.html','server.mjs','sequence.mjs','THIRD-PARTY-NOTICES.txt',
                       'skills/gittoolbox/SKILL.md','mcp.json','plugin.json'])
    assert.ok(files['plugins/gittoolbox/' + name])
})

test('重新运行不会替换已启用的插件，移除安装技能后插件仍可用', t => {
  const { home, run, release, installedSkill } = fixture(t)
  run('--check')
  assert.ok(!existsSync(release))
  run('--install')
  const config = join(home, 'config.toml')
  const before = readFileSync(config, 'utf8')
  assert.ok(existsSync(join(release,'plugins/gittoolbox/server.mjs')))
  assert.ok(existsSync(join(home,'plugins/cache/gittoolbox-local/gittoolbox/1.1.0/panel.html')))
  run('--install')
  assert.equal(readFileSync(config, 'utf8'), before)
  rmSync(installedSkill, { recursive: true })
  assert.ok(existsSync(join(release, '.agents/plugins/marketplace.json')))
  assert.ok(existsSync(join(home,'plugins/cache/gittoolbox-local/gittoolbox/1.1.0/mcp.json')))
})

test('拒绝有损安装包，不注册插件', t => {
  const { installedSkill, run, release } = fixture(t)
  writeFileSync(join(installedSkill, bundle), 'broken')
  assert.match(run('--install', false), /摘要不匹配/)
  assert.ok(!existsSync(release))
})

test('同名目录已有其他内容时保留原文件', t => {
  const { run, release } = fixture(t)
  mkdirSync(release, { recursive: true })
  const marker = join(release, 'original.txt')
  writeFileSync(marker, 'keep')
  assert.match(run('--install', false), /未覆盖/)
  assert.equal(readFileSync(marker,'utf8'), 'keep')
  assert.ok(!existsSync(join(release,'plugins')))
})
