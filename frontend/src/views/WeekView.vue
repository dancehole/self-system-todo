<template>
  <div class="week-page">
    <Teleport to="#cal-range">
      <span class="range-text">{{ rangeText }}</span>
      <span class="dbl-hint">双击日期列可快速添加</span>
    </Teleport>

    <Teleport to="#cal-tools">
      <el-button size="small" @click="overviewVisible = true">
        <el-icon><DataAnalysis /></el-icon>
        总结
      </el-button>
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
      <el-date-picker
        v-model="pickerWeek"
        type="week"
        size="small"
        format="YYYY年 第 ww 周"
        value-format="YYYY-MM-DD"
        :shortcuts="weekShortcuts"
        @change="onWeekPick"
      />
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

      <!-- 第 8 格：周总结 -->
      <div class="week-summary-card" @click="overviewVisible = true">
        <div class="ws-head">
          <span class="ws-title"><el-icon><DataAnalysis /></el-icon> 周总结</span>
          <span class="ws-hint">查看详情</span>
        </div>
        <div class="ws-body markdown-content" v-html="summaryPreview"></div>
      </div>
    </div>

    <!-- 总结抽屉：数据看板 + 笔记 -->
    <el-drawer v-model="overviewVisible" :with-header="false" size="520px" destroy-on-close @closed="loadNotes">
      <div class="drawer-inner">
        <div class="drawer-title">周总结 · 数据看板</div>
        <div class="stats-panel">
          <div class="stats-grid">
            <div class="stat-card total"><div class="stat-value">{{ periodStats.total }}</div><div class="stat-label">制定任务</div></div>
            <div class="stat-card ontime"><div class="stat-value">{{ periodStats.onTime }}</div><div class="stat-label">按时完成</div><div class="stat-sub">{{ periodStats.onTimeRate }}%</div></div>
            <div class="stat-card latedone"><div class="stat-value">{{ periodStats.lateDone }}</div><div class="stat-label">逾期完成</div></div>
            <div class="stat-card overdue"><div class="stat-value">{{ periodStats.overduePending }}</div><div class="stat-label">逾期未完成</div></div>
            <div class="stat-card completion"><div class="stat-value">{{ periodStats.completionRate }}%</div><div class="stat-label">完成率</div></div>
          </div>
          <div class="stats-progress" v-if="periodStats.total">
            <div class="progress-bar">
              <div class="segment ontime-seg" :style="{ width: periodStats.onTimeRate + '%' }"></div>
              <div class="segment late-seg" :style="{ width: periodStats.lateDone / periodStats.total * 100 + '%' }"></div>
              <div class="segment pending-seg" :style="{ width: (periodStats.overduePending / periodStats.total * 100) + '%' }"></div>
            </div>
            <div class="progress-legend">
              <span class="legend-item"><i class="dot ontime"></i>按时</span>
              <span class="legend-item"><i class="dot late"></i>逾期完成</span>
              <span class="legend-item"><i class="dot pending"></i>逾期未完成</span>
            </div>
          </div>
        </div>
        <NotesPanel
          title="计划与总结"
          scope="week"
          :period="weekPeriod"
        />
      </div>
    </el-drawer>

    <!-- 周期选择已改为 inline 面板 -->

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
import { ArrowLeft, ArrowRight, Plus, Finished, DataAnalysis, Close } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import isoWeek from 'dayjs/plugin/isoWeek'
import { marked } from 'marked'
import { taskApi, listApi, periodicNoteApi } from '../utils/api'
import TaskEditor from '../components/TaskEditor.vue'
import NotesPanel from '../components/NotesPanel.vue'
import QuickAdd from '../components/QuickAdd.vue'
import ListFilter from '../components/ListFilter.vue'
import ChecklistInvoke from '../components/ChecklistInvoke.vue'
import { filterState, setListFilter, setInboxOnly, getDefaultListId, matchesTaskFilter } from '../utils/filter'

dayjs.extend(isoWeek)

const loading = ref(false)
const overviewVisible = ref(false)
const navVisible = ref(false)  // 保留占位，已不再使用
const weekStart = ref(mondayOf(dayjs()))
const pickerWeek = ref(dayjs().format('YYYY-MM-DD'))
const weekShortcuts = [
  { text: '本周', value: () => mondayOf(dayjs()).format('YYYY-MM-DD') },
  { text: '上周', value: () => mondayOf(dayjs().subtract(1, 'week')).format('YYYY-MM-DD') },
  { text: '下周', value: () => mondayOf(dayjs().add(1, 'week')).format('YYYY-MM-DD') },
]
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

// 第 8 格周总结卡片预览
const notePreview = ref('')
async function loadNotes() {
  try {
    const notes = await periodicNoteApi.list('week', weekPeriod.value)
    const found = notes.find(n => n.kind === 'note') || notes[0]
    notePreview.value = found?.content || ''
  } catch (e) {
    notePreview.value = ''
  }
}
const summaryPreview = computed(() => {
  if (!notePreview.value) {
    return '<p class="ws-empty">本周还没有计划与总结<br/>点击这里记录 →</p>'
  }
  return marked(notePreview.value)
})

// 周/月/年度看板统计
const periodStats = computed(() => {
  const list = tasks.value.filter(t => t.planned_time && !t.is_template)
  const total = list.length
  const today = dayjs()
  let onTime = 0, lateDone = 0, overduePending = 0
  for (const t of list) {
    const due = dayjs(t.planned_time).endOf('day')
    if (t.status === '已完成') {
      const done = dayjs(t.end_time || t.updated_at)
      if (done.isBefore(due) || done.isSame(due)) onTime++
      else lateDone++
    } else if (due.isBefore(today.endOf('day'))) {
      overduePending++
    }
  }
  const completed = onTime + lateDone
  return {
    total,
    onTime,
    lateDone,
    completed,
    overduePending,
    completionRate: total ? Math.round(completed / total * 100) : 0,
    overdueRate: total ? Math.round((lateDone + overduePending) / total * 100) : 0,
    onTimeRate: total ? Math.round(onTime / total * 100) : 0,
  }
})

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
watch(weekPeriod, loadNotes)

async function loadLists() {
  try {
    lists.value = await listApi.list()
  } catch (e) {
    // 忽略
  }
}

function shiftWeek(delta) {
  weekStart.value = weekStart.value.add(delta, 'week')
  pickerWeek.value = weekStart.value.format('YYYY-MM-DD')
  load()
}

function goThisWeek() {
  weekStart.value = mondayOf(dayjs())
  pickerWeek.value = dayjs().format('YYYY-MM-DD')
  load()
}

function pickThisWeek() {
  const today = dayjs()
  weekStart.value = mondayOf(today)
  pickerWeek.value = today.format('YYYY-MM-DD')
  load()
}

function onWeekPick(v) {
  if (!v) return
  weekStart.value = mondayOf(dayjs(v))
  load()
}

function navGoto(which) {
  const today = dayjs()
  if (which === 'this') weekStart.value = mondayOf(today)
  else if (which === 'prev') weekStart.value = weekStart.value.add(-1, 'week')
  else if (which === 'next') weekStart.value = weekStart.value.add(1, 'week')
  pickerWeek.value = weekStart.value.format('YYYY-MM-DD')
  navVisible.value = false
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
  loadNotes()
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
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
}

.week-column {
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 10px;
  display: flex;
  flex-direction: column;
  min-height: 240px;
}

/* 第 8 格：周总结卡片 */
.week-summary-card {
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 10px;
  min-height: 240px;
  padding: 10px 12px;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  transition: border-color 0.15s, box-shadow 0.15s;
}
.week-summary-card:hover {
  border-color: var(--primary-border);
  box-shadow: 0 0 0 2px rgba(64, 158, 255, 0.08);
}
.ws-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--border-color);
}
.ws-title {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  font-weight: 600;
}
.ws-hint {
  font-size: 12px;
  color: var(--primary-color);
}
.ws-body {
  margin-top: 8px;
  font-size: 12px;
  line-height: 1.6;
  color: var(--text-secondary);
  overflow: hidden;
  max-height: 180px;
  position: relative;
}
.ws-body :deep(.ws-sec) { margin-bottom: 8px; }
.ws-body :deep(.ws-sec-h) {
  font-size: 11px;
  font-weight: 600;
  color: var(--primary-color);
  margin-bottom: 2px;
}
.ws-body :deep(.ws-empty) {
  color: var(--text-faint);
  text-align: center;
  margin-top: 60px;
  line-height: 1.8;
}
.ws-body :deep(ul), .ws-body :deep(ol) { padding-left: 16px; margin: 2px 0; }
.ws-body :deep(h1), .ws-body :deep(h2), .ws-body :deep(h3) { font-size: 12px; margin: 4px 0; }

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

/* 数据看板 */
.drawer-inner {
  padding: 20px 22px 24px;
  height: 100%;
  overflow-y: auto;
}
.drawer-title {
  font-size: 16px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 16px;
}
.stats-panel {
  background: transparent;
  border: none;
  border-radius: 0;
  padding: 0;
  margin: 0 0 20px 0;
}
.stats-header {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 12px;
}
.stats-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 10px;
}
.stat-card {
  background: var(--bg-page);
  border-radius: 8px;
  padding: 12px 14px;
  text-align: center;
  border: 1px solid var(--border-color);
}
.stat-card .stat-value {
  font-size: 24px;
  font-weight: 700;
  line-height: 1.2;
  color: var(--text-primary);
}
.stat-card .stat-label {
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 4px;
}
.stat-card .stat-sub {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
  margin-top: 2px;
}
.stat-card.ontime .stat-value { color: var(--success-color, #52c41a); }
.stat-card.latedone .stat-value { color: var(--warning-color, #faad14); }
.stat-card.overdue .stat-value { color: var(--danger-color, #ff4d4f); }
.stat-card.completion .stat-value { color: var(--primary-color, #1677ff); }
.stats-progress {
  margin-top: 14px;
}
.progress-bar {
  display: flex;
  height: 10px;
  border-radius: 6px;
  overflow: hidden;
  background: var(--bg-page);
}
.progress-bar .segment {
  height: 100%;
  min-width: 1px;
  transition: width 0.3s;
}
.progress-bar .ontime-seg { background: var(--success-color, #52c41a); }
.progress-bar .late-seg { background: var(--warning-color, #faad14); }
.progress-bar .pending-seg { background: var(--danger-color, #ff4d4f); opacity: 0.55; }
.progress-legend {
  display: flex;
  gap: 16px;
  margin-top: 8px;
  font-size: 12px;
  color: var(--text-secondary);
}
.progress-legend .dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 4px;
  vertical-align: middle;
}
.progress-legend .dot.ontime { background: var(--success-color, #52c41a); }
.progress-legend .dot.late { background: var(--warning-color, #faad14); }
.progress-legend .dot.pending { background: var(--danger-color, #ff4d4f); opacity: 0.55; }

@media (max-width: 900px) {
  .stats-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 900px) {
  .week-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 560px) {
  .week-grid {
    grid-template-columns: 1fr;
  }
}

.nav-inline-panel {
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 10px;
  padding: 14px 16px;
  margin-bottom: 12px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  animation: navSlide 0.18s ease-out;
}
@keyframes navSlide {
  from { opacity: 0; transform: translateY(-6px); }
  to   { opacity: 1; transform: translateY(0); }
}
.nav-inline-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 14px;
  font-weight: 600;
}
.nav-close {
  cursor: pointer;
  color: var(--text-secondary);
  font-size: 16px;
}
.nav-close:hover { color: var(--primary-color); }

.nav-current {
  font-size: 14px;
  color: var(--text-primary);
  padding: 10px 12px;
  background: var(--bg-secondary, #f5f7fa);
  border-radius: 6px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.nav-current-sub {
  font-size: 12px;
  color: var(--text-secondary);
}
.nav-actions {
  display: flex;
  gap: 8px;
}
.nav-actions .el-button {
  flex: 1;
}
.nav-inline-panel .el-date-picker {
  width: 100%;
}
</style>
