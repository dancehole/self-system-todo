<template>
  <section class="notes-panel">
    <el-collapse :model-value="open ? ['notes'] : []" @change="(v) => (open = v.includes('notes'))">
      <el-collapse-item :title="`${title}`" name="notes">
        <el-tabs v-model="activeTab" class="note-tabs">
          <el-tab-pane v-for="k in kinds" :key="k.key" :label="k.label" :name="k.key">
            <div class="note-toolbar">
              <el-radio-group v-model="modes[k.key]" size="small">
                <el-radio-button label="edit">编辑</el-radio-button>
                <el-radio-button label="preview">预览</el-radio-button>
              </el-radio-group>
              <span v-if="updated[k.key]" class="note-time">
                更新于 {{ formatTime(updated[k.key]) }}
              </span>
            </div>

            <textarea
              v-if="modes[k.key] === 'edit'"
              v-model="drafts[k.key]"
              class="note-input"
              :placeholder="k.placeholder || '写点什么…支持 Markdown'"
            ></textarea>
            <div
              v-else
              class="note-preview markdown-content"
              v-html="rendered(drafts[k.key])"
            ></div>

            <div class="note-footer">
              <el-button size="small" type="primary" :loading="saving[k.key]" @click="save(k.key)">
                保存{{ k.label }}
              </el-button>
            </div>
          </el-tab-pane>
        </el-tabs>
      </el-collapse-item>
    </el-collapse>
  </section>
</template>

<script setup>
import { ref, reactive, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { marked } from 'marked'
import dayjs from 'dayjs'
import { periodicNoteApi } from '../utils/api'

const props = defineProps({
  title: { type: String, default: '计划与总结' },
  scope: { type: String, required: true },      // year / month / week
  period: { type: String, required: true },     // 2026 / 2026-11 / 2026-W45
  kinds: { type: Array, required: true },       // [{key,label,placeholder}]
  defaultOpen: { type: Boolean, default: false }
})

const open = ref(props.defaultOpen)
const activeTab = ref(props.kinds[0]?.key || 'plan')
const drafts = reactive({})
const modes = reactive({})
const updated = reactive({})
const saving = reactive({})

props.kinds.forEach(k => {
  drafts[k.key] = ''
  modes[k.key] = 'edit'
  updated[k.key] = null
  saving[k.key] = false
})

function formatTime(v) {
  return v ? dayjs(v).format('YYYY-MM-DD HH:mm') : ''
}

function rendered(text) {
  return text ? marked(text) : '<p class="empty-hint">暂无内容</p>'
}

async function load() {
  try {
    const notes = await periodicNoteApi.list(props.scope, props.period)
    props.kinds.forEach(k => {
      const found = notes.find(n => n.kind === k.key)
      drafts[k.key] = found?.content || ''
      updated[k.key] = found?.updated_at || null
    })
  } catch (e) {
    // 加载失败保持空白，可继续编辑
  }
}

async function save(kind) {
  saving[kind] = true
  try {
    const saved = await periodicNoteApi.save(props.scope, props.period, kind, drafts[kind] || '')
    updated[kind] = saved.updated_at
    ElMessage.success('已保存')
  } catch (e) {
    ElMessage.error('保存失败')
  } finally {
    saving[kind] = false
  }
}

watch(() => [props.scope, props.period], load, { immediate: true })
</script>

<style scoped>
.notes-panel {
  margin-top: 14px;
}

.notes-panel :deep(.el-collapse) {
  border: none;
}

.notes-panel :deep(.el-collapse-item__header) {
  font-size: 14px;
  font-weight: 600;
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 10px 10px 0 0;
  padding: 0 14px;
}

.notes-panel :deep(.el-collapse-item__wrap) {
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-top: none;
  border-radius: 0 0 10px 10px;
}

.notes-panel :deep(.el-collapse-item__content) {
  padding: 10px 14px 14px;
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
  min-height: 120px;
  padding: 10px;
  border: 1px solid var(--border-color);
  border-radius: 6px;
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
  min-height: 120px;
  padding: 10px;
  border: 1px dashed var(--border-color);
  border-radius: 6px;
  max-height: 320px;
  overflow-y: auto;
}

.empty-hint {
  color: var(--text-faint);
  font-size: 13px;
  margin: 0;
}

.note-footer {
  margin-top: 8px;
  display: flex;
  justify-content: flex-end;
}
</style>
