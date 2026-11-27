<template>
  <div class="calendar-page">
    <!-- 日历内部侧边栏：切换周 / 月 / 年视图 -->
    <aside class="sidebar">
      <div class="sidebar-title">日历视图</div>
      <nav class="side-nav">
        <button
          v-for="item in viewItems"
          :key="item.key"
          class="side-item"
          :class="{ active: view === item.key }"
          @click="view = item.key"
        >
          <el-icon class="side-icon"><component :is="item.icon" /></el-icon>
          <span class="side-label">{{ item.label }}</span>
        </button>
      </nav>
    </aside>

    <!-- 主区域 -->
    <section class="workspace">
      <header class="cal-head">
        <span class="cal-title">{{ headTitle }}</span>
        <div id="cal-range" class="cal-range"></div>
        <div id="cal-tools" class="cal-tools"></div>
      </header>

      <template v-if="ready">
        <WeekView v-if="view === 'week'" />
        <MonthView v-else-if="view === 'month'" />
        <YearView v-else />
      </template>
    </section>
  </div>
</template>

<script setup>
import { computed, ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Calendar, Grid, TrendCharts } from '@element-plus/icons-vue'
import WeekView from './WeekView.vue'
import MonthView from './MonthView.vue'
import YearView from './YearView.vue'

const route = useRoute()
const router = useRouter()

// 子视图会把工具栏 Teleport 到顶部栏，需等本组件挂载到 document 后再渲染
const ready = ref(false)
onMounted(() => {
  ready.value = true
})

const viewItems = [
  { key: 'week', label: '周视图', icon: Calendar },
  { key: 'month', label: '月视图', icon: Grid },
  { key: 'year', label: '年度视图', icon: TrendCharts }
]

const view = computed({
  get() {
    const v = route.query.view
    return viewItems.some(i => i.key === v) ? v : 'week'
  },
  set(value) {
    router.replace({ path: '/calendar', query: { view: value } })
  }
})

const headTitle = computed(() =>
  viewItems.find(i => i.key === view.value)?.label || '日历'
)
</script>

<style scoped>
.calendar-page {
  display: grid;
  grid-template-columns: 200px minmax(0, 1fr);
  min-height: calc(100vh - 56px);
  max-width: 1440px;
  margin: 0 auto;
}

/* 侧边栏（与工作台一致） */
.sidebar {
  border-right: 1px solid var(--border-color);
  background: var(--card-bg);
  padding: 18px 12px;
}

.sidebar-title {
  font-size: 12px;
  color: var(--text-secondary);
  padding: 8px 10px 4px;
}

.side-nav {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.side-item {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 9px 10px;
  border: none;
  border-radius: 8px;
  background: transparent;
  color: var(--text-color);
  font-size: 14px;
  cursor: pointer;
  text-align: left;
}

.side-item:hover {
  background: var(--bg-hover);
}

.side-item.active {
  background: var(--primary-soft);
  color: var(--primary-color);
  font-weight: 500;
}

.side-icon {
  font-size: 16px;
}

.side-label {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* 主区 */
.workspace {
  display: flex;
  flex-direction: column;
  padding: 20px 24px 28px;
  min-width: 0;
}

.cal-head {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 16px;
}

.cal-title {
  font-size: 22px;
  font-weight: 600;
}

.cal-range {
  display: flex;
  align-items: baseline;
  gap: 10px;
  min-width: 0;
}

.cal-tools {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-left: auto;
}

@media (max-width: 900px) {
  .calendar-page {
    grid-template-columns: 1fr;
    min-height: auto;
  }

  .sidebar {
    border-right: none;
    border-bottom: 1px solid var(--border-color);
    padding: 10px;
  }

  .sidebar-title {
    display: none;
  }

  .side-nav {
    flex-direction: row;
    overflow-x: auto;
    gap: 6px;
  }

  .side-item {
    width: auto;
    white-space: nowrap;
    padding: 7px 12px;
  }

  .workspace {
    padding: 16px 12px 20px;
  }

  .cal-title {
    font-size: 18px;
  }
}
</style>
