<template>
  <div class="dt-panel">
    <div class="seg">
      <button
        type="button"
        :class="{ active: !draft.isRange }"
        @click="switchMode(false)"
      >日期</button>
      <button
        type="button"
        :class="{ active: draft.isRange }"
        @click="switchMode(true)"
      >时间段</button>
    </div>

    <div class="quick-row">
      <button
        v-for="q in quickPicks"
        :key="q.text"
        type="button"
        :title="q.text"
        :class="{ active: draft.date === q.date }"
        @click="pickDate(q.date)"
      >
        <el-icon><component :is="q.icon" /></el-icon>
      </button>
    </div>

    <div class="cal-head">
      <span class="cal-title">{{ viewMonth.format('YYYY年M月') }}</span>
      <div class="cal-nav">
        <button type="button" @click="shiftMonth(-1)">‹</button>
        <button type="button" @click="shiftMonth(1)">›</button>
      </div>
    </div>
    <div class="cal-grid">
      <span v-for="w in weekdays" :key="w" class="cal-weekday">{{ w }}</span>
      <button
        v-for="d in days"
        :key="d.date"
        type="button"
        class="cal-day"
        :class="{ muted: !d.inMonth, today: d.isToday, selected: d.date === draft.date }"
        @click="pickDate(d.date)"
      >{{ d.day }}</button>
    </div>

    <div class="rows">
      <!-- 时间 / 时间段 -->
      <div class="row" @click="toggleTimeRow">
        <el-icon><Clock /></el-icon>
        <span class="row-label">{{ draft.isRange ? '时间段' : '时间' }}</span>
        <span class="row-value">{{ timeText }}</span>
        <el-icon class="row-arrow"><ArrowRight /></el-icon>
      </div>
      <div v-if="activeRow === 'time'" class="row-detail">
        <div class="inline-fields">
          <el-time-picker
            v-model="draft.time"
            format="HH:mm"
            value-format="HH:mm"
            placeholder="开始时间"
            size="small"
          />
          <template v-if="draft.isRange">
            <span class="dash">-</span>
            <el-time-picker
              v-model="draft.timeEnd"
              format="HH:mm"
              value-format="HH:mm"
              placeholder="结束时间"
              size="small"
            />
          </template>
        </div>
        <button type="button" class="mini-clear" @click.stop="clearTime">清除时间</button>
      </div>

      <!-- 提醒 -->
      <div class="row" @click="toggleReminder">
        <el-icon><Bell /></el-icon>
        <span class="row-label">提醒</span>
        <span class="row-value">{{ reminderText }}</span>
        <el-icon class="row-arrow"><ArrowRight /></el-icon>
      </div>
      <div v-if="draft.reminder" class="row-detail">
        <div class="chips">
          <button
            v-for="p in presets"
            :key="p.value"
            type="button"
            :class="{ active: draft.reminderOffset === p.value }"
            @click.stop="pickReminder(p.value)"
          >{{ p.text }}</button>
          <button
            type="button"
            :class="{ active: draft.reminderOffset === null }"
            @click.stop="pickReminder(null)"
          >自定义</button>
        </div>
        <el-date-picker
          v-if="draft.reminderOffset === null"
          v-model="draft.reminderAt"
          type="datetime"
          format="YYYY-MM-DD HH:mm"
          value-format="YYYY-MM-DD HH:mm"
          size="small"
          placeholder="选择提醒时间"
          style="width: 100%; margin-top: 8px"
        />
        <span v-if="!draft.date" class="warn">请先选择日期</span>
      </div>

      <!-- 重复（时间段模式不支持） -->
      <template v-if="!draft.isRange">
        <div class="row" @click="toggleRepeatRow">
          <el-icon><RefreshRight /></el-icon>
          <span class="row-label">重复</span>
          <span class="row-value">{{ repeatText }}</span>
          <el-icon class="row-arrow"><ArrowRight /></el-icon>
        </div>
        <div v-if="activeRow === 'repeat'" class="row-detail">
          <div class="chips">
            <button
              v-for="f in freqs"
              :key="f.value"
              type="button"
              :class="{ active: draft.repeatFreq === f.value }"
              @click.stop="pickFreq(f.value)"
            >{{ f.text }}</button>
          </div>
        </div>

        <div v-if="draft.repeatFreq" class="row" @click="toggleRepeatEndRow">
          <el-icon><RefreshRight /></el-icon>
          <span class="row-label">结束重复</span>
          <span class="row-value">{{ repeatEndText }}</span>
          <el-icon class="row-arrow"><ArrowRight /></el-icon>
        </div>
        <div v-if="draft.repeatFreq && activeRow === 'repeatEnd'" class="row-detail">
          <div class="chips">
            <button type="button" :class="{ active: draft.repeatEndType === 'never' }" @click.stop="pickEndType('never')">一直重复</button>
            <button type="button" :class="{ active: draft.repeatEndType === 'until' }" @click.stop="pickEndType('until')">指定日期</button>
            <button type="button" :class="{ active: draft.repeatEndType === 'count' }" @click.stop="pickEndType('count')">重复次数</button>
          </div>
          <el-date-picker
            v-if="draft.repeatEndType === 'until'"
            v-model="draft.repeatUntil"
            type="date"
            value-format="YYYY-MM-DD"
            size="small"
            placeholder="结束日期"
            style="width: 100%; margin-top: 8px"
          />
          <div v-if="draft.repeatEndType === 'count'" class="count-row">
            <span>重复</span>
            <el-input-number
              v-model="draft.repeatCount"
              :min="2"
              :max="999"
              size="small"
              controls-position="right"
            />
            <span>次后结束</span>
          </div>
        </div>
      </template>
    </div>

    <div class="panel-actions">
      <el-button size="small" @click="clearAll">清除</el-button>
      <el-button size="small" type="primary" @click="confirm">确定</el-button>
    </div>
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import dayjs from 'dayjs'
import { ElMessage } from 'element-plus'
import {
  Sunny, Sunrise, Calendar, Moon, Clock, Bell, RefreshRight, ArrowRight
} from '@element-plus/icons-vue'
import {
  emptyTimeValue, REMINDER_PRESETS, REPEAT_FREQS, formatTimeValue
} from '../utils/timePanel'

const props = defineProps({
  modelValue: { type: Object, default: null }
})
const emit = defineEmits(['confirm', 'clear'])

const draft = reactive({ ...emptyTimeValue() })
const activeRow = ref('')
const viewMonth = ref(dayjs().startOf('month'))

const weekdays = ['日', '一', '二', '三', '四', '五', '六']
const presets = REMINDER_PRESETS
const freqs = REPEAT_FREQS

const quickPicks = computed(() => [
  { text: '今天', icon: Sunny, date: dayjs().format('YYYY-MM-DD') },
  { text: '明天', icon: Sunrise, date: dayjs().add(1, 'day').format('YYYY-MM-DD') },
  { text: '7天后', icon: Calendar, date: dayjs().add(7, 'day').format('YYYY-MM-DD') },
  { text: '下周一', icon: Moon, date: dayjs().add(1, 'week').startOf('week').add(1, 'day').format('YYYY-MM-DD') }
])

const days = computed(() => {
  const start = viewMonth.value.startOf('month')
  const gridStart = start.subtract(start.day(), 'day')
  return Array.from({ length: 42 }, (_, i) => {
    const d = gridStart.add(i, 'day')
    return {
      date: d.format('YYYY-MM-DD'),
      day: d.date(),
      inMonth: d.month() === viewMonth.value.month(),
      isToday: d.isSame(dayjs(), 'day')
    }
  })
})

const timeText = computed(() => {
  if (draft.isRange) {
    if (!draft.time && !draft.timeEnd) return '未设置'
    return `${draft.time || '--:--'} - ${draft.timeEnd || '--:--'}`
  }
  return draft.time || '全天'
})

const reminderText = computed(() => {
  if (!draft.reminder) return '未开启'
  if (draft.reminderOffset === 60) return '提前1小时'
  if (draft.reminderOffset === 1440) return '提前1天'
  return draft.reminderAt ? `自定义 ${draft.reminderAt}` : '自定义'
})

const repeatText = computed(() => {
  const freq = REPEAT_FREQS.find(f => f.value === draft.repeatFreq)
  return freq ? freq.text : '未开启'
})

const repeatEndText = computed(() => {
  if (draft.repeatEndType === 'until') {
    return draft.repeatUntil ? `${draft.repeatUntil} 结束` : '未选日期'
  }
  if (draft.repeatEndType === 'count') return `${draft.repeatCount} 次后结束`
  return '一直重复'
})

watch(
  () => props.modelValue,
  (val) => {
    Object.assign(draft, emptyTimeValue(), val || {})
    const base = draft.date ? dayjs(draft.date) : dayjs()
    viewMonth.value = base.startOf('month')
    activeRow.value = ''
  },
  { immediate: true, deep: true }
)

function pickDate(date) {
  if (draft.date === date) {
    draft.date = ''
    return
  }
  draft.date = date
  const d = dayjs(date)
  viewMonth.value = d.startOf('month')
}

function shiftMonth(offset) {
  viewMonth.value = viewMonth.value.add(offset, 'month')
}

function switchMode(isRange) {
  if (draft.isRange === isRange) return
  draft.isRange = isRange
  if (isRange) {
    if (!draft.time) draft.time = '09:00'
    if (!draft.timeEnd) draft.timeEnd = '10:00'
    // 时间段不支持重复
    draft.repeatFreq = ''
    draft.repeatEndType = 'never'
    draft.repeatUntil = ''
  } else {
    draft.timeEnd = ''
  }
}

function toggleTimeRow() {
  if (activeRow.value === 'time') {
    if (draft.time || draft.timeEnd) {
      clearTime()
    } else {
      activeRow.value = ''
    }
    return
  }
  activeRow.value = 'time'
}

function clearTime() {
  draft.time = ''
  draft.timeEnd = ''
  activeRow.value = ''
}

function toggleReminder() {
  draft.reminder = !draft.reminder
  if (draft.reminder && draft.reminderOffset === null && !draft.reminderAt) {
    draft.reminderOffset = 60
  }
}

function pickReminder(offset) {
  if (draft.reminderOffset === offset) {
    draft.reminder = false
    draft.reminderOffset = 60
    draft.reminderAt = ''
    return
  }
  draft.reminder = true
  draft.reminderOffset = offset
  if (offset !== null) draft.reminderAt = ''
}

function toggleRepeatRow() {
  if (activeRow.value === 'repeat') {
    if (draft.repeatFreq) {
      draft.repeatFreq = ''
      draft.repeatEndType = 'never'
      draft.repeatUntil = ''
      draft.repeatCount = 3
      activeRow.value = ''
    } else {
      activeRow.value = ''
    }
    return
  }
  activeRow.value = 'repeat'
}

function pickFreq(freq) {
  if (draft.repeatFreq === freq) {
    draft.repeatFreq = ''
    draft.repeatEndType = 'never'
    draft.repeatUntil = ''
    return
  }
  draft.repeatFreq = freq
}

function toggleRepeatEndRow() {
  activeRow.value = activeRow.value === 'repeatEnd' ? '' : 'repeatEnd'
}

function pickEndType(type) {
  if (draft.repeatEndType === type && type !== 'never') {
    draft.repeatEndType = 'never'
    return
  }
  draft.repeatEndType = type
}

function clearAll() {
  Object.assign(draft, emptyTimeValue())
  activeRow.value = ''
  emit('clear')
}

function confirm() {
  if (!draft.date) {
    if (draft.time || draft.timeEnd || draft.reminder || draft.repeatFreq) {
      ElMessage.warning('请先选择日期')
      return
    }
    emit('clear')
    return
  }
  if (draft.isRange && !draft.timeEnd) {
    ElMessage.warning('请选择结束时间')
    return
  }
  if (draft.reminder && draft.reminderOffset === null && !draft.reminderAt) {
    ElMessage.warning('请选择提醒时间')
    return
  }
  if (draft.repeatFreq && draft.repeatEndType === 'until' && !draft.repeatUntil) {
    ElMessage.warning('请选择结束日期')
    return
  }
  emit('confirm', {
    ...draft,
    summary: formatTimeValue(draft)
  })
}
</script>

<style scoped>
.dt-panel {
  width: 100%;
  font-size: 13px;
  color: var(--text-primary);
}

.seg {
  display: flex;
  background: var(--bg-subtle);
  border-radius: 8px;
  padding: 3px;
  margin-bottom: 10px;
}

.seg button {
  flex: 1;
  border: none;
  background: transparent;
  border-radius: 6px;
  padding: 5px 0;
  font-size: 13px;
  color: var(--text-secondary);
  cursor: pointer;
}

.seg button.active {
  background: var(--surface-color);
  color: var(--text-primary);
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}

.quick-row {
  display: flex;
  justify-content: space-around;
  margin-bottom: 8px;
}

.quick-row button {
  width: 38px;
  height: 34px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: none;
  border-radius: 8px;
  background: transparent;
  color: var(--text-regular);
  font-size: 18px;
  cursor: pointer;
}

.quick-row button:hover,
.quick-row button.active {
  background: var(--primary-soft);
  color: var(--primary-color);
}

.cal-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: 4px 0 6px;
}

.cal-title {
  font-size: 14px;
  font-weight: 600;
}

.cal-nav button {
  border: none;
  background: transparent;
  font-size: 16px;
  color: var(--text-secondary);
  cursor: pointer;
  padding: 0 6px;
}

.cal-grid {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 2px;
  margin-bottom: 10px;
}

.cal-weekday {
  text-align: center;
  font-size: 12px;
  color: var(--text-faint);
  padding: 2px 0;
}

.cal-day {
  height: 32px;
  border: none;
  background: transparent;
  border-radius: 50%;
  color: var(--text-primary);
  cursor: pointer;
  font-size: 13px;
}

.cal-day:hover {
  background: var(--bg-hover);
}

.cal-day.muted {
  color: var(--text-faint);
}

.cal-day.today {
  color: var(--primary-color);
  font-weight: 600;
}

.cal-day.selected {
  background: var(--primary-color);
  color: #fff;
}

.rows {
  border-top: 1px solid var(--border-color);
}

.row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 9px 2px;
  border-bottom: 1px solid var(--border-color);
  cursor: pointer;
  color: var(--text-regular);
}

.row:hover {
  background: var(--bg-hover);
}

.row-label {
  flex: none;
}

.row-value {
  flex: 1;
  text-align: right;
  color: var(--text-secondary);
  font-size: 12px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.row-arrow {
  color: var(--text-faint);
  font-size: 12px;
}

.row-detail {
  padding: 10px 2px;
  border-bottom: 1px solid var(--border-color);
  background: var(--bg-subtle);
}

.inline-fields {
  display: flex;
  align-items: center;
  gap: 6px;
}

.inline-fields :deep(.el-date-editor) {
  flex: 1;
  min-width: 0;
}

.dash {
  color: var(--text-faint);
}

.mini-clear {
  margin-top: 6px;
  border: none;
  background: transparent;
  color: var(--text-secondary);
  font-size: 12px;
  cursor: pointer;
}

.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.chips button {
  border: 1px solid var(--border-color);
  background: var(--surface-color);
  color: var(--text-regular);
  border-radius: 14px;
  padding: 3px 10px;
  font-size: 12px;
  cursor: pointer;
}

.chips button.active {
  border-color: var(--primary-color);
  color: var(--primary-color);
  background: var(--primary-soft);
}

.count-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 8px;
  font-size: 12px;
  color: var(--text-secondary);
}

.warn {
  display: block;
  margin-top: 6px;
  font-size: 11px;
  color: var(--status-delay);
}

.panel-actions {
  display: flex;
  gap: 8px;
  margin-top: 12px;
}

.panel-actions .el-button {
  flex: 1;
  margin: 0;
}
</style>
