<template>
  <div class="tree-node">
    <div
      class="node-row"
      :class="{ active: node.type === 'file' && node.path === activePath }"
      :style="{ paddingLeft: level * 14 + 8 + 'px' }"
      :title="node.path"
      @click="onRowClick"
      @contextmenu.prevent.stop="$emit('context', node, $event)"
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
        @open="$emit('open', $event)"
        @context="(n, e) => $emit('context', n, e)"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'

const props = defineProps({
  node: { type: Object, required: true },
  level: { type: Number, default: 0 },
  activePath: { type: String, default: '' },
  dirtyPath: { type: String, default: '' },
})

const emit = defineEmits(['open', 'context'])

// 顶层目录默认展开，深层按需展开
const expanded = ref(props.level < 1)

function onRowClick() {
  if (props.node.type === 'dir') {
    expanded.value = !expanded.value
  } else {
    emit('open', props.node.path)
  }
}

// 当前打开的文件在某个目录下时，自动展开该目录
watch(
  () => props.activePath,
  (path) => {
    if (props.node.type !== 'dir' || !path) return
    if (path.startsWith(props.node.path + '/')) expanded.value = true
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
  cursor: pointer;
  user-select: none;
  font-size: 13px;
  color: var(--text-regular);
}

.node-row:hover {
  background: var(--bg-hover);
}

.node-row.active {
  background: var(--primary-soft);
  color: var(--primary-color);
  font-weight: 500;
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
