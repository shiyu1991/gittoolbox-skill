// 同一份预构建插件同时用于原生 Git 市场和可离线安装的 Codex Skill。
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { gzipSync } from 'node:zlib'
import { createHash } from 'node:crypto'
import { fileURLToPath } from 'node:url'
import { resolve, dirname } from 'node:path'

const root = fileURLToPath(new URL('../', import.meta.url))
const files = [
  '.agents/plugins/marketplace.json',
  ...['server.mjs', 'sequence.mjs', 'mcp.json', 'plugin.json', 'panel.html', 'mark.svg',
      'skills/gittoolbox/SKILL.md', 'skills/gittoolbox/agents/openai.yaml',
      'THIRD-PARTY-NOTICES.txt'].map(file => 'plugins/gittoolbox/' + file),
]
const contents = Object.fromEntries(files.map(name => [name, readFileSync(resolve(root, name), 'utf8')]))
const version = JSON.parse(contents['plugins/gittoolbox/plugin.json']).version
const bytes = gzipSync(JSON.stringify(contents), {level: 9})
const dest = resolve(root, 'skills/gittoolbox/assets/gittoolbox.json.gz')
mkdirSync(dirname(dest), {recursive:true})
writeFileSync(dest, bytes)
console.log(version, createHash('sha256').update(bytes).digest('hex'))
