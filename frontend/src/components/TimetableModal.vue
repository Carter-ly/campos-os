<template>
  <div class="overlay" @click.self="$emit('close')">
    <div class="modal">
      <h3>{{ model.id ? '编辑课程' : '添加课程' }}</h3>
      <div class="field">
        <label>课程名称</label>
        <input v-model="model.course" list="timetable-course-list" placeholder="选择已添加的课程" autofocus />
        <datalist id="timetable-course-list">
          <option v-for="c in courses" :key="c" :value="c" />
        </datalist>
      </div>
      <div class="row">
        <div class="field">
          <label>星期</label>
          <select v-model="model.day">
            <option value="">选择</option>
            <option v-for="d in weekdays" :key="d" :value="d">{{ d }}</option>
          </select>
        </div>
        <div class="field">
          <label>地点（可选）</label>
          <input v-model="model.place" placeholder="如：A101" />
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
      <div class="field">
        <label>备注（可选）</label>
        <input v-model="model.note" placeholder="周次/教师等" />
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

const props = defineProps({ event: Object, weekdays: Array, courses: Array })
const emit = defineEmits(['close', 'save', 'remove'])

const empty = { id: null, course: '', day: '', start: '', end: '', place: '', note: '' }
const model = reactive({ ...empty })
const localHint = ref('')

watch(() => props.event, (e) => {
  Object.assign(model, empty, e || {})
  localHint.value = ''
}, { immediate: true })

function save() {
  localHint.value = ''
  if (!model.course.trim()) { localHint.value = '请填写课程名称'; return }
  if (!model.day) { localHint.value = '请选择星期'; return }
  if (!model.start || !model.end) { localHint.value = '请填写开始和结束时间'; return }
  if (model.end <= model.start) { localHint.value = '结束时间需晚于开始'; return }
  const data = {
    course: model.course.trim(), day: model.day, start: model.start,
    end: model.end, place: model.place.trim(), note: model.note.trim()
  }
  if (model.id) data.id = model.id
  emit('save', data)
}

function remove() {
  if (!confirm(`删除课程「${model.course}」？`)) return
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