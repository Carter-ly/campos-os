<template>
  <div class="project-board">
    <div v-if="error" class="board-error">{{ error }}</div>
    <div v-if="loading" class="loading">加载中…</div>
    <template v-else>
      <div v-if="projects.length" class="project-grid">
        <article v-for="project in projects" :key="project.id" class="project-card">
          <header class="project-head">
            <div class="project-title">
              <span class="project-kind">{{ labels.project }}</span>
              <h3>{{ project.name }}</h3>
              <span class="project-count">{{ project.items.length }} 个{{ labels.item }}</span>
            </div>
            <div class="project-actions">
              <button class="add-item" :title="`添加${labels.item}`" @click="openItem(project)">＋</button>
              <button class="mini-btn" title="重命名" @click="openRename(project)">✎</button>
              <button class="mini-btn del" title="删除" @click="removeProject(project)">🗑</button>
            </div>
          </header>

          <div class="item-list">
            <div v-for="item in project.items" :key="item.id" class="project-item">
              <div class="item-main">
                <div class="item-name">{{ item.name }}</div>
                <div class="item-meta">
                  <span v-if="item.due" class="item-due">截止 {{ item.due }}</span>
                  <span v-if="item.note" class="item-note">{{ item.note }}</span>
                </div>
              </div>
              <div class="item-actions">
                <select :value="item.status" :aria-label="`${item.name}状态`"
                        @change="setStatus(project, item, $event.target.value)">
                  <option v-for="s in statuses" :key="s" :value="s">{{ s }}</option>
                </select>
                <button class="mini-btn" title="编辑" @click="openItem(project, item)">✎</button>
                <button class="mini-btn del" title="删除" @click="removeItem(project, item)">🗑</button>
              </div>
            </div>
            <button class="empty-add" @click="openItem(project)">＋ 添加{{ labels.item }}</button>
          </div>
        </article>
      </div>
      <div v-else class="project-empty">
        <p>还没有{{ labels.project }}</p>
        <button class="btn primary" @click="openProject">＋ 新建{{ labels.project }}</button>
      </div>
    </template>

    <ProjectModal v-if="modal" :mode="mode" :project="activeProject" :item="activeItem"
                  :labels="labels" :statuses="statuses" :error="modalError" :saving="saving"
                  @close="modal = false" @save="save" />
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { api } from '../api'
import ProjectModal from './ProjectModal.vue'

const props = defineProps({ board: { type: String, required: true } })
const COPY = {
  实习: { project: '公司', item: '岗位', statuses: ['未投递', '已投递', '笔试', '面试', 'Offer', '已结束'] },
  科研: { project: '研究项目', item: '子任务', statuses: ['未开始', '进行中', '已完成'] },
  考证: { project: '认证', item: '子任务', statuses: ['未开始', '进行中', '已完成'] }
}

const projects = ref([])
const loading = ref(false)
const error = ref('')
const modal = ref(false)
const mode = ref('project')
const activeProject = ref(null)
const activeItem = ref(null)
const modalError = ref('')
const saving = ref(false)

const labels = computed(() => COPY[props.board])
const statuses = computed(() => labels.value.statuses)

async function reload() {
  loading.value = true
  error.value = ''
  try {
    projects.value = (await api.projects(props.board)).projects || []
  } catch (e) {
    error.value = '加载失败：' + e.message
  } finally {
    loading.value = false
  }
}

function openProject() {
  mode.value = 'project'
  activeProject.value = null
  activeItem.value = null
  modalError.value = ''
  modal.value = true
}

function openRename(project) {
  mode.value = 'project'
  activeProject.value = project
  activeItem.value = null
  modalError.value = ''
  modal.value = true
}

function openItem(project, item = null) {
  mode.value = 'item'
  activeProject.value = project
  activeItem.value = item
  modalError.value = ''
  modal.value = true
}

async function save(data) {
  if (saving.value) return
  saving.value = true
  modalError.value = ''
  try {
    if (mode.value === 'project') {
      if (activeProject.value) {
        const updated = await api.projectUpdate(activeProject.value.id, data)
        const index = projects.value.findIndex(p => p.id === activeProject.value.id)
        if (index >= 0) projects.value[index] = { ...updated, items: projects.value[index].items }
      } else {
        projects.value.push(await api.projectCreate({ board: props.board, ...data }))
      }
    } else if (activeItem.value) {
      const updated = await api.projectItemUpdate(activeItem.value.id, data)
      const items = activeProject.value.items
      const index = items.findIndex(i => i.id === activeItem.value.id)
      if (index >= 0) items[index] = updated
    } else {
      const created = await api.projectItemCreate(activeProject.value.id, data)
      activeProject.value.items.push(created)
    }
    modal.value = false
  } catch (e) {
    modalError.value = e.message
  } finally {
    saving.value = false
  }
}

async function setStatus(project, item, status) {
  error.value = ''
  try {
    const updated = await api.projectItemUpdate(item.id, { status })
    const index = project.items.findIndex(i => i.id === item.id)
    if (index >= 0) project.items[index] = updated
  } catch (e) {
    error.value = '更新失败：' + e.message
  }
}

async function removeProject(project) {
  if (!confirm(`删除${labels.value.project}「${project.name}」？其下 ${project.items.length} 个${labels.value.item}也会一并删除。`)) return
  try {
    await api.projectRemove(project.id)
    projects.value = projects.value.filter(p => p.id !== project.id)
  } catch (e) {
    error.value = '删除失败：' + e.message
  }
}

async function removeItem(project, item) {
  if (!confirm(`删除${labels.value.item}「${item.name}」？`)) return
  try {
    await api.projectItemRemove(item.id)
    project.items = project.items.filter(i => i.id !== item.id)
  } catch (e) {
    error.value = '删除失败：' + e.message
  }
}

watch(() => props.board, reload, { immediate: true })
defineExpose({ openProject, reload })
</script>

<style scoped>
.project-board { min-width: 0; }
.board-error { color: #ffb4b4; background: rgba(239, 68, 68, .08); border: 1px solid #5b2230; border-radius: 10px; padding: 10px 14px; margin-bottom: 14px; }
.project-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); gap: 16px; align-items: start; }
.project-card { background: var(--panel); border: 1px solid var(--line); border-radius: var(--radius); overflow: hidden; }
.project-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; padding: 15px 16px; background: rgba(27, 37, 71, .55); border-bottom: 1px solid var(--line); }
.project-title { min-width: 0; }
.project-kind { color: var(--accent); font-size: 11px; letter-spacing: .08em; }
h3 { margin: 3px 0 5px; font-size: 17px; overflow-wrap: anywhere; }
.project-count { color: var(--muted); font-size: 12px; }
.project-actions, .item-actions { display: flex; align-items: center; gap: 6px; flex-shrink: 0; }
.add-item { width: 28px; height: 28px; color: var(--accent); background: rgba(45, 212, 191, .1); border: 1px solid rgba(45, 212, 191, .3); font-size: 18px; line-height: 1; }
.item-list { padding: 6px 14px 12px; }
.project-item { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 12px 0; border-bottom: 1px solid rgba(42, 53, 96, .7); }
.item-main { min-width: 0; }
.item-name { font-size: 14px; font-weight: 600; overflow-wrap: anywhere; }
.item-meta { display: flex; flex-direction: column; gap: 3px; margin-top: 5px; color: var(--muted); font-size: 12px; }
.item-note { white-space: pre-wrap; overflow-wrap: anywhere; }
.item-actions select { max-width: 96px; padding: 6px 7px; border-radius: 8px; background: #0d1330; color: var(--text); border: 1px solid var(--line); font-size: 12px; }
.empty-add { width: 100%; margin-top: 8px; padding: 8px; background: transparent; border: 1px dashed var(--line); color: var(--muted); font-size: 13px; }
.empty-add:hover { color: var(--accent); border-color: var(--accent); }
.project-empty { padding: 54px 20px; border: 1px dashed var(--line); border-radius: var(--radius); text-align: center; color: var(--muted); }
.project-empty p { margin: 0 0 16px; }
@media (max-width: 700px) {
  .project-grid { grid-template-columns: 1fr; }
  .project-item { align-items: flex-start; flex-direction: column; }
  .item-actions { width: 100%; }
  .item-actions select { flex: 1; max-width: none; }
}
</style>
