<template>
  <div class="list-filter">
    <el-dropdown
      trigger="click"
      placement="bottom-end"
      :hide-on-click="false"
      @command="handleCommand"
    >
      <el-button size="small" class="filter-btn" :class="{ active: hasFilter }">
        <el-icon><Filter /></el-icon>
        <span class="filter-label">{{ filterLabel }}</span>
        <el-icon class="caret"><ArrowDown /></el-icon>
      </el-button>
      <template #dropdown>
        <el-dropdown-menu class="filter-menu">
          <!-- 全部 -->
          <el-dropdown-item
            command="all"
            :class="{ is_selected: selectedList.length === 0 && !inboxOnlyFlag }"
          >
            <span class="menu-item">
              <el-icon><Grid /></el-icon>
              <span>全部清单</span>
            </span>
          </el-dropdown-item>
          <!-- 收集箱 -->
          <el-dropdown-item
            command="inbox"
            :class="{ is_selected: inboxOnlyFlag }"
          >
            <span class="menu-item">
              <span class="dot" style="background:#909399"></span>
              <span>收集箱</span>
              <span class="count-badge">{{ inboxCount }}</span>
              <el-icon v-if="inboxOnlyFlag" class="check"><Check /></el-icon>
            </span>
          </el-dropdown-item>
          <el-dropdown-item divided disabled>
            <span class="section-title">按清单筛选（可多选）</span>
          </el-dropdown-item>
          <el-dropdown-item
            v-for="item in lists"
            :key="item.id"
            :command="item.id"
            :class="{ is_selected: selectedList.includes(item.id) }"
          >
            <span class="menu-item">
              <span class="dot" :style="{ background: item.color }"></span>
              <span>{{ item.name }}</span>
              <span class="count-badge">{{ item.task_count ?? 0 }}</span>
              <el-icon v-if="selectedList.includes(item.id)" class="check"><Check /></el-icon>
            </span>
          </el-dropdown-item>
        </el-dropdown-menu>
      </template>
    </el-dropdown>

    <!-- 已选收集箱与清单颜色条 -->
    <div v-if="hasFilter" class="color-strip" :title="colorStripTitle">
      <span v-if="inboxOnlyFlag" class="strip-dot" style="background:#909399"></span>
      <span
        v-for="id in selectedList"
        :key="id"
        class="strip-dot"
        :style="{ background: getListColor(id) }"
      ></span>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { Filter, ArrowDown, Check, Grid } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { taskApi } from '../utils/api'

const props = defineProps({
  lists: { type: Array, default: () => [] },
  selected: { type: Array, default: () => [] },
  inboxOnly: { type: Boolean, default: false }
})

const emit = defineEmits(['update:selected', 'update:inboxOnly'])

const selectedList = computed(() => props.selected || [])
const inboxOnlyFlag = computed(() => !!props.inboxOnly)

const hasFilter = computed(() => selectedList.value.length > 0 || inboxOnlyFlag.value)

const filterLabel = computed(() => {
  const count = selectedList.value.length
  if (inboxOnlyFlag.value && count) return `收集箱 + ${count} 个清单`
  if (inboxOnlyFlag.value) return '收集箱'
  if (count === 0) return '全部清单'
  return `${count} 个清单`
})

const colorStripTitle = computed(() => {
  const names = selectedList.value.map(id => getListName(id))
  if (inboxOnlyFlag.value) names.unshift('收集箱')
  return names.join(' · ')
})

function getList(id) {
  return props.lists.find(l => l.id === id)
}
function getListName(id) { return getList(id)?.name || `清单#${id}` }
function getListColor(id) { return getList(id)?.color || '#409eff' }

let inboxCount = 0
async function refreshInboxCount() {
  try {
    const res = await taskApi.getTasks({ inbox: true, is_archived: false, page_size: 1 })
    inboxCount = res.total
  } catch (e) { /* ignore */ }
}
refreshInboxCount()

function handleCommand(cmd) {
  if (cmd === 'all') {
    emit('update:selected', [])
    emit('update:inboxOnly', false)
    return
  }
  if (cmd === 'inbox') {
    emit('update:inboxOnly', !inboxOnlyFlag.value)
    return
  }
  // 清单与收集箱可独立多选、组合筛选
  const id = cmd
  const curr = [...selectedList.value]
  const idx = curr.indexOf(id)
  if (idx >= 0) curr.splice(idx, 1)
  else curr.push(id)
  emit('update:selected', curr)
}
</script>

<style scoped>
.list-filter {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.filter-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.filter-btn.active {
  border-color: var(--primary-color);
  color: var(--primary-color);
  background: var(--primary-soft);
}

.filter-label {
  max-width: 120px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.caret {
  font-size: 11px;
  opacity: 0.6;
}

.color-strip {
  display: inline-flex;
  gap: 2px;
  padding: 0 4px;
}

.strip-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  display: inline-block;
  border: 1px solid rgba(0, 0, 0, 0.08);
}

.filter-menu .menu-item {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  width: 100%;
}

.dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  flex: none;
}

.count-badge {
  margin-left: auto;
  font-size: 11px;
  color: var(--text-secondary);
  padding: 0 6px;
  background: var(--bg-hover);
  border-radius: 10px;
  height: 16px;
  line-height: 16px;
}

.check {
  font-size: 13px;
  color: var(--primary-color);
}

.section-title {
  font-size: 12px;
  color: var(--text-secondary);
}

:deep(.el-dropdown-menu__item.is_selected) {
  color: var(--primary-color);
  font-weight: 500;
  background: var(--primary-soft);
}
</style>
