import { reactive, watch } from 'vue'

const STORAGE_KEY = 'todo_filter_state'

function load() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (raw) return JSON.parse(raw)
  } catch { /* ignore */ }
  return { selectedListIds: [], inboxOnly: false }
}

const initial = load()

/**
 * 全局筛选状态（工作台 + 日历各视图共享）
 * selectedListIds: 选中的清单 ID 数组（可为空，表示全部）
 * inboxOnly: 是否包含收集箱（无清单的任务）
 * 收集箱与清单可同时选中，任务命中任意一个筛选项即展示
 */
export const filterState = reactive({
  selectedListIds: Array.isArray(initial.selectedListIds) ? initial.selectedListIds : [],
  inboxOnly: !!initial.inboxOnly
})

watch(
  () => ({ selectedListIds: filterState.selectedListIds, inboxOnly: filterState.inboxOnly }),
  (val) => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(val))
    } catch { /* ignore */ }
  },
  { deep: true }
)

export function setListFilter(ids) {
  filterState.selectedListIds = Array.isArray(ids) ? [...ids] : []
}

export function setInboxOnly(val) {
  filterState.inboxOnly = !!val
}

// 收集箱与清单采用并集匹配；未设置筛选时展示全部
export function matchesTaskFilter(task) {
  const hasListFilter = filterState.selectedListIds.length > 0
  if (!hasListFilter && !filterState.inboxOnly) return true
  return (
    (filterState.inboxOnly && !task.list_id) ||
    (task.list_id != null && filterState.selectedListIds.includes(task.list_id))
  )
}

export function clearFilter() {
  filterState.selectedListIds = []
  filterState.inboxOnly = false
}

/**
 * 当前筛选命中的单一清单 ID（用于新建任务默认分类）
 * 规则：只选了一个清单时返回该 ID；多选、收集箱、全部 都返回 null
 */
export function getDefaultListId() {
  if (filterState.inboxOnly) return null
  if (filterState.selectedListIds.length === 1) return filterState.selectedListIds[0]
  return null
}
