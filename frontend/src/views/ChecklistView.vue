<template>
  <div class="checklist-page">
    <header class="page-head">
      <div class="head-left">
        <h1 class="page-title">检查单</h1>
        <span class="range-text">模板作为母版，可一键调用到工作台、周视图、月视图</span>
      </div>
      <div class="head-right">
        <el-button type="primary" size="small" @click="createTemplate">
          <el-icon><Plus /></el-icon>
          新建模板
        </el-button>
      </div>
    </header>

    <div class="checklist-body" v-loading="loading">
      <!-- 模板列表 -->
      <aside class="tpl-side">
        <div class="side-title">
          <span>模板</span>
          <span class="side-num">{{ checklists.length }}</span>
        </div>
        <div
          v-for="tpl in checklists"
          :key="tpl.id"
          class="tpl-item"
          :class="{ active: activeId === tpl.id }"
          @click="selectTemplate(tpl)"
        >
          <el-icon class="tpl-icon"><Finished /></el-icon>
          <div class="tpl-info">
            <div class="tpl-name">{{ tpl.title }}</div>
            <div class="tpl-count">{{ tpl.item_count }} 项</div>
          </div>
        </div>
        <div v-if="!checklists.length" class="side-empty">还没有模板</div>
      </aside>

      <!-- 模板编辑 -->
      <section v-if="active" class="tpl-main">
        <div class="main-head">
          <el-input
            v-model="title"
            class="title-input"
            maxlength="255"
            placeholder="检查单名称，例如「出行随身物品」"
            @input="dirty = true"
          />
          <div class="head-actions">
            <el-button size="small" @click="openInvoke">
              <el-icon><Finished /></el-icon>
              调用
            </el-button>
            <el-button
              type="primary"
              size="small"
              :disabled="!dirty"
              :loading="saving"
              @click="saveTemplate"
            >
              保存
            </el-button>
            <el-button size="small" type="danger" plain @click="removeTemplate">删除</el-button>
          </div>
        </div>

        <div class="desc-editor">
          <div class="desc-head">
            <div class="desc-head-left">
              <span class="items-title">模板说明</span>
              <el-button
                v-if="content"
                link
                size="small"
                class="desc-expand"
                @click="toggleDescExpanded"
              >
                {{ descExpanded ? '收起' : '展开' }}
              </el-button>
            </div>
            <el-radio-group v-model="descMode" size="small">
              <el-radio-button label="edit">编辑</el-radio-button>
              <el-radio-button label="preview">预览</el-radio-button>
              <el-radio-button label="split">分屏</el-radio-button>
            </el-radio-group>
          </div>

          <div v-if="descMode !== 'preview'" class="desc-toolbar">
            <button type="button" title="加粗" @click="insertDescMarkdown('**', '**')">B</button>
            <button type="button" title="标题" @click="insertDescLine('## ')">H</button>
            <button type="button" title="列表" @click="insertDescLine('- ')">•</button>
            <button type="button" title="待办" @click="insertDescLine('- [ ] ')">☑</button>
            <button type="button" title="引用" @click="insertDescLine('> ')">❝</button>
            <button type="button" title="代码" @click="insertDescMarkdown('`', '`')">&lt;/&gt;</button>
            <button type="button" title="链接" @click="insertDescMarkdown('[', '](url)')">链</button>
          </div>

          <div class="desc-md-body" :class="`mode-${descMode}`">
            <textarea
              v-if="descMode !== 'preview'"
              ref="descInput"
              v-model="content"
              class="desc-md-input"
              placeholder="模板说明（可留空），支持 Markdown…"
              @input="dirty = true"
              @blur="onDescBlur"
            ></textarea>
            <div
              v-if="descMode !== 'edit'"
              class="desc-preview markdown-content preview-dblclick"
              :class="descExpanded ? 'is-expanded' : 'is-collapsed'"
              v-html="renderedContent"
              @dblclick="onDescDblClick"
              title="双击进入编辑"
            ></div>
          </div>
        </div>

        <div class="items-head">
          <span class="items-title">检查项</span>
          <span class="items-count">{{ items.length }} 项</span>
        </div>

        <div class="items-list">
          <div v-for="(item, index) in items" :key="item.id" class="item-row">
            <span class="item-index">{{ index + 1 }}</span>
            <div class="item-content">
              <textarea
                v-if="editingItemId === item.id"
                ref="itemInput"
                v-model="itemDraft"
                class="item-edit-input"
                rows="2"
                placeholder="第一行为检查项标题，其余内容支持 Markdown"
                @keydown.enter="onItemEnter($event, item)"
                @keydown.esc="cancelItemEdit"
                @blur="saveItem(item)"
              ></textarea>
              <template v-else>
                <div
                  class="item-preview markdown-content preview-dblclick"
                  :class="{ 'is-collapsed': !expandedItems[item.id] }"
                  v-html="renderItem(item)"
                  @dblclick="startItemEdit(item)"
                  title="双击进入编辑"
                ></div>
                <el-button
                  v-if="item.content"
                  link
                  size="small"
                  class="item-expand"
                  @click="toggleItemExpanded(item.id)"
                >
                  {{ expandedItems[item.id] ? '收起' : '展开' }}
                </el-button>
              </template>
            </div>
            <el-button
              link
              size="small"
              class="item-remove"
              @mousedown.prevent
              @click="removeItem(item)"
            >
              <el-icon><Delete /></el-icon>
            </el-button>
          </div>
          <div v-if="!items.length" class="items-empty">还没有检查项，从下面添加第一条</div>
        </div>

        <div class="add-item-row">
          <textarea
            v-model="newItem"
            class="add-item"
            rows="2"
            placeholder="添加检查项：第一行为标题，支持 Markdown；Shift+Enter 换行，Enter 保存"
            @keydown.enter="onNewItemEnter"
          ></textarea>
          <el-button class="add-item-button" :loading="addingItem" @click="addItem">添加</el-button>
        </div>

        <p class="tip">
          模板只是母版；调用后生成独立的 todo 任务，实例里的检查项可以自由增删，不影响模板。
        </p>
      </section>

      <section v-else class="tpl-main empty-main">
        <div class="empty-icon">☑</div>
        <p>从左侧选择模板进行编辑，或新建一个检查单</p>
      </section>
    </div>

    <ChecklistInvoke
      v-model:visible="invokeVisible"
      :date="invokeDate"
      :lists="lists"
      @created="onInstantiated"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Delete, Finished } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import { marked } from 'marked'
import { checklistApi, listApi } from '../utils/api'
import ChecklistInvoke from '../components/ChecklistInvoke.vue'

const checklists = ref([])
const lists = ref([])
const activeId = ref(null)
const loading = ref(false)
const saving = ref(false)
const dirty = ref(false)

const title = ref('')
const content = ref('')
const items = ref([])
const newItem = ref('')
const editingItemId = ref(null)
const itemDraft = ref('')
const itemInput = ref(null)
const itemSaving = ref(false)
const addingItem = ref(false)
const expandedItems = ref({})
const descMode = ref('preview')
const descExpanded = ref(localStorage.getItem('checklist.descExpanded') === '1')
const descInput = ref(null)
const renderedContent = computed(() =>
  content.value
    ? marked.parse(content.value, { gfm: true, breaks: true })
    : '<p class="empty-hint">暂无模板说明，双击进入编辑</p>'
)

function toggleDescExpanded() {
  descExpanded.value = !descExpanded.value
  localStorage.setItem('checklist.descExpanded', descExpanded.value ? '1' : '0')
}

function onDescDblClick() {
  descMode.value = 'edit'
  nextTick(() => descInput.value?.focus())
}

let descBlurTimer = null
function onDescBlur() {
  clearTimeout(descBlurTimer)
  if (descMode.value !== 'edit') return
  descBlurTimer = setTimeout(() => {
    if (descMode.value === 'edit' && document.activeElement !== descInput.value) {
      descMode.value = 'preview'
    }
  }, 120)
}

function insertDescMarkdown(before, after = '') {
  const el = descInput.value
  if (!el) return
  const start = el.selectionStart
  const end = el.selectionEnd
  const selected = content.value.slice(start, end)
  content.value = content.value.slice(0, start) + before + selected + after + content.value.slice(end)
  dirty.value = true
  nextTick(() => {
    el.focus()
    el.selectionStart = start + before.length
    el.selectionEnd = start + before.length + selected.length
  })
}

function insertDescLine(prefix) {
  const el = descInput.value
  if (!el) return
  const start = el.selectionStart
  const lineStart = content.value.lastIndexOf('\n', start - 1) + 1
  content.value = content.value.slice(0, lineStart) + prefix + content.value.slice(lineStart)
  dirty.value = true
  nextTick(() => {
    el.focus()
    el.selectionStart = el.selectionEnd = start + prefix.length
  })
}

const invokeVisible = ref(false)
const invokeDate = ref(dayjs().format('YYYY-MM-DD'))

const active = computed(() => checklists.value.find(c => c.id === activeId.value) || null)

function splitItemText(text) {
  const normalized = (text || '').replace(/\r\n?/g, '\n')
  const lineBreak = normalized.indexOf('\n')
  return {
    title: (lineBreak === -1 ? normalized : normalized.slice(0, lineBreak)).trim(),
    content: lineBreak === -1 ? '' : normalized.slice(lineBreak + 1)
  }
}

function joinItemText(item) {
  return item.content ? `${item.title || ''}\n${item.content}` : (item.title || '')
}

function renderItem(item) {
  return marked.parse(joinItemText(item), { gfm: true, breaks: true })
}

function toggleItemExpanded(itemId) {
  expandedItems.value = {
    ...expandedItems.value,
    [itemId]: !expandedItems.value[itemId]
  }
}

function startItemEdit(item) {
  if (itemSaving.value || (editingItemId.value && editingItemId.value !== item.id)) return
  editingItemId.value = item.id
  itemDraft.value = joinItemText(item)
  nextTick(() => itemInput.value?.focus())
}

function cancelItemEdit() {
  editingItemId.value = null
  itemDraft.value = ''
}

function shouldSaveOnEnter(event) {
  if (event.isComposing || event.keyCode === 229) return false
  if (event.shiftKey || event.ctrlKey || event.altKey || event.metaKey) return false
  event.preventDefault()
  return true
}

function onItemEnter(event, item) {
  if (shouldSaveOnEnter(event)) saveItem(item)
}

function onNewItemEnter(event) {
  if (shouldSaveOnEnter(event)) addItem()
}

async function load() {
  loading.value = true
  try {
    checklists.value = await checklistApi.list()
    if (activeId.value) {
      const current = checklists.value.find(c => c.id === activeId.value)
      if (current) {
        title.value = current.title
        content.value = current.content || ''
        items.value = [...current.items]
        dirty.value = false
      } else {
        activeId.value = null
        resetEditor()
      }
    }
  } catch (e) {
    ElMessage.error('检查单加载失败')
  } finally {
    loading.value = false
  }
}

async function loadLists() {
  try {
    lists.value = await listApi.list()
  } catch (e) {
    // 清单加载失败不阻塞
  }
}

function resetEditor() {
  clearTimeout(descBlurTimer)
  title.value = ''
  content.value = ''
  items.value = []
  newItem.value = ''
  dirty.value = false
  descMode.value = 'preview'
  cancelItemEdit()
}

function selectTemplate(tpl) {
  clearTimeout(descBlurTimer)
  cancelItemEdit()
  activeId.value = tpl.id
  title.value = tpl.title
  content.value = tpl.content || ''
  items.value = [...tpl.items]
  newItem.value = ''
  dirty.value = false
  descMode.value = 'preview'
}

async function createTemplate() {
  try {
    const { value } = await ElMessageBox.prompt('检查单名称', '新建检查单', {
      confirmButtonText: '创建',
      cancelButtonText: '取消',
      inputPattern: /^.{1,100}$/,
      inputErrorMessage: '请输入 1-100 个字符'
    })
    const created = await checklistApi.create({ title: value, items: [] })
    await load()
    activeId.value = created.id
    selectTemplate(checklists.value.find(c => c.id === created.id) || created)
    ElMessage.success('模板已创建，接着添加检查项')
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('创建失败')
  }
}

async function saveTemplate() {
  if (!active.value || saving.value) return
  if (!title.value.trim()) {
    ElMessage.warning('请填写检查单名称')
    return
  }
  saving.value = true
  try {
    await checklistApi.update(active.value.id, {
      title: title.value.trim(),
      content: content.value
    })
    ElMessage.success('已保存')
    dirty.value = false
    descMode.value = 'preview'
    await load()
  } catch (e) {
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

async function removeTemplate() {
  if (!active.value) return
  try {
    await ElMessageBox.confirm(
      `删除模板「${active.value.title}」？已生成的任务实例不受影响。`,
      '删除检查单',
      { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning' }
    )
    await checklistApi.remove(active.value.id)
    activeId.value = null
    resetEditor()
    await load()
    ElMessage.success('模板已删除')
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('删除失败')
  }
}

function validateItemData(data) {
  if (!data.title) {
    ElMessage.warning('第一行检查项标题不能为空')
    return false
  }
  if (data.title.length > 255) {
    ElMessage.warning('第一行检查项标题不能超过 255 个字符')
    return false
  }
  return true
}

async function addItem() {
  if (addingItem.value || !active.value || !newItem.value.trim()) return
  const data = splitItemText(newItem.value)
  if (!validateItemData(data)) return
  const templateId = active.value.id
  addingItem.value = true
  try {
    const created = await checklistApi.addItem(templateId, data)
    const tpl = checklists.value.find(c => c.id === templateId)
    if (tpl) {
      tpl.items = [...(tpl.items || []), created]
      tpl.item_count = tpl.items.length
    }
    if (activeId.value === templateId) {
      items.value.push(created)
      newItem.value = ''
    }
  } catch (e) {
    ElMessage.error('添加检查项失败')
  } finally {
    addingItem.value = false
  }
}

async function saveItem(item) {
  if (itemSaving.value || editingItemId.value !== item.id) return
  const data = splitItemText(itemDraft.value)
  if (data.title === item.title && data.content === (item.content || '')) {
    cancelItemEdit()
    return
  }
  if (!validateItemData(data)) return
  itemSaving.value = true
  try {
    const updated = await checklistApi.updateItem(item.id, data)
    Object.assign(item, {
      title: updated.title,
      content: updated.content || ''
    })
    cancelItemEdit()
  } catch (e) {
    ElMessage.error('保存检查项失败')
  } finally {
    itemSaving.value = false
  }
}

async function removeItem(item) {
  if (itemSaving.value && editingItemId.value === item.id) return
  if (editingItemId.value === item.id) cancelItemEdit()
  try {
    await checklistApi.removeItem(item.id)
    items.value = items.value.filter(i => i.id !== item.id)
    const tpl = checklists.value.find(c => c.id === activeId.value)
    if (tpl) {
      tpl.items = (tpl.items || []).filter(i => i.id !== item.id)
      tpl.item_count = tpl.items.length
    }
    const nextExpanded = { ...expandedItems.value }
    delete nextExpanded[item.id]
    expandedItems.value = nextExpanded
  } catch (e) {
    ElMessage.error('删除检查项失败')
  }
}

function openInvoke() {
  if (!active.value) return
  invokeDate.value = dayjs().format('YYYY-MM-DD')
  invokeVisible.value = true
}

function onInstantiated() {
  // 生成实例后无需刷新模板页
}

onMounted(() => {
  load()
  loadLists()
})
</script>

<style scoped>
.checklist-page {
  max-width: 1440px;
  margin: 0 auto;
  padding: 20px 24px 28px;
}

.page-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.head-left {
  display: flex;
  align-items: baseline;
  gap: 12px;
}

.page-title {
  margin: 0;
  font-size: 22px;
  font-weight: 600;
}

.range-text {
  font-size: 13px;
  color: var(--text-secondary);
}

.checklist-body {
  display: grid;
  grid-template-columns: 236px minmax(0, 1fr);
  gap: 16px;
  align-items: start;
}

/* 模板列表 */
.tpl-side {
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 10px;
  padding: 12px;
  position: sticky;
  top: 76px;
}

.side-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 12px;
  color: var(--text-secondary);
  padding: 2px 6px 8px;
}

.side-num {
  color: var(--text-faint);
}

.tpl-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 9px 10px;
  border-radius: 8px;
  cursor: pointer;
}

.tpl-item:hover {
  background: var(--bg-hover);
}

.tpl-item.active {
  background: var(--primary-soft);
  color: var(--primary-color);
}

.tpl-icon {
  font-size: 16px;
  flex: none;
}

.tpl-info {
  min-width: 0;
}

.tpl-name {
  font-size: 14px;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.tpl-count {
  font-size: 12px;
  color: var(--text-secondary);
}

.side-empty {
  padding: 20px 8px;
  font-size: 13px;
  color: var(--text-secondary);
  text-align: center;
}

/* 模板编辑 */
.tpl-main {
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 10px;
  padding: 18px 20px 20px;
  min-height: 480px;
}

.main-head {
  display: flex;
  align-items: center;
  gap: 12px;
}

.title-input :deep(.el-input__wrapper) {
  box-shadow: none;
  padding: 0;
}

.title-input :deep(.el-input__inner) {
  font-size: 20px;
  font-weight: 600;
  height: 36px;
}

.head-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: none;
}

.desc-editor {
  margin-top: 12px;
}

.desc-head,
.desc-head-left {
  display: flex;
  align-items: center;
}

.desc-head {
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 6px;
}

.desc-head-left {
  gap: 8px;
}

.desc-expand {
  padding: 0;
  height: auto;
  font-size: 12px;
}

.desc-toolbar {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  padding: 4px 6px;
  background: var(--bg-sunken);
  border: 1px solid var(--border-color);
  border-bottom: none;
  border-radius: 6px 6px 0 0;
}

.desc-toolbar button {
  width: 26px;
  height: 24px;
  padding: 0;
  border: none;
  border-radius: 4px;
  background: transparent;
  color: var(--text-secondary);
  font-size: 13px;
  cursor: pointer;
}

.desc-toolbar button:hover {
  background: var(--bg-hover);
  color: var(--text-color);
}

.desc-md-body {
  display: flex;
  gap: 10px;
}

.desc-md-input,
.desc-preview {
  flex: 1;
  min-width: 0;
  box-sizing: border-box;
  border: 1px solid var(--border-color);
  border-radius: 6px;
  background: var(--card-bg);
  color: var(--text-color);
}

.desc-md-input {
  width: 100%;
  min-height: 88px;
  padding: 10px;
  resize: vertical;
  font-family: inherit;
  font-size: 14px;
  line-height: 1.6;
  outline: none;
}

.desc-md-input:focus {
  border-color: var(--primary-color);
}

.desc-preview {
  min-height: 58px;
  padding: 4px 10px;
  overflow: hidden;
  cursor: text;
}

.desc-preview.is-collapsed {
  max-height: 58px;
}

.desc-preview.is-expanded {
  max-height: none;
  overflow: visible;
}

.desc-preview :deep(:first-child) {
  margin-top: 0;
}

.desc-preview :deep(:last-child) {
  margin-bottom: 0;
}

.empty-hint {
  color: var(--text-faint);
  font-size: 13px;
}

.items-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 20px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--border-color);
}

.items-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary);
}

.items-count {
  font-size: 12px;
  color: var(--text-faint);
}

.items-list {
  margin-top: 6px;
}

.item-row {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 7px 0;
  border-bottom: 1px solid var(--border-light);
}

.item-row:hover {
  background: var(--bg-subtle);
}

.item-index {
  width: 20px;
  padding-top: 3px;
  text-align: right;
  font-size: 12px;
  line-height: 20px;
  color: var(--text-faint);
  flex: none;
}

.item-content {
  flex: 1;
  min-width: 0;
}

.item-preview {
  padding: 2px 6px;
  cursor: text;
  overflow-wrap: anywhere;
}

.item-preview.is-collapsed {
  max-height: 52px;
  overflow: hidden;
}

.item-preview :deep(p) {
  margin: 0 0 4px;
}

.item-preview :deep(p:last-child) {
  margin-bottom: 0;
}

.item-preview :deep(:first-child) {
  margin-top: 0;
}

.item-preview :deep(:last-child) {
  margin-bottom: 0;
}

.item-expand {
  height: 20px;
  padding: 0 6px;
  font-size: 12px;
}

.item-edit-input,
.add-item {
  box-sizing: border-box;
  width: 100%;
  padding: 8px 10px;
  border: 1px solid var(--border-color);
  border-radius: 6px;
  outline: none;
  background: var(--card-bg);
  color: var(--text-color);
  font-family: inherit;
  font-size: 14px;
  line-height: 1.6;
  resize: vertical;
}

.item-edit-input {
  min-height: 64px;
}

.item-edit-input:focus,
.add-item:focus {
  border-color: var(--primary-color);
}

.item-remove {
  flex: none;
  margin-top: 3px;
  opacity: 0;
}

.item-row:hover .item-remove,
.item-remove:focus {
  opacity: 1;
}

.items-empty {
  padding: 22px 0;
  text-align: center;
  font-size: 13px;
  color: var(--text-secondary);
}

.add-item-row {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin-top: 12px;
}

.add-item {
  flex: 1;
  min-height: 60px;
}

.add-item-button {
  flex: none;
}

.tip {
  margin: 14px 0 0;
  font-size: 12px;
  color: var(--text-faint);
}

.empty-main {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: var(--text-secondary);
}

.empty-main .empty-icon {
  font-size: 34px;
  margin-bottom: 8px;
}

.empty-main p {
  margin: 0;
  font-size: 13px;
}

@media (max-width: 900px) {
  .checklist-body {
    grid-template-columns: 1fr;
  }

  .tpl-side {
    position: static;
  }

  .checklist-page {
    padding: 14px 12px;
  }

  .main-head,
  .desc-head {
    flex-wrap: wrap;
  }

  .desc-md-body {
    flex-direction: column;
  }
}
</style>
