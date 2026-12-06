<template>
  <div class="tree-node">
    <div
      class="node-row"
      :class="{
        active: node.type === 'file' && node.path === activePath,
        dragging: dragState === 'source',
        'drop-target': dragState === 'target' && canDrop,
        'drop-forbidden': dragState === 'target' && !canDrop,
      }"
      :style="{ paddingLeft: level * 14 + 8 + 'px' }"
      :title="node.path"
      draggable="true"
      @click="onRowClick"
      @contextmenu.prevent.stop="$emit('context', node, $event)"
      @dragstart="onDragStart"
      @dragover.prevent="onDragOver"
      @dragleave="onDragLeave"
      @drop.prevent.stop="onDrop"
      @dragend="onDragEnd"
    >
      <span v-if="node.type === 'dir'" class="caret" @click.stop="expanded = !expanded">
        <el-icon class="caret-icon" :class="{ open: expanded }"><ArrowRight /></el-icon>
      </span>
      <span v-else class="caret placeholder"></span>

      <el-icon class="node-icon" :class="{ dir: node.type === 'dir' }">
        <FolderOpened v-if="node.type === 'dir' && expanded" />
        <Folder v-else-if="node.type === 'dir'" />
        <Document v-else />
      </el-icon>

      <span class="node-name">{{ node.name }}</span>
      <span v-if="node.path === dirtyPath" class="dirty-dot" title="有未保存的修改"></span>
    </div>

    <div v-if="node.type === 'dir' && expanded" class="node-children">
      <FileTreeNode
        v-for="child in node.children"
        :key="child.path"
        :node="child"
        :level="level + 1"
        :active-path="activePath"
        :dirty-path="dirtyPath"
        :dragging-path="draggingPath"
        :drop-target-path="dropTargetPath"
        @open="$emit('open', $event)"
        @context="(n, e) => $emit('context', n, e)"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, inject } from 'vue'

const props = defineProps({
  node: { type: Object, required: true },
  level: { type: Number, default: 0 },
  activePath: { type: String, default: '' },
  dirtyPath: { type: String, default: '' },
  draggingPath: { type: String, default: '' },
  dropTargetPath: { type: String, default: '' },
})

const emit = defineEmits(['open', 'context', 'drop'])

// 拖拽状态（本地）
const isHoverDrop = ref(false)

// 从父组件注入全局拖拽路径（避免递归层层传递事件）
const globalDraggingPath = inject('kbDraggingPath', ref(''))
const globalDropTargetPath = inject('kbDropTargetPath', ref(''))
const setDropTarget = inject('kbSetDropTarget', null)
const clearDropTarget = inject('kbClearDropTarget', null)
const startDrag = inject('kbStartDrag', null)
const endDrag = inject('kbEndDrag', null)

// 全局展开状态（persist 到 localStorage）
const expandedPaths = inject('kbExpandedPaths', ref(new Set()))
const setPathExpanded = inject('kbSetExpanded', null)
const collapseSignal = inject('kbCollapseSignal', ref({ seq: 0 }))
const restoreSignal = inject('kbRestoreSignal', ref({ seq: 0, snapshot: new Set() }))

// 顶层默认展开，其余从全局集合读取（reloadTree 后也能正确恢复）
const expanded = ref(
  props.level < 1 || expandedPaths.value.has(props.node.path)
)

// 响应父级的"全部折叠/还原"信号
let lastCollapseSeq = collapseSignal.value.seq
let lastRestoreSeq = restoreSignal.value.seq
watch(collapseSignal, (v) => {
  if (v.seq !== lastCollapseSeq) {
    lastCollapseSeq = v.seq
    expanded.value = false
  }
})
watch(restoreSignal, (v) => {
  if (v.seq !== lastRestoreSeq) {
    lastRestoreSeq = v.seq
    expanded.value = v.snapshot.has(props.node.path)
  }
})

const dragState = computed(() => {
  const dragging = globalDraggingPath.value
  if (!dragging) return ''
  if (dragging === props.node.path) return 'source'
  if (props.node.type === 'dir' && globalDropTargetPath.value === props.node.path) {
    return canDrop.value ? 'target' : 'forbidden'
  }
  return ''
})

// 能否作为放置目标：
// - 目标必须是文件夹
// - 源 != 目标
// - 目标不能是源文件夹的子项（源为 dir 时）
const canDrop = computed(() => {
  const dragging = globalDraggingPath.value
  if (!dragging) return false
  if (props.node.type !== 'dir') return false
  if (dragging === props.node.path) return false
  // 源是目录，且目标在源内部 → 禁止
  if (props.node.type === 'dir' && dragging && props.node.path.startsWith(dragging + '/')) return false
  return true
})

function onRowClick() {
  if (props.node.type === 'dir') {
    expanded.value = !expanded.value
    // 同步到全局集合 → localStorage 持久化
    setPathExpanded?.(props.node.path, expanded.value)
  } else {
    emit('open', props.node.path)
  }
}

function onDragStart(e) {
  e.dataTransfer.setData('text/plain', props.node.path)
  e.dataTransfer.effectAllowed = 'move'
  startDrag?.(props.node.path)
}

function onDragOver(e) {
  if (props.node.type !== 'dir') return
  if (canDrop.value) {
    e.dataTransfer.dropEffect = 'move'
    setDropTarget?.(props.node.path)
    isHoverDrop.value = true
  }
}

function onDragLeave() {
  // 小防抖：子元素 dragleave 冒泡会误触发，检查 relatedTarget
  isHoverDrop.value = false
}

function onDrop(e) {
  if (props.node.type !== 'dir') return
  if (!canDrop.value) return
  emit('drop', { source: globalDraggingPath.value, target: props.node.path })
  endDrag?.()
}

function onDragEnd() {
  endDrag?.()
}

// 当前打开的文件在某个目录下时，自动展开该目录（也要写全局 Set 持久化）
watch(
  () => props.activePath,
  (path) => {
    if (props.node.type !== 'dir' || !path) return
    if (path.startsWith(props.node.path + '/')) {
      expanded.value = true
      setPathExpanded?.(props.node.path, true)
    }
  }
)
</script>

<style scoped>
.node-row {
  display: flex;
  align-items: center;
  gap: 4px;
  height: 28px;
  padding-right: 8px;
  border-radius: 5px;
  cursor: grab;
  user-select: none;
  font-size: 13px;
  color: var(--text-regular);
  transition: background 0.15s, outline 0.15s;
}

.node-row:active {
  cursor: grabbing;
}

.node-row:hover {
  background: var(--bg-hover);
}

.node-row.active {
  background: var(--primary-soft);
  color: var(--primary-color);
  font-weight: 500;
}

.node-row.dragging {
  opacity: 0.45;
  cursor: grabbing;
}

.node-row.drop-target {
  background: var(--primary-soft);
  outline: 2px dashed var(--primary-color);
  outline-offset: -2px;
}

.node-row.drop-forbidden {
  background: #fecaca;
  outline: 2px dashed #dc2626;
  outline-offset: -2px;
  cursor: not-allowed;
}

.caret {
  width: 14px;
  height: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex: none;
  color: var(--text-muted);
}

.caret.placeholder {
  visibility: hidden;
}

.caret-icon {
  font-size: 11px;
  transition: transform 0.15s ease;
}

.caret-icon.open {
  transform: rotate(90deg);
}

.node-icon {
  font-size: 14px;
  color: var(--text-muted);
  flex: none;
}

.node-icon.dir {
  color: #eab308;
}

.node-name {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.dirty-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #f59e0b;
  flex: none;
}
</style>
