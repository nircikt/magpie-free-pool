#!/usr/bin/env node
// tools/reset_pool.mjs — 一键解除「整个池看着被限流」的状态。
//
// 做两件事：
//   1) 快照里 status=dead 的记录删掉（下一轮健康检查会重新探测，好模型能回到模型表）；
//   2) 删掉熔断状态文件（~/.magpie-free-pool/breaker-state.json），本地 fail-fast 立刻解除。
//
// 用法：
//   node tools/reset_pool.mjs            # 两个都做
//   node tools/reset_pool.mjs --dry      # 只报告，不落地
//   node tools/reset_pool.mjs --snapshot-only | --breakers-only
//
// 什么时候用：模型表越变越少、agent 一直回 429，但上游其实已经恢复（拿 curl 打一个
// `POST <baseUrl>/chat/completions` 能 200）。正常情况下不用手点：插件对 dead 超过
// 2 小时（REVIVE_AFTER_MS）的记录会自动重新开始，429 也按 retry-after 精确冷却。

import { readFile, writeFile, rename, unlink, mkdir } from 'node:fs/promises'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { dirname, join } from 'node:path'

const here = dirname(fileURLToPath(import.meta.url))
const pkgRoot = join(here, '..')
const { breakerStatePath } = await import(pathToFileURL(join(pkgRoot, 'risk.mjs')).href)

const argv = process.argv.slice(2)
const dry = argv.includes('--dry')
const snapshotOnly = argv.includes('--snapshot-only')
const breakersOnly = argv.includes('--breakers-only')
const positional = argv.find((a) => !a.startsWith('--'))
const snapshotPath = positional || join(pkgRoot, 'free_pool_snapshot.json')

async function resetSnapshot() {
  let raw
  try {
    raw = JSON.parse(await readFile(snapshotPath, 'utf8'))
  } catch (err) {
    console.log(`快照读不了（跳过）：${snapshotPath} — ${err?.message || err}`)
    return
  }
  const models = raw.models ?? {}
  const dead = Object.entries(models).filter(([, m]) => m?.status === 'dead').map(([id]) => id)
  if (!dead.length) {
    console.log('快照里没有 dead 记录，无需重置')
    return
  }
  const bySource = {}
  for (const id of dead) {
    const src = String(id).split('/')[0]
    bySource[src] = (bySource[src] ?? 0) + 1
    delete models[id]
  }
  raw.summary = { ...(raw.summary ?? {}), pool: Object.values(models).filter((m) => m?.status === 'alive' || m?.status === 'suspect').length }
  if (dry) {
    console.log(`[dry] 将删除 ${dead.length} 条 dead 记录：${JSON.stringify(bySource)}`)
    return
  }
  const tmp = `${snapshotPath}.tmp-${process.pid}`
  await mkdir(dirname(snapshotPath), { recursive: true })
  await writeFile(tmp, `${JSON.stringify(raw, null, 2)}\n`, { encoding: 'utf8' })
  await rename(tmp, snapshotPath)
  console.log(`已删除 ${dead.length} 条 dead 记录：${JSON.stringify(bySource)}`)
}

async function resetBreakers() {
  const p = breakerStatePath()
  try {
    if (dry) {
      console.log(`[dry] 将删除熔断状态：${p}`)
      return
    }
    await unlink(p)
    console.log(`已清空熔断状态：${p}`)
  } catch (err) {
    if (err?.code === 'ENOENT') console.log('没有熔断状态文件（本来就没在冷却）')
    else console.log(`熔断状态没删掉：${err?.message || err}`)
  }
}

if (!breakersOnly) await resetSnapshot()
if (!snapshotOnly) await resetBreakers()
console.log('提示：magpie 的模型表要等下一轮 provider.models 钩子（10–20 秒）才刷新。')
