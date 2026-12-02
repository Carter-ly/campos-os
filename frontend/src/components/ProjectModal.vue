<template>
  <div class="overlay" @click.self="close">
    <div class="modal">
      <h3>{{ editing ? '编辑' : '新建' }}{{ currentLabel }}</h3>
      <div v-if="mode === 'item'" class="field">
        <label>所属{{ labels.project }}</label>
        <input :value="project?.name" disabled />
      </div>
      <div class="field">
        <label>{{ currentLabel }}名称</label>
        <input v-model="model.name" :placeholder="`请输入${currentLabel}名称`" @keyup.enter="save" />
      </div>
      <template v-if="mode === 'item'">
        <div class="row">
          <div class="field">
            <label>状态</label>
            <select v-model="model.status">
              <option v-for="s in statuses" :key="s" :value="s">{{ s }}</option>
            </select>
          </div>
          <div class="field">
            <label>截止日期</label>
            <input type="date" v-model="model.due" />
          </div>
        </div>
        <div class="field">
          <label>备注</label>
          <textarea v-model="model.note" rows="3" placeholder="详情 / 备注"></textarea>
        </div>
      </template>
      <p v-if="error" class="form-error">{{ error }}</p>
      <div class="foot">
        <button class="btn" @click="close">取消</button>
        <button class="btn primary" :disabled="!model.name.trim() || saving" @click="save">
          {{ saving ? '保存中…' : '保存' }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, reactive, watch } from 'vue'

const props = defineProps({
  mode: String,
  project: Object,
  item: Object,
  labels: Object,
  statuses: Array,
  error: String,
  saving: Boolean
})
const emit = defineEmits(['close', 'save'])
const model = reactive({ name: '', status: '', due: '', note: '' })

const editing = computed(() => props.mode === 'project' ? !!props.project?.id : !!props.item?.id)
const currentLabel = computed(() => props.mode === 'project' ? props.labels.project : props.labels.item)

watch(() => [props.mode, props.project, props.item], () => {
  const source = props.mode === 'project' ? props.project : props.item
  Object.assign(model, {
    name: source?.name || '',
    status: source?.status || props.statuses[0],
    due: source?.due || '',
    note: source?.note || ''
  })
}, { immediate: true })

function close() { if (!props.saving) emit('close') }
function save() {
  if (!model.name.trim() || props.saving) return
  const data = { name: model.name.trim() }
  if (props.mode === 'item') Object.assign(data, { status: model.status, due: model.due, note: model.note })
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
  padding: 20px; width: 100%; max-width: 460px; max-height: 90vh; overflow-y: auto;
}
h3 { margin: 0 0 16px; font-size: 18px; }
.row { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.field input:disabled { color: var(--muted); cursor: default; }
.form-error { color: #ffb4b4; font-size: 13px; margin: 0 0 12px; }
.foot { display: flex; justify-content: flex-end; gap: 10px; margin-top: 8px; }
@media (max-width: 480px) { .row { grid-template-columns: 1fr; } }
</style>
