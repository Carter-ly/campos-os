<template>
  <div class="card" :class="{ done: task.status === '已完成' }">
    <div class="top">
      <span class="title">{{ task.title }}</span>
      <span class="prio" :style="{ color: prioColor }">{{ task.priority || '' }}</span>
    </div>
    <div class="meta">
      <span class="pill" v-if="task.board">📚 {{ task.board }}</span>
      <span class="pill" v-if="task.type">{{ task.type }}</span>
      <span class="pill due" v-if="task.due" :class="{ overdue: isOverdue }">
        {{ task.due }}{{ isOverdue ? ' · 逾期' : '' }}
      </span>
    </div>
    <div class="note" v-if="task.note">{{ task.note }}</div>
    <div class="actions">
      <select :value="task.status" @change="$emit('set-status', $event.target.value)">
        <option v-for="s in statuses" :key="s" :value="s">{{ s }}</option>
      </select>
      <button class="btn ghost" @click="$emit('edit', task)">编辑</button>
      <button class="btn danger" @click="$emit('remove', task)">删除</button>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
const props = defineProps({ task: Object, statuses: Array })
defineEmits(['edit', 'remove', 'set-status'])

const prioColor = computed(() => {
  const p = props.task.priority || ''
  if (p.includes('高')) return 'var(--red)'
  if (p.includes('中')) return 'var(--amber)'
  if (p.includes('低')) return 'var(--green)'
  return 'var(--muted)'
})
const isOverdue = computed(() => {
  if (!props.task.due || props.task.status === '已完成') return false
  const today = new Date(); today.setHours(0, 0, 0, 0)
  return new Date(props.task.due) < today
})
</script>

<style scoped>
.card {
  background: var(--panel); border: 1px solid var(--line); border-radius: var(--radius);
  padding: 14px; display: flex; flex-direction: column; gap: 8px;
}
.card.done { opacity: .55; }
.card.done .title { text-decoration: line-through; }
.top { display: flex; justify-content: space-between; gap: 8px; align-items: flex-start; }
.title { font-size: 15px; font-weight: 600; line-height: 1.35; word-break: break-word; }
.prio { font-size: 13px; white-space: nowrap; }
.meta { display: flex; flex-wrap: wrap; gap: 6px; }
.pill { font-size: 12px; padding: 3px 9px; border-radius: 999px; background: var(--panel-2); border: 1px solid var(--line); }
.due.overdue { color: #ffb4b4; border-color: #5b2230; }
.note { font-size: 13px; color: var(--muted); line-height: 1.4; }
.actions { display: flex; gap: 8px; align-items: center; margin-top: 2px; }
.actions select {
  flex: 1; padding: 7px 8px; border-radius: 8px; background: #0d1330; color: var(--text);
  border: 1px solid var(--line); font-size: 13px;
}
.actions .btn { padding: 7px 12px; font-size: 13px; }
</style>
