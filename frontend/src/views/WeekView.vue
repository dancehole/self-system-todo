<template>
  <div class="week-page">
    <Teleport to="#cal-range">
      <span class="range-text">{{ rangeText }}</span>
      <span class="dbl-hint">双击日期列可快速添加</span>
    </Teleport>

    <Teleport to="#cal-tools">
      <el-button size="small" @click="openInvoke">
        <el-icon><Finished /></el-icon>
        检查单
      </el-button>
      <ListFilter
        :lists="lists"
        :selected="filterState.selectedListIds"
        :inbox-only="filterState.inboxOnly"
        @update:selected="setListFilter"
        @update:inbox-only="setInboxOnly"
      />
      <el-button circle size="small" @click="shiftWeek(-1)">
        <el-icon><ArrowLeft /></el-icon>
      </el-button>
      <el-button size="small" @click="goThisWeek">本周</el-button>
      <el-button circle size="small" @click="shiftWeek(1)">
        <el-icon><ArrowRight /></el-icon>
      </el-button>
    </Teleport>

    <div class="week-grid" v-loading="loading">
      <div
        v-for="day in days"
        :key="day.date"
        class="week-column"
        :class="{ today: day.isToday }"
        title="双击快速添加任务"
        @dblclick="openQuickAdd(day.date)"
      >
        <div class="day-head">
          <span class="week-name">{{ day.weekName }}</span>
          <span class="day-num" :class="{ today: day.isToday }">{{ day.dayNum }}</span>
        </div>

        <div class="day-tasks">
          <div
            v-for="task in day.tasks"
            :key="task.id"
            class="task-chip"
            :class="{ done: task.status === '已完成', milestone: task.is_milestone }"
            @click="openTask(task)"
            @dblclick.stop
          >
            <span v-if="task.is_milestone" class="milestone-flag">★</span>
            <span
              v-if="task.list_id"
              class="list-dot"
              :style="{ background: task.status === '顺延' ? 'var(--status-delay)' : listColor(task.list_id) }"
            ></span>
            <span class="priority-dot" v-if="!isRecordTask(task)" :class="task.priority.toLowerCase()"></span>
            <span class="chip-title">{{ task.title }}</span>
            <span
              v-if="taskStatus(task)"
              class="chip-status"
              :class="`status-${taskStatus(task).key}`"
            >{{ taskStatus(task).text }}</span>
          </div>

          <button class="add-day" @click="openCreate(day.date)" @dblclick.stop>
            <el-icon><Plus /></el-icon>
          </button>
        </div>
      </div>
    </div>

    <!-- 周计划与总结 -->
    <NotesPanel
      title="周计划与总结"
      scope="week"
      :period="weekPeriod"
      :kinds="weekNoteKinds"
    />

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
        :default-date="defaultDate"
        :default-list-id="null"
        @saved="onSaved"
        @close="editorVisible = false"
        @deleted="onDeleted"
        @archived="onArchived"
        @restore-task="editingTask = $event"
      />
    </el-drawer>

    <QuickAdd
      v-model:visible="quickVisible"
      :date="quickDate"
      :list-id="getDefaultListId()"
      @created="load"
      @invoke="openInvokeAt(quickDate)"
    />

    <ChecklistInvoke
      v-model:visible="invokeVisible"
      :date="invokeDate"
      :lists="lists"
      @created="load"
    />
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { ArrowLeft, ArrowRight, Plus, Finished } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import isoWeek from 'dayjs/plugin/isoWeek'
import { taskApi, listApi } from '../utils/api'
import TaskEditor from '../components/TaskEditor.vue'
import NotesPanel from '../components/NotesPanel.vue'
import QuickAdd from '../components/QuickAdd.vue'
import ListFilter from '../components/ListFilter.vue'
import ChecklistInvoke from '../components/ChecklistInvoke.vue'
import { filterState, setListFilter, setInboxOnly, getDefaultListId, matchesTaskFilter } from '../utils/filter'

dayjs.extend(isoWeek)

const loading = ref(false)
const weekStart = ref(mondayOf(dayjs()))
const tasks = ref([])
const lists = ref([])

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
const defaultDate = ref('')

const quickVisible = ref(false)
const quickDate = ref(dayjs().format('YYYY-MM-DD'))

const invokeVisible = ref(false)
const invokeDate = ref(dayjs().format('YYYY-MM-DD'))

function openInvoke() {
  openInvokeAt(weekStart.value.format('YYYY-MM-DD'))
}

function openInvokeAt(date) {
  invokeDate.value = date
  invokeVisible.value = true
}

function openQuickAdd(date) {
  quickDate.value = date
  quickVisible.value = true
}

function mondayOf(d) {
  return d.startOf('day').subtract((d.day() + 6) % 7, 'day')
}

const days = computed(() => {
  return Array.from({ length: 7 }).map((_, i) => {
    const day = weekStart.value.add(i, 'day')
    const date = day.format('YYYY-MM-DD')
    const dayTasks = sortDayTasks(
      tasks.value.filter(t => t.planned_time && dayjs(t.planned_time).format('YYYY-MM-DD') === date)
    )
    return {
      date,
      weekName: day.format('ddd'),
      dayNum: day.format('DD'),
      isToday: day.isSame(dayjs(), 'day'),
      tasks: dayTasks
    }
  })
})

// 排序：关键事项置顶 → 有明确时间的按时间升序 → 无明确时间的排最下 → 同组按优先级
function sortDayTasks(list) {
  return [...list].sort((a, b) => {
    // 1. 关键事项置顶
    if (a.is_milestone && !b.is_milestone) return -1
    if (!a.is_milestone && b.is_milestone) return 1

    // 2. 有明确时间 vs 无明确时间（时间部分非 00:00:00 算有明确时间）
    const tA = a.planned_time ? dayjs(a.planned_time) : null
    const tB = b.planned_time ? dayjs(b.planned_time) : null
    const hasTimeA = tA && (tA.hour() !== 0 || tA.minute() !== 0)
    const hasTimeB = tB && (tB.hour() !== 0 || tB.minute() !== 0)
    if (hasTimeA && !hasTimeB) return -1
    if (!hasTimeA && hasTimeB) return 1

    // 3. 都有明确时间 → 按时间升序
    if (hasTimeA && hasTimeB) return tA.valueOf() - tB.valueOf()

    // 4. 都无明确时间 → 按优先级
    const rank = { P0: 0, P1: 1, P2: 2, P3: 3 }
    const pr = (rank[a.priority] ?? 3) - (rank[b.priority] ?? 3)
    if (pr !== 0) return pr
    // 5. 同优先级按创建时间倒序
    return (b.created_at ? dayjs(b.created_at).valueOf() : 0) -
           (a.created_at ? dayjs(a.created_at).valueOf() : 0)
  })
}

const rangeText = computed(() =>
  `${weekStart.value.format('YYYY年MM月DD日')} - ${weekStart.value.add(6, 'day').format('MM月DD日')}`
)

const weekPeriod = computed(() => {
  const d = weekStart.value
  return `${d.isoWeekYear()}-W${String(d.isoWeek()).padStart(2, '0')}`
})

const weekNoteKinds = [
  { key: 'plan', label: '周计划', placeholder: '这周的计划安排…支持 Markdown' },
  { key: 'summary', label: '周总结', placeholder: '这周的总结复盘…' }
]

async function load() {
  loading.value = true
  try {
    const start = weekStart.value.format('YYYY-MM-DD')
    const end = weekStart.value.add(7, 'day').format('YYYY-MM-DD')
    const params = { only_parent: true, calendar_only: true }
    if (filterState.selectedListIds.length > 0) {
      params.list_id = filterState.selectedListIds
      params.include_inbox = filterState.inboxOnly
    }
    const all = await taskApi.getRange(start, end, params)
    tasks.value = all.filter(matchesTaskFilter)
  } catch (e) {
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

watch(() => [filterState.selectedListIds, filterState.inboxOnly], () => load(), { deep: true })

async function loadLists() {
  try {
    lists.value = await listApi.list()
  } catch (e) {
    // 忽略
  }
}

function shiftWeek(delta) {
  weekStart.value = weekStart.value.add(delta, 'week')
  load()
}

function goThisWeek() {
  weekStart.value = mondayOf(dayjs())
  load()
}

function listColor(id) {
  return lists.value.find(l => l.id === id)?.color || '#909399'
}
function listName(id) {
  return lists.value.find(l => l.id === id)?.name || ''
}

function isRecordTask(task) {
  const target = lists.value.find(l => l.id === task.list_id)
  return !!target && target.list_type === 'record'
}

// 是否已逾期：精确到时刻，无具体时间(00:00)的任务按当天结束前算
function isOverdue(task) {
  if (!task.planned_time) return false
  if (isRecordTask(task)) return false
  if (task.status === '已完成' || task.status === '已放弃' || task.status === '顺延') return false
  const p = dayjs(task.planned_time)
  const due = p.hour() === 0 && p.minute() === 0 ? p.endOf('day') : p
  return due.isBefore(dayjs())
}

// 每个任务最多显示一个状态：重要 > 逾期 > 延期 > 部分
function taskStatus(task) {
  if (task.status === '已完成' || task.status === '已放弃') return null
  if (task.priority === 'P0') return { key: 'urgent', text: '重要' }
  if (isOverdue(task)) return { key: 'delayed', text: '逾期' }
  if (task.status === '顺延') return { key: 'postponed', text: '延期' }
  if (task.status === '完成部分（挂起）') return { key: 'partial', text: '部分' }
  return null
}

function openCreate(date) {
  editingTask.value = null
  defaultDate.value = date
  editorVisible.value = true
}

function openTask(task) {
  editingTask.value = task
  defaultDate.value = task.planned_time
    ? dayjs(task.planned_time).format('YYYY-MM-DD')
    : weekStart.value.format('YYYY-MM-DD')
  editorVisible.value = true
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
.week-page {
  min-width: 0;
}

.range-text {
  font-size: 13px;
  color: var(--text-secondary);
}

.dbl-hint {
  font-size: 12px;
  color: var(--text-faint);
  padding-left: 4px;
}

.week-grid {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 10px;
  min-height: 420px;
}

.week-column {
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 10px;
  display: flex;
  flex-direction: column;
  min-height: 420px;
}

.week-column.today {
  border-color: var(--primary-border);
  box-shadow: 0 0 0 2px rgba(64, 158, 255, 0.08);
}

.day-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 12px;
  border-bottom: 1px solid var(--border-color);
}

.week-name {
  font-size: 12px;
  color: var(--text-secondary);
}

.day-num {
  font-size: 15px;
  font-weight: 600;
  width: 24px;
  height: 24px;
  line-height: 24px;
  text-align: center;
  border-radius: 50%;
}

.day-num.today {
  background: var(--primary-color);
  color: #fff;
}

.day-tasks {
  flex: 1;
  padding: 8px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  overflow-y: auto;
}

.task-chip {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 8px;
  border-radius: 6px;
  background: var(--bg-sunken);
  cursor: pointer;
  font-size: 12px;
  transition: background 0.15s;
}

.task-chip:hover {
  background: var(--bg-hover);
}

.task-chip.done {
  opacity: 0.6;
}

.task-chip.done .chip-title {
  text-decoration: line-through;
}

/* 关键事项样式 */
.task-chip.milestone {
  background: var(--milestone-bg);
  border: 1px solid var(--milestone-border);
  color: var(--milestone-text);
  font-weight: 500;
}

.task-chip.milestone:hover {
  background: var(--milestone-bg-hover);
}

.task-chip.milestone.done {
  background: var(--milestone-bg-soft);
  border-color: var(--milestone-border-soft);
  color: var(--milestone-text-dim);
}

.milestone-flag {
  color: var(--milestone-flag);
  font-size: 11px;
  flex: none;
  font-weight: bold;
}

.chip-title {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.chip-status {
  font-size: 10px;
  font-weight: 600;
  flex: none;
}

.chip-status.status-urgent {
  color: var(--p0-color);
}

.chip-status.status-delayed,
.chip-status.status-postponed {
  color: var(--status-delay);
}

.chip-status.status-partial {
  color: #d48806;
}

.list-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex: none;
  border: 1px solid rgba(0, 0, 0, 0.08);
}

.chip-list {
  font-size: 10px;
  padding: 1px 5px;
  border-radius: 8px;
  background: var(--chip-bg);
  font-weight: 500;
  flex: 0 1 auto;
  min-width: 0;
  max-width: 60px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.chip-check {
  color: var(--primary-color);
  background: var(--primary-soft);
}

.chip-record {
  color: var(--record-text);
  background: var(--record-bg);
}

.add-day {
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1px dashed var(--border-color);
  background: transparent;
  border-radius: 6px;
  color: var(--text-secondary);
  height: 28px;
  cursor: pointer;
  margin-top: auto;
}

.add-day:hover {
  border-color: var(--primary-color);
  color: var(--primary-color);
}

@media (max-width: 900px) {
  .week-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
