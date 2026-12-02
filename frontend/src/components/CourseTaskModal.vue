<template>
  <div class="overlay" @click.self="$emit('close')">
    <div class="modal">
      <h3>{{ courseOnly ? '添加课程' : (model.id ? '编辑任务' : '添加任务') }}</h3>
      <div v-if="!courseOnly" class="field">
        <label>任务名称</label>
        <input v-model="model.name" placeholder="如：第一次作业 / 课程报告" autofocus />
      </div>
      <div class="field">
        <label>{{ courseOnly ? '课程名称' : '所属课程' }}</label>
        <input v-model="model.course" list="course-list" placeholder="选择或输入课程名" :readonly="lockCourse" />
        <datalist id="course-list">
          <option v-for="c in courses" :key="c" :value="c" />
        </datalist>
      </div>
      <div v-if="!courseOnly" class="row">
        <div class="field">
          <label>截止日期（可选）</label>
          <input type="date" v-model="model.due" />
        </div>
        <div class="field">
          <label>状态</label>
          <select v-model="model.done">
            <option :value="false">未完成</option>
            <option :value="true">已完成</option>
          </select>
        </div>
      </div>
      <div v-if="!courseOnly" class="field">
        <label>备注（可选）</label>
        <input v-model="model.note" placeholder="补充说明" />
      </div>
      <p v-if="localHint" class="hint">{{ localHint }}</p>
      <div class="foot">
        <button v-if="model.id && !courseOnly" class="btn danger" @click="remove">删除</button>
        <span class="spacer"></span>
        <button class="btn" @click="$emit('close')">取消</button>
        <button class="btn primary" @click="save">保存</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref, watch } from 'vue'

const props = defineProps({ event: Object, courses: Array, lockCourse: Boolean, courseOnly: Boolean })
const emit = defineEmits(['close', 'save', 'remove'])

const empty = { id: null, name: '', course: '', due: '', done: false, note: '' }
const model = reactive({ ...empty })
const localHint = ref('')

watch(() => props.event, (e) => {
  Object.assign(model, empty, e || {})
  if (model.done === undefined) model.done = false
  localHint.value = ''
}, { immediate: true })

function save() {
  localHint.value = ''
  if (!model.course.trim()) { localHint.value = '请填写课程名称'; return }
  if (props.courseOnly) { emit('save', { name: model.course.trim() }); return }
  if (!model.name.trim()) { localHint.value = '请填写任务名称'; return }
  const data = {
    name: model.name.trim(), course: model.course.trim(),
    due: model.due, done: !!model.done, note: model.note.trim()
  }
  if (model.id) data.id = model.id
  emit('save', data)
}

function remove() {
  if (!confirm(`删除任务「${model.name}」？`)) return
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