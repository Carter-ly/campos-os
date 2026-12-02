<template>
  <div class="overlay" @click.self="$emit('close')">
    <div class="modal">
      <h3>{{ model.id ? '编辑任务' : '新建任务' }}</h3>
      <div class="field">
        <label>任务</label>
        <input v-model="model.title" placeholder="任务名称" />
      </div>
      <div class="row">
        <div class="field">
          <label>板块</label>
          <select v-model="model.board">
            <option value="">未分类</option>
            <option v-for="b in config.boards" :key="b" :value="b">{{ b }}</option>
          </select>
        </div>
        <div class="field">
          <label>类型</label>
          <select v-model="model.type">
            <option value="">未分类</option>
            <option v-for="t in config.types" :key="t" :value="t">{{ t }}</option>
          </select>
        </div>
      </div>
      <div class="row">
        <div class="field">
          <label>状态</label>
          <select v-model="model.status">
            <option v-for="s in config.statuses" :key="s" :value="s">{{ s }}</option>
          </select>
        </div>
        <div class="field">
          <label>优先级</label>
          <select v-model="model.priority">
            <option value="">未设置</option>
            <option v-for="p in config.priorities" :key="p" :value="p">{{ p }}</option>
          </select>
        </div>
      </div>
      <div class="field">
        <label>截止日期</label>
        <input type="date" v-model="model.due" />
      </div>
      <div class="field">
        <label>备注</label>
        <textarea v-model="model.note" rows="3" placeholder="详情 / 备注"></textarea>
      </div>
      <div class="foot">
        <button class="btn" @click="$emit('close')">取消</button>
        <button class="btn primary" :disabled="!model.title" @click="save">保存</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, watch } from 'vue'
const props = defineProps({ task: Object, config: Object })
const emit = defineEmits(['close', 'save'])

const empty = { id: null, title: '', board: '', status: '未开始', priority: '', type: '', due: '', note: '' }
const model = reactive({ ...empty })

watch(() => props.task, (t) => {
  Object.assign(model, empty, t || {})
}, { immediate: true })

function save() {
  const data = { title: model.title, board: model.board, status: model.status,
                 priority: model.priority, type: model.type, due: model.due, note: model.note }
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
  padding: 20px; width: 100%; max-width: 460px; max-height: 90vh; overflow-y: auto;
}
h3 { margin: 0 0 16px; font-size: 18px; }
.row { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.foot { display: flex; justify-content: flex-end; gap: 10px; margin-top: 8px; }
@media (max-width: 480px) { .row { grid-template-columns: 1fr; } }
</style>
