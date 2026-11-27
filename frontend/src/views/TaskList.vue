<template>
  <div class="list-page">
    <header class="page-head">
      <div class="head-left">
        <h1 class="page-title">全部任务</h1>
        <span class="range-text">已加载 {{ tasks.length }} / 共 {{ total }} 个</span>
      </div>
      <el-button type="primary" size="small" @click="openCreate">
        <el-icon><Plus /></el-icon>
        新建任务
      </el-button>
    </header>

    <div class="filters">
      <el-input
        v-model="filters.keyword"
        placeholder="搜索标题或正文"
        clearable
        size="small"
        class="filter-search"
        @keyup.enter="flushSearch"
        @clear="flushSearch"
      />
      <el-select
        v-model="filters.status"
        placeholder="状态"
        clearable
        size="small"
        class="filter-select"
        @change="reload"
      >
        <el-option v-for="s in statusOptions" :key="s" :label="s" :value="s" />
      </el-select>
      <el-select
        v-model="filters.priority"
        placeholder="优先级"
        clearable
        size="small"
        class="filter-select"
        @change="reload"
      >
        <el-option v-for="p in ['P0', 'P1', 'P2', 'P3']" :key="p" :label="p" :value="p" />
      </el-select>
      <el-select
        v-model="filters.list_id"
        placeholder="清单"
        clearable
        size="small"
        class="filter-select wide"
        @change="reload"
      >
        <el-option v-for="item in lists" :key="item.id" :label="item.name" :value="item.id" />
      </el-select>
      <el-select v-model="filters.sort_by" size="small" class="filter-select wide" @change="reload">
        <el-option label="计划时间" value="planned_time" />
        <el-option label="优先级" value="priority" />
        <el-option label="创建时间" value="created_at" />
        <el-option label="完成时间" value="end_time" />
      </el-select>
      <el-button size="small" @click="flushSearch">刷新</el-button>
    </div>

    <div class="task-table" v-loading="loading">
      <div v-if="!tasks.length && !loading" class="empty-state">
        <div class="empty-icon">🔍</div>
        <p>没有符合条件的任务</p>
      </div>
      <div
        v-for="task in tasks"
        :key="task.id"
        class="task-row"
        :class="{ done: task.status === '已完成' }"
        @click="openTask(task)"
      >
        <el-checkbox
          :model-value="task.status === '已完成'"
          @click.stop
          @change="(v) => toggleComplete(task, v)"
        />
        <span class="priority-dot" :class="task.priority.toLowerCase()"></span>
        <div class="row-main">
          <div class="row-title">{{ task.title }}</div>
          <div class="row-meta">
            <span class="row-time">{{ formatDate(task.planned_time) }}</span>
            <span class="row-chip">{{ listName(task.list_id) }}</span>
            <span class="row-chip">{{ task.status }}</span>
            <span v-for="tag in task.tags" :key="tag.id" class="row-tag">#{{ tag.tag_name }}</span>
          </div>
        </div>
        <span class="row-priority" :class="`priority-${task.priority.toLowerCase()}`">{{ task.priority }}</span>
        <el-button link size="small" class="row-action" @click.stop="archiveTask(task)">
          <el-icon><Collection /></el-icon>
        </el-button>
      </div>

      <div ref="sentinel" class="list-footer">
        <span v-if="loadingMore" class="footer-text">加载中…</span>
        <el-button v-else-if="hasMore" link size="small" @click="loadMore">加载更多</el-button>
        <span v-else-if="tasks.length" class="footer-text">已全部加载</span>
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
        :default-list-id="filters.list_id"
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
import { ref, reactive, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus, Collection } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import { taskApi, listApi } from '../utils/api'
import TaskEditor from '../components/TaskEditor.vue'

const PAGE_SIZE = 50
const statusOptions = ['未开始', '计划中', '进行中', '完成部分（挂起）', '已完成', '已放弃', '已挂起（停滞）']

const loading = ref(false)
const loadingMore = ref(false)
const tasks = ref([])
const total = ref(0)
const page = ref(1)
const lists = ref([])
const today = dayjs().format('YYYY-MM-DD')
const sentinel = ref(null)

const filters = reactive({
  keyword: '',
  status: '',
  priority: '',
  list_id: null,
  sort_by: 'planned_time'
})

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

const hasMore = computed(() => tasks.value.length < total.value)

// 分页拉取：reset=true 时回到第一页，否则追加下一页
async function fetchPage(reset) {
  if (reset) {
    if (loading.value) return
    loading.value = true
  } else {
    if (loading.value || loadingMore.value || !hasMore.value) return
    loadingMore.value = true
  }
  const target = reset ? 1 : page.value + 1
  try {
    const res = await taskApi.getTasks({
      page: target,
      page_size: PAGE_SIZE,
      keyword: filters.keyword.trim() || undefined,
      status: filters.status || undefined,
      priority: filters.priority || undefined,
      list_id: filters.list_id || undefined,
      is_archived: false,
      only_parent: true,
      sort_by: filters.sort_by,
      order: filters.sort_by === 'created_at' || filters.sort_by === 'end_time' ? 'desc' : 'asc'
    })
    tasks.value = reset ? res.tasks : tasks.value.concat(res.tasks)
    total.value = res.total
    page.value = target
  } catch (e) {
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
    loadingMore.value = false
  }
}

function reload() {
  fetchPage(true)
}

function loadMore() {
  fetchPage(false)
}

// 关键词防抖，避免每次按键都触发全表搜索
let searchTimer = null
function scheduleSearch() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(reload, 350)
}
function flushSearch() {
  clearTimeout(searchTimer)
  reload()
}

watch(() => filters.keyword, scheduleSearch)

async function loadLists() {
  try {
    lists.value = await listApi.list()
  } catch (e) {
    // 忽略
  }
}

function listName(id) {
  if (!id) return '收集箱'
  return lists.value.find(l => l.id === id)?.name || '清单'
}

function formatDate(value) {
  return value ? dayjs(value).format('MM-DD') : '无日期'
}

function openCreate() {
  editingTask.value = null
  editorVisible.value = true
}

function openTask(task) {
  editingTask.value = task
  editorVisible.value = true
}

async function toggleComplete(task, completed) {
  try {
    await taskApi.complete(task.id, completed)
    reload()
  } catch (e) {
    ElMessage.error('更新失败')
  }
}

async function archiveTask(task) {
  try {
    await taskApi.archive(task.id)
    ElMessage.success('已归档')
    reload()
  } catch (e) {
    ElMessage.error('归档失败')
  }
}

function onSaved() {
  reload()
}

function onDeleted() {
  editorVisible.value = false
  reload()
}

function onArchived() {
  editorVisible.value = false
  reload()
}

// 滚动到底部自动加载下一页
let observer = null
onMounted(() => {
  loadLists()
  reload()
  observer = new IntersectionObserver(
    (entries) => {
      if (entries[0].isIntersecting) loadMore()
    },
    { rootMargin: '240px' }
  )
  if (sentinel.value) observer.observe(sentinel.value)
})

onBeforeUnmount(() => {
  clearTimeout(searchTimer)
  if (observer) observer.disconnect()
})
</script>

<style scoped>
.list-page {
  max-width: 1100px;
  margin: 0 auto;
  padding: 20px 24px 28px;
}

.page-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 14px;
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

.filters {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  margin-bottom: 12px;
}

.filter-search {
  width: 190px;
}

.filter-select {
  width: 92px;
}

.filter-select.wide {
  width: 106px;
}

.task-table {
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 10px;
  padding: 6px;
  min-height: 240px;
}

.task-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 11px 10px;
  border-bottom: 1px solid var(--border-light);
  cursor: pointer;
}

.task-row:last-child {
  border-bottom: none;
}

.task-row:hover {
  background: var(--bg-subtle);
}

.task-row.done .row-title {
  color: var(--text-secondary);
  text-decoration: line-through;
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

.row-time {
  color: var(--text-secondary);
}

.row-chip {
  background: var(--bg-hover);
  border-radius: 4px;
  padding: 1px 6px;
  font-size: 11px;
}

.row-tag {
  color: var(--primary-color);
  font-size: 11px;
}

.row-priority {
  font-size: 12px;
  font-weight: 600;
}

.row-action {
  opacity: 0;
}

.task-row:hover .row-action {
  opacity: 1;
}

.list-footer {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 34px;
  padding: 4px 0;
}

.footer-text {
  font-size: 12px;
  color: var(--text-faint);
}

.empty-state {
  text-align: center;
  padding: 56px 0;
  color: var(--text-secondary);
}

.empty-icon {
  font-size: 30px;
  margin-bottom: 8px;
}

.empty-state p {
  margin: 0;
  font-size: 13px;
}

@media (max-width: 768px) {
  .list-page {
    padding: 14px 12px;
  }

  .filter-search {
    width: 100%;
  }
}
</style>
