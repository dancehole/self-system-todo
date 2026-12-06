<template>
  <el-dialog
    :model-value="visible"
    :title="`快速添加 · ${dateLabel}`"
    width="420px"
    append-to-body
    destroy-on-close
    close-on-click-modal
    :before-close="onBeforeClose"
    @update:model-value="close"
    @opened="focusInput"
    @closed="resetForm"
  >
    <el-input
      ref="inputRef"
      v-model="title"
      placeholder="输入任务标题，回车保存；/ 调用检查单"
      size="large"
      @keyup.enter="save"
    />
    <div class="quick-row">
      <span class="quick-label">优先级</span>
      <el-radio-group v-model="priority" size="small">
        <el-radio-button
          v-for="p in priorityOptions"
          :key="p.value"
          :label="p.value"
        >
          {{ p.text }}
        </el-radio-button>
      </el-radio-group>
    </div>
    <div class="quick-row">
      <span class="quick-label">时间</span>
      <el-time-select
        v-model="time"
        start="00:00"
        step="00:30"
        end="23:30"
        placeholder="默认全天"
        clearable
        style="width: 140px"
      />
      <label class="quick-check">
        <el-checkbox v-model="isMilestone" size="small" />
        <span>关键事项</span>
      </label>
    </div>
    <template #footer>
      <span class="quick-hint">回车保存，Esc 关闭</span>
      <el-button size="small" @click="close(false)">取消</el-button>
      <el-button size="small" type="primary" @click="save">保存</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import dayjs from 'dayjs'
import { taskApi } from '../utils/api'

const props = defineProps({
  visible: { type: Boolean, default: false },
  date: { type: String, required: true },
  listId: { type: Number, default: null }
})

const emit = defineEmits(['update:visible', 'created', 'invoke'])

const inputRef = ref(null)
const title = ref('')
const priority = ref('P2')
const time = ref('')
const isMilestone = ref(false)
const saving = ref(false)

const priorityOptions = [
  { value: 'P0', text: 'P0 紧急' },
  { value: 'P1', text: 'P1 高' },
  { value: 'P2', text: 'P2 中' },
  { value: 'P3', text: 'P3 低' }
]

// 脏数据：有输入内容或改过默认选项
const dirty = computed(() => {
  return !!title.value.trim()
    || priority.value !== 'P2'
    || !!time.value
    || isMilestone.value
})

function resetForm() {
  title.value = ''
  priority.value = 'P2'
  time.value = ''
  isMilestone.value = false
  saving.value = false
}

const dateLabel = computed(() => {
  const d = dayjs(props.date)
  if (!d.isValid()) return props.date
  if (d.isSame(dayjs(), 'day')) return `今天 ${d.format('MM月DD日')}`
  return d.format('MM月DD日 ddd')
})

function focusInput() {
  nextTick(() => inputRef.value?.focus())
}

function close(val) {
  emit('update:visible', val)
}

async function onBeforeClose(done) {
  if (!dirty.value) { done(); return }
  try {
    await ElMessageBox.confirm('当前有未保存的内容，确定放弃吗？', '关闭确认', {
      confirmButtonText: '放弃',
      cancelButtonText: '继续编辑',
      type: 'warning'
    })
    done()
  } catch {
    // 用户点"继续编辑"或 Esc — 留在弹窗里
  }
}

async function save() {
  const text = title.value.trim()
  if (!text) {
    inputRef.value?.focus()
    return
  }
  // 输入 / 开头：交给父组件打开检查单调用
  if (text.startsWith('/')) {
    title.value = ''
    close(false)
    emit('invoke')
    return
  }
  if (saving.value) return
  saving.value = true
  try {
    const planned = time.value ? `${props.date}T${time.value}:00` : `${props.date}T00:00:00`
    await taskApi.createTask({
      title: text,
      priority: priority.value,
      planned_time: planned,
      is_milestone: isMilestone.value,
      list_id: props.listId || null
    })
    ElMessage.success('已添加')
    title.value = ''
    time.value = ''
    isMilestone.value = false
    priority.value = 'P2'
    emit('created')
    close(false)
  } catch (e) {
    ElMessage.error('添加失败')
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.quick-row {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 14px;
}

.quick-label {
  font-size: 13px;
  color: var(--text-secondary);
  width: 44px;
}

.quick-hint {
  float: left;
  font-size: 12px;
  color: var(--text-faint);
  line-height: 24px;
}

.quick-check {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: var(--text-secondary);
  cursor: pointer;
}
</style>
