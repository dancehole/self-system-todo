<template>
  <div class="task-editor">
    <div class="editor-toolbar-top">
      <div class="left">
        <el-checkbox
          v-if="!recordMode"
          :model-value="isCompleted"
          :disabled="!taskId"
          @change="toggleComplete"
        />
        <span class="toolbar-hint">{{ recordMode ? '记录' : (isCompleted ? '已完成' : '待完成') }}</span>
      </div>
      <div class="right">
        <el-button
          v-if="taskId"
          link
          size="small"
          @click="toggleArchive"
        >
          {{ form.is_archived ? '恢复' : '归档' }}
        </el-button>
        <el-popover
          v-if="taskId && isOverdue"
          placement="bottom-end"
          :width="240"
          trigger="click"
        >
          <template #reference>
            <el-button link size="small" type="warning">顺延</el-button>
          </template>
          <div class="postpone-panel">
            <span class="postpone-tip">顺延到（默认今天，不设具体时刻）</span>
            <el-date-picker
              v-model="postponeDate"
              type="date"
              size="small"
              value-format="YYYY-MM-DD"
              :clearable="false"
              style="width: 100%"
            />
            <el-button
              type="primary"
              size="small"
              class="postpone-confirm"
              @click="doPostpone"
            >确认顺延</el-button>
          </div>
        </el-popover>
        <el-button link size="small" @click="tryClose">
          <el-icon><Close /></el-icon>
        </el-button>
      </div>
    </div>

    <el-input
      v-model="form.title"
      type="textarea"
      class="title-input"
      placeholder="准备做什么？"
      maxlength="255"
      :autosize="{ minRows: 1, maxRows: 6 }"
      resize="none"
    />

    <div class="meta-row">
      <label v-if="!recordMode" class="schedule-switch">
        <span>排期</span>
        <el-switch v-model="hasSchedule" size="small" />
      </label>
      <el-popover
        v-model:visible="timePanelOpen"
        placement="bottom-start"
        :width="294"
        trigger="click"
        :disabled="!recordMode && !hasSchedule"
      >
        <template #reference>
          <button
            type="button"
            class="time-trigger"
            :disabled="!recordMode && !hasSchedule"
          >
            <el-icon><Calendar /></el-icon>
            <span>{{ timeSummary || (recordMode ? '记录日期时间' : '计划完成时间') }}</span>
          </button>
        </template>
        <DateTimePanel
          :model-value="timePanelValue"
          @confirm="applyTimePanel"
          @clear="clearTimePanel"
        />
      </el-popover>
      <el-select v-model="form.list_id" placeholder="收集箱" clearable size="small" class="list-select">
        <el-option
          v-for="item in lists"
          :key="item.id"
          :label="item.name"
          :value="item.id"
        >
          <span class="list-option">
            <span class="list-dot" :style="{ background: item.color }"></span>
            {{ item.name }}
            <span v-if="item.list_type === 'record'" class="record-tag">记录</span>
          </span>
        </el-option>
      </el-select>
      <el-select v-if="!recordMode" v-model="form.priority" size="small" class="priority-select">
        <el-option v-for="p in priorityOptions" :key="p.value" :label="p.label" :value="p.value">
          <span :class="`priority-${p.value.toLowerCase()}`">{{ p.label }}</span>
        </el-option>
      </el-select>
      <label v-if="!recordMode" class="schedule-switch">
        <span>关键事项</span>
        <el-switch v-model="form.is_milestone" size="small" />
      </label>
    </div>

    <!-- Markdown 编辑器 -->
    <div class="editor-section">
      <div class="section-head">
        <div class="section-left">
          <span class="section-title">详情</span>
          <el-button
            v-if="form.content"
            link size="small"
            class="toggle-expand"
            @click="detailsExpanded = !detailsExpanded"
          >
            {{ detailsExpanded ? '收起' : '展开' }}
          </el-button>
        </div>
        <el-radio-group v-model="editorMode" size="small">
          <el-radio-button label="edit">编辑</el-radio-button>
          <el-radio-button label="preview">预览</el-radio-button>
          <el-radio-button label="split">分屏</el-radio-button>
        </el-radio-group>
      </div>

      <div v-if="editorMode !== 'preview'" class="md-toolbar">
        <button type="button" title="加粗" @click="insertMarkdown('**', '**')">B</button>
        <button type="button" title="标题" @click="insertLine('## ')">H</button>
        <button type="button" title="列表" @click="insertLine('- ')">•</button>
        <button type="button" title="待办" @click="insertLine('- [ ] ')">☑</button>
        <button type="button" title="引用" @click="insertLine('> ')">❝</button>
        <button type="button" title="代码" @click="insertMarkdown('`', '`')">&lt;/&gt;</button>
        <button type="button" title="链接" @click="insertMarkdown('[', '](url)')">🔗</button>
      </div>

      <div class="md-body" :class="['expandable', detailsExpanded ? 'is-expanded' : 'is-collapsed', `mode-${editorMode}`]">
        <textarea
          v-if="editorMode !== 'preview'"
          ref="mdInput"
          v-model="form.content"
          class="md-input"
          placeholder="写下任务详情，支持 Markdown…"
          @blur="onEditBlur"
        ></textarea>
        <div
          v-if="editorMode !== 'edit'"
          class="md-preview markdown-content preview-dblclick"
          v-html="renderedContent"
          @dblclick="onPreviewDblClick"
          title="双击进入编辑"
        ></div>
      </div>
    </div>

    <!-- 标签 -->
    <div class="editor-section">
      <div class="section-head">
        <span class="section-title">标签</span>
      </div>
      <div class="tags-row">
        <el-tag
          v-for="tag in localTags"
          :key="tag.id || tag.tag_name"
          effect="plain"
          closable
          size="small"
          :style="{
            color: tag.tag_color || '#409eff',
            borderColor: tag.tag_color || '#409eff'
          }"
          @close="removeTag(tag)"
        >
          {{ tag.tag_name }}
        </el-tag>
        <el-input
          v-model="tagInput"
          size="small"
          placeholder="输入标签后回车"
          class="tag-input"
          @keyup.enter="addTag"
        />
      </div>
    </div>

    <!-- 子任务 -->
    <div v-if="taskId && !recordMode" class="editor-section">
      <div class="section-head">
        <span class="section-title">{{ task?.template_id ? '检查项' : '子任务' }}</span>
        <span class="subtask-count">{{ childrenDone }}/{{ children.length }}</span>
      </div>
      <div class="subtask-list">
        <div v-for="child in children" :key="child.id" class="subtask-item">
          <el-checkbox
            :model-value="child.status === '已完成'"
            @click.stop
            @change="(val) => toggleChild(child, val)"
          />
          <span
            class="subtask-title"
            :class="{ done: child.status === '已完成' }"
            title="点击打开子任务"
            @click.stop="openSubtask(child)"
          >
            {{ child.title }}
          </span>
          <span v-if="child.planned_time" class="subtask-date">
            {{ dayjs(child.planned_time).format('MM-DD') }}
          </span>
          <el-icon class="subtask-open" @click.stop="openSubtask(child)"><ArrowRight /></el-icon>
          <el-button link size="small" @click.stop="removeChild(child)">
            <el-icon><Delete /></el-icon>
          </el-button>
        </div>
        <el-input
          v-model="subtaskInput"
          size="small"
          placeholder="添加子任务后回车"
          @keyup.enter="addSubtask"
        />
      </div>
    </div>

    <!-- 更多属性 -->
    <el-collapse v-if="!recordMode" v-model="advancedOpen" class="advanced">
      <el-collapse-item title="更多属性" name="advanced">
        <div class="advanced-grid">
          <label>
            <span>状态</span>
            <el-select v-model="form.status" size="small" @change="onStatusChange">
              <el-option v-for="s in statusOptions" :key="s" :label="s" :value="s" />
            </el-select>
          </label>
          <label>
            <span>工作量
              <el-tooltip placement="bottom" effect="light" :show-after="200">
                <template #content>
                  <div style="max-width:340px;line-height:1.7;font-size:13px">
                    <div style="font-weight:600;margin-bottom:4px;color:#e6a23c">⚡ 2 分钟内能完成的事</div>
                    <div style="margin-bottom:10px">比如订机票、打电话 — <b>不要记 todo</b>，现在立刻就做，没有记录的意义。</div>
                    <div style="font-weight:600;margin-bottom:4px;color:#409eff">📌 短期任务（2–10 min）</div>
                    <div style="margin-bottom:10px">知道具体多久能完成（上课 40min、面试 30min）— <b>不需要计时</b>，时间已明确。</div>
                    <div style="font-weight:600;margin-bottom:4px;color:#67c23a">🎯 中期任务（30 min–7 天）</div>
                    <div style="margin-bottom:10px">不确定花多久，但有明确完成标志（整理资料完成为止、做计划并发出去等）— <b>需要计时</b>。</div>
                    <div style="font-weight:600;margin-bottom:4px;color:#909399">♾️ 长期任务（1 天以上）</div>
                    <div>无明确完成 flag，需长期迭代维护（小红书运营、互联网项目等）— <b>需要计时</b>。</div>
                  </div>
                </template>
                <el-icon style="cursor:help;color:#a8abb2;vertical-align:middle;margin-left:3px" size="13"><QuestionFilled /></el-icon>
              </el-tooltip>
            </span>
            <el-select v-model="form.workload_type" size="small">
              <el-option v-for="w in workloadOptions" :key="w" :label="w" :value="w" />
            </el-select>
          </label>
          <label>
            <span>四象限</span>
            <el-select v-model="form.quadrant" size="small" clearable placeholder="未分类">
              <el-option v-for="q in quadrantOptions" :key="q" :label="q" :value="q" />
            </el-select>
          </label>
          <label class="readonly-field">
            <span>创建时间</span>
            <em>{{ formatDateTime(form.created_at) }}</em>
          </label>
          <label class="readonly-field">
            <span>完成时间</span>
            <em>{{ formatDateTime(form.end_time) }}</em>
          </label>
        </div>

        <!-- 计时区块：仅中期/长期任务显示 -->
        <div class="timer-block" v-if="form.workload_type === '中期任务' || form.workload_type === '长期任务'">
          <div class="timer-row">
            <span class="timer-label">
              <el-icon style="margin-right:4px"><Timer /></el-icon>
              计时
            </span>
            <div class="timer-display" :class="{ running: timerRunning }">
              {{ formatTimer(timerDisplay) }}
            </div>
            <div class="timer-btns">
              <template v-if="!timerRunning">
                <el-button
                  size="small"
                  type="success"
                  plain
                  @click="startTimer"
                  :disabled="!taskId || form.status === '已完成'"
                >开始</el-button>
              </template>
              <template v-else>
                <el-button
                  size="small"
                  type="warning"
                  plain
                  @click="pauseTimer"
                >暂停</el-button>
              </template>
              <el-button
                size="small"
                plain
                @click="resetTimer"
                :disabled="!taskId"
              >重置</el-button>
            </div>
          </div>
          <div class="timer-sub">
            累计时长 <b>{{ formatTimer(totalDuration) }}</b>
            <span v-if="timerStartedAt" class="timer-since">
              · {{ timerRunning ? '进行中' : '已暂停' }}
            </span>
          </div>
        </div>
      </el-collapse-item>
    </el-collapse>

    <div class="editor-footer">
      <el-button
        v-if="taskId"
        type="danger"
        plain
        size="small"
        @click="removeTask"
      >
        删除
      </el-button>
      <div class="footer-right">
        <el-button size="small" @click="tryClose">取消</el-button>
        <el-button type="primary" size="small" :loading="saving" @click="save">
          保存
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, nextTick, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Close, Delete, Calendar, ArrowRight, Timer, QuestionFilled } from '@element-plus/icons-vue'
import { marked } from 'marked'
import dayjs from 'dayjs'
import { taskApi, tagApi } from '../utils/api'
import DateTimePanel from './DateTimePanel.vue'
import { timeValueFromTask, timeFieldsFromValue, formatTimeValue } from '../utils/timePanel'

const props = defineProps({
  task: { type: Object, default: null },
  lists: { type: Array, default: () => [] },
  defaultDate: { type: String, default: '' },
  defaultListId: { type: Number, default: null }
})

const emit = defineEmits(['saved', 'close', 'deleted', 'archived', 'open-subtask', 'restore-task'])

const priorityOptions = [
  { label: 'P0 最高', value: 'P0' },
  { label: 'P1 重要', value: 'P1' },
  { label: 'P2 普通', value: 'P2' },
  { label: 'P3 较低', value: 'P3' }
]
const statusOptions = ['未开始', '计划中', '进行中', '完成部分（挂起）', '已完成', '已放弃', '已挂起（停滞）', '顺延']
const workloadOptions = ['短期任务', '中期任务', '长期任务', '周期任务', '定时任务']
const quadrantOptions = ['重要紧急', '重要不紧急', '紧急不重要', '不重要不紧急']

const taskId = computed(() => props.task?.id || null)
const isCompleted = computed(() => form.value.status === '已完成')

// 当前所选清单是否为"只记录"清单
const recordMode = computed(() => {
  const target = props.lists.find(l => l.id === form.value.list_id)
  return !!target && target.list_type === 'record'
})

// 待办是否已排期（记录清单固定有日期）
const hasSchedule = computed({
  get: () => !!form.value.planned_time,
  set: (val) => {
    form.value.planned_time = val
      ? `${props.defaultDate || dayjs().format('YYYY-MM-DD')}T00:00:00`
      : null
  }
})

const editorMode = ref('preview')
const mdInput = ref(null)
const saving = ref(false)
const advancedOpen = ref(JSON.parse(localStorage.getItem('te.adv') || '[]'))
const tagInput = ref('')
const subtaskInput = ref('')
const localTags = ref([])
const children = ref([])
const postponeDate = ref(dayjs().format('YYYY-MM-DD'))
const timePanelOpen = ref(false)
const detailsExpanded = ref(localStorage.getItem('te.det') === '1')

// 原始快照 —— 用于检测关闭时是否有未保存修改
const originalSnapshot = ref('')

// 持久化折叠面板状态
watch(advancedOpen, (v) => localStorage.setItem('te.adv', JSON.stringify(v)), { deep: true })
watch(detailsExpanded, (v) => localStorage.setItem('te.det', v ? '1' : '0'))

function buildSnapshot() {
  return JSON.stringify({
    title: form.value.title,
    content: form.value.content,
    priority: form.value.priority,
    quadrant: form.value.quadrant,
    workload_type: form.value.workload_type,
    status: form.value.status,
    is_milestone: form.value.is_milestone,
    planned_time: form.value.planned_time,
    list_id: form.value.list_id,
    is_archived: form.value.is_archived,
    time_end: form.value.time_end,
    reminder_offset: form.value.reminder_offset,
    reminder_at: form.value.reminder_at,
    repeat_freq: form.value.repeat_freq,
    repeat_end_type: form.value.repeat_end_type,
    repeat_until: form.value.repeat_until,
    repeat_count: form.value.repeat_count,
    duration: form.value.duration,
    timer_started_at: form.value.timer_started_at
  })
}

const dirty = computed(() => originalSnapshot.value !== buildSnapshot())

// 时间面板当前值 / 展示文案
const timePanelValue = computed(() => timeValueFromTask(form.value))
const timeSummary = computed(() => formatTimeValue(timePanelValue.value))

function applyTimePanel(value) {
  Object.assign(form.value, timeFieldsFromValue(value))
  timePanelOpen.value = false
}

function clearTimePanel() {
  Object.assign(form.value, timeFieldsFromValue(null))
  timePanelOpen.value = false
}

// 当前任务是否已逾期（记录清单、已完成/放弃/顺延 不算）
const isOverdue = computed(() => {
  if (!taskId.value || recordMode.value) return false
  if (['已完成', '已放弃', '顺延'].includes(form.value.status)) return false
  if (!form.value.planned_time) return false
  const p = dayjs(form.value.planned_time)
  const due = p.hour() === 0 && p.minute() === 0 ? p.endOf('day') : p
  return due.isBefore(dayjs())
})

function formatDateTime(value) {
  return value ? dayjs(value).format('YYYY-MM-DD HH:mm') : '—'
}

const childrenDone = computed(() =>
  children.value.filter(c => c.status === '已完成').length
)

const form = ref(createBlank())

const renderedContent = computed(() =>
  form.value.content ? marked(form.value.content) : '<p class="empty-hint">暂无内容</p>'
)

function onPreviewDblClick() {
  editorMode.value = 'edit'
  nextTick(() => mdInput.value?.focus())
}

let blurTimer = null
function onEditBlur() {
  clearTimeout(blurTimer)
  // split 模式下同时显示 textarea+preview，blur 不切；只在纯 edit 模式下自动切 preview
  if (editorMode.value !== 'edit') return
  blurTimer = setTimeout(() => {
    if (editorMode.value === 'edit' && document.activeElement !== mdInput.value) {
      editorMode.value = 'preview'
    }
  }, 120)
}

function createBlank() {
  return {
    title: '',
    content: '',
    priority: 'P2',
    quadrant: null,
    workload_type: '短期任务',
    status: '未开始',
    is_milestone: false,
    // 待办默认不排期；从日历入口打开时才带上日期
    planned_time: props.defaultDate ? `${props.defaultDate}T00:00:00` : null,
    list_id: props.defaultListId,
    parent_id: null,
    is_archived: false,
    time_end: null,
    reminder_offset: null,
    reminder_at: null,
    repeat_freq: null,
    repeat_end_type: null,
    repeat_until: null,
    repeat_count: null,
    created_at: null,
    end_time: null,
    duration: 0,
    timer_started_at: null,
    tags: []
  }
}

function fillForm(task) {
  if (!task) {
    form.value = createBlank()
    localTags.value = []
    children.value = []
    return
  }
  form.value = {
    title: task.title || '',
    content: task.content || '',
    priority: task.priority || 'P2',
    quadrant: task.quadrant || null,
    workload_type: task.workload_type || '短期任务',
    status: task.status || '未开始',
    is_milestone: !!task.is_milestone,
    planned_time: task.planned_time
      ? dayjs(task.planned_time).format('YYYY-MM-DDTHH:mm:ss')
      : null,
    list_id: task.list_id || null,
    parent_id: task.parent_id || null,
    is_archived: !!task.is_archived,
    time_end: task.time_end || null,
    reminder_offset: task.reminder_offset ?? null,
    reminder_at: task.reminder_at || null,
    repeat_freq: task.repeat_freq || null,
    repeat_end_type: task.repeat_end_type || null,
    repeat_until: task.repeat_until || null,
    repeat_count: task.repeat_count ?? null,
    created_at: task.created_at || null,
    end_time: task.end_time || null,
    duration: task.duration ?? 0,
    timer_started_at: task.timer_started_at
      ? dayjs(task.timer_started_at).format('YYYY-MM-DDTHH:mm:ss')
      : null
  }
  localTags.value = task.tags ? [...task.tags] : []
  children.value = task.children ? [...task.children] : []
  originalSnapshot.value = buildSnapshot()
}

watch(() => props.defaultDate, () => {
  if (!props.task) fillForm(null)
})

// === 计时逻辑 ===
const timerRunning = ref(false)
let timerIntervalId = null

// 全局注册表：{ taskId: { duration, timer_started_at } }
// 用于页面关闭时自动停止计时
function ensureRegistry() {
  if (!window.__timingRegistry) window.__timingRegistry = {}
  return window.__timingRegistry
}
function registerTiming() {
  if (!taskId.value || !form.value.timer_started_at) return
  ensureRegistry()[taskId.value] = {
    duration: form.value.duration || 0,
    timer_started_at: form.value.timer_started_at
  }
}
function unregisterTiming() {
  if (!taskId.value) return
  const reg = ensureRegistry()
  if (reg[taskId.value]) delete reg[taskId.value]
}
function updateRegistry() {
  if (taskId.value && form.value.timer_started_at) {
    registerTiming()
  } else {
    unregisterTiming()
  }
}

function getTimerElapsed() {
  if (!form.value.timer_started_at) return 0
  const start = dayjs(form.value.timer_started_at)
  return Math.max(0, Math.floor((Date.now() - start.valueOf()) / 1000))
}

const timerStartedAt = computed(() => form.value.timer_started_at)
const timerDisplay = computed(() => (form.value.duration || 0) + getTimerElapsed())
const totalDuration = computed(() => form.value.duration || 0)

function formatTimer(totalSeconds) {
  if (!totalSeconds || totalSeconds < 0) totalSeconds = 0
  const h = Math.floor(totalSeconds / 3600)
  const m = Math.floor((totalSeconds % 3600) / 60)
  const s = totalSeconds % 60
  const pad = (n) => String(n).padStart(2, '0')
  return h > 0 ? `${pad(h)}:${pad(m)}:${pad(s)}` : `${pad(m)}:${pad(s)}`
}

function startTimerTick() {
  stopTimerTick()
  timerIntervalId = setInterval(() => {
    // 触发 computed 重算
  }, 1000)
}
function stopTimerTick() {
  if (timerIntervalId) {
    clearInterval(timerIntervalId)
    timerIntervalId = null
  }
}

function startTimer() {
  if (!taskId.value) return
  form.value.timer_started_at = dayjs().format('YYYY-MM-DDTHH:mm:ss')
  // 开始计时自动切状态为进行中
  if (form.value.status !== '已完成' && form.value.status !== '进行中') {
    form.value.status = '进行中'
  }
  timerRunning.value = true
  startTimerTick()
  updateRegistry()
}

function pauseTimer() {
  // 累加已过时长到 duration
  const elapsed = getTimerElapsed()
  if (elapsed > 0) {
    form.value.duration = (form.value.duration || 0) + elapsed
  }
  form.value.timer_started_at = null
  timerRunning.value = false
  stopTimerTick()
  updateRegistry()
}

function resetTimer() {
  form.value.duration = 0
  form.value.timer_started_at = null
  timerRunning.value = false
  stopTimerTick()
  updateRegistry()
}

function onStatusChange() {
  // 如果状态改为非进行中，停止计时
  if (form.value.status !== '进行中' && timerRunning.value) {
    pauseTimer()
  }
  // 如果改为进行中，恢复计时
  if (form.value.status === '进行中' && !timerRunning.value && form.value.timer_started_at) {
    timerRunning.value = true
    startTimerTick()
  }
}

// 监听 timer_started_at 的变化自动管理计时器
watch(() => form.value.timer_started_at, (val) => {
  if (val && !timerRunning.value) {
    timerRunning.value = true
    startTimerTick()
  } else if (!val && timerRunning.value) {
    timerRunning.value = false
    stopTimerTick()
  }
}, { immediate: true })

// 切换任务/清空时重置计时器状态
watch(() => props.task?.id, () => {
  timerRunning.value = false
  stopTimerTick()
  // 新任务如果正在计时，自动恢复
  if (props.task?.id && props.task.timer_started_at) {
    // fillForm 后 form.value.timer_started_at 已有值，上面的 watch 会自动启动
  }
}, { flush: 'sync' })

onUnmounted(() => {
  stopTimerTick()
})

// 切到"只记录"清单时，记录必须有日期
watch(recordMode, (val) => {
  if (val && !form.value.planned_time) hasSchedule.value = true
})

const payload = () => {
  // 如果计时还在运行（timer_started_at 非空），先把前端显示的总时长传给后端
  // 后端会自己计算 elapsed 并累加。这里传的是前端累计 duration（不含未保存的 running 时间）
  // 如果用户按"暂停"再"保存"，duration 已在前端累加完成；如果直接"保存"，后端补算剩余 elapsed
  let durationToSave = form.value.duration || 0
  let timerStartedToSave = form.value.timer_started_at || null
  return {
    title: form.value.title.trim(),
    content: form.value.content,
    priority: form.value.priority,
    quadrant: form.value.quadrant || null,
    workload_type: form.value.workload_type,
    status: form.value.status,
    is_milestone: form.value.is_milestone,
    planned_time: form.value.planned_time,
    time_end: form.value.time_end,
    reminder_offset: form.value.reminder_offset,
    reminder_at: form.value.reminder_at,
    repeat_freq: form.value.repeat_freq,
    repeat_end_type: form.value.repeat_end_type,
    repeat_until: form.value.repeat_until,
    repeat_count: form.value.repeat_count,
    list_id: form.value.list_id || null,
    parent_id: form.value.parent_id || null,
    duration: durationToSave,
    timer_started_at: timerStartedToSave
  }
}

async function save() {
  if (!form.value.title.trim()) {
    ElMessage.warning('请填写任务标题')
    return
  }

  // === 保存前：如果计时正在运行，先把 running 段结算到 duration ===
  if (form.value.timer_started_at) {
    const elapsed = getTimerElapsed()
    if (elapsed > 0) {
      form.value.duration = (form.value.duration || 0) + elapsed
    }
    // 重置起点为当前时刻，保持计时继续但不重复累加
    form.value.timer_started_at = dayjs().format('YYYY-MM-DDTHH:mm:ss')
  }

  updateRegistry() // 保存后注册表同步最新起点

  saving.value = true
  try {
    let saved
    if (taskId.value) {
      saved = await taskApi.updateTask(taskId.value, payload())
    } else {
      saved = await taskApi.createTask({
        ...payload(),
        tags: localTags.value
          .filter(t => !t.id)
          .map(t => ({ tag_name: t.tag_name, tag_color: t.tag_color }))
      })
    }
    ElMessage.success(taskId.value ? '已保存' : '任务已创建')
    emit('saved', saved)
    if (!taskId.value) emit('close')
  } catch (e) {
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

async function toggleComplete(val) {
  if (!taskId.value) return

  // 勾选完成：如果计时中，先停计时并累加时长
  if (val && form.value.timer_started_at) {
    const elapsed = getTimerElapsed()
    if (elapsed > 0) {
      form.value.duration = (form.value.duration || 0) + elapsed
    }
    form.value.timer_started_at = null
    await taskApi.updateTask(taskId.value, {
      duration: form.value.duration,
      timer_started_at: null
    })
    timerRunning.value = false
    stopTimerTick()
  }

  try {
    const updated = await taskApi.complete(taskId.value, val)
    form.value.status = updated.status
    form.value.end_time = updated.end_time
    // 重复任务完成后会推进到下一次，同步时间
    form.value.planned_time = updated.planned_time
      ? dayjs(updated.planned_time).format('YYYY-MM-DDTHH:mm:ss')
      : null
    form.value.time_end = updated.time_end || null
    form.value.reminder_at = updated.reminder_at || null
    emit('saved', updated)
  } catch (e) {
    ElMessage.error('更新失败')
  }
}

async function doPostpone() {
  if (!taskId.value) return
  const date = postponeDate.value || dayjs().format('YYYY-MM-DD')
  try {
    const updated = await taskApi.updateTask(taskId.value, {
      status: '顺延',
      planned_time: `${date}T00:00:00`
    })
    form.value.status = updated.status
    form.value.planned_time = updated.planned_time
    form.value.end_time = updated.end_time
    ElMessage.success(`已顺延到 ${date}`)
    emit('saved', updated)
  } catch (e) {
    ElMessage.error('顺延失败')
  }
}

async function toggleArchive() {  if (!taskId.value) return
  try {
    const updated = form.value.is_archived
      ? await taskApi.unarchive(taskId.value)
      : await taskApi.archive(taskId.value)
    form.value.is_archived = updated.is_archived
    ElMessage.success(updated.is_archived ? '已归档' : '已恢复')
    emit('archived', updated)
  } catch (e) {
    ElMessage.error('操作失败')
  }
}

async function removeTask() {
  try {
    await ElMessageBox.confirm('删除后无法恢复，确定删除该任务？', '删除任务', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await taskApi.deleteTask(taskId.value)
    ElMessage.success('已删除')
    emit('deleted', taskId.value)
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('删除失败')
  }
}

async function addTag() {
  const name = tagInput.value.trim()
  if (!name) return
  if (localTags.value.some(t => t.tag_name === name)) {
    tagInput.value = ''
    return
  }
  const draft = { tag_name: name, tag_color: '#409eff' }
  if (taskId.value) {
    try {
      const created = await tagApi.create(taskId.value, draft)
      localTags.value.push(created)
    } catch (e) {
      ElMessage.error('添加标签失败')
    }
  } else {
    localTags.value.push(draft)
  }
  tagInput.value = ''
}

async function removeTag(tag) {
  if (tag.id) {
    try {
      await tagApi.delete(tag.id)
    } catch (e) {
      ElMessage.error('删除标签失败')
      return
    }
  }
  localTags.value = localTags.value.filter(t => (t.id || t.tag_name) !== (tag.id || tag.tag_name))
}

async function openSubtask(child) {
  emit('open-subtask', child)
}

async function addSubtask() {
  const title = subtaskInput.value.trim()
  if (!title || !taskId.value) return
  try {
    const created = await taskApi.createTask({
      title,
      parent_id: taskId.value,
      planned_time: form.value.planned_time,
      list_id: form.value.list_id
    })
    children.value.push(created)
    subtaskInput.value = ''
  } catch (e) {
    ElMessage.error('添加子任务失败')
  }
}

async function toggleChild(child, val) {
  try {
    const updated = await taskApi.complete(child.id, val)
    const index = children.value.findIndex(c => c.id === child.id)
    if (index > -1) children.value[index] = updated
  } catch (e) {
    ElMessage.error('更新子任务失败')
  }
}

async function removeChild(child) {
  try {
    await taskApi.deleteTask(child.id)
    children.value = children.value.filter(c => c.id !== child.id)
  } catch (e) {
    ElMessage.error('删除子任务失败')
  }
}

function insertMarkdown(before, after = '') {
  const el = mdInput.value
  if (!el) return
  const start = el.selectionStart
  const end = el.selectionEnd
  const text = form.value.content || ''
  const selected = text.slice(start, end)
  form.value.content = text.slice(0, start) + before + selected + after + text.slice(end)
  nextTick(() => {
    el.focus()
    el.selectionStart = start + before.length
    el.selectionEnd = start + before.length + selected.length
  })
}

function insertLine(prefix) {
  const el = mdInput.value
  if (!el) return
  const start = el.selectionStart
  const text = form.value.content || ''
  const lineStart = text.lastIndexOf('\n', start - 1) + 1
  form.value.content = text.slice(0, lineStart) + prefix + text.slice(lineStart)
  nextTick(() => {
    el.focus()
    el.selectionStart = el.selectionEnd = start + prefix.length
  })
}

async function tryClose() {
  // 新增任务（taskId 为空）—— 就算 dirty 也说明内容还没真正创建，直接关闭不弹框
  if (!taskId.value) {
    emit('close')
    return
  }
  if (!dirty.value) {
    emit('close')
    return
  }
  try {
    await ElMessageBox.confirm('有未保存的修改，是否保存？', '关闭任务', {
      confirmButtonText: '保存',
      cancelButtonText: '不保存',
      distinguishCancelAndClose: true,
      type: 'warning'
    })
    // 用户点"保存"
    await save()
    emit('close')
  } catch (action) {
    if (action === 'cancel') {
      // 用户点"不保存"
      emit('close')
    }
    // action === 'close' —— 用户点遮罩/右上角 X，留在当前页
  }
}

// 暴露给父组件：dirty 状态 + tryClose 拦截逻辑
defineExpose({ dirty, tryClose })

// 切换任务时的 dirty 拦截（用户在列表中点了另一个任务，或点了新建）
watch(() => props.task, async (val, oldVal) => {
  // 首次加载（immediate）、或切换到同一个任务 id —— 直接 fillForm
  if (!oldVal || val?.id === oldVal?.id) {
    fillForm(val)
  } else if (oldVal?.id && dirty.value) {
    // 有旧任务 id 且 dirty —— 弹框拦截（不管新 task 是 null 还是另一个 id）
    let actionTaken = false
    try {
      await ElMessageBox.confirm('有未保存的修改，是否保存后切换？', '切换任务', {
        confirmButtonText: '保存并切换',
        cancelButtonText: '不保存切换',
        distinguishCancelAndClose: true,
        type: 'warning'
      })
      await save()
      actionTaken = true
    } catch (action) {
      if (action === 'close') {
        // 用户点遮罩/X，取消切换 —— emit 让父组件恢复 editingTask
        emit('restore-task', oldVal)
        return
      }
      // cancel —— 不保存切换，继续 fillForm
      actionTaken = true
    }
    fillForm(val)
  } else {
    fillForm(val)
  }

  // 不管哪种路径，fillForm 之后都要加载子任务/标签树
  if (val?.id) {
    try {
      const tree = await taskApi.getTaskTree(val.id)
      children.value = tree.children || []
      localTags.value = tree.tags || []
    } catch (e) {
      // 忽略子任务加载失败
    }
  }
}, { flush: 'sync', immediate: true })
</script>

<style scoped>
.task-editor {
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding: 4px 2px 8px;
}

.editor-toolbar-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.editor-toolbar-top .left {
  display: flex;
  align-items: center;
  gap: 6px;
}

.toolbar-hint {
  font-size: 12px;
  color: var(--text-secondary);
}

.title-input :deep(.el-textarea__inner) {
  min-height: 36px !important;
  padding: 0;
  border: none;
  box-shadow: none;
  font-size: 20px;
  font-weight: 600;
  line-height: 36px;
  resize: none;
}

.title-input :deep(.el-textarea__inner:focus) {
  box-shadow: none;
}

.meta-row {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  align-items: center;
}

.time-trigger {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 24px;
  padding: 0 10px;
  border: 1px solid var(--border-color);
  border-radius: 6px;
  background: var(--surface-color);
  color: var(--text-regular);
  font-size: 12px;
  cursor: pointer;
  max-width: 260px;
}

.time-trigger span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.time-trigger:hover:not(:disabled) {
  border-color: var(--primary-color);
  color: var(--primary-color);
}

.time-trigger:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.schedule-switch {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--text-secondary);
}

.record-tag {
  margin-left: auto;
  font-size: 10px;
  color: var(--primary-color);
  background: var(--primary-soft);
  border-radius: 6px;
  padding: 1px 5px;
}

.list-select {
  width: 130px;
}

.priority-select {
  width: 110px;
}

.list-option {
  display: flex;
  align-items: center;
  gap: 6px;
}

.list-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.editor-section {
  border-top: 1px solid var(--border-color);
  padding-top: 10px;
}

.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.section-left {
  display: flex;
  align-items: center;
  gap: 6px;
}

.toggle-expand {
  padding: 0;
  height: auto;
  font-size: 12px;
}

.section-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary);
}

.md-toolbar {
  display: flex;
  gap: 4px;
  padding: 4px 6px;
  background: var(--bg-sunken);
  border: 1px solid var(--border-color);
  border-bottom: none;
  border-radius: 6px 6px 0 0;
}

.md-toolbar button {
  border: none;
  background: transparent;
  cursor: pointer;
  width: 26px;
  height: 24px;
  border-radius: 4px;
  color: var(--text-secondary);
  font-size: 13px;
}

.md-toolbar button:hover {
  background: var(--bg-hover);
  color: var(--text-color);
}

.md-body {
  display: flex;
  gap: 10px;
}

.md-body.expandable.is-collapsed {
  max-height: 180px;
  overflow: hidden;
  position: relative;
}

.md-body.expandable.is-collapsed::after {
  content: '';
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  height: 28px;
  background: linear-gradient(to bottom, transparent, var(--card-bg));
  pointer-events: none;
}

.md-body.expandable.is-expanded {
  max-height: none;
}

.md-input {
  flex: 1;
  min-height: 160px;
  padding: 10px;
  border: 1px solid var(--border-color);
  border-radius: 0 0 6px 6px;
  resize: vertical;
  font-family: inherit;
  font-size: 14px;
  line-height: 1.6;
  outline: none;
  background: var(--card-bg);
}

.mode-preview .md-input {
  border-radius: 6px;
}

.md-preview {
  flex: 1;
  min-height: 160px;
  padding: 10px;
  border: 1px solid var(--border-color);
  border-radius: 6px;
  background: var(--card-bg);
  line-height: 1.7;
  overflow-y: auto;
}

.md-preview.preview-dblclick { cursor: text; }
.md-preview.preview-dblclick :deep(img) { max-width: 500px; cursor: zoom-in; }
.md-preview.preview-dblclick :deep(a) { cursor: inherit; }

.mode-split .md-preview {
  min-height: 200px;
}

.empty-hint {
  color: var(--text-faint);
  font-size: 13px;
}

.tags-row {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.tag-input {
  width: 130px;
}

.tag-input :deep(.el-input__wrapper) {
  box-shadow: none;
  border: 1px dashed var(--border-color);
}

.subtask-count {
  font-size: 12px;
  color: var(--text-secondary);
}

.subtask-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.subtask-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 6px;
  border-radius: 5px;
}

.subtask-item:hover {
  background: var(--bg-hover);
}

.subtask-title {
  flex: 1;
  font-size: 13px;
  cursor: pointer;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.subtask-title:hover {
  color: var(--primary-color);
}

.subtask-date {
  flex: none;
  font-size: 11px;
  color: var(--text-faint);
}

.subtask-open {
  flex: none;
  font-size: 12px;
  color: var(--text-faint);
  cursor: pointer;
}

.subtask-open:hover {
  color: var(--primary-color);
}

.subtask-title.done {
  color: var(--text-secondary);
  text-decoration: line-through;
}

.advanced {
  border-top: 1px solid var(--border-color);
}

.advanced :deep(.el-collapse-item__header) {
  font-size: 13px;
  color: var(--text-secondary);
  height: 34px;
  border-bottom: none;
}

.advanced :deep(.el-collapse-item__wrap) {
  border-bottom: none;
}

.advanced-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.advanced-grid label {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 12px;
  color: var(--text-secondary);
}

.advanced-grid .readonly-field em {
  font-style: normal;
  font-size: 13px;
  color: var(--text-regular);
  padding: 5px 0;
}

.postpone-panel {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.postpone-tip {
  font-size: 12px;
  color: var(--text-secondary);
}

.postpone-confirm {
  width: 100%;
}

.switch-line {
  flex-direction: row !important;
  align-items: center;
  justify-content: space-between;
}

.editor-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-top: 1px solid var(--border-color);
  padding-top: 12px;
}

.footer-right {
  display: flex;
  gap: 8px;
  margin-left: auto;
}

@media (max-width: 768px) {
  .md-body {
    flex-direction: column;
  }

  .advanced-grid {
    grid-template-columns: 1fr;
  }
}

.timer-block {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px dashed var(--border-color);
}

.timer-row {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.timer-label {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary);
  display: inline-flex;
  align-items: center;
}

.timer-display {
  font-family: 'SF Mono', Consolas, Monaco, monospace;
  font-size: 22px;
  font-weight: 600;
  color: var(--text-regular);
  letter-spacing: 1px;
  min-width: 90px;
  text-align: center;
  padding: 2px 10px;
  background: var(--bg-sunken);
  border-radius: 6px;
  border: 1px solid var(--border-color);
  transition: all 0.3s;
}

.timer-display.running {
  color: #52c41a;
  border-color: #52c41a;
  background: rgba(82, 196, 26, 0.08);
  animation: timer-pulse 2s ease-in-out infinite;
}

@keyframes timer-pulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(82, 196, 26, 0); }
  50% { box-shadow: 0 0 0 6px rgba(82, 196, 26, 0.15); }
}

.timer-btns {
  display: flex;
  gap: 6px;
  margin-left: auto;
}

.timer-sub {
  margin-top: 6px;
  font-size: 12px;
  color: var(--text-faint);
}

.timer-sub b {
  font-family: 'SF Mono', Consolas, Monaco, monospace;
  color: var(--text-secondary);
  font-weight: 500;
}

.timer-since {
  margin-left: 4px;
}
</style>
