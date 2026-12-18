<template>
  <div
    v-if="open"
    class="check-backdrop"
    role="presentation"
    @click.self="close"
  >
    <section
      class="check-sheet"
      role="dialog"
      aria-modal="true"
      aria-label="频道问题检测"
    >
      <header class="check-head">
        <div>
          <h2>频道检测</h2>
          <p>检测电台流是否可达，失效台会标红。</p>
        </div>
        <button
          type="button"
          class="check-close"
          aria-label="关闭频道检测"
          @click="close"
        >
          ×
        </button>
      </header>

      <div class="check-actions">
        <button
          type="button"
          class="check-action check-action--primary"
          :disabled="!current || running"
          @click="runCheck(current ? [current] : [], '当前电台')"
        >
          检测当前
        </button>
        <button
          type="button"
          class="check-action"
          :disabled="!favoriteStations.length || running"
          @click="runCheck(favoriteStations, '收藏电台')"
        >
          收藏 {{ favoriteStations.length }}
        </button>
        <button
          type="button"
          class="check-action"
          :disabled="!listStations.length || running"
          @click="runCheck(listStations.slice(0, 100), '当前列表')"
        >
          当前列表
        </button>
        <button
          v-if="running"
          type="button"
          class="check-action check-action--stop"
          @click="stopCheck"
        >
          停止
        </button>
      </div>

      <div
        v-if="running || results.length"
        class="check-summary"
        aria-live="polite"
      >
        <span>{{ scopeLabel }}</span>
        <strong>{{ doneCount }}/{{ totalCount }}</strong>
        <span class="is-ok">通 {{ okCount }}</span>
        <span class="is-warn">受限 {{ warnCount }}</span>
        <span class="is-bad">失效 {{ badCount }}</span>
      </div>
      <div
        v-if="running"
        class="check-progress"
        aria-hidden="true"
      >
        <span :style="{ width: `${progressPercent}%` }" />
      </div>

      <p
        v-if="!results.length && !running"
        class="check-empty"
      >
        {{ current ? `当前：${current.name}` : '先选一个电台，或直接检测收藏/当前列表。' }}
      </p>

      <ul
        v-else
        class="check-results"
      >
        <li
          v-for="item in sortedResults"
          :key="item.key"
          class="check-result"
          :class="`check-result--${item.status}`"
        >
          <span
            class="check-dot"
            aria-hidden="true"
          />
          <button
            type="button"
            class="check-result-main"
            :title="`播放 ${item.name}`"
            @click="playResult(item)"
          >
            <span class="check-name">{{ item.name }}</span>
            <span class="check-detail">{{ item.detail }}</span>
          </button>
          <span class="check-badge">{{ statusText(item.status) }}</span>
        </li>
      </ul>

      <p class="check-note">
        “受限”表示服务器有响应，但浏览器跨域规则不让读取详情，不等于失效。国内台请关 VPN，国外台请开 VPN。
      </p>
    </section>
  </div>
</template>

<script setup>
/**
 * 频道检测工具：HLS 优先读取播放列表；直链用临时 audio 探测。
 * 跨域读不到详情时用 no-cors 探活，避免把 CORS 误报成失效。
 */
import { computed, defineEmits, defineProps, ref, watch } from 'vue'

const props = defineProps({
  open: { type: Boolean, default: false },
  current: { type: Object, default: null },
  isPlaying: { type: Boolean, default: false },
  favoriteStations: { type: Array, default: () => [] },
  listStations: { type: Array, default: () => [] }
})

const emit = defineEmits(['close', 'play'])

const running = ref(false)
const results = ref([])
const scopeLabel = ref('检测结果')
const totalCount = ref(0)
let runToken = 0

const doneCount = computed(() => results.value.filter((r) => r.status !== 'checking').length)
const okCount = computed(() => results.value.filter((r) => r.status === 'ok').length)
const warnCount = computed(() => results.value.filter((r) => r.status === 'warn').length)
const badCount = computed(() => results.value.filter((r) => r.status === 'bad').length)
const progressPercent = computed(() =>
  totalCount.value ? Math.round((doneCount.value / totalCount.value) * 100) : 0
)
const sortedResults = computed(() => {
  const rank = { bad: 0, checking: 1, warn: 2, ok: 3 }
  return [...results.value].sort((a, b) => rank[a.status] - rank[b.status])
})

watch(
  () => props.open,
  (open) => {
    if (open && props.current && !results.value.length) {
      runCheck([props.current], '当前电台')
    }
  }
)

function close () {
  stopCheck()
  emit('close')
}

function stopCheck () {
  runToken += 1
  running.value = false
  results.value = results.value.map((r) =>
    r.status === 'checking'
      ? { ...r, status: 'warn', detail: '已停止检测' }
      : r
  )
}

function statusText (status) {
  return { checking: '检测中', ok: '通', warn: '受限', bad: '失效' }[status] || status
}

function stationUrl (station) {
  return String(station?.url_resolved || station?.url || '').trim()
}

function stationKey (station, index) {
  return station?.stationuuid || stationUrl(station) || `station-${index}`
}

function formatOf (station, url) {
  if (station?.hls === 1 || /\.m3u8(\?|$)/i.test(url)) return 'HLS'
  const codec = String(station?.codec || '').trim().toUpperCase()
  if (codec && codec !== 'UNKNOWN') return codec
  const ext = url.match(/\.(mp3|aac|ogg|opus|flac)(\?|$)/i)
  return ext ? ext[1].toUpperCase() : '音频流'
}

function withTimeout (ms) {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), ms)
  return { controller, done: () => clearTimeout(timer) }
}

async function probeNoCors (url) {
  const { controller, done } = withTimeout(8000)
  try {
    await fetch(url, {
      mode: 'no-cors',
      cache: 'no-store',
      signal: controller.signal
    })
    return true
  } catch {
    return false
  } finally {
    done()
  }
}

async function probeHls (station, url) {
  const started = performance.now()
  const { controller, done } = withTimeout(9000)
  try {
    const res = await fetch(url, {
      mode: 'cors',
      cache: 'no-store',
      signal: controller.signal
    })
    const ms = Math.round(performance.now() - started)
    if (!res.ok) {
      return { status: 'bad', detail: `HTTP ${res.status} · HLS · ${ms}ms` }
    }
    const text = await res.text()
    if (!text.includes('#EXTM3U')) {
      return { status: 'bad', detail: `不是有效播放列表 · HTTP ${res.status} · ${ms}ms` }
    }
    const segments = (text.match(/#EXTINF/g) || []).length
    return {
      status: 'ok',
      detail: `HTTP ${res.status} · HLS${segments ? ` · ${segments} 个分片` : ''} · ${ms}ms`
    }
  } catch {
    const reachable = await probeNoCors(url)
    return reachable
      ? { status: 'warn', detail: '服务器可达 · HLS · 跨域受限，无法读取状态' }
      : { status: 'bad', detail: '连接失败或超时 · HLS' }
  } finally {
    done()
  }
}

function probeAudio (station, url) {
  return new Promise((resolve) => {
    const started = performance.now()
    const audio = new Audio()
    let settled = false
    const finish = (result) => {
      if (settled) return
      settled = true
      clearTimeout(timer)
      audio.removeAttribute('src')
      audio.load()
      resolve(result)
    }
    const timer = setTimeout(async () => {
      const reachable = await probeNoCors(url)
      finish(
        reachable
          ? { status: 'warn', detail: `服务器可达 · ${formatOf(station, url)} · 音频加载超时` }
          : { status: 'bad', detail: `连接失败或超时 · ${formatOf(station, url)}` }
      )
    }, 9000)
    audio.preload = 'metadata'
    audio.muted = true
    audio.addEventListener('loadedmetadata', () => {
      finish({
        status: 'ok',
        detail: `可加载 · ${formatOf(station, url)} · ${Math.round(performance.now() - started)}ms`
      })
    }, { once: true })
    audio.addEventListener('canplay', () => {
      finish({
        status: 'ok',
        detail: `可播放 · ${formatOf(station, url)} · ${Math.round(performance.now() - started)}ms`
      })
    }, { once: true })
    audio.addEventListener('error', async () => {
      const reachable = await probeNoCors(url)
      finish(
        reachable
          ? { status: 'warn', detail: `服务器可达 · ${formatOf(station, url)} · 格式或跨域受限` }
          : { status: 'bad', detail: `连接失败 · ${formatOf(station, url)}` }
      )
    }, { once: true })
    audio.src = url
    audio.load()
  })
}

async function probeStation (station) {
  const url = stationUrl(station)
  if (!url) return { status: 'bad', detail: '没有播放地址' }
  if (
    props.isPlaying &&
    props.current &&
    stationKey(station, 0) === stationKey(props.current, 0)
  ) {
    return { status: 'ok', detail: `正在播放 · ${formatOf(station, url)}` }
  }
  return formatOf(station, url) === 'HLS'
    ? probeHls(station, url)
    : probeAudio(station, url)
}

async function runCheck (stations, label) {
  const list = stations.filter(Boolean)
  if (!list.length || running.value) return
  const token = ++runToken
  scopeLabel.value = label
  totalCount.value = list.length
  running.value = true
  results.value = list.map((station, index) => ({
    key: `${stationKey(station, index)}-${index}`,
    station,
    name: station.name || '未命名电台',
    status: 'checking',
    detail: '正在连接…'
  }))

  let cursor = 0
  async function worker () {
    while (cursor < list.length && token === runToken) {
      const index = cursor++
      const result = await probeStation(list[index])
      if (token !== runToken) return
      results.value.splice(index, 1, { ...results.value[index], ...result })
    }
  }
  await Promise.all(Array.from({ length: Math.min(4, list.length) }, worker))
  if (token === runToken) running.value = false
}

function playResult (item) {
  emit('play', item.station)
  close()
}
</script>

<style>
.check-backdrop {
  position: fixed;
  inset: 0;
  z-index: 90;
  display: flex;
  align-items: flex-end;
  justify-content: center;
  background: rgba(8, 12, 24, 0.48);
  backdrop-filter: blur(3px);
}
.check-sheet {
  width: min(560px, 100%);
  max-height: min(82dvh, 760px);
  overflow: auto;
  padding: 18px 16px calc(16px + env(safe-area-inset-bottom, 0px));
  border: 1px solid var(--border);
  border-bottom: 0;
  border-radius: 22px 22px 0 0;
  background: var(--bg-panel);
  color: var(--text);
  box-shadow: 0 -18px 48px rgba(0, 0, 0, 0.28);
}
.check-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}
.check-head h2 { margin: 0; font-size: 20px; }
.check-head p { margin: 4px 0 0; color: var(--text-muted); font-size: 13px; }
.check-close {
  width: 40px;
  height: 40px;
  flex: 0 0 auto;
  border: 1px solid var(--border);
  border-radius: 50%;
  background: var(--bg-card);
  color: var(--text);
  font-size: 24px;
  line-height: 1;
  cursor: pointer;
}
.check-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 16px 0 12px;
}
.check-action {
  min-height: 42px;
  padding: 0 15px;
  border: 1px solid var(--border);
  border-radius: 999px;
  background: var(--bg-card);
  color: var(--text);
  font-weight: 700;
  cursor: pointer;
}
.check-action:disabled { opacity: 0.42; cursor: not-allowed; }
.check-action--primary {
  border-color: transparent;
  background: linear-gradient(135deg, var(--accent), var(--brand-end));
  color: #fff;
}
.check-action--stop { color: #dc2626; }
.check-summary {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 14px;
  align-items: center;
  font-size: 13px;
  color: var(--text-muted);
}
.check-summary strong { color: var(--text); }
.is-ok { color: #16a34a; }
.is-warn { color: #d97706; }
.is-bad { color: #dc2626; }
.check-progress {
  height: 6px;
  margin-top: 10px;
  overflow: hidden;
  border-radius: 999px;
  background: var(--surface-muted);
}
.check-progress span {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, var(--accent), var(--brand-end));
  transition: width 0.2s ease;
}
.check-empty {
  margin: 22px 0;
  color: var(--text-muted);
  text-align: center;
}
.check-results {
  display: grid;
  gap: 8px;
  margin: 14px 0 0;
  padding: 0;
  list-style: none;
}
.check-result {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 58px;
  padding: 9px 10px;
  border: 1px solid var(--border);
  border-radius: 14px;
  background: var(--bg-card);
}
.check-result--bad { border-color: rgba(220, 38, 38, 0.45); }
.check-dot {
  width: 10px;
  height: 10px;
  flex: 0 0 auto;
  border-radius: 50%;
  background: #94a3b8;
}
.check-result--ok .check-dot { background: #22c55e; }
.check-result--warn .check-dot { background: #f59e0b; }
.check-result--bad .check-dot { background: #ef4444; }
.check-result--checking .check-dot { animation: check-pulse 1s ease-in-out infinite; }
@keyframes check-pulse { 50% { opacity: 0.35; transform: scale(0.78); } }
.check-result-main {
  display: grid;
  flex: 1;
  min-width: 0;
  gap: 2px;
  padding: 0;
  border: 0;
  background: transparent;
  color: inherit;
  text-align: left;
  cursor: pointer;
}
.check-name {
  overflow: hidden;
  font-size: 14px;
  font-weight: 700;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.check-detail { color: var(--text-muted); font-size: 12px; }
.check-badge {
  flex: 0 0 auto;
  padding: 4px 8px;
  border-radius: 999px;
  background: var(--surface-muted);
  color: var(--text-muted);
  font-size: 12px;
  font-weight: 800;
}
.check-result--ok .check-badge { color: #15803d; }
.check-result--warn .check-badge { color: #b45309; }
.check-result--bad .check-badge { color: #dc2626; }
.check-note {
  margin: 14px 2px 0;
  color: var(--text-muted);
  font-size: 12px;
  line-height: 1.55;
}
@media (min-width: 769px) {
  .check-backdrop { align-items: center; padding: 24px; }
  .check-sheet { border-bottom: 1px solid var(--border); border-radius: 22px; }
}
</style>
