import axios from 'axios'

// API基础配置
const api = axios.create({
  baseURL: '/api/todo',
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json'
  },
  // axios 默认把数组序列化成 foo[]=1&foo[]=2，FastAPI Query(List[int]) 需要 foo=1&foo=2
  paramsSerializer: {
    serialize: (params) => {
      const parts = []
      for (const [key, value] of Object.entries(params)) {
        if (Array.isArray(value)) {
          for (const v of value) parts.push(`${encodeURIComponent(key)}=${encodeURIComponent(v)}`)
        } else if (value !== undefined && value !== null && value !== '') {
          parts.push(`${encodeURIComponent(key)}=${encodeURIComponent(value)}`)
        }
      }
      return parts.join('&')
    }
  }
})

// 请求拦截器
api.interceptors.request.use(
  config => config,
  error => {
    return Promise.reject(error)
  }
)

// 响应拦截器
api.interceptors.response.use(
  response => {
    return response.data
  },
  error => {
    console.error('API错误:', error)
    return Promise.reject(error)
  }
)

// 任务相关API
export const taskApi = {
  // 获取任务列表
  getTasks(params) {
    return api.get('/tasks/', { params })
  },

  // 工作台（某一天的任务、逾期任务、完成进度）
  getWorkbench(date, params = {}) {
    return api.get('/tasks/workbench', { params: { date, ...params } })
  },

  // 日期范围任务（周/月视图）
  getRange(start, end, params = {}) {
    return api.get('/tasks/range', { params: { start, end, ...params } })
  },

  // 归档任务
  getArchived(params) {
    return api.get('/tasks/archived', { params })
  },

  // 获取今日任务
  getTodayTasks(date) {
    return api.get('/tasks/today', { params: { date } })
  },

  // 获取本周任务
  getWeekTasks(date) {
    return api.get('/tasks/week', { params: { date } })
  },

  // 年度统计（12个月总量与完成量）
  getYearStats(year, params = {}) {
    return api.get('/tasks/year-stats', { params: { year, ...params } })
  },

  // 获取本月任务
  getMonthTasks(date) {
    return api.get('/tasks/month', { params: { date } })
  },

  // 获取单个任务
  getTask(id) {
    return api.get(`/tasks/${id}`)
  },

  // 创建任务
  createTask(data) {
    return api.post('/tasks/', data)
  },

  // 更新任务
  updateTask(id, data) {
    return api.put(`/tasks/${id}`, data)
  },

  // 删除任务
  deleteTask(id) {
    return api.delete(`/tasks/${id}`)
  },

  // 更新任务状态
  updateStatus(id, status) {
    return api.patch(`/tasks/${id}/status?status=${status}`)
  },

  // 勾选完成 / 取消完成
  complete(id, completed = true) {
    return api.patch(`/tasks/${id}/complete`, null, { params: { completed } })
  },

  // 归档 / 恢复
  archive(id) {
    return api.post(`/tasks/${id}/archive`)
  },

  unarchive(id) {
    return api.post(`/tasks/${id}/unarchive`)
  },

  // 获取任务树
  getTaskTree(id) {
    return api.get(`/tasks/${id}/tree`)
  },

  // 获取根任务树
  getRootTasksTree() {
    return api.get('/tasks/tree')
  },

  // 获取统计信息
  getStats() {
    return api.get('/stats/')
  }
}

// 清单相关API
export const listApi = {
  list() {
    return api.get('/lists/')
  },

  create(data) {
    return api.post('/lists/', data)
  },

  update(id, data) {
    return api.put(`/lists/${id}`, data)
  },

  delete(id) {
    return api.delete(`/lists/${id}`)
  }
}

// 计划/总结笔记API
export const noteApi = {
  // 获取某周期全部笔记
  list(scope, period) {
    return api.get('/notes/', { params: { scope, period } })
  },

  // 保存一条笔记（创建或更新）
  save(scope, period, kind, content) {
    return api.put('/notes/', { scope, period, kind, content })
  },

  // 年度十二宫格：12 个月目标与完成情况
  yearOverview(year) {
    return api.get('/notes/year-overview', { params: { year } })
  }
}

// 检查单（模板 / 条目 / 实例化）
export const checklistApi = {
  list() {
    return api.get('/checklists/')
  },

  get(id) {
    return api.get(`/checklists/${id}`)
  },

  create(data) {
    return api.post('/checklists/', data)
  },

  update(id, data) {
    return api.put(`/checklists/${id}`, data)
  },

  remove(id) {
    return api.delete(`/checklists/${id}`)
  },

  addItem(id, data) {
    return api.post(`/checklists/${id}/items`, data)
  },

  updateItem(itemId, data) {
    return api.put(`/checklist-items/${itemId}`, data)
  },

  removeItem(itemId) {
    return api.delete(`/checklist-items/${itemId}`)
  },

  // 生成实例：{ date, time, list_id, title }
  instantiate(id, data = {}) {
    return api.post(`/checklists/${id}/instantiate`, data)
  }
}

// 自由便签 API（单表 models.Note）
export const stickyNoteApi = {
  list(params = {}) {
    return api.get('/notes/', { params })
  },
  get(id) {
    return api.get(`/notes/${id}`)
  },
  create(data) {
    return api.post('/notes/', data)
  },
  update(id, data) {
    return api.put(`/notes/${id}`, data)
  },
  remove(id) {
    return api.delete(`/notes/${id}`)
  },
  // target_list_id 可选；add_to_calendar 用 query
  convert(id, data = {}, add_to_calendar = false) {
    return api.post(`/notes/${id}/convert?add_to_calendar=${add_to_calendar}`, data)
  },
  emptyCount() {
    return api.get('/notes/empty/count')
  },
  purgeEmpty() {
    return api.delete('/notes/empty')
  }
}

// 周期性计划/总结笔记 API（年/月/周 scope）
export const periodicNoteApi = {
  list(scope, period) {
    return api.get('/periodic-notes/', { params: { scope, period } })
  },
  save(scope, period, kind, content) {
    return api.put('/periodic-notes/', { scope, period, kind, content })
  },
  yearOverview(year) {
    return api.get('/periodic-notes/year-overview', { params: { year } })
  }
}

// 知识库 API（本地 Markdown 文件树 / 读写 / 搜索）
export const knowledgeApi = {
  // 文件树
  tree() {
    return api.get('/kb/tree')
  },
  // 读取文件
  file(path) {
    return api.get('/kb/file', { params: { path } })
  },
  // 保存文件（baseMtime 用于检测外部修改）
  save(path, content, baseMtime = null) {
    return api.put('/kb/file', { path, content, base_mtime: baseMtime })
  },
  // 新建文件（无扩展名时后端自动补 .md）
  createFile(path, content = '') {
    return api.post('/kb/file', { path, content })
  },
  // 新建文件夹
  createFolder(path) {
    return api.post('/kb/folder', { path })
  },
  // 重命名 / 移动
  rename(path, newPath) {
    return api.post('/kb/rename', { path, new_path: newPath })
  },
  // 删除（目录需 recursive=true）
  remove(path, recursive = false) {
    return api.delete('/kb/item', { params: { path, recursive } })
  },
  // 属性
  stat(path) {
    return api.get('/kb/stat', { params: { path } })
  },
  // 搜索文件名 / 正文
  search(q) {
    return api.get('/kb/search', { params: { q } })
  },
  // 图片等静态资源地址
  rawUrl(path) {
    return `/api/todo/kb/raw?path=${encodeURIComponent(path)}`
  }
}

// 附件相关API
export const attachmentApi = {
  // 上传附件
  upload(taskId, file) {
    const formData = new FormData()
    formData.append('file', file)
    return api.post(`/tasks/${taskId}/attachments/`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },

  // 获取附件列表
  list(taskId) {
    return api.get(`/tasks/${taskId}/attachments/`)
  },

  // 删除附件
  delete(id) {
    return api.delete(`/attachments/${id}`)
  }
}

// 标签相关API
export const tagApi = {
  // 创建标签
  create(taskId, data) {
    return api.post(`/tasks/${taskId}/tags/`, data)
  },

  // 获取标签列表
  list(taskId) {
    return api.get(`/tasks/${taskId}/tags/`)
  },

  // 删除标签
  delete(id) {
    return api.delete(`/tags/${id}`)
  }
}

export default api