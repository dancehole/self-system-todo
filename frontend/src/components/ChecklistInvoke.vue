<template>
  <el-dialog
    :model-value="visible"
    title="调用检查单"
    width="620px"
    append-to-body
    destroy-on-close
    :close-on-click-modal="false"
    @update:model-value="close"
  >
    <el-input
      v-model="search"
      placeholder="搜索检查单模板…"
      prefix-icon="Search"
      clearable
      class="invoke-search"
    />

    <div class="tpl-scroll">
      <div v-if="loading" class="invoke-hint">加载中…</div>
      <div v-else-if="!filtered.length" class="invoke-hint">
        没有匹配的检查单模板，可以先到「检查单」页面新建
      </div>
      <div v-else class="tpl-grid">
        <div
          v-for="tpl in filtered"
          :key="tpl.id"
          class="tpl-card"
          :class="{ active: selectedId === tpl.id }"
          @click="selectTemplate(tpl)"
        >
          <div class="tpl-title">{{ tpl.title }}</div>
          <div class="tpl-count">{{ tpl.item_count }} 个检查项</div>
          <div class="tpl-items">
            <span v-for="item in tpl.items.slice(0, 3)" :key="item.id" class="tpl-item">
              · {{ item.title }}
            </span>
            <span v-if="tpl.items.length > 3" class="tpl-more">等 {{ tpl.items.length }} 项</span>
          </div>
        </div>
      </div>
    </div>

    <div class="invoke-form">
      <span class="form-label">安排到</span>
      <el-date-picker
        v-model="dayValue"
        type="date"
        format="YYYY-MM-DD"
        value-format="YYYY-MM-DD"
        size="small"
        style="width: 140px"
      />
      <el-time-select
        v-model="timeValue"
        start="00:00"
        step="00:30"
        end="23:30"
        placeholder="全天"
        clearable
        size="small"
        style="width: 110px"
      />
      <el-select
        v-model="listValue"
        placeholder="模板默认清单"
        clearable
        size="small"
        style="width: 150px"
      >
        <el-option
          v-for="item in lists"
          :key="item.id"
          :label="item.name"
          :value="item.id"
        />
      </el-select>
    </div>

    <div v-if="selected" class="invoke-preview">
      将生成「{{ selected.title }}」和 {{ selected.item_count }} 个检查项；生成后可独立增删微调。
    </div>

    <template #footer>
      <el-button size="small" @click="close(false)">取消</el-button>
      <el-button
        type="primary"
        size="small"
        :disabled="!selectedId"
        :loading="saving"
        @click="generate"
      >
        生成任务
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { ElMessage } from 'element-plus'
import dayjs from 'dayjs'
import { checklistApi } from '../utils/api'

const props = defineProps({
  visible: { type: Boolean, default: false },
  date: { type: String, default: '' },
  listId: { type: Number, default: null },
  lists: { type: Array, default: () => [] },
  keyword: { type: String, default: '' }
})

const emit = defineEmits(['update:visible', 'created'])

const templates = ref([])
const loading = ref(false)
const saving = ref(false)
const search = ref('')
const selectedId = ref(null)
const dayValue = ref(dayjs().format('YYYY-MM-DD'))
const timeValue = ref('')
const listValue = ref(null)

const filtered = computed(() => {
  const kw = (search.value || '').trim().toLowerCase()
  if (!kw) return templates.value
  return templates.value.filter(t =>
    t.title.toLowerCase().includes(kw) ||
    t.items.some(i => i.title.toLowerCase().includes(kw))
  )
})

const selected = computed(() => templates.value.find(t => t.id === selectedId.value) || null)

watch(() => props.visible, (val) => {
  if (!val) return
  search.value = props.keyword || ''
  selectedId.value = null
  dayValue.value = props.date || dayjs().format('YYYY-MM-DD')
  timeValue.value = ''
  listValue.value = props.listId || null
  loadTemplates()
})

async function loadTemplates() {
  loading.value = true
  try {
    templates.value = await checklistApi.list()
  } catch (e) {
    ElMessage.error('检查单模板加载失败')
  } finally {
    loading.value = false
  }
}

function selectTemplate(tpl) {
  selectedId.value = tpl.id
}

function close(val) {
  emit('update:visible', val)
}

async function generate() {
  if (!selected.value || saving.value) return
  saving.value = true
  try {
    await checklistApi.instantiate(selected.value.id, {
      date: dayValue.value,
      time: timeValue.value || null,
      list_id: listValue.value || null
    })
    ElMessage.success(`已生成「${selected.value.title}」`)
    emit('created')
    close(false)
  } catch (e) {
    ElMessage.error('生成失败')
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.invoke-search {
  margin-bottom: 12px;
}

.tpl-scroll {
  max-height: 300px;
  overflow-y: auto;
}

.tpl-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.tpl-card {
  border: 1px solid var(--border-color);
  border-radius: 10px;
  padding: 12px 14px;
  cursor: pointer;
  transition: all 0.15s;
  background: var(--card-bg);
}

.tpl-card:hover {
  border-color: var(--primary-border);
  background: var(--primary-soft);
}

.tpl-card.active {
  border-color: var(--primary-color);
  background: var(--primary-soft);
  box-shadow: 0 0 0 2px rgba(64, 158, 255, 0.1);
}

.tpl-title {
  font-size: 14px;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.tpl-count {
  margin-top: 3px;
  font-size: 12px;
  color: var(--text-secondary);
}

.tpl-items {
  margin-top: 8px;
  display: flex;
  flex-direction: column;
  gap: 2px;
  font-size: 12px;
  color: var(--text-secondary);
}

.tpl-item {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.tpl-more {
  color: var(--text-faint);
}

.invoke-hint {
  padding: 28px 0;
  text-align: center;
  font-size: 13px;
  color: var(--text-secondary);
}

.invoke-form {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 16px;
  padding-top: 14px;
  border-top: 1px solid var(--border-color);
}

.form-label {
  font-size: 13px;
  color: var(--text-secondary);
}

.invoke-preview {
  margin-top: 12px;
  font-size: 12px;
  color: var(--text-secondary);
  background: var(--bg-sunken);
  border-radius: 8px;
  padding: 8px 10px;
}

@media (max-width: 640px) {
  .tpl-grid {
    grid-template-columns: 1fr;
  }

  .invoke-form {
    flex-wrap: wrap;
  }
}
</style>
