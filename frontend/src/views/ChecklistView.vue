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

        <el-input
          v-model="content"
          type="textarea"
          :rows="2"
          resize="none"
          class="desc-input"
          placeholder="模板说明（可留空），例如：出差/旅行前逐项确认…"
          @input="dirty = true"
        />

        <div class="items-head">
          <span class="items-title">检查项</span>
          <span class="items-count">{{ items.length }} 项</span>
        </div>

        <div class="items-list">
          <div v-for="(item, index) in items" :key="item.id" class="item-row">
            <span class="item-index">{{ index + 1 }}</span>
            <el-input
              v-model="item.title"
              size="small"
              class="item-input"
              maxlength="255"
              @change="saveItem(item)"
            />
            <el-button link size="small" class="item-remove" @click="removeItem(item)">
              <el-icon><Delete /></el-icon>
            </el-button>
          </div>
          <div v-if="!items.length" class="items-empty">还没有检查项，从下面添加第一条</div>
        </div>

        <el-input
          v-model="newItem"
          size="small"
          class="add-item"
          placeholder="添加检查项，回车保存"
          @keyup.enter="addItem"
        >
          <template #append>
            <el-button @click="addItem">添加</el-button>
          </template>
        </el-input>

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
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Delete, Finished } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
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

const invokeVisible = ref(false)
const invokeDate = ref(dayjs().format('YYYY-MM-DD'))

const active = computed(() => checklists.value.find(c => c.id === activeId.value) || null)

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
  title.value = ''
  content.value = ''
  items.value = []
  dirty.value = false
}

function selectTemplate(tpl) {
  activeId.value = tpl.id
  title.value = tpl.title
  content.value = tpl.content || ''
  items.value = [...tpl.items]
  dirty.value = false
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

async function addItem() {
  const text = newItem.value.trim()
  if (!text || !active.value) return
  try {
    const created = await checklistApi.addItem(active.value.id, { title: text })
    items.value.push(created)
    newItem.value = ''
    const tpl = checklists.value.find(c => c.id === active.value.id)
    if (tpl) tpl.item_count = items.value.length
  } catch (e) {
    ElMessage.error('添加检查项失败')
  }
}

async function saveItem(item) {
  const text = (item.title || '').trim()
  if (!text) {
    ElMessage.warning('检查项不能为空')
    return
  }
  try {
    await checklistApi.updateItem(item.id, { title: text })
  } catch (e) {
    ElMessage.error('保存检查项失败')
  }
}

async function removeItem(item) {
  try {
    await checklistApi.removeItem(item.id)
    items.value = items.value.filter(i => i.id !== item.id)
    const tpl = checklists.value.find(c => c.id === activeId.value)
    if (tpl) tpl.item_count = items.value.length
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

.desc-input {
  margin-top: 10px;
}

.desc-input :deep(.el-textarea__inner) {
  border-radius: 8px;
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
  align-items: center;
  gap: 10px;
  padding: 5px 0;
  border-bottom: 1px solid var(--border-light);
}

.item-row:hover {
  background: var(--bg-subtle);
}

.item-index {
  width: 20px;
  text-align: right;
  font-size: 12px;
  color: var(--text-faint);
  flex: none;
}

.item-input :deep(.el-input__wrapper) {
  box-shadow: none;
}

.item-input :deep(.el-input__inner) {
  font-size: 14px;
}

.item-remove {
  flex: none;
  opacity: 0;
}

.item-row:hover .item-remove {
  opacity: 1;
}

.items-empty {
  padding: 22px 0;
  text-align: center;
  font-size: 13px;
  color: var(--text-secondary);
}

.add-item {
  margin-top: 12px;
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

  .main-head {
    flex-wrap: wrap;
  }
}
</style>
