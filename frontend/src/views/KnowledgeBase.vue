<template>
  <div class="kb-page" :class="{ 'show-editor': !!activePath }">
    <!-- 顶部 -->
    <header class="page-head">
      <div class="head-left">
        <h1 class="page-title">知识库</h1>
        <span class="page-sub">本地 Markdown · 修改同步到文件</span>
      </div>
      <div class="head-right">
        <el-input
          v-model="searchKeyword"
          class="head-search"
          placeholder="搜索文件名或内容"
          clearable
          size="small"
          prefix-icon="Search"
          @keyup.enter="doSearch"
          @clear="clearSearch"
        />
      </div>
    </header>

    <div class="kb-body">
      <!-- 左侧：文件树 / 搜索结果 -->
      <aside class="side-col">
        <div class="list-head">
          <span class="root-name">
            <el-icon><Notebook /></el-icon>
            {{ rootName }}
          </span>
          <span class="list-count">{{ fileCount }} 个文件</span>
        </div>

        <div ref="treeActionsRef" class="tree-actions" :class="{ compact: treeActionsCompact }">
          <el-tooltip content="新建文件" placement="top" :show-after="200">
            <el-button size="small" text @click="promptCreateFile('')">
              <el-icon><DocumentAdd /></el-icon><span class="label">新建文件</span>
            </el-button>
          </el-tooltip>
          <el-tooltip content="新建文件夹" placement="top" :show-after="200">
            <el-button size="small" text @click="promptCreateFolder('')">
              <el-icon><FolderAdd /></el-icon><span class="label">新建文件夹</span>
            </el-button>
          </el-tooltip>
          <span class="sep"></span>
          <el-tooltip content="刷新文件树" placement="top" :show-after="200">
            <el-button size="small" text @click="reloadTree">
              <el-icon><Refresh /></el-icon><span class="label">刷新</span>
            </el-button>
          </el-tooltip>
          <el-tooltip :content="collapsedSnapshot ? '还原折叠' : '全部折叠'" placement="top" :show-after="200">
            <el-button size="small" text @click="collapsedSnapshot ? restoreAllTree() : collapseAllTree()">
              <el-icon><Fold /></el-icon><span class="label">{{ collapsedSnapshot ? '还原' : '折叠' }}</span>
            </el-button>
          </el-tooltip>
        </div>

        <!-- 搜索结果 -->
        <div v-if="searchResults" class="search-panel">
          <div class="search-head">
            <span>搜索结果 · {{ searchResults.length }}</span>
            <el-button size="small" text @click="clearSearch">返回目录</el-button>
          </div>
          <div class="search-list" v-loading="searching">
            <div v-if="!searchResults.length && !searching" class="empty-side">
              没有匹配「{{ lastQuery }}」的文件
            </div>
            <div
              v-for="(r, idx) in searchResults"
              :key="r.path + '#' + idx"
              class="search-item"
              :class="{ active: r.path === activePath }"
              @click="requestOpen(r.path)"
            >
              <div class="si-name">{{ r.name }}</div>
              <div class="si-path">{{ r.path }}<span v-if="r.line"> · 第 {{ r.line }} 行</span></div>
              <div v-if="r.snippet" class="si-snippet">{{ r.snippet }}</div>
            </div>
          </div>
        </div>

        <!-- 文件树 -->
        <div
          v-else
          class="tree-wrap"
          :class="{ 'drop-target-root': !!kbDraggingPath }"
          v-loading="loadingTree"
          @contextmenu.prevent="openContextMenu(null, $event)"
          @dragover.prevent="onRootDragOver"
          @dragoverleave="kbClearDropTarget"
          @drop.prevent="onRootDrop"
        >
          <FileTreeNode
            v-for="n in tree"
            :key="n.path"
            :node="n"
            :level="0"
            :active-path="activePath"
            :dirty-path="dirtyPath"
            @open="requestOpen"
            @context="openContextMenu"
            @drop="handleMoveFromNode"
          />
          <div v-if="!tree.length && !loadingTree" class="empty-side">
            <div class="empty-icon">📂</div>
            <p>知识库为空<br>右键或上方按钮新建文件</p>
          </div>
        </div>
      </aside>

      <!-- 右侧：编辑器 -->
      <section class="main-col">
        <template v-if="activePath">
          <div class="editor-head">
            <div class="editor-head-left">
              <el-button class="back-btn" size="small" text @click="closeEditor">← 返回</el-button>
              <span class="crumb" :title="activePath">{{ activePath }}</span>
              <span v-if="saveStatusText" class="editor-status" :class="saveState">{{ saveStatusText }}</span>
            </div>
            <div class="head-actions">
              <el-button size="small" :type="dirty ? 'primary' : 'default'" :disabled="!dirty" @click="saveFile">
                保存
              </el-button>
              <label class="auto-toggle" title="开启后停止输入 1.5 秒自动写入磁盘；关闭可减少磁盘写入">
                <el-switch v-model="autoSave" size="small" @change="onAutoSaveChange" />
                <span>自动保存</span>
              </label>
              <el-button-group class="mode-group">
                <el-button size="small" :type="mode === 'edit' ? 'primary' : 'default'" @click="mode = 'edit'">编辑</el-button>
                <el-button size="small" :type="mode === 'split' ? 'primary' : 'default'" @click="mode = 'split'">分栏</el-button>
                <el-button size="small" :type="mode === 'preview' ? 'primary' : 'default'" @click="mode = 'preview'">预览</el-button>
              </el-button-group>
            </div>
          </div>

          <div class="editor-body" :class="'mode-' + mode" v-loading="loadingFile">
            <textarea
              v-if="mode !== 'preview'"
              ref="mdInput"
              v-model="draft"
              class="md-input"
              spellcheck="false"
              placeholder="开始书写 Markdown…"
              @blur="onEditBlur"
            ></textarea>
            <div
              v-if="mode !== 'edit'"
              class="preview-pane markdown-content preview-dblclick"
              v-html="rendered"
              @click="onPreviewClick"
              @dblclick="onPreviewDblClick"
              title="双击进入编辑"
            ></div>
          </div>

          <div class="editor-foot">
            <span>{{ lineCount }} 行 · {{ charCount }} 字符</span>
            <span v-if="fileMeta">更新于 {{ fmtTime(fileMeta.modified_at) }}</span>
            <span class="foot-hint">Ctrl+S 保存</span>
          </div>
        </template>

        <template v-else>
          <div class="empty-main">
            <div class="empty-main-icon">📚</div>
            <p>从左侧选择一篇 Markdown 文档开始阅读或编辑</p>
            <p class="empty-tip">右键文件 / 文件夹可新建、重命名、删除</p>
          </div>
        </template>
      </section>
    </div>

    <!-- 右键菜单 -->
    <div v-if="ctx.visible" class="ctx-menu" :style="{ left: ctx.x + 'px', top: ctx.y + 'px' }">
      <template v-if="ctx.node && ctx.node.type === 'dir'">
        <div class="ctx-item" @click="promptCreateFile(ctx.node.path)"><el-icon><DocumentAdd /></el-icon>新建文件</div>
        <div class="ctx-item" @click="promptCreateFolder(ctx.node.path)"><el-icon><FolderAdd /></el-icon>新建文件夹</div>
        <div class="ctx-item" @click="promptRename(ctx.node)"><el-icon><EditPen /></el-icon>重命名</div>
        <div class="ctx-item danger" @click="confirmDelete(ctx.node)"><el-icon><Delete /></el-icon>删除</div>
        <div class="ctx-item" @click="showProps(ctx.node)"><el-icon><InfoFilled /></el-icon>属性</div>
        <div class="ctx-item" @click="copyPath(ctx.node)"><el-icon><CopyDocument /></el-icon>复制路径</div>
      </template>
      <template v-else-if="ctx.node">
        <div class="ctx-item" @click="requestOpen(ctx.node.path)"><el-icon><View /></el-icon>打开</div>
        <div class="ctx-item" @click="promptRename(ctx.node)"><el-icon><EditPen /></el-icon>重命名</div>
        <div class="ctx-item danger" @click="confirmDelete(ctx.node)"><el-icon><Delete /></el-icon>删除</div>
        <div class="ctx-item" @click="showProps(ctx.node)"><el-icon><InfoFilled /></el-icon>属性</div>
        <div class="ctx-item" @click="copyPath(ctx.node)"><el-icon><CopyDocument /></el-icon>复制路径</div>
      </template>
      <template v-else>
        <div class="ctx-item" @click="promptCreateFile('')"><el-icon><DocumentAdd /></el-icon>新建文件</div>
        <div class="ctx-item" @click="promptCreateFolder('')"><el-icon><FolderAdd /></el-icon>新建文件夹</div>
        <div class="ctx-item" @click="reloadTree"><el-icon><Refresh /></el-icon>刷新</div>
      </template>
    </div>

    <!-- 属性 -->
    <el-dialog v-model="propVisible" title="属性" width="440px">
      <div class="prop-list" v-loading="propLoading">
        <div class="prop-row"><span>名称</span><b>{{ prop.name }}</b></div>
        <div class="prop-row"><span>路径</span><b class="prop-path">{{ prop.path }}</b></div>
        <div class="prop-row"><span>类型</span><b>{{ prop.type === 'dir' ? '文件夹' : '文件' }}</b></div>
        <div v-if="prop.type !== 'dir'" class="prop-row"><span>大小</span><b>{{ prop.size_text }}</b></div>
        <div v-if="prop.line_count != null" class="prop-row">
          <span>内容</span><b>{{ prop.line_count }} 行 / {{ prop.char_count }} 字符</b>
        </div>
        <div class="prop-row"><span>创建时间</span><b>{{ fmtTime(prop.created_at) }}</b></div>
        <div class="prop-row"><span>修改时间</span><b>{{ fmtTime(prop.modified_at) }}</b></div>
        <div class="prop-row"><span>权限</span><b>{{ prop.readonly ? '只读' : '可读写' }}</b></div>
      </div>
      <template #footer>
        <el-button size="small" @click="propVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount, nextTick, provide } from 'vue'
import { onBeforeRouteLeave } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh, DocumentAdd, FolderAdd, Fold } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import { marked } from 'marked'
import FileTreeNode from '../components/FileTreeNode.vue'
import { knowledgeApi } from '../utils/api'

marked.setOptions({ gfm: true, breaks: true })

// ========== 拖拽移动（provide 给递归 FileTreeNode） ==========
const kbDraggingPath = ref('')
const kbDropTargetPath = ref('')

function kbStartDrag(path) {
  kbDraggingPath.value = path
  kbDropTargetPath.value = ''
  ctx.value.visible = false
}
function kbSetDropTarget(path) {
  if (kbDraggingPath.value && path !== kbDraggingPath.value) kbDropTargetPath.value = path
}
function kbClearDropTarget() { kbDropTargetPath.value = '' }
function kbEndDrag() {
  kbDraggingPath.value = ''
  kbDropTargetPath.value = ''
}
provide('kbDraggingPath', kbDraggingPath)
provide('kbDropTargetPath', kbDropTargetPath)
provide('kbStartDrag', kbStartDrag)
provide('kbSetDropTarget', kbSetDropTarget)
provide('kbClearDropTarget', kbClearDropTarget)
provide('kbEndDrag', kbEndDrag)

// ========== 展开状态持久化 ==========
const EXPANDED_KEY = 'kb_expanded'
const LAST_FILE_KEY = 'kb_last_file'
const collapsedSnapshot = ref(null) // Set | null，折叠前的快照

function loadExpandedPaths() {
  try {
    const raw = localStorage.getItem(EXPANDED_KEY)
    if (raw) {
      const arr = JSON.parse(raw)
      return new Set(Array.isArray(arr) ? arr : [])
    }
  } catch {}
  return new Set()
}
const expandedPaths = ref(loadExpandedPaths())

function persistExpanded() {
  try { localStorage.setItem(EXPANDED_KEY, JSON.stringify(Array.from(expandedPaths.value))) } catch {}
}

function kbSetExpanded(path, expanded) {
  if (expanded) {
    expandedPaths.value.add(path)
  } else {
    expandedPaths.value.delete(path)
  }
  persistExpanded()
}

const kbCollapseSignal = ref({ seq: 0 })
const kbRestoreSignal = ref({ seq: 0, snapshot: new Set() })

function collapseAllTree() {
  // 快照：localStorage 里记录的 + 所有顶层目录（默认展开，不在 localStorage）
  const snap = new Set(expandedPaths.value)
  for (const n of tree.value) if (n.type === 'dir') snap.add(n.path)
  collapsedSnapshot.value = snap
  expandedPaths.value.clear()
  persistExpanded()
  kbCollapseSignal.value = { seq: kbCollapseSignal.value.seq + 1 }
}

function restoreAllTree() {
  if (!collapsedSnapshot.value) {
    // 没有快照 → 全部展开
    collapsedSnapshot.value = collectAllDirPaths(tree.value)
  }
  expandedPaths.value = new Set(collapsedSnapshot.value)
  persistExpanded()
  kbRestoreSignal.value = {
    seq: kbRestoreSignal.value.seq + 1,
    snapshot: new Set(collapsedSnapshot.value),
  }
  collapsedSnapshot.value = null
}

function collectAllDirPaths(nodes) {
  const set = new Set()
  for (const n of nodes) {
    if (n.type === 'dir') {
      set.add(n.path)
      if (n.children?.length) {
        for (const c of collectAllDirPaths(n.children)) set.add(c)
      }
    }
  }
  return set
}

provide('kbExpandedPaths', expandedPaths)
provide('kbSetExpanded', kbSetExpanded)
provide('kbCollapseSignal', kbCollapseSignal)
provide('kbRestoreSignal', kbRestoreSignal)

// activePath 持久化：打开文件时写入；加载时尝试恢复
function persistActivePath() {
  if (activePath.value) {
    localStorage.setItem(LAST_FILE_KEY, activePath.value)
  } else {
    localStorage.removeItem(LAST_FILE_KEY)
  }
}

// ========== 文件树 ==========
const tree = ref([])
const rootName = ref('知识库')
const fileCount = ref(0)
const loadingTree = ref(false)

// ========== 编辑器 ==========
const activePath = ref('')
// 在 activePath 定义之后 watch
watch(activePath, persistActivePath)
const draft = ref('')
const baseMtime = ref(null)
const fileMeta = ref(null)
const loadingFile = ref(false)
const dirty = ref(false)
const saveState = ref('idle')   // idle | pending | saving | saved | error | conflict
const mode = ref('preview')     // edit | split | preview
const autoSave = ref(localStorage.getItem('kb_autosave') === '1')
const mdInput = ref(null)
const treeActionsRef = ref(null)
const treeActionsCompact = ref(false)
let _raf = null
function checkCompact() {
  cancelAnimationFrame(_raf)
  _raf = requestAnimationFrame(() => {
    const el = treeActionsRef.value
    if (!el) return
    const parent = el.parentElement
    if (!parent) return
    const avail = parent.clientWidth
    // 5 个图标按钮(含分隔线)，每个按钮约 38px，加 padding ≈ 200
    treeActionsCompact.value = avail < 210
  })
}

let autoSaveTimer = null
let suppressWatch = false

const dirtyPath = computed(() => (dirty.value ? activePath.value : ''))

const saveStatusText = computed(() => ({
  pending: '未保存',
  saving: '保存中…',
  saved: '已保存',
  error: '保存失败',
  conflict: '外部已修改',
}[saveState.value] || ''))

const lineCount = computed(() => (draft.value ? draft.value.split('\n').length : 0))
const charCount = computed(() => draft.value.length)

// ========== 搜索 ==========
const searchKeyword = ref('')
const lastQuery = ref('')
const searchResults = ref(null)
const searching = ref(false)

// ========== 右键菜单 / 属性 ==========
const ctx = ref({ visible: false, x: 0, y: 0, node: null })
const propVisible = ref(false)
const propLoading = ref(false)
const prop = ref({})

// ========== 树加载 ==========
async function reloadTree() {
  loadingTree.value = true
  try {
    const r = await knowledgeApi.tree()
    tree.value = r.tree || []
    rootName.value = r.root || '知识库'
    fileCount.value = r.file_count || 0
  } catch {
    ElMessage.error('加载知识库失败')
  } finally {
    loadingTree.value = false
  }
}

// ========== 打开 / 保存 ==========
async function loadFile(path) {
  loadingFile.value = true
  try {
    const r = await knowledgeApi.file(path)
    suppressWatch = true
    activePath.value = r.path
    draft.value = r.content
    baseMtime.value = r.mtime
    fileMeta.value = { size_text: r.size_text, modified_at: r.modified_at }
    dirty.value = false
    saveState.value = 'idle'
    nextTick(() => { suppressWatch = false; mdInput.value?.focus() })
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || '打开文件失败')
  } finally {
    loadingFile.value = false
  }
}

function clearEditor() {
  suppressWatch = true
  activePath.value = ''
  draft.value = ''
  baseMtime.value = null
  fileMeta.value = null
  dirty.value = false
  saveState.value = 'idle'
  nextTick(() => { suppressWatch = false })
}

// 切换文件前处理缓冲区：保存并切换 / 放弃修改 / 取消
async function confirmDiscardOrSave() {
  if (!dirty.value) return true
  try {
    await ElMessageBox.confirm('当前文件有未保存的修改。', '提示', {
      confirmButtonText: '保存并切换',
      cancelButtonText: '放弃修改',
      distinguishCancelAndClose: true,
      type: 'warning',
    })
    await saveFile()
    return !dirty.value
  } catch (action) {
    if (action === 'cancel') {
      dirty.value = false
      saveState.value = 'idle'
      return true
    }
    return false
  }
}

async function requestOpen(path) {
  if (!path || path === activePath.value) return
  if (!(await confirmDiscardOrSave())) return
  await loadFile(path)
}

async function closeEditor() {
  if (!(await confirmDiscardOrSave())) return
  clearEditor()
}

function scheduleAutoSave() {
  clearTimeout(autoSaveTimer)
  if (!autoSave.value || !activePath.value) return
  autoSaveTimer = setTimeout(() => { saveFile() }, 1500)
}

async function saveFile() {
  if (!activePath.value) return
  clearTimeout(autoSaveTimer)

  const path = activePath.value
  const content = draft.value
  const mtime = baseMtime.value
  saveState.value = 'saving'

  try {
    const r = await knowledgeApi.save(path, content, mtime)
    if (activePath.value !== path) return
    baseMtime.value = r.mtime
    fileMeta.value = { size_text: r.size_text, modified_at: r.modified_at }
    if (draft.value === content) {
      dirty.value = false
      saveState.value = 'saved'
    } else {
      // 保存过程中继续输入，保持未保存状态
      saveState.value = 'pending'
      scheduleAutoSave()
    }
  } catch (e) {
    if (e?.response?.status === 409) {
      saveState.value = 'conflict'
      handleConflict()
    } else {
      saveState.value = 'error'
      ElMessage.error(e?.response?.data?.detail || '保存失败')
    }
  }
}

async function handleConflict() {
  try {
    await ElMessageBox.confirm(
      '本地文件已被其他程序修改。重新加载会丢弃当前未保存内容，强制保存会覆盖本地修改。',
      '文件冲突',
      {
        confirmButtonText: '重新加载',
        cancelButtonText: '强制保存',
        distinguishCancelAndClose: true,
        type: 'warning',
      }
    )
    await loadFile(activePath.value)
  } catch (action) {
    if (action === 'cancel') {
      try {
        const r = await knowledgeApi.save(activePath.value, draft.value, null)
        baseMtime.value = r.mtime
        fileMeta.value = { size_text: r.size_text, modified_at: r.modified_at }
        dirty.value = false
        saveState.value = 'saved'
        ElMessage.success('已强制覆盖保存')
      } catch {
        saveState.value = 'error'
        ElMessage.error('强制保存失败')
      }
    }
  }
}

watch(draft, () => {
  if (suppressWatch || !activePath.value) return
  dirty.value = true
  saveState.value = 'pending'
  scheduleAutoSave()
})

function onAutoSaveChange(val) {
  localStorage.setItem('kb_autosave', val ? '1' : '0')
  if (val && dirty.value) scheduleAutoSave()
}

// ========== 新建 / 重命名 / 删除 ==========
function joinPath(dir, name) {
  const clean = (name || '').replace(/^\/+|\/+$/g, '')
  return dir ? `${dir}/${clean}` : clean
}

function isCancel(err) {
  return err === 'cancel' || err === 'close'
}

async function promptCreateFile(dirPath) {
  ctx.value.visible = false
  try {
    const { value } = await ElMessageBox.prompt('文件名（可省略 .md）', dirPath ? `在「${dirPath}」下新建文件` : '新建文件', {
      inputValue: '未命名.md',
      confirmButtonText: '创建',
      cancelButtonText: '取消',
      inputValidator: (v) => (!!v && !!v.trim()) || '请输入文件名',
    })
    const r = await knowledgeApi.createFile(joinPath(dirPath, value.trim()))
    await reloadTree()
    await loadFile(r.path)
    ElMessage.success('已创建')
  } catch (e) {
    if (!isCancel(e)) ElMessage.error(e?.response?.data?.detail || '创建失败')
  }
}

async function promptCreateFolder(dirPath) {
  ctx.value.visible = false
  try {
    const { value } = await ElMessageBox.prompt('文件夹名称', dirPath ? `在「${dirPath}」下新建文件夹` : '新建文件夹', {
      inputValue: '新建文件夹',
      confirmButtonText: '创建',
      cancelButtonText: '取消',
      inputValidator: (v) => (!!v && !!v.trim()) || '请输入文件夹名称',
    })
    await knowledgeApi.createFolder(joinPath(dirPath, value.trim()))
    await reloadTree()
    ElMessage.success('文件夹已创建')
  } catch (e) {
    if (!isCancel(e)) ElMessage.error(e?.response?.data?.detail || '创建失败')
  }
}

async function promptRename(node) {
  ctx.value.visible = false
  const parent = node.path.includes('/') ? node.path.slice(0, node.path.lastIndexOf('/')) : ''
  try {
    const { value } = await ElMessageBox.prompt('新的名称', '重命名', {
      inputValue: node.name,
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      inputValidator: (v) => (!!v && !!v.trim()) || '请输入名称',
    })
    const newPath = joinPath(parent, value.trim())
    if (newPath === node.path) return
    await knowledgeApi.rename(node.path, newPath)

    // 同步当前打开文件的路径
    if (activePath.value === node.path) {
      activePath.value = newPath
    } else if (activePath.value.startsWith(node.path + '/')) {
      activePath.value = newPath + activePath.value.slice(node.path.length)
    }
    await reloadTree()
    ElMessage.success('已重命名')
  } catch (e) {
    if (!isCancel(e)) ElMessage.error(e?.response?.data?.detail || '重命名失败')
  }
}

// ========== 拖拽移动 ==========
async function handleMove(sourcePath, targetDir) {
  if (!sourcePath) return
  if (!targetDir && targetDir !== '') return
  kbEndDrag()

  // 解析源名称
  const sourceName = sourcePath.includes('/') ? sourcePath.slice(sourcePath.lastIndexOf('/') + 1) : sourcePath
  const newPath = targetDir ? `${targetDir}/${sourceName}` : sourceName

  if (newPath === sourcePath) return

  // 防循环：源是目录且目标在源内部
  const srcIsDir = treeContainsDir(tree.value, sourcePath)
  if (srcIsDir && targetDir && targetDir.startsWith(sourcePath + '/')) {
    ElMessage.warning('不能拖到自身子目录')
    return
  }

  try {
    await knowledgeApi.rename(sourcePath, newPath)

    // 同步当前打开文件路径
    if (activePath.value === sourcePath) {
      activePath.value = newPath
    } else if (activePath.value.startsWith(sourcePath + '/')) {
      activePath.value = newPath + activePath.value.slice(sourcePath.length)
    }

    await reloadTree()
    ElMessage.success('已移动')
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || '移动失败')
  }
}

// 递归查找某路径是否是文件夹
function treeContainsDir(nodes, path) {
  for (const n of nodes) {
    if (n.path === path) return n.type === 'dir'
    if (n.children?.length && treeContainsDir(n.children, path)) return true
  }
  return false
}

function handleMoveFromNode({ source, target }) {
  handleMove(source, target)
}

function onRootDragOver(e) {
  if (!kbDraggingPath.value) return
  if (kbDropTargetPath.value) kbClearDropTarget()
}

function onRootDrop(e) {
  const source = kbDraggingPath.value || e.dataTransfer.getData('text/plain')
  if (!source) return
  handleMove(source, '')
}

async function confirmDelete(node) {
  ctx.value.visible = false
  const isDir = node.type === 'dir'
  try {
    await ElMessageBox.confirm(
      `删除${isDir ? '文件夹' : '文件'}「${node.name}」${isDir ? '及其全部内容' : ''}？此操作不可撤销。`,
      '删除确认',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' }
    )
  } catch { return }

  try {
    await knowledgeApi.remove(node.path, isDir)
    if (activePath.value === node.path || activePath.value.startsWith(node.path + '/')) {
      clearEditor()
    }
    await reloadTree()
    ElMessage.success('已删除')
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || '删除失败')
  }
}

// ========== 属性 / 复制路径 ==========
async function showProps(node) {
  ctx.value.visible = false
  prop.value = {}
  propVisible.value = true
  propLoading.value = true
  try {
    prop.value = await knowledgeApi.stat(node.path)
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || '读取属性失败')
    propVisible.value = false
  } finally {
    propLoading.value = false
  }
}

async function copyPath(node) {
  ctx.value.visible = false
  try {
    await navigator.clipboard.writeText(node.path)
    ElMessage.success('路径已复制')
  } catch {
    ElMessage.info(node.path)
  }
}

// ========== 搜索 ==========
async function doSearch() {
  const q = searchKeyword.value.trim()
  if (!q) { searchResults.value = null; return }
  lastQuery.value = q
  searching.value = true
  searchResults.value = []
  try {
    const r = await knowledgeApi.search(q)
    searchResults.value = r.results || []
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || '搜索失败')
    searchResults.value = []
  } finally {
    searching.value = false
  }
}

function clearSearch() {
  searchKeyword.value = ''
  searchResults.value = null
}

// ========== Markdown 渲染 ==========
function resolveRelative(filePath, href) {
  if (!href) return ''
  const raw = href.trim()
  if (!raw || raw.startsWith('#') || raw.startsWith('//') || /^[a-z][a-z0-9+.-]*:/i.test(raw)) return ''

  let clean = raw.split('#')[0].split('?')[0]
  try { clean = decodeURIComponent(clean) } catch { /* 保留原始值 */ }
  if (!clean) return ''

  const base = filePath.includes('/') ? filePath.slice(0, filePath.lastIndexOf('/')) : ''
  const stack = base ? base.split('/') : []
  for (const seg of clean.replace(/\\/g, '/').split('/')) {
    if (!seg || seg === '.') continue
    if (seg === '..') stack.pop()
    else stack.push(seg)
  }
  return stack.join('/')
}

function renderMarkdown(text) {
  const tpl = document.createElement('template')
  tpl.innerHTML = marked.parse(text || '')
  const filePath = activePath.value

  // 基础安全处理：移除脚本类节点与内联事件
  tpl.content.querySelectorAll('script,style,iframe,object,embed,link,meta').forEach((el) => el.remove())
  tpl.content.querySelectorAll('*').forEach((el) => {
    for (const attr of [...el.attributes]) {
      if (/^on/i.test(attr.name)) el.removeAttribute(attr.name)
      if ((attr.name === 'href' || attr.name === 'src') && /^\s*javascript:/i.test(attr.value)) {
        el.removeAttribute(attr.name)
      }
    }
  })

  // 相对图片路径 → 知识库资源接口
  tpl.content.querySelectorAll('img').forEach((img) => {
    const resolved = resolveRelative(filePath, img.getAttribute('src') || '')
    if (resolved) {
      img.setAttribute('src', knowledgeApi.rawUrl(resolved))
      img.setAttribute('loading', 'lazy')
    }
  })

  // 相对链接：Markdown 文档在应用内打开，其他资源走 raw 接口
  tpl.content.querySelectorAll('a').forEach((a) => {
    const resolved = resolveRelative(filePath, a.getAttribute('href') || '')
    if (!resolved) return
    if (/\.(md|markdown|txt)$/i.test(resolved)) {
      a.setAttribute('href', '#')
      a.setAttribute('data-kb-path', resolved)
    } else {
      a.setAttribute('href', knowledgeApi.rawUrl(resolved))
      a.setAttribute('target', '_blank')
      a.setAttribute('rel', 'noopener')
    }
  })

  return tpl.innerHTML
}

const rendered = computed(() => renderMarkdown(draft.value))

function onPreviewClick(e) {
  const link = e.target.closest('a')
  if (!link) return
  const path = link.dataset.kbPath
  if (path) {
    e.preventDefault()
    requestOpen(path)
  }
}

function onPreviewDblClick() {
  // 双击预览区域 → 进入编辑
  mode.value = 'edit'
  nextTick(() => mdInput.value?.focus())
}

let blurTimer = null
function onEditBlur() {
  clearTimeout(blurTimer)
  // split 模式下不切；只在纯 edit 模式下自动切 preview
  if (mode.value !== 'edit') return
  blurTimer = setTimeout(() => {
    if (mode.value === 'edit' && document.activeElement !== mdInput.value) {
      mode.value = 'preview'
    }
  }, 120)
}

// ========== 右键菜单 ==========
function openContextMenu(node, e) {
  const menuW = 190
  const menuH = node && node.type === 'dir' ? 240 : 210
  ctx.value = {
    visible: true,
    node,
    x: Math.max(8, Math.min(e.clientX, window.innerWidth - menuW - 8)),
    y: Math.max(8, Math.min(e.clientY, window.innerHeight - menuH - 8)),
  }
}

function closeMenu() {
  ctx.value.visible = false
}

// ========== 工具 ==========
function fmtTime(iso) {
  if (!iso) return '-'
  const d = dayjs(iso)
  if (!d.isValid()) return iso
  return d.isSame(dayjs(), 'day') ? d.format('今天 HH:mm') : d.format('YYYY-MM-DD HH:mm')
}

function onKeydown(e) {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') {
    e.preventDefault()
    if (activePath.value) saveFile()
  }
}

function onBeforeUnload(e) {
  if (!dirty.value) return
  e.preventDefault()
  e.returnValue = ''
}

// ========== 生命周期 ==========
onMounted(async () => {
  await reloadTree()
  // 恢复上次打开的文件（如果还在树里）
  const lastFile = localStorage.getItem(LAST_FILE_KEY)
  if (lastFile && treeContainsFile(tree.value, lastFile)) {
    await loadFile(lastFile)
  }
  document.addEventListener('click', closeMenu)
  document.addEventListener('keydown', onKeydown)
  window.addEventListener('beforeunload', onBeforeUnload)
  window.addEventListener('resize', checkCompact)
  // 初次 + DOM 更新后检查
  checkCompact()
  nextTick(() => { requestAnimationFrame(checkCompact) })
})

function treeContainsFile(nodes, path) {
  for (const n of nodes) {
    if (n.path === path) return true
    if (n.type === 'dir' && n.children?.length && treeContainsFile(n.children, path)) return true
  }
  return false
}

onBeforeUnmount(() => {
  clearTimeout(autoSaveTimer)
  cancelAnimationFrame(_raf)
  document.removeEventListener('click', closeMenu)
  document.removeEventListener('keydown', onKeydown)
  window.removeEventListener('beforeunload', onBeforeUnload)
  window.removeEventListener('resize', checkCompact)
})

onBeforeRouteLeave(() => {
  if (!dirty.value) return true
  return confirmDiscardOrSave()
})
</script>

<style scoped>
.kb-page {
  height: calc(100vh - 56px);
  max-width: 1440px;
  margin: 0 auto;
  padding: 16px 24px 20px;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

/* ===== 顶部 ===== */
.page-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
  flex-wrap: wrap;
  flex: none;
}
.head-left { display: flex; flex-direction: column; }
.page-title { font-size: 20px; margin: 0 0 2px; }
.page-sub { font-size: 12px; color: var(--text-secondary); }
.head-right { display: flex; gap: 8px; align-items: center; }
.head-search { width: 240px; }

/* ===== 主体 ===== */
.kb-body {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: 300px minmax(0, 1fr);
  gap: 16px;
}

/* ===== 左栏 ===== */
.side-col {
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 10px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  min-height: 0;
}
.list-head {
  flex: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 10px 14px;
  border-bottom: 1px solid var(--border-color);
  font-size: 13px;
  font-weight: 600;
  color: var(--text-regular);
}
.root-name { display: flex; align-items: center; gap: 6px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.list-count { font-size: 11px; font-weight: 400; color: var(--text-muted); flex: none; }

.tree-actions {
  flex: none;
  display: flex;
  align-items: center;
  gap: 2px;
  padding: 6px 6px;
  border-bottom: 1px solid var(--border-light);
  flex-wrap: wrap;
}
.tree-actions .sep {
  flex: none;
  width: 1px;
  height: 14px;
  background: var(--border-color);
  margin: 0 4px;
}
.tree-actions .label {
  margin-left: 3px;
}
.tree-actions :deep(.el-button) { margin-left: 0; }

/* 宽度不够时只显示图标，文字隐藏 */
.tree-actions.compact .label { display: none; }
.tree-actions.compact .sep { display: none; }

.tree-wrap {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 6px;
  border-radius: 8px;
  transition: background 0.15s, outline 0.15s;
}

.tree-wrap.drop-target-root {
  background: var(--primary-soft);
  outline: 2px dashed var(--primary-color);
  outline-offset: -2px;
}

.empty-side { padding: 40px 20px; text-align: center; color: var(--text-muted); }
.empty-side .empty-icon { font-size: 40px; margin-bottom: 8px; }
.empty-side p { font-size: 13px; line-height: 1.6; }

/* ===== 搜索 ===== */
.search-panel { flex: 1; min-height: 0; display: flex; flex-direction: column; }
.search-head {
  flex: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  font-size: 12px;
  color: var(--text-secondary);
  border-bottom: 1px solid var(--border-light);
}
.search-list { flex: 1; min-height: 0; overflow-y: auto; padding: 6px; }
.search-item {
  padding: 8px 10px;
  border-radius: 7px;
  cursor: pointer;
  border: 1px solid transparent;
}
.search-item:hover { background: var(--bg-subtle); }
.search-item.active { border-color: var(--primary-color); background: var(--primary-soft); }
.si-name { font-size: 13px; font-weight: 600; color: var(--text-color); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.si-path { font-size: 11px; color: var(--text-muted); margin-top: 2px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.si-snippet {
  font-size: 12px; color: var(--text-secondary); margin-top: 4px; line-height: 1.45;
  display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
  word-break: break-word;
}

/* ===== 右栏 ===== */
.main-col {
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 10px;
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  min-height: 0;
}
.empty-main { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; color: var(--text-muted); }
.empty-main p { margin: 4px 0; font-size: 14px; }
.empty-tip { font-size: 12px !important; color: var(--text-faint); }
.empty-main-icon { font-size: 56px; margin-bottom: 12px; opacity: 0.5; }

.editor-head {
  flex: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 10px;
}
.editor-head-left { display: flex; align-items: center; gap: 10px; min-width: 0; flex: 1; }
.back-btn { display: none; padding: 4px 6px; }
.crumb {
  font-size: 13px; color: var(--text-regular); font-weight: 500;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.editor-status { flex: none; font-size: 12px; color: var(--text-muted); }
.editor-status.pending { color: #f59e0b; }
.editor-status.saving { color: #3b82f6; }
.editor-status.saved { color: #22c55e; }
.editor-status.error,
.editor-status.conflict { color: #ef4444; }

.head-actions { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.auto-toggle { display: flex; align-items: center; gap: 5px; font-size: 12px; color: var(--text-secondary); cursor: pointer; user-select: none; }
.mode-group :deep(.el-button) { padding: 5px 10px; }

/* ===== 编辑区 ===== */
.editor-body { flex: 1; min-height: 0; display: flex; gap: 10px; }
.editor-body.mode-edit .md-input,
.editor-body.mode-preview .preview-pane { flex: 1; }
.editor-body.mode-split { display: grid; grid-template-columns: 1fr 1fr; }
.editor-body.mode-split .md-input,
.editor-body.mode-split .preview-pane { min-width: 0; }

.md-input {
  width: 100%;
  min-height: 0;
  padding: 12px 14px;
  border: 1px solid var(--border-color);
  border-radius: 8px;
  resize: none;
  font-family: Consolas, Monaco, 'Courier New', monospace;
  font-size: 13.5px;
  line-height: 1.75;
  color: var(--text-color);
  box-sizing: border-box;
  outline: none;
  transition: border-color 0.15s;
}
.md-input:focus { border-color: var(--primary-border); box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.08); }

.preview-pane {
  border: 1px solid var(--border-color);
  border-radius: 8px;
  background: var(--bg-subtle);
  padding: 16px 20px;
  overflow-y: auto;
  min-height: 0;
  line-height: 1.75;
}

/* Markdown 展示样式 */
.markdown-content :deep(h1) { font-size: 22px; font-weight: 700; margin: 18px 0 10px; padding-bottom: 6px; border-bottom: 1px solid var(--border-light); }
.markdown-content :deep(h2) { font-size: 18px; font-weight: 600; margin: 16px 0 8px; }
.markdown-content :deep(h3) { font-size: 15.5px; font-weight: 600; margin: 12px 0 6px; }
.markdown-content :deep(h4) { font-size: 14px; font-weight: 600; margin: 10px 0 5px; }
.markdown-content :deep(p) { margin: 8px 0; }
.markdown-content :deep(ul),
.markdown-content :deep(ol) { padding-left: 24px; margin: 8px 0; }
.markdown-content :deep(li) { margin: 3px 0; }
.markdown-content :deep(blockquote) {
  border-left: 3px solid #f59e0b;
  background: var(--quote-bg);
  color: var(--quote-text);
  margin: 10px 0;
  padding: 8px 14px;
  border-radius: 0 5px 5px 0;
}
.markdown-content :deep(code) {
  background: var(--bg-hover);
  padding: 2px 6px;
  border-radius: 4px;
  font-family: Consolas, Monaco, monospace;
  font-size: 12.5px;
  color: var(--code-text);
}
.markdown-content :deep(pre) {
  background: var(--bg-sunken);
  border: 1px solid var(--border-light);
  border-radius: 8px;
  padding: 12px 14px;
  overflow-x: auto;
  margin: 10px 0;
}
.markdown-content :deep(pre code) { background: transparent; padding: 0; color: var(--text-color); }
.markdown-content :deep(img) { max-width: 500px; border-radius: 6px; margin: 6px 0; cursor: zoom-in; }
.preview-dblclick { cursor: text; }
.preview-dblclick :deep(a) { cursor: inherit; }
.markdown-content :deep(a) { color: var(--primary-color); text-decoration: underline; text-underline-offset: 2px; }
.markdown-content :deep(table) { border-collapse: collapse; margin: 10px 0; width: 100%; }
.markdown-content :deep(th),
.markdown-content :deep(td) { border: 1px solid var(--border-color); padding: 6px 10px; font-size: 13px; }
.markdown-content :deep(th) { background: var(--bg-subtle); }
.markdown-content :deep(hr) { border: none; border-top: 1px solid var(--border-light); margin: 16px 0; }
.markdown-content :deep(input[type='checkbox']) { margin-right: 5px; }

/* ===== 底部 ===== */
.editor-foot {
  flex: none;
  display: flex;
  align-items: center;
  gap: 16px;
  padding-top: 8px;
  margin-top: 8px;
  border-top: 1px solid var(--border-light);
  font-size: 12px;
  color: var(--text-muted);
}
.foot-hint { margin-left: auto; }

/* ===== 右键菜单 ===== */
.ctx-menu {
  position: fixed;
  z-index: 3000;
  min-width: 170px;
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  box-shadow: 0 8px 24px rgba(15, 23, 42, 0.12);
  padding: 5px;
}
.ctx-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 7px 10px;
  border-radius: 5px;
  font-size: 13px;
  color: var(--text-regular);
  cursor: pointer;
}
.ctx-item:hover { background: var(--bg-hover); }
.ctx-item.danger { color: #ef4444; }
.ctx-item.danger:hover { background: var(--danger-soft); }

/* ===== 属性 ===== */
.prop-list { display: flex; flex-direction: column; gap: 2px; }
.prop-row {
  display: flex;
  gap: 12px;
  padding: 7px 4px;
  border-bottom: 1px dashed var(--border-light);
  font-size: 13px;
}
.prop-row span { width: 70px; flex: none; color: var(--text-muted); }
.prop-row b { font-weight: 500; color: var(--text-regular); word-break: break-all; }
.prop-path { font-size: 12px; }

/* ===== 移动端：列表页 / 编辑页互斥 ===== */
@media (max-width: 900px) {
  .kb-page { padding: 10px 12px; height: calc(100vh - 56px); }
  .kb-body { grid-template-columns: 1fr; gap: 0; }
  .kb-page .main-col { display: none; }
  .kb-page.show-editor .page-head { display: none; }
  .kb-page.show-editor .side-col { display: none; }
  .kb-page.show-editor .main-col { display: flex; }
  .back-btn { display: inline-flex; }
  .main-col { padding: 12px; }
  .editor-body.mode-split { grid-template-columns: 1fr; }
  .editor-body.mode-split .preview-pane { display: none; }
  .md-input, .preview-pane { min-height: 55vh; }
  .head-search { width: 170px; }
}

@media (max-width: 560px) {
  .page-title { font-size: 17px; }
  .page-sub { display: none; }
  .head-search { width: 140px; }
  .head-actions { gap: 6px; }
  .auto-toggle span { display: none; }
}
</style>
