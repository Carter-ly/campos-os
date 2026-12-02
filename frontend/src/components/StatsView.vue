<template>
  <div class="stats">
    <div class="stats-head">
      <div class="seg" v-if="admin">
        <button v-for="r in ranges" :key="r.key" :class="{ active: range === r.key }"
                @click="setRange(r.key)">{{ r.label }}</button>
      </div>
      <button class="btn mini" @click="load" :disabled="loading">刷新</button>
    </div>

    <p v-if="error" class="banner">{{ error }}</p>
    <div v-if="loading" class="loading">加载中…</div>

    <template v-else-if="data">
      <!-- 概览卡片 -->
      <div class="cards">
        <template v-if="admin">
          <div class="card"><div class="k">注册用户</div><div class="v">{{ data.totals.users }}</div></div>
          <div class="card"><div class="k">当前在线</div><div class="v accent">{{ data.totals.online }}</div></div>
          <div class="card"><div class="k">区间访问量</div><div class="v">{{ data.totals.visits }}</div></div>
          <div class="card"><div class="k">区间登录次数</div><div class="v">{{ data.totals.logins }}</div></div>
        </template>
        <template v-else>
          <div class="card"><div class="k">我的登录次数</div><div class="v">{{ data.login_count }}</div></div>
          <div class="card"><div class="k">最近登录</div><div class="v small">{{ fmt(data.last_login) || '—' }}</div></div>
          <div class="card"><div class="k">近 30 天访问</div><div class="v">{{ data.total_visits }}</div></div>
        </template>
      </div>

      <!-- 模块访问量 -->
      <section class="panel">
        <h3>{{ admin ? '各模块访问量' : '我的模块访问量' }}
          <span class="hint">{{ admin ? rangeLabel : '近 30 天' }}</span>
        </h3>
        <div v-if="modules.length" class="bars">
          <div v-for="m in modules" :key="m.module" class="bar-row">
            <span class="bar-name">{{ m.module }}</span>
            <div class="bar-track"><div class="bar-fill" :style="{ width: pct(m.count) + '%' }"></div></div>
            <span class="bar-num">{{ m.count }}</span>
          </div>
        </div>
        <p v-else class="empty-mini">还没有访问记录</p>
      </section>

      <!-- 用户统计（仅管理员） -->
      <section v-if="admin" class="panel">
        <h3>用户登录情况</h3>
        <div class="table-wrap">
          <table class="tbl">
            <thead>
              <tr><th>用户</th><th>角色</th><th>登录次数</th><th>最近登录</th></tr>
            </thead>
            <tbody>
              <tr v-for="u in data.users" :key="u.username">
                <td>{{ u.username }}</td>
                <td><span class="pill" :class="{ gold: u.is_admin }">{{ u.is_admin ? '管理员' : '普通用户' }}</span></td>
                <td>{{ u.login_count }}</td>
                <td class="muted">{{ fmt(u.last_login) || '—' }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <!-- 在线（仅管理员） -->
      <section v-if="admin" class="panel">
        <h3>当前在线<span class="hint">最近 5 分钟有活动</span></h3>
        <div v-if="data.online.length" class="chips">
          <span v-for="o in data.online" :key="o.username" class="chip">🟢 {{ o.username }}</span>
        </div>
        <p v-else class="empty-mini">当前没有在线用户</p>
      </section>

      <p v-if="admin" class="privacy">仅展示聚合数据与用户名，不包含任何用户的记录内容。</p>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { api } from '../api'

const props = defineProps({ admin: { type: Boolean, default: false } })

const ranges = [
  { key: 'day', label: '近 24 小时' },
  { key: 'week', label: '近 7 天' },
  { key: 'month', label: '近 30 天' }
]
const range = ref('week')
const data = ref(null)
const loading = ref(false)
const error = ref('')

const rangeLabel = computed(() => ranges.find(r => r.key === range.value)?.label || '')
const modules = computed(() => data.value?.modules || [])
const maxCount = computed(() => Math.max(1, ...modules.value.map(m => m.count)))
const pct = (n) => Math.round((n / maxCount.value) * 100)

function fmt(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return ''
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    data.value = props.admin ? await api.adminStats(range.value) : await api.myStats()
  } catch (e) {
    error.value = '加载失败：' + e.message
  } finally {
    loading.value = false
  }
}

function setRange(key) {
  range.value = key
  load()
}

onMounted(load)
defineExpose({ load })
</script>

<style scoped>
.stats { display: flex; flex-direction: column; gap: 14px; }
.stats-head { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; }
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; }
.card { background: var(--panel); border: 1px solid var(--line); border-radius: var(--radius); padding: 14px 16px; }
.card .k { font-size: 12px; color: var(--muted); }
.card .v { font-size: 26px; font-weight: 700; margin-top: 6px; }
.card .v.small { font-size: 16px; font-weight: 600; }
.card .v.accent { color: var(--accent); }
.panel { background: var(--panel); border: 1px solid var(--line); border-radius: var(--radius); padding: 14px 16px; }
.panel h3 { margin: 0 0 12px; font-size: 15px; display: flex; align-items: center; gap: 8px; }
.hint { font-size: 12px; color: var(--muted); font-weight: 400; }
.bars { display: flex; flex-direction: column; gap: 9px; }
.bar-row { display: flex; align-items: center; gap: 10px; }
.bar-name { flex: 0 0 72px; font-size: 13px; color: var(--muted); }
.bar-track { flex: 1; height: 10px; background: #0d1330; border-radius: 999px; overflow: hidden; }
.bar-fill { height: 100%; background: linear-gradient(90deg, var(--accent), var(--blue)); border-radius: 999px; }
.bar-num { flex: 0 0 42px; text-align: right; font-size: 13px; font-variant-numeric: tabular-nums; }
.table-wrap { overflow-x: auto; }
.tbl { width: 100%; border-collapse: collapse; font-size: 13px; }
.tbl th, .tbl td { text-align: left; padding: 9px 8px; border-bottom: 1px solid var(--line); white-space: nowrap; }
.tbl th { color: var(--muted); font-weight: 500; font-size: 12px; }
.tbl .muted { color: var(--muted); }
.pill.gold { color: var(--gold); border-color: #4a3c12; }
.chips { display: flex; flex-wrap: wrap; gap: 8px; }
.chip { font-size: 13px; background: var(--panel-2); border: 1px solid var(--line); border-radius: 999px; padding: 5px 12px; }
.privacy { font-size: 12px; color: var(--muted); margin: 0; }
.loading { color: var(--muted); font-size: 13px; }
</style>
