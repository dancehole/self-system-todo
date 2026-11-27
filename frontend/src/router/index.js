import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    redirect: '/workbench'
  },
  {
    path: '/workbench',
    name: 'Workbench',
    component: () => import('../views/Workbench.vue'),
    meta: { title: '工作台' }
  },
  {
    path: '/checklists',
    name: 'ChecklistView',
    component: () => import('../views/ChecklistView.vue'),
    meta: { title: '检查单' }
  },
  {
    path: '/knowledge',
    name: 'KnowledgeBase',
    component: () => import('../views/KnowledgeBase.vue'),
    meta: { title: '知识库' }
  },
  {
    path: '/sticky-notes',
    name: 'StickyNotes',
    component: () => import('../views/StickyNotes.vue'),
    meta: { title: '便签' }
  },
  {
    path: '/daily',
    redirect: '/workbench'
  },
  {
    path: '/calendar',
    name: 'CalendarView',
    component: () => import('../views/CalendarView.vue'),
    meta: { title: '日历' }
  },
  {
    path: '/week',
    redirect: { path: '/calendar', query: { view: 'week' } }
  },
  {
    path: '/month',
    redirect: to => ({ path: '/calendar', query: { view: 'month', ...to.query } })
  },
  {
    path: '/year',
    redirect: { path: '/calendar', query: { view: 'year' } }
  },
  {
    path: '/tasks',
    name: 'TaskList',
    component: () => import('../views/TaskList.vue'),
    meta: { title: '全部任务' }
  },
  {
    path: '/archive',
    name: 'ArchiveView',
    component: () => import('../views/ArchiveView.vue'),
    meta: { title: '归档' }
  },
  {
    path: '/task/:id',
    name: 'TaskDetail',
    component: () => import('../views/TaskDetail.vue'),
    meta: { title: '任务详情' }
  },
  {
    path: '/settings',
    name: 'Settings',
    component: () => import('../views/Settings.vue'),
    meta: { title: '设置' }
  }
]

const router = createRouter({
  history: createWebHistory('/todo/'),
  routes
})

export default router
