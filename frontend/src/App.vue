<template>
  <div id="app">
    <header class="app-header">
      <div class="header-inner">
        <div class="brand" @click="$router.push('/workbench')">
          <span class="brand-mark">✓</span>
          <span class="brand-name">Self Todo</span>
        </div>

        <nav class="nav-tabs">
          <router-link
            v-for="item in navItems"
            :key="item.path"
            :to="item.path"
            class="nav-tab"
            :class="{ active: isActive(item.path) }"
          >
            <el-icon><component :is="item.icon" /></el-icon>
            <span>{{ item.label }}</span>
          </router-link>
        </nav>

        <div class="header-right">
          <span class="today-text">{{ todayText }}</span>
          <button
            class="theme-btn"
            :title="theme === 'dark' ? '切换到白天视图' : '切换到黑夜视图'"
            @click="toggleTheme"
          >
            <el-icon><Sunny v-if="theme === 'dark'" /><Moon v-else /></el-icon>
          </button>
          <div class="user-entry" :class="{ active: route.path === '/settings' }" title="设置 / 用户" @click="$router.push('/settings')">
            <span class="user-avatar">{{ profile.avatar }}</span>
            <span class="user-name">{{ profile.nickname }}</span>
          </div>
        </div>
      </div>
    </header>

    <main class="app-main">
      <router-view v-slot="{ Component }">
        <keep-alive include="Workbench,StickyNotes,KnowledgeBase,CalendarView,TaskList,ArchiveView,ChecklistView,Settings">
          <component :is="Component" />
        </keep-alive>
      </router-view>
    </main>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { Calendar, DataLine, Finished, List, Collection, Memo, Reading, Moon, Sunny } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import { theme, profile, toggleTheme } from './utils/settings'

const route = useRoute()

const navItems = [
  { path: '/workbench', label: '工作台', icon: DataLine },
  { path: '/calendar', label: '日历', icon: Calendar },
  { path: '/sticky-notes', label: '便签', icon: Memo },
  { path: '/knowledge', label: '知识库', icon: Reading },
  { path: '/tasks', label: '全部任务', icon: List },
  { path: '/archive', label: '归档', icon: Collection },
  { path: '/checklists', label: '检查单', icon: Finished }
]

const isActive = (path) => route.path.startsWith(path)

const todayText = computed(() => dayjs().format('YYYY年MM月DD日'))
</script>

<style scoped>
.app-header {
  position: sticky;
  top: 0;
  z-index: 100;
  background: var(--card-bg);
  border-bottom: 1px solid var(--border-color);
}

.header-inner {
  display: flex;
  align-items: center;
  gap: 28px;
  height: 56px;
  padding: 0 20px;
  max-width: 1440px;
  margin: 0 auto;
}

.brand {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  flex: none;
}

.brand-mark {
  width: 24px;
  height: 24px;
  border-radius: 7px;
  background: linear-gradient(135deg, #409eff, #6aa7ff);
  color: #fff;
  font-size: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.brand-name {
  font-size: 16px;
  font-weight: 600;
  letter-spacing: 0.3px;
}

.nav-tabs {
  display: flex;
  gap: 4px;
  flex: 1;
}

.nav-tab {
  display: flex;
  align-items: center;
  gap: 5px;
  padding: 7px 14px;
  border-radius: 8px;
  color: var(--text-secondary);
  text-decoration: none;
  font-size: 14px;
  transition: all 0.2s;
}

.nav-tab:hover {
  background: var(--bg-hover);
  color: var(--text-color);
}

.nav-tab.active {
  background: var(--primary-soft);
  color: var(--primary-color);
  font-weight: 500;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 10px;
  color: var(--text-secondary);
  font-size: 13px;
  flex: none;
}

.today-text {
  white-space: nowrap;
}

.theme-btn {
  width: 30px;
  height: 30px;
  border: 1px solid var(--border-color);
  border-radius: 8px;
  background: transparent;
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  font-size: 15px;
  transition: all 0.15s;
}

.theme-btn:hover {
  background: var(--bg-hover);
  color: var(--primary-color);
  border-color: var(--primary-border);
}

.user-entry {
  display: flex;
  align-items: center;
  gap: 7px;
  padding: 3px 10px 3px 4px;
  border-radius: 999px;
  border: 1px solid transparent;
  cursor: pointer;
  transition: all 0.15s;
}

.user-entry:hover {
  background: var(--bg-hover);
}

.user-entry.active {
  background: var(--primary-soft);
  border-color: var(--primary-border);
}

.user-avatar {
  width: 26px;
  height: 26px;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--primary-color), #7bb8ff);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  flex: none;
}

.user-name {
  font-size: 13px;
  max-width: 96px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--text-regular);
}

.app-main {
  min-height: calc(100vh - 56px);
}

@media (max-width: 768px) {
  .header-inner {
    gap: 12px;
    padding: 0 10px;
    overflow-x: auto;
  }

  .brand-name,
  .today-text,
  .user-name {
    display: none;
  }

  .nav-tab {
    padding: 7px 10px;
    white-space: nowrap;
  }
}
</style>
