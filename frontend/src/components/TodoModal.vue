<script setup>
import { reactive, computed } from 'vue'
const props = defineProps({ todo: Object, date: String })
const emit = defineEmits(['close', 'save'])
const CATS = ['学业', '竞赛', '科研', '生活', '其他']
const form = reactive({
  title: props.todo?.title || '',
  plan_date: props.todo?.plan_date || props.date || '',
  deadline: props.todo?.deadline || '',
  category: props.todo?.category || '其他',
})
const title = computed(() => props.todo ? '编辑 To-do' : '添加 To-do')
function submit() {
  if (!form.title.trim()) return alert('请填写标题')
  emit('save', { id: props.todo?.id, ...form })
}
</script>

<template>
  <div class="modal-mask" @click.self="emit('close')">
    <div class="modal">
      <h3 class="modal-title">{{ title }}</h3>
      <form @submit.prevent="submit">
        <div class="field">
          <label>标题</label>
          <input v-model="form.title" placeholder="要做什么？" required />
        </div>
        <div class="field-row">
          <div class="field"><label>哪天做（可空）</label><input type="date" v-model="form.plan_date" /></div>
          <div class="field"><label>DDL（可空）</label><input type="date" v-model="form.deadline" /></div>
        </div>
        <div class="field">
          <label>类别</label>
          <select v-model="form.category">
            <option v-for="c in CATS" :key="c" :value="c">{{ c }}</option>
          </select>
        </div>
        <div class="hint">「哪天做」用于点击清单项时在日历里定位高亮该日；两者都可留空。</div>
        <div class="modal-actions">
          <button type="button" class="btn" @click="emit('close')">取消</button>
          <button type="submit" class="btn primary">保存</button>
        </div>
      </form>
    </div>
  </div>
</template>

<style scoped>
.modal-mask { position: fixed; inset: 0; background: rgba(0, 0, 0, .6); display: flex; align-items: center; justify-content: center; z-index: 100; padding: 20px; }
.modal { background: var(--panel); border: 1px solid var(--line); border-radius: var(--radius); padding: 22px; width: 100%; max-width: 400px; max-height: 90vh; overflow-y: auto; }
.modal-title { font-size: 18px; margin-bottom: 16px; }
.field { margin-bottom: 12px; }
.field label { display: block; font-size: 12px; color: var(--muted); margin-bottom: 5px; }
.field input, .field select { width: 100%; padding: 8px 10px; background: var(--bg); border: 1px solid var(--line); border-radius: 8px; color: var(--text); font-size: 14px; }
.field-row { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.hint { font-size: 12px; color: var(--muted); margin-bottom: 14px; line-height: 1.6; }
.modal-actions { display: flex; justify-content: flex-end; gap: 10px; margin-top: 6px; }
</style>
