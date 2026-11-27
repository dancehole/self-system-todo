<template>
  <div class="archive-page">
    <header class="page-head">
      <div class="head-left">
        <h1 class="page-title">归档</h1>
        <span class="range-text">共 {{ total }} 个任务</span>
      </div>
      <div class="head-right">
        <el-input
          v-model="keyword"
          placeholder="搜索归档任务"
          clearable
          size="small"
          class="search-input"
          @keyup.enter="load"
          @clear="load"
        />
        <el-button size="small" @click="load">搜索</el-button>
      </div>
    </header>

    <div class="archive-list" v-loading="loading">
      <div v-if="!tasks.length" class="empty-state">
        <div class="empty-icon">🗄️</div>
        <p>还没有归档任务</p>
      </div>

      <div
        v-for="task in tasks"
        :key="task.id"
        class="archive-row"
        @click="openTask(task)"
      >
        <span class="priority-dot" :class="task.priority.toLowerCase()"></span>
        <div class="row-main">
          <div class="row-title">{{ task.title }}</div>
          <div class="row-meta">
            <span class="row-chip">归档于 {{ formatDate(task.archived_at) }}</span>
            <span v-if="task.planned_time" class="row-time">
              计划 {{ formatDate(task.planned_time) }}
            </span>
            <span v-for="tag in task.tags" :key="tag.id" class="row-tag">#{{ tag.tag_name }}</span>
          </div>
        </div>
        <div class="row-actions" @click.stop>
          <el-button size="small" @click="restore(task)">恢复</el-button>
          <el-button size="small" type="danger" plain @click="remove(task)">删除</el-button>
        </div>
      </div>
    </div>

    <el-drawer
      v-model="editorVisible"
      :with-header="false"
      size="460px"
      destroy-on-close
      :before-close="handleEditorBeforeClose"
    >
      <TaskEditor
        ref="taskEditorRef"
        :task="editingTask"
        :lists="lists"
        :default-date="today"
        :default-list-id="null"
        @saved="onSaved"
        @close="editorVisible = false"
        @deleted="onDeleted"
        @archived="onArchived"
        @restore-task="editingTask = $event"
      />
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import dayjs from 'dayjs'
import { taskApi, listApi } from '../utils/api'
import TaskEditor from '../components/TaskEditor.vue'

const loading = ref(false)
const tasks = ref([])
const total = ref(0)
const keyword = ref('')
const lists = ref([])
const today = dayjs().format('YYYY-MM-DD')

const editorVisible = ref(false)
const taskEditorRef = ref(null)

async function handleEditorBeforeClose(done) {
  const editor = taskEditorRef.value
  if (!editor) { done(); return }
  if (!editor.dirty) { done(); return }
  try {
    await editor.tryClose()
    done()
  } catch {
    // 用户取消弹框，不关闭
  }
}

const editingTask = ref(null)

async function load() {
  loading.value = true
  try {
    const res = await taskApi.getArchived({
      keyword: keyword.value || undefined,
      page_size: 300
    })
    tasks.value = res.tasks
    total.value = res.total
  } catch (e) {
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

async function loadLists() {
  try {
    lists.value = await listApi.list()
  } catch (e) {
    // 忽略
  }
}

function formatDate(value) {
  return value ? dayjs(value).format('YYYY-MM-DD') : '-'
}

function openTask(task) {
  editingTask.value = task
  editorVisible.value = true
}

async function restore(task) {
  try {
    await taskApi.unarchive(task.id)
    ElMessage.success('已恢复')
    load()
  } catch (e) {
    ElMessage.error('恢复失败')
  }
}

async function remove(task) {
  try {
    await ElMessageBox.confirm('删除后无法恢复，确定永久删除？', '删除任务', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await taskApi.deleteTask(task.id)
    ElMessage.success('已删除')
    load()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('删除失败')
  }
}

function onSaved() {
  load()
}

function onDeleted() {
  editorVisible.value = false
  load()
}

function onArchived() {
  editorVisible.value = false
  load()
}

onMounted(() => {
  loadLists()
  load()
})
</script>

<style scoped>
.archive-page {
  max-width: 1000px;
  margin: 0 auto;
  padding: 20px 24px 28px;
}

.page-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.head-left {
  display: flex;
  align-items: baseline;
  gap: 12px;
}

.page-title {
  margin: 0;
  font-size: 22px;
  font-weight: 600;
}

.range-text {
  font-size: 13px;
  color: var(--text-secondary);
}

.head-right {
  display: flex;
  gap: 8px;
}

.search-input {
  width: 220px;
}

.archive-list {
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 10px;
  padding: 6px;
  min-height: 240px;
}

.archive-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 10px;
  border-bottom: 1px solid var(--border-light);
  cursor: pointer;
}

.archive-row:last-child {
  border-bottom: none;
}

.archive-row:hover {
  background: var(--bg-subtle);
}

.row-main {
  flex: 1;
  min-width: 0;
}

.row-title {
  font-size: 14px;
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.row-meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 3px;
  font-size: 12px;
  color: var(--text-secondary);
}

.row-chip {
  background: var(--bg-hover);
  border-radius: 4px;
  padding: 1px 6px;
  font-size: 11px;
}

.row-time {
  color: var(--text-secondary);
}

.row-tag {
  color: var(--primary-color);
  font-size: 11px;
}

.row-actions {
  display: flex;
  gap: 6px;
}

.empty-state {
  text-align: center;
  padding: 56px 0;
  color: var(--text-secondary);
}

.empty-icon {
  font-size: 32px;
  margin-bottom: 8px;
}

.empty-state p {
  margin: 0;
  font-size: 13px;
}

@media (max-width: 768px) {
  .archive-page {
    padding: 14px 12px;
  }

  .page-head {
    flex-wrap: wrap;
    gap: 8px;
  }

  .search-input {
    width: 160px;
  }
}
</style>
