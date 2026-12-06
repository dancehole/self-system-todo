<template>
  <div class="year-page">
    <Teleport to="#cal-range">
      <span class="range-text">任务总量与完成量对比</span>
    </Teleport>

    <Teleport to="#cal-tools">
      <el-button size="small" @click="overviewVisible = true">
        <el-icon><DataAnalysis /></el-icon>
        总结
      </el-button>
      <ListFilter
        :lists="lists"
        :selected="filterState.selectedListIds"
        :inbox-only="filterState.inboxOnly"
        @update:selected="setListFilter"
        @update:inbox-only="setInboxOnly"
      />
      <el-button circle size="small" @click="shiftYear(-1)">
        <el-icon><ArrowLeft /></el-icon>
      </el-button>
      <el-date-picker
        v-model="pickerYear"
        type="year"
        size="small"
        format="YYYY年"
        value-format="YYYY"
        :shortcuts="yearShortcuts"
        @change="onYearPick"
      />
      <el-button circle size="small" @click="shiftYear(1)">
        <el-icon><ArrowRight /></el-icon>
      </el-button>
    </Teleport>

    <!-- 年度总结抽屉 -->
    <el-drawer v-model="overviewVisible" :with-header="false" size="520px" destroy-on-close>
      <div class="drawer-inner">
        <div class="drawer-title">年度总结 · 数据看板</div>
        <div class="stats-panel" v-loading="loading">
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
          scope="year"
          :period="String(year)"
        />
      </div>
    </el-drawer>

    <!-- 12 个月柱状对比 -->
    <div class="chart-card">
      <div class="chart-legend">
        <span class="legend-item"><i class="dot total"></i>总任务</span>
        <span class="legend-item"><i class="dot completed"></i>已完成</span>
      </div>
      <div class="chart">
        <div
          v-for="m in months"
          :key="m.month"
          class="chart-col"
          :class="{ current: isCurrentMonth(m), empty: !m.total }"
          @click="goMonth(m)"
        >
          <div class="bars">
            <div class="bar-track">
              <div
                class="bar total"
                :style="{ height: barHeight(m.total) }"
              >
                <span v-if="m.total" class="bar-num">{{ m.total }}</span>
              </div>
            </div>
            <div class="bar-track">
              <div
                class="bar completed"
                :style="{ height: barHeight(m.completed) }"
              >
                <span v-if="m.completed" class="bar-num">{{ m.completed }}</span>
              </div>
            </div>
          </div>
          <span class="month-name">{{ m.month }}月</span>
        </div>
      </div>
    </div>

    <!-- 12 个月卡片 -->
    <div class="month-grid">
      <div
        v-for="m in months"
        :key="'card' + m.month"
        class="month-card"
        :class="{ current: isCurrentMonth(m) }"
        title="单击进入月视图 · 双击设定月度目标"
        @click="onCardClick(m)"
        @dblclick="onCardDblclick(m)"
      >
        <div class="card-head">
          <span class="card-month">{{ m.month }}月</span>
          <span class="card-rate">{{ rate(m) }}%</span>
        </div>
        <div class="card-nums">
          <span class="num-completed">{{ m.completed }}</span>
          <span class="num-sep">/</span>
          <span class="num-total">{{ m.total }}</span>
        </div>
        <div class="card-bar">
          <div class="card-bar-fill" :style="{ width: rate(m) + '%' }"></div>
        </div>
        <div class="card-goal" @click.stop="openOverview(m)">
          <el-icon class="goal-icon"><Aim /></el-icon>
          <span class="goal-text" :class="{ empty: !overview(m).content }">
            {{ goalPreview(m) }}
          </span>
          <el-tag v-if="overview(m).content" size="small" type="success" effect="plain">已记录</el-tag>
        </div>
        <div class="card-foot">完成 {{ m.completed }} · 共 {{ m.total }}</div>
      </div>
    </div>

    <!-- 月度「计划与总结」编辑 -->
    <el-dialog
      v-model="monthDialogVisible"
      :title="`${overviewPeriod} 目标与完成情况`"
      width="560px"
      destroy-on-close
      @closed="load"
    >
      <NotesPanel
        title="计划与总结"
        scope="month"
        :period="overviewPeriod"
      />
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft, ArrowRight, Aim, DataAnalysis, Close } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import { taskApi, periodicNoteApi, listApi } from '../utils/api'
import NotesPanel from '../components/NotesPanel.vue'
import ListFilter from '../components/ListFilter.vue'
import { filterState, setListFilter, setInboxOnly, matchesTaskFilter } from '../utils/filter'

const router = useRouter()
const loading = ref(false)
const year = ref(dayjs().year())
const pickerYear = ref(String(dayjs().year()))
const yearShortcuts = [
  { text: '今年', value: () => String(dayjs().year()) },
  { text: '去年', value: () => String(dayjs().year() - 1) },
  { text: '明年', value: () => String(dayjs().year() + 1) },
]
const months = ref([])
const overviews = ref([])
const overviewVisible = ref(false)
const navVisible = ref(false)  // 保留占位，已不再使用
const monthDialogVisible = ref(false)
const overviewPeriod = ref('')
const yearTasks = ref([])

const lists = ref([])

// 年度数据看板
const periodStats = computed(() => {
  const list = yearTasks.value.filter(t => t.planned_time)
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

const maxTotal = computed(() =>
  Math.max(1, ...months.value.map(m => m.total))
)

const yearTotal = computed(() =>
  months.value.reduce((s, m) => s + m.total, 0)
)

const yearCompleted = computed(() =>
  months.value.reduce((s, m) => s + m.completed, 0)
)

const completionRate = computed(() =>
  yearTotal.value ? Math.round(yearCompleted.value / yearTotal.value * 100) : 0
)

const bestMonthLabel = computed(() => {
  const best = [...months.value].sort((a, b) => b.completed - a.completed)[0]
  return best && best.completed ? `${best.month}月(${best.completed})` : '-'
})

function barHeight(value) {
  if (!value) return '0%'
  return Math.max(4, Math.round(value / maxTotal.value * 100)) + '%'
}

function rate(m) {
  return m.total ? Math.round(m.completed / m.total * 100) : 0
}

function isCurrentMonth(m) {
  return year.value === dayjs().year() && m.month === dayjs().month() + 1
}

async function load() {
  loading.value = true
  try {
    const hasFilter = filterState.selectedListIds.length > 0 || filterState.inboxOnly
    const start = `${year.value}-01-01`
    const end = `${year.value + 1}-01-01`
    if (hasFilter) {
      const params = {}
      if (filterState.selectedListIds.length > 0) {
        params.list_id = filterState.selectedListIds
        params.include_inbox = filterState.inboxOnly
      }
      const [active, archived] = await Promise.all([
        taskApi.getRange(start, end, params),
        taskApi.getRange(start, end, { ...params, archived: true })
      ])
      const filtered = [...active, ...archived].filter(matchesTaskFilter)
      yearTasks.value = filtered
      months.value = Array.from({ length: 12 }, (_, index) => {
        const monthTasks = filtered.filter(t => dayjs(t.planned_time).month() === index)
        return {
          month: index + 1,
          total: monthTasks.length,
          completed: monthTasks.filter(t => t.status === '已完成').length
        }
      })
    } else {
      const data = await taskApi.getYearStats(year.value)
      months.value = data.months
      const all = await taskApi.getRange(start, end)
      yearTasks.value = all.filter(t => !t.is_template)
    }
    const ov = await periodicNoteApi.yearOverview(year.value)
    overviews.value = ov.months
  } catch (e) {
    ElMessage.error('加载年度统计失败')
  } finally {
    loading.value = false
  }
}

watch(() => [filterState.selectedListIds, filterState.inboxOnly], () => load(), { deep: true })

async function loadLists() {
  try { lists.value = await listApi.list() } catch (e) { /* ignore */ }
}

function overview(m) {
  return overviews.value.find(o => o.period === `${year.value}-${String(m.month).padStart(2, '0')}`) || { content: '' }
}

function goalPreview(m) {
  const content = overview(m).content
  if (!content) return '设定月度计划与总结'
  const plain = content.replace(/[#>*`\-\[\]]/g, '').replace(/\s+/g, ' ').trim()
  return plain.length > 26 ? plain.slice(0, 26) + '…' : plain
}

function openOverview(m) {
  overviewPeriod.value = `${year.value}-${String(m.month).padStart(2, '0')}`
  monthDialogVisible.value = true
}

// 单击/双击消歧：单击延迟跳转，双击取消跳转改为设定月度目标
let cardClickTimer = null
function onCardClick(m) {
  clearTimeout(cardClickTimer)
  cardClickTimer = setTimeout(() => goMonth(m), 220)
}

function onCardDblclick(m) {
  clearTimeout(cardClickTimer)
  openOverview(m)
}

function shiftYear(delta) {
  year.value += delta
  pickerYear.value = String(year.value)
  load()
}

function goThisYear() {
  year.value = dayjs().year()
  pickerYear.value = String(year.value)
  load()
}

function pickThisYear() {
  year.value = dayjs().year()
  pickerYear.value = String(year.value)
  load()
}

function onYearPick(v) {
  if (!v) return
  year.value = parseInt(v, 10)
  load()
}

function navGoto(which) {
  const now = dayjs().year()
  if (which === 'this') year.value = now
  else if (which === 'prev') year.value -= 1
  else if (which === 'next') year.value += 1
  pickerYear.value = String(year.value)
  navVisible.value = false
  load()
}

function goMonth(m) {
  router.push({ path: '/calendar', query: { view: 'month', month: `${year.value}-${String(m.month).padStart(2, '0')}` } })
}

onMounted(() => {
  loadLists()
  load()
})
</script>

<style scoped>
.year-page {
  min-width: 0;
}

.range-text {
  font-size: 13px;
  color: var(--text-secondary);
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

/* 汇总 */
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
.stat-card .stat-value { font-size: 24px; font-weight: 700; line-height: 1.2; color: var(--text-primary); }
.stat-card .stat-label { font-size: 12px; color: var(--text-secondary); margin-top: 4px; }
.stat-card .stat-sub { font-size: 12px; font-weight: 600; color: var(--text-secondary); margin-top: 2px; }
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

/* 图表 */
.chart-card {
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 10px;
  padding: 16px 18px 12px;
  margin-bottom: 16px;
}

.chart-legend {
  display: flex;
  gap: 16px;
  margin-bottom: 10px;
  font-size: 12px;
  color: var(--text-secondary);
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 5px;
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  display: inline-block;
}

.dot.total { background: var(--text-faint); }
.dot.completed { background: var(--success-color); }

.chart {
  display: grid;
  grid-template-columns: repeat(12, 1fr);
  gap: 6px;
  align-items: end;
}

.chart-col {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  padding: 4px 0;
  border-radius: 8px;
}

.chart-col:hover {
  background: var(--bg-hover);
}

.chart-col.current .month-name {
  color: var(--primary-color);
  font-weight: 600;
}

.bars {
  display: flex;
  align-items: flex-end;
  gap: 3px;
  height: 140px;
}

.bar-track {
  width: 14px;
  height: 100%;
  display: flex;
  align-items: flex-end;
  border-radius: 4px;
}

.bar {
  width: 100%;
  border-radius: 4px 4px 0 0;
  position: relative;
  min-height: 0;
  transition: height 0.3s;
}

.bar.total { background: var(--text-faint); }

.bar.completed { background: var(--success-color); }

.bar-num {
  position: absolute;
  top: -16px;
  left: 50%;
  transform: translateX(-50%);
  font-size: 10px;
  color: var(--text-secondary);
  white-space: nowrap;
}

.month-name {
  font-size: 12px;
  color: var(--text-secondary);
}

/* 月卡片 */
.month-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.month-card {
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 10px;
  padding: 14px 16px;
  cursor: pointer;
  transition: all 0.15s;
}

.month-card:hover {
  border-color: var(--primary-border);
  box-shadow: 0 2px 8px rgba(64, 158, 255, 0.08);
}

.month-card.current {
  border-color: var(--primary-color);
}

.card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.card-month {
  font-size: 14px;
  font-weight: 600;
}

.card-rate {
  font-size: 12px;
  color: var(--success-color);
  font-weight: 600;
}

.card-nums {
  margin: 8px 0 6px;
  display: flex;
  align-items: baseline;
  gap: 3px;
}

.num-completed {
  font-size: 22px;
  font-weight: 600;
}

.num-sep {
  color: var(--text-secondary);
}

.num-total {
  font-size: 14px;
  color: var(--text-secondary);
}

.card-bar {
  height: 6px;
  background: var(--bg-hover);
  border-radius: 3px;
  overflow: hidden;
}

.card-bar-fill {
  height: 100%;
  background: linear-gradient(90deg, #52c41a, #7fd14d);
  border-radius: 3px;
  transition: width 0.3s;
}

.card-foot {
  margin-top: 8px;
  font-size: 12px;
  color: var(--text-secondary);
}

.card-goal {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 8px;
  padding: 6px 8px;
  border-radius: 6px;
  background: var(--bg-sunken);
  min-height: 30px;
}

.card-goal:hover {
  background: var(--primary-soft);
}

.goal-icon {
  color: var(--primary-color);
  flex: none;
  font-size: 13px;
}

.goal-text {
  flex: 1;
  font-size: 12px;
  color: var(--text-color);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.goal-text.empty {
  color: var(--text-faint);
}

@media (max-width: 900px) {
  .stats-grid,
  .month-grid {
    grid-template-columns: repeat(2, 1fr);
  }

  .chart {
    gap: 2px;
  }

  .bar-track {
    width: 8px;
  }
}
</style>
