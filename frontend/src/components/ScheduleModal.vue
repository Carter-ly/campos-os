<template>
  <div class="overlay" @click.self="$emit('close')">
    <div class="modal">
      <h3>{{ model.id ? '编辑安排' : '添加安排' }}</h3>
      <div class="field">
        <label>标题</label>
        <input v-model="model.title" placeholder="做什么？" autofocus />
      </div>
      <div class="row">
        <div class="field">
          <label>类别</label>
          <select v-model="model.category">
            <option v-for="c in CATS" :key="c" :value="c">{{ c }}</option>
          </select>
        </div>
        <div class="field">
          <label>从 To-do 清单添加（可选）</label>
          <select v-model="model.todo_id" @change="onPickTodo">
            <option :value="null">不关联</option>
            <option v-for="t in todos" :key="t.id" :value="t.id">{{ t.title }}</option>
          </select>
        </div>
      </div>
      <div class="row">
        <div class="field">
          <label>日期</label>
          <input type="date" v-model="model.date" />
        </div>
      </div>
      <div class="row">
        <div class="field">
          <label>开始</label>
          <input type="time" v-model="model.start" step="300" />
        </div>
        <div class="field">
          <label>结束</label>
          <input type="time" v-model="model.end" step="300" />
        </div>
      </div>
      <p class="hint-ok">不填时间段 = 时间未定，先记在这天</p>
      <div class="field">
        <label>备注（可选）</label>
        <input v-model="model.note" placeholder="补充说明" />
      </div>
      <p v-if="hint || localHint" class="hint">{{ localHint || hint }}</p>
      <div class="foot">
        <button class="btn" :disabled="saving" @click="$emit('close')">取消</button>
        <button class="btn primary" :disabled="saving" @click="save">{{ saving ? '保存中…' : '保存' }}</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref, watch, computed } from 'vue'

const props = defineProps({ event: Object, date: String, todos: { type: Array, default: () => [] } })
const emit = defineEmits(['close', 'save'])

const CATS = ['学业', '竞赛', '科研', '生活', '其他']
const empty = { id: null, title: '', date: '', start: '', end: '', note: '', category: '其他', todo_id: null }
const model = reactive({ ...empty })
const saving = ref(false)
const localHint = ref('')

watch(() => [props.event, props.date], () => {
  Object.assign(model, empty, props.event || {})
  if (!model.date) model.date = props.date || ''
  saving.value = false
  localHint.value = ''
}, { immediate: true })

const invalid = computed(() =>
  (model.start && !model.end) || (!model.start && model.end) ||
  (model.start && model.end && model.end <= model.start)
)
const hint = computed(() => {
  if ((model.start && !model.end) || (!model.start && model.end)) return '开始/结束需成对填写，或都留空'
  if (model.start && model.end && model.end <= model.start) return '结束时间需晚于开始时间'
  return ''
})

function onPickTodo() {
  const t = props.todos.find(x => String(x.id) === String(model.todo_id))
  if (t) {
    if (!model.title.trim()) model.title = t.title
    if (t.category) model.category = t.category
  }
}

function save() {
  localHint.value = ''
  if (!model.title.trim()) { localHint.value = '请填写标题'; return }
  if (!model.date) { localHint.value = '请选择日期'; return }
  if (invalid.value) { localHint.value = hint.value || '时间填写有误'; return }
  saving.value = true
  const data = {
    title: model.title.trim(), date: model.date, start: model.start, end: model.end,
    note: model.note?.trim() || '', category: model.category || '其他',
    todo_id: model.todo_id ? Number(model.todo_id) : null,
  }
  if (model.id) data.id = model.id
  emit('save', data)
}
</script>

<style scoped>
.overlay {
  position: fixed; inset: 0; background: rgba(4, 8, 22, .72);
  display: flex; align-items: center; justify-content: center; padding: 16px; z-index: 50;
}
.modal {
  background: var(--panel); border: 1px solid var(--line); border-radius: 16px;
  padding: 20px; width: 100%; max-width: 420px; max-height: 90vh; overflow-y: auto;
}
h3 { margin: 0 0 16px; font-size: 18px; }
.row { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.foot { display: flex; justify-content: flex-end; gap: 10px; margin-top: 8px; }
.hint { color: var(--red); font-size: 12px; margin: 0 0 4px; }
.hint-ok { color: var(--muted); font-size: 12px; margin: -4px 0 12px; }
@media (max-width: 480px) { .row { grid-template-columns: 1fr; } }
</style>