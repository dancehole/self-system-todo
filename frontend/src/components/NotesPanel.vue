<template>
  <section class="notes-panel">
    <div class="np-title">{{ title }}</div>
    <div class="note-toolbar">
      <el-radio-group v-model="mode" size="small">
        <el-radio-button label="edit">编辑</el-radio-button>
        <el-radio-button label="preview">预览</el-radio-button>
      </el-radio-group>
      <span v-if="updatedAt" class="note-time">更新于 {{ formatTime(updatedAt) }}</span>
    </div>

    <textarea
      v-if="mode === 'edit'"
      v-model="draft"
      class="note-input"
      :placeholder="placeholder"
    ></textarea>
    <div
      v-else
      class="note-preview markdown-content"
      v-html="rendered(draft)"
      @click="onPreviewClick"
    ></div>

    <div class="note-footer">
      <span v-if="mode === 'preview'" class="muted-hint">预览中可点击复选框</span>
      <el-button size="small" type="primary" :loading="saving" @click="save()">保存</el-button>
    </div>
  </section>
</template>

<script setup>
import { ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { marked } from 'marked'
import dayjs from 'dayjs'
import { periodicNoteApi } from '../utils/api'

const props = defineProps({
  title: { type: String, default: '计划与总结' },
  scope: { type: String, required: true },      // year / month / week
  period: { type: String, required: true },     // 2026 / 2026-11 / 2026-W45
  placeholder: { type: String, default: '记录本期的计划与总结…支持 Markdown（- [ ] 可勾选）' }
})

const KEEP_KEY = 'np.mode'

const draft = ref('')
const updatedAt = ref(null)
const saving = ref(false)
const mode = ref(localStorage.getItem(KEEP_KEY) || 'edit')
watch(mode, (v) => localStorage.setItem(KEEP_KEY, v))

function formatTime(v) {
  return v ? dayjs(v).format('YYYY-MM-DD HH:mm') : ''
}

// 渲染 Markdown，并把任务清单复选框变为可点击（去掉 disabled）
function rendered(text) {
  if (!text) return '<p class="empty-hint">暂无内容</p>'
  return marked(text)
    .replace(/<input([^>]*)type="checkbox"([^>]*)>/g, '<input$1type="checkbox" class="md-task"$2>')
    .replace(/\sdisabled(="")?/g, '')
}

// 预览区点击复选框 → 修改源文本 - [ ] ↔ - [x] 并自动保存
function onPreviewClick(e) {
  const cb = e.target.closest('input.md-task')
  if (!cb) return
  e.preventDefault()
  const boxes = Array.from(e.currentTarget.querySelectorAll('input.md-task'))
  const idx = boxes.indexOf(cb)
  if (idx < 0) return
  toggleTask(idx)
}

function toggleTask(idx) {
  const text = draft.value || ''
  let n = -1
  const next = text.replace(
    /(^|\n)([ \t]*[-*+][ \t]+\[)([ xX])(\])/g,
    (m, pre, mid, mark, close) => {
      n++
      if (n === idx) return pre + mid + (mark === ' ' ? 'x' : ' ') + close
      return m
    }
  )
  if (next !== text) {
    draft.value = next
    save(true)
  }
}

async function load() {
  try {
    const notes = await periodicNoteApi.list(props.scope, props.period)
    const found = notes.find(n => n.kind === 'note') || notes[0]
    draft.value = found?.content || ''
    updatedAt.value = found?.updated_at || null
  } catch (e) {
    draft.value = ''
    updatedAt.value = null
  }
}

async function save(silent = false) {
  saving.value = true
  try {
    const saved = await periodicNoteApi.save(props.scope, props.period, 'note', draft.value || '')
    updatedAt.value = saved.updated_at
    if (!silent) ElMessage.success('已保存')
  } catch (e) {
    if (!silent) ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

watch(() => [props.scope, props.period], load, { immediate: true })
</script>

<style scoped>
.notes-panel {
  margin-top: 14px;
}

.np-title {
  font-size: 14px;
  font-weight: 600;
  margin-bottom: 8px;
}

.note-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.note-time {
  font-size: 12px;
  color: var(--text-secondary);
}

.note-input {
  width: 100%;
  min-height: 180px;
  padding: 10px;
  border: 1px solid var(--border-color);
  border-radius: 8px;
  resize: vertical;
  font-family: inherit;
  font-size: 13px;
  line-height: 1.6;
  outline: none;
  background: var(--card-bg);
  box-sizing: border-box;
}

.note-input:focus {
  border-color: var(--primary-color);
}

.note-preview {
  min-height: 180px;
  padding: 10px;
  border: 1px dashed var(--border-color);
  border-radius: 8px;
  max-height: 520px;
  overflow-y: auto;
}

.note-preview :deep(input.md-task) {
  cursor: pointer;
  margin-right: 4px;
  vertical-align: middle;
}

.note-preview :deep(li.task-list-item) {
  list-style: none;
  margin-left: -18px;
}

.empty-hint {
  color: var(--text-faint);
  font-size: 13px;
  margin: 0;
}

.note-footer {
  margin-top: 8px;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 12px;
}

.muted-hint {
  font-size: 12px;
  color: var(--text-faint);
}
</style>
