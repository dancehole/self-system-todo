<template>
  <div class="sticky-page" :class="{ 'show-editor': !!current }">
    <!-- 顶部 header：标题 + 搜索 + 新建便签 -->
    <header class="page-head">
      <div class="head-left">
        <h1 class="page-title">便签</h1>
        <span class="page-sub">随手记，自动保存</span>
      </div>
      <div class="head-right">
        <el-input
          v-model="keyword"
          placeholder="搜索便签"
          clearable
          size="small"
          class="head-search"
          prefix-icon="Search"
          @keyup.enter="reload"
          @clear="reload"
        />
        <el-tooltip content="从本浏览器导出残留的离线草稿" placement="top">
          <el-button size="small" text @click="exportLocalDrafts">💾 导出草稿</el-button>
        </el-tooltip>
        <el-tooltip content="删除服务器上空的便签（content+tags+未置顶）" placement="top">
          <el-button size="small" text type="warning" @click="manualPurgeEmpty">🧹 清理空便签</el-button>
        </el-tooltip>
        <el-button type="primary" size="small" @click="createNote">
          <el-icon><Plus /></el-icon>
          新建便签
        </el-button>
      </div>
    </header>

    <div class="sticky-body">
      <!-- ============ 左列：便签列表（无分组） ============ -->
      <aside class="side-col">
        <div class="list-head">
          <span>全部便签</span>
          <span class="list-count">{{ totalCount }}</span>
        </div>
        <div class="note-list" v-loading="loading">
          <div v-if="!notes.length && !loading" class="empty-side">
            <div class="empty-icon">📝</div>
            <p>还没有便签<br>点「新建便签」开始记录</p>
          </div>

          <div
            v-for="n in notes"
            :key="n.id"
            class="note-card"
            :class="{ active: selectedId === n.id }"
            @click="openNote(n)"
          >
            <button type="button" class="card-del" title="删除便签" @click.stop="removeNote(n)">×</button>
            <div class="card-title">
              <span v-if="n.pinned" class="pin-dot">📌</span>
              <span class="title-text">{{ splitContent(n.content).title }}</span>
            </div>
            <div v-if="splitContent(n.content).rest" class="card-preview">
              {{ splitContent(n.content).rest }}
            </div>
            <div class="card-meta">
              <span class="meta-time">{{ fmtTime(n.updated_at) }}</span>
              <span v-for="t in n.tags" :key="t.tag_name" class="meta-tag" :style="tagStyle(t)">
                #{{ t.tag_name }}
              </span>
            </div>
          </div>
        </div>
      </aside>

      <!-- ============ 右列：编辑器 ============ -->
      <section class="main-col">
        <template v-if="current">
          <!-- 编辑器顶部 -->
          <div class="editor-head">
            <div class="editor-head-left">
              <el-button class="back-btn" size="small" text @click="closeEditor">← 返回</el-button>
              <span class="editor-status" :class="saveState">{{ saveStatusText }}</span>
            </div>
            <div class="head-actions">
              <el-tooltip content="置顶" placement="top">
                <el-button size="small" :type="current.pinned ? 'warning' : 'default'" @click="togglePin">
                  📌
                </el-button>
              </el-tooltip>
              <el-tooltip content="添加到 Todo（便签将删除）" placement="top">
                <el-button size="small" type="primary" plain @click="convertToTask(false)">→Todo</el-button>
              </el-tooltip>
              <el-tooltip content="添加到日历（计划日期=今天，便签将删除）" placement="top">
                <el-button size="small" type="success" plain @click="convertToTask(true)">→日历</el-button>
              </el-tooltip>
              <el-button size="small" type="danger" plain @click="deleteCurrent">删除</el-button>
            </div>
          </div>

          <!-- Markdown 工具条 + 编辑/预览 模式切换 -->
          <div class="editor-toolbar">
            <template v-if="editorMode === 'edit'">
              <button type="button" title="加粗" @click="wrapSelection('**', '**')"><b>B</b></button>
              <button type="button" title="斜体" @click="wrapSelection('*', '*')"><i>I</i></button>
              <button type="button" title="H2" @click="prefixSelection('## ')">H2</button>
              <button type="button" title="H3" @click="prefixSelection('### ')">H3</button>
              <button type="button" title="复选框" @click="prefixSelection('- [ ] ')"><span>☑</span></button>
              <button type="button" title="无序列表" @click="prefixSelection('- ')">•</button>
              <button type="button" title="有序列表" @click="prefixSelection('1. ')">1.</button>
              <button type="button" title="引用" @click="prefixSelection('> ')">❝</button>
              <button type="button" title="行内代码" @click="wrapSelection('`', '`')"><span>&lt;/&gt;</span></button>
              <button type="button" title="链接" @click="wrapSelection('[', '](url)')">🔗</button>
            </template>
            <div class="tb-spacer"></div>
            <el-button size="small" :type="editorMode === 'preview' ? 'warning' : 'default'" plain @click="toggleMode">
              {{ editorMode === 'edit' ? '预览' : '编辑' }}
            </el-button>
          </div>

          <div class="editor-body">
            <textarea
              v-if="editorMode === 'edit'"
              ref="mdInput"
              v-model="current.content"
              class="md-input"
              placeholder="写点什么... 第一段会作为标题，支持 Markdown"
              @blur="onEditBlur"
            ></textarea>
            <div
              v-else
              class="preview-pane markdown-content preview-dblclick"
              v-html="renderedContent"
              @dblclick="toggleMode"
              title="双击进入编辑"
            ></div>
          </div>

          <!-- 标签 -->
          <div class="editor-tags">
            <el-tag
              v-for="t in (current.tags || [])"
              :key="t.tag_name"
              effect="plain"
              closable
              size="small"
              :style="{ color: t.tag_color || '#409eff', borderColor: t.tag_color || '#409eff' }"
              @close="removeTag(t)"
            >#{{ t.tag_name }}</el-tag>
            <el-input
              v-model="tagInput"
              size="small"
              placeholder="标签回车"
              class="tag-input"
              @keyup.enter="addTag"
            />
          </div>

          <div class="editor-foot">
            <span class="foot-hint">更新于 {{ fmtTime(current.updated_at) }}</span>
          </div>
        </template>
        <template v-else>
          <div class="empty-main">
            <div class="empty-main-icon">📝</div>
            <p>选择左侧一条便签开始编辑，或点「新建便签」创建新便签</p>
          </div>
        </template>
      </section>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import dayjs from 'dayjs'
import { marked } from 'marked'
import { stickyNoteApi } from '../utils/api'

const DRAFT_PREFIX = 'sticky_draft_'
const PENDING_KEY = 'sticky_pending'
const DRAFT_TTL_MS = 24 * 60 * 60 * 1000 // 草稿保留 24 小时
const NEW_DRAFT_ID = 'new'

// ========== 草稿 / 离线辅助 ==========
function draftKey(id) { return `${DRAFT_PREFIX}${id}` }

function loadDraft(id) {
  try {
    const raw = localStorage.getItem(draftKey(id))
    if (!raw) return null
    const data = JSON.parse(raw)
    if (!data || typeof data !== 'object') return null
    // 超过 TTL 自动丢弃
    if (data.ts && Date.now() - data.ts > DRAFT_TTL_MS) {
      localStorage.removeItem(draftKey(id))
      return null
    }
    return data
  } catch { return null }
}

function saveDraft(id, payload) {
  try {
    localStorage.setItem(draftKey(id), JSON.stringify({ ...payload, ts: Date.now() }))
  } catch { /* localStorage 满或禁用时忽略 */ }
}

function clearDraft(id) {
  try { localStorage.removeItem(draftKey(id)) } catch {}
}

function getAllLocalDrafts() {
  const result = []
  try {
    for (const key of Object.keys(localStorage)) {
      if (!key.startsWith(DRAFT_PREFIX)) continue
      const id = key.slice(DRAFT_PREFIX.length)
      const data = loadDraft(id)
      if (data && (data.content || data.pinned || (data.tags?.length))) {
        result.push({ id, ...data })
      }
    }
    // 还有 pending 队列
    const pending = getPending()
    if (pending.length) result.push({ __pending__: true, queue: pending })
  } catch {}
  return result
}

function exportLocalDrafts() {
  const drafts = getAllLocalDrafts()
  if (!drafts.length) {
    alert('本浏览器没有残留的离线草稿。')
    return
  }
  const blob = new Blob([JSON.stringify({ exportedAt: new Date().toISOString(), drafts }, null, 2)], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `sticky-drafts-${Date.now()}.json`
  a.click()
  URL.revokeObjectURL(url)
  alert(`已导出 ${drafts.length} 条本地草稿到下载目录。`)
}

async function manualPurgeEmpty() {
  let count = 0
  try {
    const r = await stickyNoteApi.emptyCount()
    count = r.count || 0
  } catch {}
  if (!count) {
    alert('服务器上没有空便签。')
    return
  }
  const ok = confirm(`检测到 ${count} 条空便签（content 空白 + 标签为空 + 未置顶）。\n\n确认要删除吗？此操作不可撤销。`)
  if (!ok) return
  try {
    const r = await stickyNoteApi.purgeEmpty()
    alert(`已删除 ${r.removed} 条空便签。`)
    await reload()
  } catch (e) {
    if (e?.response?.data?.detail) {
      alert('清理被保护拦截：' + e.response.data.detail + '\n(超过 5 条需带 force=1，前端已自动带，请联系开发者)')
    } else {
      alert('清理失败：' + (e?.message || e))
    }
  }
}

function getPending() {
  try { return JSON.parse(localStorage.getItem(PENDING_KEY) || '[]') } catch { return [] }
}
function savePending(items) {
  try { localStorage.setItem(PENDING_KEY, JSON.stringify(items)) } catch {}
}

async function pushPending() {
  const queue = getPending()
  if (!queue.length) return
  const remaining = []
  for (const item of queue) {
    try {
      if (item.action === 'update' && item.id) {
        const updated = await stickyNoteApi.update(item.id, item.payload)
        clearDraft(item.id)
        const idx = notes.value.findIndex(x => x.id === updated.id)
        if (idx >= 0) notes.value[idx] = { ...notes.value[idx], ...updated }
        if (current.value?.id === updated.id) current.value.updated_at = updated.updated_at
      } else if (item.action === 'create') {
        const created = await stickyNoteApi.create(item.payload)
        clearDraft(NEW_DRAFT_ID)
        await reload()
        suppressWatch = true
        selectedId.value = created.id
        current.value = { ...created, tags: [...(created.tags || [])] }
        editorMode.value = 'edit'
        saveState.value = 'saved'
        nextTick(() => { suppressWatch = false; mdInput.value?.focus() })
      } else if (item.action === 'delete' && item.id) {
        await stickyNoteApi.remove(item.id)
        notes.value = notes.value.filter(x => x.id !== item.id)
        clearDraft(item.id)
      }
    } catch {
      remaining.push(item)
    }
  }
  savePending(remaining)
}

// 网络/切页时自动推送 pending
function onOnline() { pushPending() }
function onVisibility() {
  if (document.visibilityState === 'visible') pushPending()
}

window.addEventListener('online', onOnline)
document.addEventListener('visibilitychange', onVisibility)

// ========== 状态 ==========
const loading = ref(false)
const keyword = ref('')
const notes = ref([])
const selectedId = ref(null)
const current = ref(null)
const tagInput = ref('')
const mdInput = ref(null)
const editorMode = ref('preview')       // edit | preview，单按钮切换
const saveState = ref('idle')           // idle | pending | saving | saved | error

// 自动保存
let saveTimer = null
let dirty = false
let suppressWatch = false

const totalCount = computed(() => notes.value.length)

const saveStatusText = computed(() => ({
  pending: '未保存（已缓存到本地）',
  saving: '保存中…',
  saved: '已自动保存',
  error: '保存失败（已缓存到本地）',
}[saveState.value] || ''))

// 预览渲染
const renderedContent = computed(() =>
  current.value?.content ? marked.parse(current.value.content) : '<p class="empty-hint">暂无内容</p>'
)

// ========== 正文 → 标题/摘要 ==========
// 标题 = 正文首段（直到空行为止），去掉常见 Markdown 标记
function plainText(s) {
  return s
    .split('\n')
    .map(l => l.trim())
    .filter(Boolean)
    .map(l => l
      .replace(/^#{1,6}\s*/, '')
      .replace(/^>\s*/, '')
      .replace(/^([-*+•]|\d+\.)\s+/, ''))
    .join(' ')
    .replace(/[*`]/g, '')
    .trim()
}

function splitContent(content) {
  const text = (content || '').replace(/\r\n/g, '\n').trim()
  if (!text) return { title: '（空便签）', rest: '' }
  const idx = text.search(/\n[ \t]*\n/)
  const head = idx >= 0 ? text.slice(0, idx) : text
  const rest = idx >= 0 ? text.slice(idx).trim() : ''
  return { title: plainText(head) || '（空便签）', rest: plainText(rest) }
}

function tagStyle(t) {
  const c = t.tag_color || 'var(--text-muted)'
  return { color: c, borderColor: c }
}

function fmtTime(iso) {
  if (!iso) return ''
  const d = dayjs(iso)
  const now = dayjs()
  if (d.isSame(now, 'day')) return d.format('HH:mm')
  if (d.isSame(now.subtract(1, 'day'), 'day')) return '昨天 ' + d.format('HH:mm')
  if (d.isSame(now, 'year')) return d.format('MM-DD HH:mm')
  return d.format('YYYY-MM-DD')
}

function isBlankNote(note) {
  const c = (note?.content || '').trim()
  const emptyTags = !note?.tags || note.tags.length === 0
  return !c && emptyTags && !note?.pinned
}

// ========== 加载 ==========
async function reload() {
  loading.value = true
  try {
    const params = { page_size: 500 }
    if (keyword.value) params.keyword = keyword.value
    const r = await stickyNoteApi.list(params)
    notes.value = r.notes || []

    // 把 localStorage 里的离线草稿合并到列表展示
    try {
      for (const key of Object.keys(localStorage)) {
        if (!key.startsWith(DRAFT_PREFIX) || key === draftKey(NEW_DRAFT_ID)) continue
        const idStr = key.slice(DRAFT_PREFIX.length)
        const id = Number(idStr)
        if (!Number.isFinite(id)) continue
        const data = loadDraft(id)
        if (!data?.content) continue
        const idx = notes.value.findIndex(x => x.id === id)
        if (idx >= 0) {
          const existing = notes.value[idx]
          // 草稿比已存新才覆盖
          const draftTs = data.ts || 0
          const noteUpdated = existing.updated_at ? new Date(existing.updated_at).getTime() : 0
          if (draftTs > noteUpdated) {
            notes.value[idx] = { ...existing, content: data.content, pinned: !!data.pinned, tags: data.tags || [] }
          }
        }
      }
    } catch {}
  } finally { loading.value = false }
}

// ========== 自动保存 ==========
function scheduleSave() {
  if (!current.value) return
  dirty = true
  saveState.value = 'pending'
  clearTimeout(saveTimer)
  saveTimer = setTimeout(flushSave, 700)
}

async function flushSave() {
  clearTimeout(saveTimer)
  const note = current.value
  if (!note || !dirty) return
  dirty = false

  const payload = {
    content: note.content,
    pinned: !!note.pinned,
    tags: note.tags || [],
  }

  // 总是先写本地缓存，再尝试推服务器
  if (note.id && note.id !== NEW_DRAFT_ID) {
    saveDraft(note.id, payload)
  } else {
    saveDraft(NEW_DRAFT_ID, payload)
  }

  // 空便签直接在前端清理（后端接口可能在某些版本不可用，容错）
  if (note.id && isBlankNote(payload)) {
    try {
      await stickyNoteApi.remove(note.id)
      notes.value = notes.value.filter(x => x.id !== note.id)
      clearDraft(note.id)
      saveState.value = 'idle'
      if (current.value?.id === note.id) {
        current.value = null
        selectedId.value = null
      }
      return
    } catch {}
  }

  saveState.value = 'saving'
  try {
    let updated
    if (note.id && note.id !== NEW_DRAFT_ID) {
      updated = await stickyNoteApi.update(note.id, payload)
      clearDraft(note.id)
    } else {
      updated = await stickyNoteApi.create(payload)
      clearDraft(NEW_DRAFT_ID)
      // 从 new 临时态切换到真实 id
      suppressWatch = true
      current.value.id = updated.id
      suppressWatch = false
      selectedId.value = updated.id
      notes.value.unshift(updated)
    }
    if (current.value?.id === updated.id) {
      current.value.updated_at = updated.updated_at
      current.value.pinned = updated.pinned
      current.value.tags = updated.tags
    }
    const idx = notes.value.findIndex(x => x.id === updated.id)
    if (idx >= 0) notes.value[idx] = { ...notes.value[idx], ...updated }
    else notes.value.unshift(updated)
    saveState.value = 'saved'
  } catch {
    dirty = true
    saveState.value = 'error'
    // 加入离线推送队列（若还没有）
    const queue = getPending()
    if (note.id && note.id !== NEW_DRAFT_ID) {
      if (!queue.some(i => i.id === note.id && i.action === 'update')) {
        queue.push({ action: 'update', id: note.id, payload })
        savePending(queue)
      }
    } else if (!queue.some(i => i.action === 'create')) {
      queue.push({ action: 'create', payload })
      savePending(queue)
    }
    ElMessage.error('自动保存失败，已缓存到本地，联网后自动同步')
  }
}

watch(() => current.value?.content, () => {
  if (!suppressWatch) scheduleSave()
})

// ========== 便签 CRUD ==========
async function openNote(n) {
  if (current.value?.id === n.id) return
  await flushSave()
  suppressWatch = true
  selectedId.value = n.id
  const draft = loadDraft(n.id)
  if (draft?.content && draft.ts && (!n.updated_at || draft.ts > new Date(n.updated_at).getTime())) {
    // 用本地草稿覆盖服务器版本
    current.value = { ...n, content: draft.content, pinned: !!draft.pinned, tags: draft.tags || [] }
  } else {
    current.value = { ...n, tags: [...(n.tags || [])] }
  }
  editorMode.value = 'edit'
  saveState.value = 'idle'
  nextTick(() => { suppressWatch = false; mdInput.value?.focus() })
}

async function closeEditor() {
  await flushSave()
  // 空草稿 / 临时 new 草稿不保留
  if (current.value?.id === NEW_DRAFT_ID || (current.value?.id && isBlankNote(current.value))) {
    try { await stickyNoteApi.remove(current.value.id) } catch {}
    clearDraft(current.value?.id || NEW_DRAFT_ID)
  }
  current.value = null
  selectedId.value = null
}

async function createNote() {
  await flushSave()
  suppressWatch = true
  selectedId.value = null
  // 先创建本地临时态；真正保存时才 POST
  current.value = {
    id: NEW_DRAFT_ID,
    content: '',
    pinned: false,
    tags: [],
    updated_at: null,
  }
  editorMode.value = 'edit'
  saveState.value = 'pending'
  // 立刻写草稿占位
  saveDraft(NEW_DRAFT_ID, { content: '', pinned: false, tags: [] })
  nextTick(() => { suppressWatch = false; mdInput.value?.focus() })
}

async function removeNote(n) {
  try {
    await ElMessageBox.confirm(
      `删除便签「${splitContent(n.content).title}」？`,
      '删除',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' }
    )
  } catch { return }
  try {
    await stickyNoteApi.remove(n.id)
  } catch {
    // 离线时塞进 pending
    const queue = getPending()
    if (!queue.some(i => i.id === n.id && i.action === 'delete')) {
      queue.push({ action: 'delete', id: n.id })
      savePending(queue)
    }
  }
  clearDraft(n.id)
  notes.value = notes.value.filter(x => x.id !== n.id)
  if (current.value?.id === n.id) {
    dirty = false
    current.value = null
    selectedId.value = null
  }
  ElMessage.success('已删除')
}

function deleteCurrent() {
  if (current.value) return removeNote(current.value)
}

async function togglePin() {
  if (!current.value) return
  current.value.pinned = !current.value.pinned
  dirty = true
  await flushSave()
}

async function convertToTask(add_to_calendar) {
  if (!current.value) return
  await flushSave()
  if (!current.value.id || current.value.id === NEW_DRAFT_ID) {
    ElMessage.warning('请先联网保存便签后再转换')
    return
  }
  try {
    await ElMessageBox.confirm(
      add_to_calendar
        ? '添加到日历后，便签内容将移动到今天的待办，原便签自动删除。确认？'
        : '添加到 Todo 后，便签内容将移动到待办，原便签自动删除。确认？',
      '确认', { type: 'info' }
    )
    await stickyNoteApi.convert(current.value.id, {}, add_to_calendar)
    ElMessage.success(`已添加到${add_to_calendar ? '日历' : 'Todo'}`)
    clearDraft(current.value.id)
    dirty = false
    current.value = null
    selectedId.value = null
    await reload()
  } catch (e) { if (e !== 'cancel') ElMessage.error('转换失败') }
}

// ========== 标签 ==========
function addTag() {
  const name = tagInput.value.trim().replace(/^#/, '')
  if (!name || !current.value) return
  if (current.value.tags?.some(t => t.tag_name === name)) { tagInput.value = ''; return }
  const palette = ['#ef4444', '#f59e0b', '#22c55e', '#3b82f6', '#8b5cf6', '#ec4899', '#06b6d4']
  current.value.tags.push({ tag_name: name, tag_color: palette[Math.floor(Math.random() * palette.length)] })
  tagInput.value = ''
  scheduleSave()
}

function removeTag(t) {
  if (!current.value) return
  current.value.tags = current.value.tags.filter(x => x.tag_name !== t.tag_name)
  scheduleSave()
}

// ========== Markdown 选区 ==========
function getSelection() {
  const ta = mdInput.value
  if (!ta) return { start: 0, end: 0, text: '', value: '' }
  return {
    start: ta.selectionStart,
    end: ta.selectionEnd,
    text: ta.value.substring(ta.selectionStart, ta.selectionEnd),
    value: ta.value,
  }
}

function wrapSelection(before, after) {
  const s = getSelection()
  if (!current.value) return
  const wrapText = s.text || '文本'
  current.value.content = s.value.substring(0, s.start) + before + wrapText + after + s.value.substring(s.end)
  nextTick(() => {
    const ta = mdInput.value
    if (!ta) return
    ta.focus()
    ta.setSelectionRange(s.start + before.length, s.start + before.length + wrapText.length)
  })
}

function prefixSelection(prefix) {
  const s = getSelection()
  if (!current.value) return
  const newText = (s.text || '').split('\n').map(l => prefix + l).join('\n')
  current.value.content = s.value.substring(0, s.start) + newText + s.value.substring(s.end)
  nextTick(() => {
    const ta = mdInput.value
    if (!ta) return
    ta.focus()
    ta.setSelectionRange(s.start, s.start + newText.length)
  })
}

// ========== 模式切换 ==========
let blurTimer = null
function toggleMode() {
  clearTimeout(blurTimer)
  editorMode.value = editorMode.value === 'edit' ? 'preview' : 'edit'
  if (editorMode.value === 'edit') nextTick(() => { mdInput.value?.focus() })
}
function onEditBlur() {
  clearTimeout(blurTimer)
  // 给工具栏按钮 click 一个缓冲；50ms 后真正失去焦点才切 preview
  blurTimer = setTimeout(async () => {
    await flushSave()
    if (editorMode.value === 'edit' && document.activeElement !== mdInput.value) {
      editorMode.value = 'preview'
    }
  }, 120)
}

onMounted(async () => {
  await reload()
  // 启动后尝试推一次离线队列
  pushPending()
})
onBeforeUnmount(() => {
  flushSave()
  window.removeEventListener('online', onOnline)
  document.removeEventListener('visibilitychange', onVisibility)
})
</script>

<style scoped>
.sticky-page {
  height: calc(100vh - 56px);
  max-width: 1440px;
  margin: 0 auto;
  padding: 16px 24px 20px;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

/* ===== page-head ===== */
.page-head {
  display: flex; align-items: center; justify-content: space-between;
  gap: 12px; margin-bottom: 14px; flex-wrap: wrap; flex: none;
}
.head-left { display: flex; flex-direction: column; }
.page-title { font-size: 20px; margin: 0 0 2px; }
.page-sub { font-size: 12px; color: var(--text-secondary); }
.head-right { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
.head-search { width: 220px; }

/* ===== body grid ===== */
.sticky-body {
  flex: 1; min-height: 0;
  display: grid;
  grid-template-columns: 280px minmax(0, 1fr);
  gap: 16px;
}

/* ===== 左列 ===== */
.side-col {
  background: var(--card-bg); border: 1px solid var(--border-color);
  border-radius: 10px; overflow: hidden;
  display: flex; flex-direction: column; min-height: 0;
}
.list-head {
  flex: none;
  display: flex; align-items: center; justify-content: space-between;
  padding: 10px 14px; border-bottom: 1px solid var(--border-color);
  font-size: 13px; font-weight: 600; color: var(--text-regular);
}
.list-count { font-size: 11px; font-weight: 400; color: var(--text-muted); }

.note-list { flex: 1; min-height: 0; overflow-y: auto; padding: 8px; }
.empty-side { padding: 40px 20px; text-align: center; color: var(--text-muted); }
.empty-side .empty-icon { font-size: 40px; margin-bottom: 8px; }
.empty-side p { font-size: 13px; line-height: 1.6; }

/* 便签卡片：统一白底，不再五颜六色 */
.note-card {
  position: relative; margin-bottom: 8px; border-radius: 8px;
  padding: 10px 12px; cursor: pointer;
  background: var(--card-bg); border: 1px solid var(--border-color);
  transition: border-color 0.12s, box-shadow 0.15s, background 0.12s;
}
.note-card:hover { border-color: var(--border-color); box-shadow: 0 2px 8px rgba(0,0,0,0.06); }
.note-card.active { border-color: var(--primary-color); background: var(--primary-soft); box-shadow: inset 0 0 0 1px var(--primary-color); }

.card-del {
  position: absolute; top: 6px; right: 6px;
  width: 20px; height: 20px; border: none; border-radius: 50%;
  background: transparent; color: var(--text-muted);
  font-size: 14px; line-height: 1; cursor: pointer;
  display: flex; align-items: center; justify-content: center;
  opacity: 0; transition: opacity 0.12s, background 0.12s, color 0.12s;
}
.note-card:hover .card-del { opacity: 1; }
.card-del:hover { background: var(--danger-soft); color: #ef4444; }

.card-title {
  display: flex; align-items: flex-start; gap: 4px;
  font-weight: 600; font-size: 14px; line-height: 1.4;
  padding-right: 18px;
}
.title-text {
  display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical;
  overflow: hidden; word-break: break-word;
}
.pin-dot { font-size: 11px; flex: none; }
.card-preview {
  font-size: 12px; color: var(--text-secondary); margin-top: 3px;
  display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical;
  overflow: hidden; line-height: 1.4; word-break: break-word;
}
.card-meta { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 6px; font-size: 11px; color: var(--text-muted); }
.meta-tag { padding: 1px 6px; border-radius: 10px; background: var(--chip-bg); }

/* ===== 右列 ===== */
.main-col {
  background: var(--card-bg); border: 1px solid var(--border-color);
  border-radius: 10px; padding: 16px;
  display: flex; flex-direction: column;
  min-height: 0; overflow-y: auto;
}
.empty-main {
  flex: 1; display: flex; flex-direction: column;
  align-items: center; justify-content: center;
  color: var(--text-muted);
}
.empty-main-icon { font-size: 56px; margin-bottom: 12px; opacity: 0.5; }

/* 编辑器顶部 */
.editor-head {
  display: flex; gap: 12px; align-items: center; justify-content: space-between;
  margin-bottom: 10px; flex-wrap: wrap; flex: none;
}
.editor-head-left { display: flex; align-items: center; gap: 10px; min-height: 24px; }
.back-btn { display: none; padding: 4px 6px; }
.editor-status { font-size: 12px; color: var(--text-muted); }
.editor-status.saved { color: #22c55e; }
.editor-status.error { color: #ef4444; }
.head-actions { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }

/* Markdown 工具条 */
.editor-toolbar {
  display: flex; gap: 2px; padding: 6px; border-radius: 6px;
  background: var(--bg-subtle); border: 1px solid var(--border-color);
  margin-bottom: 8px; flex-wrap: wrap; align-items: center; flex: none;
}
.editor-toolbar button {
  padding: 4px 8px; border: none; background: transparent;
  border-radius: 4px; cursor: pointer; font-size: 12px;
  min-width: 28px;
}
.editor-toolbar button:hover { background: var(--border-color); }
.tb-spacer { flex: 1; }

/* 编辑 / 预览 单栏切换 */
.editor-body {
  display: flex; flex: 1; min-height: 280px;
}
.md-input {
  flex: 1; width: 100%; min-height: 280px;
  padding: 10px; border: 1px solid var(--border-color); border-radius: 6px;
  resize: none; font-family: Consolas, Monaco, monospace; font-size: 13px;
  line-height: 1.6; box-sizing: border-box;
}
.preview-pane {
  flex: 1; min-height: 280px;
  border: 1px solid var(--border-color); border-radius: 6px;
  background: var(--bg-subtle); overflow-y: auto; padding: 12px;
  line-height: 1.6;
}

/* Markdown 样式 */
.markdown-content :deep(h1) { font-size: 20px; font-weight: 700; margin: 12px 0 8px; }
.markdown-content :deep(h2) { font-size: 17px; font-weight: 600; margin: 10px 0 6px; }
.markdown-content :deep(h3) { font-size: 15px; font-weight: 600; margin: 8px 0 6px; }
.markdown-content :deep(p) { margin: 6px 0; line-height: 1.7; }
.markdown-content :deep(ul), .markdown-content :deep(ol) { padding-left: 22px; }
.markdown-content :deep(li) { margin: 2px 0; }
.markdown-content :deep(blockquote) {
  border-left: 3px solid #f59e0b; padding: 8px 12px;
  background: var(--quote-bg); border-radius: 0 4px 4px 0;
  color: var(--quote-text); margin: 8px 0;
}
.markdown-content :deep(code) {
  background: var(--bg-hover); padding: 2px 6px; border-radius: 3px;
  font-family: Consolas, monospace; font-size: 13px;
}
.markdown-content :deep(pre code) { display: block; padding: 12px; overflow-x: auto; }
.markdown-content :deep(a) { color: var(--primary-color); text-decoration: underline; }
.markdown-content :deep(img) { max-width: 500px; border-radius: 6px; margin: 6px 0; cursor: zoom-in; }
.preview-dblclick { cursor: text; }
.preview-dblclick img, .preview-dblclick a { cursor: inherit; }

/* 标签 + footer */
.editor-tags {
  display: flex; flex-wrap: wrap; gap: 6px;
  padding: 10px 0; border-top: 1px solid var(--border-color);
  margin-top: 10px; flex: none;
}
.tag-input { width: 130px; }
.editor-foot { padding-top: 6px; border-top: 1px solid var(--border-color); flex: none; }
.foot-hint { font-size: 12px; color: var(--text-muted); }

/* ===== 响应式：≤900px 两个页面（列表 / 编辑） ===== */
@media (max-width: 900px) {
  .sticky-page { height: calc(100vh - 56px); padding: 10px 12px; }
  .sticky-body { grid-template-columns: 1fr; gap: 0; }

  /* 默认只显示列表 */
  .sticky-page .main-col { display: none; }

  /* 打开便签后只显示编辑器 */
  .sticky-page.show-editor .page-head { display: none; }
  .sticky-page.show-editor .side-col { display: none; }
  .sticky-page.show-editor .main-col { display: flex; }

  .back-btn { display: inline-flex; }
  .editor-head { align-items: flex-start; }
  .main-col { padding: 12px; }
  .editor-body { min-height: 0; }
  .md-input, .preview-pane { min-height: 50vh; }

  /* 移动端删除按钮常显 */
  .card-del { opacity: 1; }
  .head-search { width: 170px; }
}

@media (max-width: 560px) {
  .page-title { font-size: 17px; }
  .page-sub { display: none; }
  .head-right { gap: 6px; }
  .head-search { width: 140px; }
}
</style>
