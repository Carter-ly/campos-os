<template>
  <div class="overlay" @click.self="$emit('close')">
    <div class="modal">
      <h3>{{ model.id ? '编辑比赛阶段' : '添加比赛阶段' }}</h3>
      <div class="field">
        <label>竞赛</label>
        <select v-model="model.comp_id">
          <option v-for="c in competitions" :key="c.id" :value="c.id">{{ c.name }}</option>
        </select>
      </div>
      <div class="row">
        <div class="field">
          <label>阶段</label>
          <select v-model="model.stage">
            <option value="">选择阶段</option>
            <option v-for="s in stages" :key="s" :value="s">{{ s }}</option>
          </select>
        </div>
        <div class="field">
          <label>日期</label>
          <input type="date" v-model="model.date" />
        </div>
      </div>
      <div class="row">
        <div class="field">
          <label>阶段状态</label>
          <select v-model="model.status">
            <option v-for="s in statuses" :key="s" :value="s">{{ s }}</option>
          </select>
        </div>
        <div class="field">
          <label>名称/备注（可选）</label>
          <input v-model="model.name" placeholder="如：提交作品 / 出成绩" />
        </div>
      </div>
      <div class="foot">
        <button v-if="model.id" class="btn danger" @click="remove">删除</button>
        <span class="spacer"></span>
        <button class="btn" @click="$emit('close')">取消</button>
        <button class="btn primary" :disabled="!model.comp_id || !model.stage" @click="save">保存</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, watch } from 'vue'

const props = defineProps({ event: Object, competitions: Array, date: String })
const emit = defineEmits(['close', 'save', 'remove'])

const stages = ['校赛', '市赛', '省赛', '区域赛', '国赛', '初赛', '复赛', '决赛', '答辩', '报名开始', '报名截止', '其他']
const statuses = ['未开始', '进行中', '已完成', '已放弃']
const empty = { id: null, comp_id: '', stage: '', date: '', name: '', status: '未开始' }
const model = reactive({ ...empty })

watch(() => [props.event, props.date], () => {
  Object.assign(model, empty, props.event || {})
  if (!model.date && props.date) model.date = props.date
}, { immediate: true })

function save() {
  const data = {
    comp_id: model.comp_id, stage: model.stage, date: model.date,
    name: model.name.trim() || model.stage, status: model.status
  }
  if (model.id) data.id = model.id
  emit('save', data)
}

function remove() {
  if (!confirm(`删除时间点「${model.name || model.stage}」？`)) return
  emit('remove', { id: model.id, comp_id: model.comp_id, name: model.name, stage: model.stage })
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
.foot { display: flex; justify-content: flex-end; align-items: center; gap: 10px; margin-top: 8px; }
.spacer { flex: 1; }
.btn.danger { border-color: #5b2230; color: var(--red); }
.btn.danger:hover { background: rgba(239, 68, 68, .12); }
@media (max-width: 460px) { .row { grid-template-columns: 1fr; } }
</style>