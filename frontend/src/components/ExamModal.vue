<template>
  <div class="overlay" @click.self="$emit('close')">
    <div class="modal">
      <h3>{{ model.id ? '编辑考核' : '添加考核' }}</h3>
      <div class="field">
        <label>所属课程</label>
        <select v-model="model.course" autofocus>
          <option value="" disabled>请选择课程</option>
          <option v-for="c in courses" :key="c" :value="c">{{ c }}</option>
        </select>
      </div>
      <div class="field">
        <label>考核名称</label>
        <input v-model="model.name" placeholder="如：期中考试 / 期末报告 / 答辩" />
      </div>
      <div class="row">
        <div class="field">
          <label>类型</label>
          <select v-model="model.type">
            <option value="">选择</option>
            <option v-for="t in types" :key="t" :value="t">{{ t }}</option>
          </select>
        </div>
        <div class="field">
          <label>日期</label>
          <input type="date" v-model="model.date" />
        </div>
      </div>
      <div class="field">
        <label>备注（可选）</label>
        <input v-model="model.note" placeholder="地点/范围等" />
      </div>
      <p v-if="localHint" class="hint">{{ localHint }}</p>
      <div class="foot">
        <button v-if="model.id" class="btn danger" @click="remove">删除</button>
        <span class="spacer"></span>
        <button class="btn" @click="$emit('close')">取消</button>
        <button class="btn primary" @click="save">保存</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref, watch } from 'vue'

const props = defineProps({ event: Object, courses: Array, types: Array })
const emit = defineEmits(['close', 'save', 'remove'])

const empty = { id: null, name: '', course: '', type: '', date: '', note: '' }
const model = reactive({ ...empty })
const localHint = ref('')

watch(() => props.event, (e) => {
  Object.assign(model, empty, e || {})
  localHint.value = ''
}, { immediate: true })

function save() {
  localHint.value = ''
  if (!model.course.trim()) { localHint.value = '请先选择所属课程'; return }
  if (!model.name.trim()) { localHint.value = '请填写考核名称'; return }
  if (!model.date) { localHint.value = '请选择考核日期'; return }
  const data = {
    name: model.name.trim(), course: model.course.trim(),
    type: model.type, date: model.date, note: model.note.trim()
  }
  if (model.id) data.id = model.id
  emit('save', data)
}

function remove() {
  if (!confirm(`删除考核「${model.name}」？`)) return
  emit('remove', { id: model.id })
}
</script>

<style scoped>
.overlay { position: fixed; inset: 0; background: rgba(4, 8, 22, .72); display: flex; align-items: center; justify-content: center; padding: 16px; z-index: 50; }
.modal { background: var(--panel); border: 1px solid var(--line); border-radius: 16px; padding: 20px; width: 100%; max-width: 420px; max-height: 90vh; overflow-y: auto; }
h3 { margin: 0 0 16px; font-size: 18px; }
.row { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.foot { display: flex; justify-content: flex-end; align-items: center; gap: 10px; margin-top: 8px; }
.spacer { flex: 1; }
.btn.danger { border-color: #5b2230; color: var(--red); }
.btn.danger:hover { background: rgba(239, 68, 68, .12); }
.hint { color: var(--red); font-size: 12px; margin: 0 0 4px; }
@media (max-width: 460px) { .row { grid-template-columns: 1fr; } }
</style>