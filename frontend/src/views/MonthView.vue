<template>
  <div class="month-page">
    <Teleport to="#cal-range">
      <span class="range-text">{{ monthLabel }}</span>
      <span class="dbl-hint">双击日期格可快速添加</span>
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
      <el-button circle size="small" @click="shiftMonth(-1)">
        <el-icon><ArrowLeft /></el-icon>
      </el-button>
      <el-date-picker
        v-model="pickerMonth"
        type="month"
        size="small"
        format="YYYY年MM月"
        value-format="YYYY-MM"
        :shortcuts="monthShortcuts"
        @change="onMonthPick"
      />
      <el-button circle size="small" @click="shiftMonth(1)">
        <el-icon><ArrowRight /></el-icon>
      </el-button>
    </Teleport>

    <div class="month-layout">
      <div class="calendar-wrap" v-loading="loading">
        <div class="weekday-row">
          <span v-for="w in weekdays" :key="w" class="weekday">{{ w }}</span>
        </div>
        <div class="calendar-grid">
          <div
            v-for="cell in cells"
            :key="cell.date"
            class="cell"
            :class="{
              outside: !cell.inMonth,
              today: cell.isToday,
              selected: cell.date === selectedDate
            }"
            title="双击快速添加任务"
            @click="selectDate(cell.date)"
            @dblclick="quickOpen(cell.date)"
          >
            <span class="cell-day">{{ cell.dayNum }}</span>
            <div class="cell-tasks">
              <div
                v-for="task in cell.tasks.slice(0, 3)"
                :key="task.id"
                class="mini-task"
                :class="{ done: task.status === '已完成', milestone: task.is_milestone }"
                @click.stop="openTask(task)"
                @dblclick.stop
              >
                <span v-if="task.is_milestone" class="mini-flag">★</span>
                <span v-if="task.list_id" class="list-dot-mini" :style="{ background: task.status === '顺延' ? 'var(--status-delay)' : listColor(task.list_id) }"></span>
                <span class="priority-dot" v-if="!isRecordTask(task)" :class="task.priority.toLowerCase()"></span>
                <span class="mini-title">{{ task.title }}</span>
              </div>
              <span v-if="cell.tasks.length > 3" class="more">
                还有 {{ cell.tasks.length - 3 }} 项
              </span>
            </div>
          </div>
        </div>
      </div>

      <div class="side-col">
      <aside
        class="day-panel"
        title="双击快速添加任务"
        @dblclick="quickOpen(selectedDate)"
      >
        <div class="panel-head">
          <div>
            <div class="panel-title">{{ selectedLabel }}</div>
            <div class="panel-sub">{{ selectedTasks.length }} 项任务</div>
          </div>
          <el-button size="small" type="primary" plain @click="openCreate(selectedDate)">
            <el-icon><Plus /></el-icon>
          </el-button>
        </div>

        <div class="panel-tasks" @dblclick.stop>
          <div v-if="!selectedTasks.length" class="panel-empty">这一天还没有任务</div>
          <div
            v-for="task in selectedTasks"
            :key="task.id"
            class="panel-task"
            :class="{ done: task.status === '已完成', milestone: task.is_milestone }"
            @click="openTask(task)"
            @dblclick.stop
          >
            <span v-if="task.is_milestone" class="panel-flag">★</span>
            <el-checkbox
              v-if="!isRecordTask(task)"
              :model-value="task.status === '已完成'"
              @click.stop
              @change="(v) => toggleComplete(task, v)"
            />
            <span v-else class="panel-record-mark">✎</span>
            <span v-if="task.list_id" class="list-dot" :style="{ background: task.status === '顺延' ? 'var(--status-delay)' : listColor(task.list_id) }"></span>
            <span class="priority-dot" v-if="!isRecordTask(task)" :class="task.priority.toLowerCase()"></span>
            <span class="panel-task-title">{{ task.title }}</span>
            <span
              v-if="taskStatus(task)"
              class="panel-status"
              :class="`status-${taskStatus(task).key}`"
            >{{ taskStatus(task).text }}</span>
          </div>
        </div>
      </aside>

      <div class="period-note-card" @click="overviewVisible = true" @dblclick.stop>
        <div class="pnc-head">
          <span class="pnc-title">月计划总结</span>
          <span class="pnc-hint">查看详情</span>
        </div>
        <div class="pnc-body-wrap">
          <div class="pnc-body markdown-content" v-html="monthNotePreview"></div>
          <div v-if="noteOverflow" class="pnc-body-overflow">
            <span>还有约 {{ overflowHintText }}</span>
          </div>
        </div>
      </div>
      </div>
      </div>

    <!-- 总结抽屉 -->
    <el-drawer v-model="overviewVisible" :with-header="false" size="520px" destroy-on-close @closed="loadNotes">
      <div class="drawer-inner">
        <div class="drawer-title">月总结 · 数据看板</div>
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
          scope="month"
          :period="monthPeriod"
        />
      </div>
    </el-drawer>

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
        :default-list-id="getDefaultListId()"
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
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft, ArrowRight, Plus, Finished, DataAnalysis, Close } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import { marked } from 'marked'
import { taskApi, listApi, periodicNoteApi } from '../utils/api'
import TaskEditor from '../components/TaskEditor.vue'
import NotesPanel from '../components/NotesPanel.vue'
import QuickAdd from '../components/QuickAdd.vue'
import ListFilter from '../components/ListFilter.vue'
import ChecklistInvoke from '../components/ChecklistInvoke.vue'
import { filterState, setListFilter, setInboxOnly, getDefaultListId, matchesTaskFilter } from '../utils/filter'

const route = useRoute()

const weekdays = ['一', '二', '三', '四', '五', '六', '日']
const loading = ref(false)
const overviewVisible = ref(false)
const navVisible = ref(false)  // 保留占位，已不再使用
const currentMonth = ref(dayjs().startOf('month'))
const selectedDate = ref(dayjs().format('YYYY-MM-DD'))
const pickerMonth = ref(dayjs().format('YYYY-MM'))
const monthShortcuts = [
  { text: '本月', value: () => dayjs().startOf('month').format('YYYY-MM') },
  { text: '上月', value: () => dayjs().subtract(1, 'month').startOf('month').format('YYYY-MM') },
  { text: '下月', value: () => dayjs().add(1, 'month').startOf('month').format('YYYY-MM') },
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
  openInvokeAt(selectedDate.value)
}

function openInvokeAt(date) {
  invokeDate.value = date
  invokeVisible.value = true
}

function quickOpen(date) {
  selectedDate.value = date
  quickDate.value = date
  quickVisible.value = true
}

function mondayOf(d) {
  return d.startOf('day').subtract((d.day() + 6) % 7, 'day')
}

const gridStart = computed(() => mondayOf(currentMonth.value))

const monthLabel = computed(() => currentMonth.value.format('YYYY年MM月'))

const monthPeriod = computed(() => currentMonth.value.format('YYYY-MM'))

// 右栏底部「月计划总结」卡片预览
const notePreview = ref('')
async function loadNotes() {
  try {
    const notes = await periodicNoteApi.list('month', monthPeriod.value)
    const found = notes.find(n => n.kind === 'note') || notes[0]
    notePreview.value = found?.content || ''
  } catch (e) {
    notePreview.value = ''
  }
}
const monthNotePreview = computed(() => {
  if (!notePreview.value) {
    return '<p class="pnc-empty">本月还没有计划与总结<br/>点击这里记录 →</p>'
  }
  return marked(notePreview.value)
})

// 月计划总结卡片底部溢出提示（基于原始 Markdown 行数/字数）
const noteOverflow = computed(() => {
  const text = notePreview.value || ''
  if (!text) return false
  const lines = text.split('\n').filter(l => l.trim())
  return lines.length > 14 || text.length > 380
})
const overflowHintText = computed(() => {
  const text = notePreview.value || ''
  const lines = text.split('\n').filter(l => l.trim()).length
  const chars = text.length
  if (lines > 14) return `${Math.max(1, lines - 14)} 行内容`
  if (chars > 380) return `${Math.max(100, chars - 280)} 字`
  return '更多内容'
})

// 月数据看板
const periodStats = computed(() => {
  const monthStart = currentMonth.value.startOf('month')
  const monthEnd = currentMonth.value.endOf('month').add(1, 'millisecond')
  const list = tasks.value.filter(t =>
    t.planned_time && !t.is_template &&
    dayjs(t.planned_time).isAfter(monthStart.subtract(1, 'millisecond')) &&
    dayjs(t.planned_time).isBefore(monthEnd)
  )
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
    total, onTime, lateDone, completed, overduePending,
    completionRate: total ? Math.round(completed / total * 100) : 0,
    overdueRate: total ? Math.round((lateDone + overduePending) / total * 100) : 0,
    onTimeRate: total ? Math.round(onTime / total * 100) : 0,
  }
})

const cells = computed(() => {
  return Array.from({ length: 42 }).map((_, i) => {
    const day = gridStart.value.add(i, 'day')
    const date = day.format('YYYY-MM-DD')
    return {
      date,
      dayNum: day.format('DD'),
      inMonth: day.month() === currentMonth.value.month(),
      isToday: day.isSame(dayjs(), 'day'),
      tasks: sortDayTasks(
        tasks.value.filter(t => t.planned_time && dayjs(t.planned_time).format('YYYY-MM-DD') === date)
      )
    }
  })
})

const selectedLabel = computed(() => dayjs(selectedDate.value).format('MM月DD日 ddd'))

const selectedTasks = computed(() =>
  sortDayTasks(tasks.value.filter(t =>
    t.planned_time && dayjs(t.planned_time).format('YYYY-MM-DD') === selectedDate.value
  ))
)

// 排序：关键事项置顶 → 有明确时间的按时间升序 → 无明确时间的排最下 → 同组按优先级
function sortDayTasks(list) {
  return [...list].sort((a, b) => {
    if (a.is_milestone && !b.is_milestone) return -1
    if (!a.is_milestone && b.is_milestone) return 1
    const tA = a.planned_time ? dayjs(a.planned_time) : null
    const tB = b.planned_time ? dayjs(b.planned_time) : null
    const hasTimeA = tA && (tA.hour() !== 0 || tA.minute() !== 0)
    const hasTimeB = tB && (tB.hour() !== 0 || tB.minute() !== 0)
    if (hasTimeA && !hasTimeB) return -1
    if (!hasTimeA && hasTimeB) return 1
    if (hasTimeA && hasTimeB) return tA.valueOf() - tB.valueOf()
    const rank = { P0: 0, P1: 1, P2: 2, P3: 3 }
    const pr = (rank[a.priority] ?? 3) - (rank[b.priority] ?? 3)
    if (pr !== 0) return pr
    return (b.created_at ? dayjs(b.created_at).valueOf() : 0) -
           (a.created_at ? dayjs(a.created_at).valueOf() : 0)
  })
}

async function load() {
  loading.value = true
  try {
    const start = gridStart.value.format('YYYY-MM-DD')
    const end = gridStart.value.add(42, 'day').format('YYYY-MM-DD')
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
watch(monthPeriod, loadNotes)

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

// 是否已逾期：精确到时刻，无具体时间的任务按当天结束前算
function isOverdue(task) {
  if (!task.planned_time || isRecordTask(task)) return false
  if (task.status === '已完成' || task.status === '已放弃' || task.status === '顺延') return false
  const planned = dayjs(task.planned_time)
  const due = planned.hour() === 0 && planned.minute() === 0 ? planned.endOf('day') : planned
  return due.isBefore(dayjs())
}

// 右侧任务列表与周视图保持一致，仅显示重要、逾期、延期、部分
function taskStatus(task) {
  if (task.status === '已完成' || task.status === '已放弃') return null
  if (task.priority === 'P0') return { key: 'urgent', text: '重要' }
  if (isOverdue(task)) return { key: 'delayed', text: '逾期' }
  if (task.status === '顺延') return { key: 'postponed', text: '延期' }
  if (task.status === '完成部分（挂起）') return { key: 'partial', text: '部分' }
  return null
}

async function loadLists() {
  try {
    lists.value = await listApi.list()
  } catch (e) {
    // 忽略
  }
}

function shiftMonth(delta) {
  currentMonth.value = currentMonth.value.add(delta, 'month')
  selectedDate.value = currentMonth.value.format('YYYY-MM-DD')
  pickerMonth.value = currentMonth.value.format('YYYY-MM')
  load()
}

function goThisMonth() {
  currentMonth.value = dayjs().startOf('month')
  selectedDate.value = dayjs().format('YYYY-MM-DD')
  pickerMonth.value = dayjs().format('YYYY-MM')
  load()
}

function pickThisMonth() {
  const today = dayjs()
  currentMonth.value = today.startOf('month')
  selectedDate.value = today.format('YYYY-MM-DD')
  pickerMonth.value = today.format('YYYY-MM')
  load()
}

function onMonthPick(v) {
  if (!v) return
  const d = dayjs(v + '-01')
  currentMonth.value = d
  selectedDate.value = d.format('YYYY-MM-DD')
  load()
}

function navGoto(which) {
  const today = dayjs()
  if (which === 'this') currentMonth.value = today.startOf('month')
  else if (which === 'prev') currentMonth.value = currentMonth.value.add(-1, 'month')
  else if (which === 'next') currentMonth.value = currentMonth.value.add(1, 'month')
  selectedDate.value = currentMonth.value.format('YYYY-MM-DD')
  pickerMonth.value = currentMonth.value.format('YYYY-MM')
  navVisible.value = false
  load()
}

function selectDate(date) {
  selectedDate.value = date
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
    : selectedDate.value
  editorVisible.value = true
}

async function toggleComplete(task, completed) {
  try {
    await taskApi.complete(task.id, completed)
    load()
  } catch (e) {
    ElMessage.error('更新失败')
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
  const q = route.query.month
  if (typeof q === 'string' && dayjs(q).isValid()) {
    currentMonth.value = dayjs(q).startOf('month')
    selectedDate.value = currentMonth.value.format('YYYY-MM-DD')
  }
  load()
  loadNotes()
})
</script>

<style scoped>
.month-page {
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

.month-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 300px;
  gap: 14px;
  align-items: stretch;
}

/* 右侧栏：任务列表面板在上，总结卡片置底与日历对齐 */
.side-col {
  display: flex;
  flex-direction: column;
  gap: 14px;
  min-height: 0;
}

.calendar-wrap {
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 10px;
  padding: 10px;
}

.weekday-row {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  padding: 4px 0 8px;
}

.weekday {
  text-align: center;
  font-size: 12px;
  color: var(--text-secondary);
}

.calendar-grid {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 4px;
}

.cell {
  min-height: 88px;
  border: 1px solid var(--border-light);
  border-radius: 8px;
  padding: 5px 6px;
  cursor: pointer;
  transition: all 0.15s;
  overflow: hidden;
}

.cell:hover {
  background: var(--bg-subtle);
  border-color: var(--border-color);
}

.cell.outside {
  opacity: 0.42;
}

.cell.today {
  border-color: var(--primary-border);
  background: var(--primary-soft);
}

.cell.selected {
  border-color: var(--primary-color);
  box-shadow: 0 0 0 2px rgba(64, 158, 255, 0.12);
}

.cell-day {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
}

.cell.today .cell-day {
  color: var(--primary-color);
}

.cell-tasks {
  margin-top: 3px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.mini-task {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  line-height: 16px;
  padding: 1px 3px;
  border-radius: 4px;
  background: var(--bg-sunken);
}

.mini-task:hover {
  background: var(--bg-hover);
}

.mini-task.done .mini-title {
  text-decoration: line-through;
  color: var(--text-secondary);
}

/* 月格子里关键事项样式 */
.mini-task.milestone {
  background: var(--milestone-bg);
  color: var(--milestone-text);
  font-weight: 500;
  border-left: 2px solid var(--milestone-flag);
}

.mini-task.milestone.done {
  background: var(--milestone-bg-soft);
  color: var(--milestone-text-dim);
}

.mini-flag {
  color: var(--milestone-flag);
  font-size: 10px;
  font-weight: bold;
  flex: none;
}

.mini-title {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.more {
  font-size: 10px;
  color: var(--text-secondary);
  padding-left: 4px;
}

.day-panel {
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 10px;
  padding: 14px;
}

/* 右栏底部：月计划总结卡片（置底对齐日历底部） */
.period-note-card {
  margin-top: auto;
  border: 1px solid var(--border-color);
  border-radius: 10px;
  padding: 12px;
  cursor: pointer;
  transition: border-color 0.15s, box-shadow 0.15s;
  background: var(--card-bg);
}
.period-note-card:hover {
  border-color: var(--primary-border);
  box-shadow: 0 0 0 2px rgba(64, 158, 255, 0.08);
}
.pnc-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--border-color);
}
.pnc-title {
  font-size: 14px;
  font-weight: 600;
}
.pnc-hint {
  font-size: 12px;
  color: var(--primary-color);
}
.pnc-body-wrap {
  position: relative;
  margin-top: 8px;
}
.pnc-body {
  font-size: 12px;
  line-height: 1.6;
  color: var(--text-secondary);
  max-height: 200px;
  overflow: hidden;
  padding-bottom: 18px;
}
.pnc-body-overflow {
  text-align: center;
  font-size: 11px;
  color: var(--text-faint);
  padding: 2px 0 0;
  margin-top: -14px;
  position: relative;
  z-index: 1;
  background: linear-gradient(to bottom, transparent 0%, var(--card-bg) 40%);
}
.pnc-body-overflow span {
  display: inline-block;
  padding: 0 8px;
  background: var(--card-bg);
}
.pnc-body :deep(.pnc-sec) { margin-bottom: 8px; }
.pnc-body :deep(.pnc-sec-h) {
  font-size: 11px;
  font-weight: 600;
  color: var(--primary-color);
  margin-bottom: 2px;
}
.pnc-body :deep(.pnc-empty) {
  color: var(--text-faint);
  text-align: center;
  margin: 40px 0;
  line-height: 1.8;
}
.pnc-body :deep(ul), .pnc-body :deep(ol) { padding-left: 16px; margin: 2px 0; }
.pnc-body :deep(h1), .pnc-body :deep(h2), .pnc-body :deep(h3) { font-size: 12px; margin: 4px 0; }

.panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}

.panel-title {
  font-size: 16px;
  font-weight: 600;
}

.panel-sub {
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 2px;
}

.panel-tasks {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.panel-empty {
  padding: 24px 0;
  text-align: center;
  font-size: 13px;
  color: var(--text-secondary);
}

.panel-task {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 6px;
  border-radius: 6px;
  cursor: pointer;
}

.panel-task:hover {
  background: var(--bg-hover);
}

.panel-task.done .panel-task-title {
  text-decoration: line-through;
  color: var(--text-secondary);
}

/* 面板里关键事项样式 */
.panel-task.milestone {
  background: var(--milestone-bg);
  border: 1px solid var(--milestone-border);
  color: var(--milestone-text);
  font-weight: 500;
}

.panel-task.milestone:hover {
  background: var(--milestone-bg-hover);
}

.panel-task.milestone.done {
  background: var(--milestone-bg-soft);
  border-color: var(--milestone-border-soft);
  color: var(--milestone-text-dim);
}

.panel-flag {
  color: var(--milestone-flag);
  font-size: 12px;
  font-weight: bold;
  flex: none;
}

.panel-task-title {
  flex: 1;
  font-size: 13px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.panel-status {
  font-size: 10px;
  font-weight: 600;
  flex: none;
}

.panel-status.status-urgent {
  color: var(--p0-color);
}

.panel-status.status-delayed,
.panel-status.status-postponed {
  color: var(--status-delay);
}

.panel-status.status-partial {
  color: #d48806;
}

.list-dot-mini {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  flex: none;
}

.list-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex: none;
  border: 1px solid rgba(0, 0, 0, 0.08);
}

.panel-list {
  font-size: 10px;
  padding: 1px 6px;
  border-radius: 10px;
  font-weight: 500;
  flex: none;
  max-width: 72px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.panel-check {
  background: var(--primary-soft);
  color: var(--primary-color);
}

.panel-record {
  background: var(--record-bg);
  color: var(--record-text);
}

.panel-record-mark {
  width: 14px;
  flex: none;
  font-size: 11px;
  color: var(--text-faint);
  text-align: center;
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
.stats-progress { margin-top: 14px; }
.progress-bar {
  display: flex;
  height: 10px;
  border-radius: 6px;
  overflow: hidden;
  background: var(--bg-page);
}
.progress-bar .segment { height: 100%; min-width: 1px; transition: width 0.3s; }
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
  .stats-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .month-layout {
    grid-template-columns: 1fr;
  }

  .day-panel {
    position: static;
  }

  .cell {
    min-height: 62px;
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
