<template>
  <div class="detail-page">
    <div class="detail-head">
      <el-button link @click="back">
        <el-icon><ArrowLeft /></el-icon>
        返回工作台
      </el-button>
    </div>

    <div v-if="loading" class="detail-loading" v-loading="true"></div>

    <div v-else-if="task" class="detail-card">
      <TaskEditor
        ref="taskEditorRef"
        :task="task"
        :lists="lists"
        :default-date="defaultDate"
        @saved="onSaved"
        @close="back"
        @deleted="back"
        @archived="back"
        @restore-task="task = $event"
      />
    </div>

    <div v-else class="empty-state">
      <p>任务不存在或已删除</p>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import { taskApi, listApi } from '../utils/api'
import TaskEditor from '../components/TaskEditor.vue'

const route = useRoute()
const router = useRouter()
const loading = ref(true)
const task = ref(null)
const taskEditorRef = ref(null)
const lists = ref([])
const defaultDate = ref(dayjs().format('YYYY-MM-DD'))

function back() {
  router.push('/workbench')
}

async function load() {
  loading.value = true
  try {
    task.value = await taskApi.getTaskTree(Number(route.params.id))
    if (task.value?.planned_time) {
      defaultDate.value = dayjs(task.value.planned_time).format('YYYY-MM-DD')
    }
  } catch (e) {
    ElMessage.error('加载任务失败')
  } finally {
    loading.value = false
  }
}

async function loadLists() {
  try {
    lists.value = await listApi.list()
  } catch (e) {
    // 忽略
  }
}

function onSaved(saved) {
  task.value = saved
}

onMounted(() => {
  loadLists()
  load()
})
</script>

<style scoped>
.detail-page {
  max-width: 720px;
  margin: 0 auto;
  padding: 20px 24px 32px;
}

.detail-head {
  margin-bottom: 12px;
}

.detail-card {
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 12px;
  padding: 20px;
}

.detail-loading {
  height: 240px;
}

.empty-state {
  text-align: center;
  padding: 72px 0;
  color: var(--text-secondary);
}
</style>
