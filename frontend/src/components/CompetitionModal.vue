<template>
  <div class="overlay" @click.self="$emit('close')">
    <div class="modal">
      <h3>{{ model.id ? '编辑竞赛' : '新建竞赛' }}</h3>
      <div class="field">
        <label>比赛名称</label>
        <input v-model="model.name" placeholder="如：百度之星 / CCF-BDCI" autofocus />
      </div>
      <div class="field">
        <label>当前状态</label>
        <select v-model="model.status">
          <option value="">未设置</option>
          <option v-for="s in statuses" :key="s" :value="s">{{ s }}</option>
        </select>
      </div>
      <div class="foot">
        <button class="btn" :disabled="saving" @click="$emit('close')">取消</button>
        <button class="btn primary" :disabled="!model.name || saving" @click="save">{{ saving ? '保存中…' : '保存' }}</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref, watch } from 'vue'

const props = defineProps({ event: Object })
const emit = defineEmits(['close', 'save'])

const statuses = ['已报名', '备赛中', '进行中', '已完成', '已放弃']
const empty = { id: null, name: '', status: '' }
const model = reactive({ ...empty })
const saving = ref(false)

watch(() => props.event, (e) => {
  Object.assign(model, empty, e || {})
  saving.value = false
}, { immediate: true })

function save() {
  saving.value = true
  const data = { name: model.name.trim(), status: model.status }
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
.foot { display: flex; justify-content: flex-end; gap: 10px; margin-top: 8px; }
</style>