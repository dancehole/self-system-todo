<template>
  <div class="year-page">
    <Teleport to="#cal-range">
      <span class="range-text">任务总量与完成量对比</span>
    </Teleport>

    <Teleport to="#cal-tools">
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
      <span class="year-label">{{ year }}</span>
      <el-button circle size="small" @click="shiftYear(1)">
        <el-icon><ArrowRight /></el-icon>
      </el-button>
      <el-button size="small" @click="goThisYear">今年</el-button>
    </Teleport>

    <!-- 年度计划与总结 -->
    <NotesPanel
      title="年度计划与总结"
      scope="year"
      :period="String(year)"
      :kinds="yearNoteKinds"
      :default-open="true"
    />

    <!-- 全年汇总 -->
    <div class="summary-row" v-loading="loading">
      <div class="summary-card">
        <span class="summary-num">{{ yearTotal }}</span>
        <span class="summary-label">全年任务</span>
      </div>
      <div class="summary-card">
        <span class="summary-num done">{{ yearCompleted }}</span>
        <span class="summary-label">已完成</span>
      </div>
      <div class="summary-card">
        <span class="summary-num">{{ completionRate }}%</span>
        <span class="summary-label">完成率</span>
      </div>
      <div class="summary-card">
        <span class="summary-num best">{{ bestMonthLabel }}</span>
        <span class="summary-label">完成最多</span>
      </div>
    </div>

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
          <span class="goal-text" :class="{ empty: !overview(m).goal }">
            {{ goalPreview(m) }}
          </span>
          <el-tag v-if="overview(m).review" size="small" type="success" effect="plain">已复盘</el-tag>
        </div>
        <div class="card-foot">完成 {{ m.completed }} · 共 {{ m.total }}</div>
      </div>
    </div>

    <!-- 月度目标 / 完成情况编辑 -->
    <el-dialog
      v-model="overviewVisible"
      :title="`${overviewPeriod} 目标与完成情况`"
      width="560px"
      destroy-on-close
    >
      <NotesPanel
        title="月度目标与复盘"
        scope="month"
        :period="overviewPeriod"
        :kinds="monthNoteKinds"
        :default-open="true"
      />
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft, ArrowRight, Aim } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import { taskApi, periodicNoteApi, listApi } from '../utils/api'
import NotesPanel from '../components/NotesPanel.vue'
import ListFilter from '../components/ListFilter.vue'
import { filterState, setListFilter, setInboxOnly, matchesTaskFilter } from '../utils/filter'

const router = useRouter()
const loading = ref(false)
const year = ref(dayjs().year())
const months = ref([])
const overviews = ref([])
const overviewVisible = ref(false)
const overviewPeriod = ref('')

const lists = ref([])

const yearNoteKinds = [
  { key: 'plan', label: '年度计划', placeholder: '今年的整体目标、关键计划…支持 Markdown' },
  { key: 'summary', label: '年度总结', placeholder: '年底回顾：收获、遗憾、明年展望…' }
]

const monthNoteKinds = [
  { key: 'goal', label: '月度总目标', placeholder: '这个月最想完成的目标…' },
  { key: 'review', label: '完成情况', placeholder: '实际完成情况、得失复盘…' }
]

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
    if (hasFilter) {
      // 复用日期范围接口，在前端对收集箱与清单取并集，保持三个日历视图一致
      const params = {}
      if (filterState.selectedListIds.length > 0) {
        params.list_id = filterState.selectedListIds
        params.include_inbox = filterState.inboxOnly
      }
      const start = `${year.value}-01-01`
      const end = `${year.value + 1}-01-01`
      const [active, archived] = await Promise.all([
        taskApi.getRange(start, end, params),
        taskApi.getRange(start, end, { ...params, archived: true })
      ])
      const filtered = [...active, ...archived].filter(matchesTaskFilter)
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
  return overviews.value.find(o => o.period === `${year.value}-${String(m.month).padStart(2, '0')}`) || { goal: '', review: '' }
}

function goalPreview(m) {
  const goal = overview(m).goal
  if (!goal) return '设定月度目标'
  const plain = goal.replace(/[#>*`\-\[\]]/g, '').replace(/\s+/g, ' ').trim()
  return plain.length > 26 ? plain.slice(0, 26) + '…' : plain
}

function openOverview(m) {
  overviewPeriod.value = `${year.value}-${String(m.month).padStart(2, '0')}`
  overviewVisible.value = true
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
  load()
}

function goThisYear() {
  year.value = dayjs().year()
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

.year-label {
  font-size: 18px;
  font-weight: 600;
  min-width: 64px;
  text-align: center;
}

/* 汇总 */
.summary-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin-bottom: 16px;
}

.summary-card {
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 10px;
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.summary-num {
  font-size: 24px;
  font-weight: 600;
}

.summary-num.done { color: var(--success-color); }

.summary-num.best {
  font-size: 18px;
  color: var(--primary-color);
}

.summary-label {
  font-size: 12px;
  color: var(--text-secondary);
}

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
  .summary-row,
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
