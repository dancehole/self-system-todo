<template>
  <div class="workbench">
    <!-- 左侧清单栏 -->
    <aside class="sidebar">
      <div class="sidebar-title">清单</div>

      <nav class="side-nav">
        <button
          v-for="item in smartViews"
          :key="item.key"
          class="side-item"
          :class="{ active: mode === item.key }"
          @click="switchMode(item.key)"
        >
          <el-icon class="side-icon"><component :is="item.icon" /></el-icon>
          <span class="side-label">{{ item.label }}</span>
          <span v-if="item.count" class="side-count">{{ item.count }}</span>
        </button>
      </nav>

      <div class="sidebar-title lists-title">
        <span>自定义清单</span>
        <el-icon class="add-list" @click="createList"><Plus /></el-icon>
      </div>

      <nav class="side-nav">
        <button
          v-for="item in lists"
          :key="item.id"
          class="side-item"
          :class="{ active: mode === 'list' && activeListId === item.id }"
          @click="switchList(item)"
        >
          <span class="list-dot" :style="{ background: item.color }"></span>
          <span class="side-label">{{ item.name }}</span>
          <span v-if="item.list_type === 'record'" class="record-badge">记录</span>
          <span v-if="item.task_count" class="side-count">{{ item.task_count }}</span>
          <el-icon class="list-edit" @click.stop="editList(item)">
            <Setting />
          </el-icon>
          <el-icon class="list-remove" @click.stop="removeList(item)">
            <Delete />
          </el-icon>
        </button>
      </nav>

      <div class="sidebar-footer">
        <el-button link size="small" @click="router.push('/archive')">
          <el-icon><Collection /></el-icon>
          归档
        </el-button>
      </div>
    </aside>

    <!-- 主内容 -->
    <section class="workspace">
      <header class="workspace-head">
        <div class="head-text">
          <h1 class="head-title">{{ headTitle }}</h1>
          <p class="head-sub">{{ headSub }}</p>
        </div>

        <div v-if="mode === 'date'" class="date-nav">
          <el-button circle size="small" @click="shiftDate(-1)">
            <el-icon><ArrowLeft /></el-icon>
          </el-button>
          <span class="current-date">{{ selectedDate }}</span>
          <el-button circle size="small" @click="shiftDate(1)">
            <el-icon><ArrowRight /></el-icon>
          </el-button>
          <el-button size="small" @click="goToday">今天</el-button>
        </div>

        <el-button type="primary" size="small" @click="openCreate">
          <el-icon><Plus /></el-icon>
          新建任务
        </el-button>

        <el-button size="small" @click="openInvoke">
          <el-icon><Finished /></el-icon>
          检查单
        </el-button>

        <ListFilter
          :lists="lists"
          :selected="filterState.selectedListIds"
          :inbox-only="filterState.inboxOnly"
          @update:selected="setListFilter"
          @update:inbox-only="setInboxOnly"
        />

        <el-select
          v-if="mode === 'list'"
          v-model="sortMode"
          size="small"
          class="sort-select"
          style="width: 116px"
        >
          <el-option label="默认排序" value="default" />
          <el-option label="按计划时间" value="planned_time" />
          <el-option label="按创建时间" value="created_at" />
          <el-option label="按优先级" value="priority" />
        </el-select>
      </header>

      <!-- 休眠任务面板：有正在休眠的进行中任务时优先显示 -->
      <div v-if="mode === 'date' && sleepingTasks.length" class="sleeping-card">
        <div class="sleeping-header">
          <span class="sleeping-title">⏸️ 继续进行 ({{ sleepingTasks.length }})</span>
          <span class="sleeping-hint">上次正在做，因退出/切换被暂停</span>
        </div>
        <div class="sleeping-list">
          <div v-for="t in sleepingTasks" :key="t.id" class="sleeping-row">
            <span class="sleeping-title-cell" :title="t.title">{{ t.title }}</span>
            <div class="sleeping-actions">
              <el-button size="small" type="primary" link @click="resumeTask(t)">继续进行</el-button>
              <el-button size="small" link @click="toggleComplete(t, true)">完成</el-button>
              <el-button size="small" link @click="suspendTask(t)">挂起</el-button>
            </div>
          </div>
        </div>
      </div>

      <!-- 今日进度（无休眠任务时显示） -->
      <div v-else-if="mode === 'date'" class="progress-card">
        <div class="progress-info">
          <span class="progress-num">{{ stats.completed }}/{{ stats.total }}</span>
          <span class="progress-label">今日完成</span>
          <span v-if="stats.overdue" class="overdue-hint">逾期 {{ stats.overdue }}</span>
        </div>
        <el-progress
          :percentage="stats.progress"
          :stroke-width="8"
          :show-text="false"
          color="#52c41a"
        />
      </div>

      <!-- 快速添加 -->
      <div v-if="mode !== 'completed'" class="quick-add">
        <el-input
          v-model="quickAddText"
          placeholder="添加任务，回车保存；输入 / 可调用检查单"
          prefix-icon="Plus"
          @keyup.enter="quickAdd"
        >
          <template #append>
            <el-popover
              v-model:visible="quickTimeOpen"
              placement="bottom-end"
              :width="294"
              trigger="click"
            >
              <template #reference>
                <button class="quick-icon-btn" :class="{ active: quickTimeActive }" title="设置日期 / 提醒 / 重复">
                  <el-icon><Calendar /></el-icon>
                  <span v-if="quickDateLabel" class="quick-icon-text">{{ quickDateLabel }}</span>
                </button>
              </template>
              <DateTimePanel
                :model-value="quickTimeValue"
                @confirm="applyQuickTime"
                @clear="clearQuickTime"
              />
            </el-popover>

            <el-popover placement="bottom-end" :width="300" trigger="click">
              <template #reference>
                <button class="quick-icon-btn" :class="{ active: quickConfigActive }" title="优先级 / 归属 / 标签">
                  <el-icon><Setting /></el-icon>
                </button>
              </template>
              <div class="quick-pop">
                <div class="pop-block">
                  <span class="pop-label">优先级</span>
                  <el-radio-group v-model="quickPriority" size="small">
                    <el-radio-button
                      v-for="p in priorityOptions"
                      :key="p.value"
                      :label="p.value"
                    >
                      {{ p.text }}
                    </el-radio-button>
                  </el-radio-group>
                </div>
                <div class="pop-block">
                  <span class="pop-label">归属</span>
                  <el-select
                    v-model="quickListValue"
                    size="small"
                    clearable
                    placeholder="默认（收集箱 / 当前清单）"
                    style="width: 100%"
                  >
                    <el-option label="收集箱" value="inbox" />
                    <el-option
                      v-for="l in taskLists"
                      :key="l.id"
                      :label="l.name"
                      :value="l.id"
                    />
                  </el-select>
                </div>
                <div class="pop-block">
                  <span class="pop-label">标签</span>
                  <el-input
                    v-model="quickTagInput"
                    size="small"
                    placeholder="输入后回车添加"
                    @keyup.enter="addQuickTag"
                  />
                  <div v-if="quickTags.length" class="quick-tags">
                    <el-tag
                      v-for="(tag, idx) in quickTags"
                      :key="tag.tag_name"
                      size="small"
                      closable
                      @close="quickTags.splice(idx, 1)"
                    >{{ tag.tag_name }}</el-tag>
                  </div>
                </div>
                <div class="pop-block inline">
                  <el-checkbox v-model="quickMilestone" size="small">关键事项</el-checkbox>
                </div>
              </div>
            </el-popover>
            <el-button @click="quickAdd">添加</el-button>
          </template>
        </el-input>
      </div>

      <div class="task-scroll" v-loading="loading">
        <!-- 日期视图 -->
        <template v-if="mode === 'date'">
          <div v-if="overdueTasks.length" class="task-group">
            <div class="group-title danger">
              逾期 <span>{{ overdueTasks.length }}</span>
            </div>
            <div
              v-for="task in overdueRows"
              :key="task.id"
              class="task-row"
              :class="{ milestone: task.is_milestone, subtask: task.__depth === 1 }"
              @click="openTask(task)"
            >
              <button
                v-if="task.__depth === 0 && childCount(task.id)"
                type="button"
                class="tree-toggle"
                :title="isCollapsed(task.id) ? '展开子任务' : '折叠子任务'"
                @click.stop="toggleCollapse(task.id)"
              >
                <el-icon><ArrowDown v-if="!isCollapsed(task.id)" /><ArrowRight v-else /></el-icon>
              </button>
              <span v-else-if="task.__depth === 0" class="tree-toggle placeholder"></span>
              <el-checkbox
                :model-value="false"
                class="row-check"
                @click.stop
                @change="(v) => toggleComplete(task, v)"
              />
              <span class="priority-dot" :class="task.priority.toLowerCase()"></span>
              <div class="row-main">
                <div class="row-title">{{ task.title }}</div>
                <div class="row-meta">
                  <span class="overdue-date">{{ formatDay(task.planned_time) }}<span class="overdue-rel">{{ relDays(task.planned_time) }}</span></span>
                  <span v-if="task.template_id" class="row-chip checklist">检查单</span>
                  <span v-for="tag in task.tags" :key="tag.id" class="row-tag">
                    #{{ tag.tag_name }}
                  </span>
                </div>
              </div>
              <el-popover
                v-if="task.__depth === 0"
                placement="bottom-end"
                :width="240"
                trigger="click"
                @show="resetPostpone"
              >
                <template #reference>
                  <el-button
                    link
                    size="small"
                    class="row-action postpone-btn"
                    title="顺延"
                    @click.stop
                  >顺延</el-button>
                </template>
                <div class="postpone-panel" @click.stop>
                  <span class="postpone-tip">顺延到（默认今天，不设具体时刻）</span>
                  <el-date-picker
                    v-model="postponeDate"
                    type="date"
                    size="small"
                    value-format="YYYY-MM-DD"
                    :clearable="false"
                    style="width: 100%"
                  />
                  <el-button
                    type="primary"
                    size="small"
                    class="postpone-confirm"
                    :loading="postponing"
                    @click="doPostpone(task)"
                  >确认顺延</el-button>
                </div>
              </el-popover>
              <el-button v-if="task.__depth === 0" link size="small" class="row-action" @click.stop="archiveTask(task)">
                <el-icon><Collection /></el-icon>
              </el-button>
            </div>
          </div>

          <!-- 进行中 -->
          <div v-if="inProgressTasks.length" class="task-group">
            <div class="group-title in-progress">
              进行中 <span>{{ inProgressTasks.length }}</span>
            </div>
            <div
              v-for="task in inProgressRows"
              :key="task.id"
              class="task-row"
              :class="{ milestone: task.is_milestone, subtask: task.__depth === 1, 'timer-active': isTaskRunning(task) }"
              @click="openTask(task)"
            >
              <button
                v-if="task.__depth === 0 && childCount(task.id)"
                type="button"
                class="tree-toggle"
                :title="isCollapsed(task.id) ? '展开子任务' : '折叠子任务'"
                @click.stop="toggleCollapse(task.id)"
              >
                <el-icon><ArrowDown v-if="!isCollapsed(task.id)" /><ArrowRight v-else /></el-icon>
              </button>
              <span v-else-if="task.__depth === 0" class="tree-toggle placeholder"></span>
              <el-checkbox
                :model-value="false"
                class="row-check"
                @click.stop
                @change="(v) => toggleComplete(task, v)"
              />
              <span class="priority-dot" :class="task.priority.toLowerCase()"></span>
              <div class="row-main">
                <div class="row-title">{{ task.title }}</div>
                <div class="row-meta">
                  <span v-if="task.planned_time" class="row-time">{{ formatDay(task.planned_time) }}</span>
                  <span class="row-chip in-progress-chip">进行中</span>
                  <span class="row-timer" :class="{ active: isTaskRunning(task) }">
                    {{ formatTimer(getTaskElapsed(task)) }}
                  </span>
                  <span v-if="task.template_id" class="row-chip checklist">检查单</span>
                  <span v-for="tag in task.tags" :key="tag.id" class="row-tag">
                    #{{ tag.tag_name }}
                  </span>
                </div>
              </div>
              <el-button v-if="task.__depth === 0" link size="small" class="row-action" @click.stop="archiveTask(task)">
                <el-icon><Collection /></el-icon>
              </el-button>
            </div>
          </div>

          <div v-if="partialTasks.length" class="task-group">
            <div class="group-title warning">
              挂起任务 <span>{{ partialTasks.length }}</span>
            </div>
            <div
              v-for="task in partialRows"
              :key="task.id"
              class="task-row"
              :class="{ milestone: task.is_milestone, subtask: task.__depth === 1 }"
              @click="openTask(task)"
            >
              <button
                v-if="task.__depth === 0 && childCount(task.id)"
                type="button"
                class="tree-toggle"
                :title="isCollapsed(task.id) ? '展开子任务' : '折叠子任务'"
                @click.stop="toggleCollapse(task.id)"
              >
                <el-icon><ArrowDown v-if="!isCollapsed(task.id)" /><ArrowRight v-else /></el-icon>
              </button>
              <span v-else-if="task.__depth === 0" class="tree-toggle placeholder"></span>
              <el-checkbox
                :model-value="false"
                class="row-check"
                @click.stop
                @change="(v) => toggleComplete(task, v)"
              />
              <span class="priority-dot" :class="task.priority.toLowerCase()"></span>
              <div class="row-main">
                <div class="row-title">{{ task.title }}</div>
                <div class="row-meta">
                  <span v-if="task.planned_time" class="overdue-date">{{ formatDay(task.planned_time) }}</span>
                  <span v-if="task.template_id" class="row-chip checklist">检查单</span>
                  <span v-for="tag in task.tags" :key="tag.id" class="row-tag">
                    #{{ tag.tag_name }}
                  </span>
                </div>
              </div>
              <el-button v-if="task.__depth === 0" link size="small" class="row-action" @click.stop="archiveTask(task)">
                <el-icon><Collection /></el-icon>
              </el-button>
            </div>
          </div>

          <div class="task-group">
            <div class="group-title">
              待完成 <span>{{ pendingTasks.length }}</span>
            </div>
            <div v-if="!pendingTasks.length" class="empty-state">
              <div class="empty-icon">🎉</div>
              <p>{{ emptyText }}</p>
            </div>
            <div
              v-for="task in pendingRows"
              :key="task.id"
              class="task-row"
              :class="{ milestone: task.is_milestone, subtask: task.__depth === 1 }"
              @click="openTask(task)"
            >
              <button
                v-if="task.__depth === 0 && childCount(task.id)"
                type="button"
                class="tree-toggle"
                :title="isCollapsed(task.id) ? '展开子任务' : '折叠子任务'"
                @click.stop="toggleCollapse(task.id)"
              >
                <el-icon><ArrowDown v-if="!isCollapsed(task.id)" /><ArrowRight v-else /></el-icon>
              </button>
              <span v-else-if="task.__depth === 0" class="tree-toggle placeholder"></span>
              <el-checkbox
                :model-value="false"
                class="row-check"
                @click.stop
                @change="(v) => toggleComplete(task, v)"
              />
              <span class="priority-dot" :class="task.priority.toLowerCase()"></span>
              <div class="row-main">
                <div class="row-title">{{ task.title }}</div>
                <div class="row-meta">
                  <span v-if="task.planned_time" class="row-time">
                    {{ formatTime(task.planned_time) }}
                  </span>
                  <span v-if="task.workload_type" class="row-chip">{{ task.workload_type }}</span>
                  <span v-if="task.is_milestone" class="row-chip milestone">★ 关键</span>
                  <span v-if="task.template_id" class="row-chip checklist">检查单</span>
                  <span v-for="tag in task.tags" :key="tag.id" class="row-tag">
                    #{{ tag.tag_name }}
                  </span>
                </div>
              </div>
              <span class="row-priority" :class="`priority-${task.priority.toLowerCase()}`">
                {{ task.priority }}
              </span>
              <el-button v-if="task.__depth === 0" link size="small" class="row-action" @click.stop="archiveTask(task)">
                <el-icon><Collection /></el-icon>
              </el-button>
            </div>
          </div>

          <div v-if="completedTasks.length" class="task-group">
            <div class="group-title muted">
              已完成 <span>{{ completedTasks.length }}</span>
            </div>
            <div
              v-for="task in completedTasks"
              :key="task.id"
              class="task-row done"
              @click="openTask(task)"
            >
              <el-checkbox
                :model-value="true"
                class="row-check"
                @click.stop
                @change="(v) => toggleComplete(task, v)"
              />
              <span class="priority-dot" :class="task.priority.toLowerCase()"></span>
              <div class="row-main">
                <div class="row-title">{{ task.title }}</div>
                <div class="row-meta">
                  <span class="row-time">{{ formatTime(task.end_time) }}</span>
                </div>
              </div>
            </div>
          </div>
        </template>

        <!-- 未来 7 天 -->
        <template v-else-if="mode === 'upcoming'">
          <div v-for="group in upcomingGroups" :key="group.date" class="task-group">
            <div class="group-title">
              {{ group.label }} <span>{{ group.tasks.length }}</span>
            </div>
            <div
              v-for="task in group.rows"
              :key="task.id"
              class="task-row"
              :class="{ subtask: task.__depth === 1 }"
              @click="openTask(task)"
            >
              <button
                v-if="task.__depth === 0 && childCount(task.id)"
                type="button"
                class="tree-toggle"
                :title="isCollapsed(task.id) ? '展开子任务' : '折叠子任务'"
                @click.stop="toggleCollapse(task.id)"
              >
                <el-icon><ArrowDown v-if="!isCollapsed(task.id)" /><ArrowRight v-else /></el-icon>
              </button>
              <span v-else-if="task.__depth === 0" class="tree-toggle placeholder"></span>
              <el-checkbox
                :model-value="task.status === '已完成'"
                class="row-check"
                @click.stop
                @change="(v) => toggleComplete(task, v)"
              />
              <span class="priority-dot" :class="task.priority.toLowerCase()"></span>
              <div class="row-main">
                <div class="row-title">{{ task.title }}</div>
                <div class="row-meta">
                  <span class="row-time">{{ formatTime(task.planned_time) }}</span>
                  <span v-if="task.template_id" class="row-chip checklist">检查单</span>
                  <span v-for="tag in task.tags" :key="tag.id" class="row-tag">#{{ tag.tag_name }}</span>
                </div>
              </div>
              <span class="row-priority" :class="`priority-${task.priority.toLowerCase()}`">
                {{ task.priority }}
              </span>
            </div>
          </div>
          <div v-if="!upcomingGroups.length && !upcomingSuspended.length" class="empty-state">
            <div class="empty-icon">🌿</div>
            <p>未来 7 天没有安排任务</p>
          </div>

          <!-- 挂起任务 -->
          <div v-if="upcomingSuspended.length" class="task-group">
            <div class="group-title warning">
              挂起任务 <span>{{ upcomingSuspended.length }}</span>
            </div>
            <div
              v-for="task in upcomingSuspendedRows"
              :key="task.id"
              class="task-row"
              :class="{ subtask: task.__depth === 1 }"
              @click="openTask(task)"
            >
              <button
                v-if="task.__depth === 0 && childCount(task.id)"
                type="button"
                class="tree-toggle"
                @click.stop="toggleCollapse(task.id)"
              >
                <el-icon><ArrowDown v-if="!isCollapsed(task.id)" /><ArrowRight v-else /></el-icon>
              </button>
              <span v-else-if="task.__depth === 0" class="tree-toggle placeholder"></span>
              <el-checkbox
                :model-value="false"
                class="row-check"
                @click.stop
                @change="(v) => toggleComplete(task, v)"
              />
              <span class="priority-dot" :class="task.priority.toLowerCase()"></span>
              <div class="row-main">
                <div class="row-title">{{ task.title }}</div>
                <div class="row-meta">
                  <span v-if="task.planned_time" class="row-time">{{ formatDay(task.planned_time) }}</span>
                  <span v-for="tag in task.tags" :key="tag.id" class="row-tag">#{{ tag.tag_name }}</span>
                </div>
              </div>
              <el-button link size="small" class="row-action" @click.stop="archiveTask(task)">
                <el-icon><Collection /></el-icon>
              </el-button>
            </div>
          </div>
        </template>

        <!-- 挂起页面：分两组 -->
        <template v-else-if="mode === 'suspended'">
          <div v-if="!listTasks.length" class="empty-state">
            <div class="empty-icon">⏸</div>
            <p>没有挂起中的任务</p>
          </div>

          <div v-if="partialSuspended.length" class="task-group">
            <div class="group-title warning">
              完成部分（挂起） <span>{{ partialSuspended.length }}</span>
            </div>
            <div
              v-for="task in partialSuspendedRows"
              :key="task.id"
              class="task-row"
              :class="{ subtask: task.__depth === 1 }"
              @click="openTask(task)"
            >
              <button
                v-if="task.__depth === 0 && childCount(task.id)"
                type="button"
                class="tree-toggle"
                @click.stop="toggleCollapse(task.id)"
              >
                <el-icon><ArrowDown v-if="!isCollapsed(task.id)" /><ArrowRight v-else /></el-icon>
              </button>
              <span v-else-if="task.__depth === 0" class="tree-toggle placeholder"></span>
              <el-checkbox
                :model-value="false"
                class="row-check"
                @click.stop
                @change="(v) => toggleComplete(task, v)"
              />
              <span class="priority-dot" :class="task.priority.toLowerCase()"></span>
              <div class="row-main">
                <div class="row-title">{{ task.title }}</div>
                <div class="row-meta">
                  <span v-if="task.planned_time" class="row-time">{{ formatDay(task.planned_time) }}</span>
                  <span v-for="tag in task.tags" :key="tag.id" class="row-tag">#{{ tag.tag_name }}</span>
                </div>
              </div>
              <el-button link size="small" class="row-action" @click.stop="archiveTask(task)">
                <el-icon><Collection /></el-icon>
              </el-button>
            </div>
          </div>

          <div v-if="fullSuspended.length" class="task-group">
            <div class="group-title danger">
              已挂起（停滞） <span>{{ fullSuspended.length }}</span>
            </div>
            <div
              v-for="task in fullSuspendedRows"
              :key="task.id"
              class="task-row"
              :class="{ subtask: task.__depth === 1 }"
              @click="openTask(task)"
            >
              <button
                v-if="task.__depth === 0 && childCount(task.id)"
                type="button"
                class="tree-toggle"
                @click.stop="toggleCollapse(task.id)"
              >
                <el-icon><ArrowDown v-if="!isCollapsed(task.id)" /><ArrowRight v-else /></el-icon>
              </button>
              <span v-else-if="task.__depth === 0" class="tree-toggle placeholder"></span>
              <el-checkbox
                :model-value="false"
                class="row-check"
                @click.stop
                @change="(v) => toggleComplete(task, v)"
              />
              <span class="priority-dot" :class="task.priority.toLowerCase()"></span>
              <div class="row-main">
                <div class="row-title">{{ task.title }}</div>
                <div class="row-meta">
                  <span v-if="task.planned_time" class="row-time">{{ formatDay(task.planned_time) }}</span>
                  <span v-for="tag in task.tags" :key="tag.id" class="row-tag">#{{ tag.tag_name }}</span>
                </div>
              </div>
              <el-button link size="small" class="row-action" @click.stop="archiveTask(task)">
                <el-icon><Collection /></el-icon>
              </el-button>
            </div>
          </div>
        </template>

        <!-- 收集箱 / 已完成 / 清单 -->
        <template v-else>
          <div v-if="!listTasks.length" class="empty-state">
            <div class="empty-icon">{{ mode === 'completed' ? '📦' : '🗂' }}</div>
            <p>{{ emptyText }}</p>
          </div>
          <div
            v-for="task in listRows"
            :key="task.id"
            class="task-row"
            :class="{
              done: task.status === '已完成',
              record: isRecordTask(task),
              subtask: task.__depth === 1,
              'drag-over': dragOverId === task.id && dragRow && dragRow.id !== task.id
            }"
            :draggable="mode !== 'completed' && sortMode === 'default'"
            @dragstart="startDrag(task)"
            @dragover.prevent="dragOverId = task.id"
            @dragend="dragRow = null; dragOverId = null"
            @drop.prevent="dropOn(task)"
            @click="openTask(task)"
          >
            <el-icon
              v-if="mode !== 'completed' && sortMode === 'default'"
              class="drag-handle"
              title="拖动排序"
            ><Rank /></el-icon>
            <span v-else class="drag-handle placeholder"></span>
            <button
              v-if="task.__depth === 0 && childCount(task.id)"
              type="button"
              class="tree-toggle"
              :title="isCollapsed(task.id) ? '展开子任务' : '折叠子任务'"
              @click.stop="toggleCollapse(task.id)"
            >
              <el-icon><ArrowDown v-if="!isCollapsed(task.id)" /><ArrowRight v-else /></el-icon>
            </button>
            <span v-else-if="task.__depth === 0" class="tree-toggle placeholder"></span>
            <el-checkbox
              v-if="!isRecordTask(task)"
              :model-value="task.status === '已完成'"
              class="row-check"
              @click.stop
              @change="(v) => toggleComplete(task, v)"
            />
            <span v-else class="record-mark">✎</span>
            <span v-if="!isRecordTask(task)" class="priority-dot" :class="task.priority.toLowerCase()"></span>
            <div class="row-main">
              <div class="row-title">{{ task.title }}</div>
              <div class="row-meta">
                <span v-if="task.planned_time" class="row-time">{{ formatDay(task.planned_time) }}</span>
                <span v-if="task.list_id" class="row-chip">{{ listName(task.list_id) }}</span>
                <span v-if="isRecordTask(task)" class="row-chip record">记录</span>
                <span v-if="task.template_id" class="row-chip checklist">检查单</span>
                <span v-for="tag in task.tags" :key="tag.id" class="row-tag">#{{ tag.tag_name }}</span>
              </div>
            </div>
            <span
              v-if="!isRecordTask(task)"
              class="row-priority"
              :class="`priority-${task.priority.toLowerCase()}`"
            >
              {{ task.priority }}
            </span>
            <el-button link size="small" class="row-action" @click.stop="archiveTask(task)">
              <el-icon><Collection /></el-icon>
            </el-button>
          </div>
        </template>
      </div>
    </section>

    <!-- 编辑抽屉 -->
    <el-drawer
      v-model="editorVisible"
      :with-header="false"
      size="460px"
      class="editor-drawer"
      destroy-on-close
      :before-close="handleEditorBeforeClose"
    >
      <TaskEditor
        ref="taskEditorRef"
        :task="editingTask"
        :lists="lists"
        :default-date="defaultEditorDate"
        :default-list-id="defaultEditorListId"
        @saved="onSaved"
        @close="editorVisible = false"
        @deleted="onDeleted"
        @archived="onArchived"
        @open-subtask="openSubtaskInEditor"
        @restore-task="editingTask = $event"
      />
    </el-drawer>

    <el-dialog
      v-model="listDialogVisible"
      :title="editingListId ? '编辑清单' : '新建清单'"
      width="360px"
    >
      <div class="dialog-field">
        <span class="dialog-label">名称</span>
        <el-input v-model="listForm.name" maxlength="30" placeholder="清单名称" />
      </div>
      <div class="dialog-field">
        <span class="dialog-label">类型</span>
        <el-radio-group v-model="listForm.list_type" size="small">
          <el-radio-button label="todo">待办</el-radio-button>
          <el-radio-button label="record">只记录</el-radio-button>
        </el-radio-group>
      </div>
      <p class="dialog-hint">
        {{ listForm.list_type === 'record'
          ? '只进日历经：不显示在工作台、不判逾期，也不需要优先级和子任务。'
          : '待办清单：进入工作台；设置日期排期后才会出现在日历里。' }}
      </p>
      <div class="dialog-field">
        <span class="dialog-label">颜色</span>
        <el-color-picker v-model="listForm.color" size="small" />
      </div>
      <template #footer>
        <el-button size="small" @click="listDialogVisible = false">取消</el-button>
        <el-button type="primary" size="small" :loading="listSaving" @click="saveList">
          {{ editingListId ? '保存' : '创建' }}
        </el-button>
      </template>
    </el-dialog>

    <ChecklistInvoke
      v-model:visible="invokeVisible"
      :date="selectedDate"
      :lists="lists"
      :list-id="mode === 'list' ? activeListId : null"
      :keyword="invokeKeyword"
      @created="load"
    />
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Sunny, Clock, Files, Finished, Plus, ArrowLeft, ArrowRight,
  Collection, Delete, CircleCloseFilled, Search, Setting, Calendar,
  ArrowDown, Rank
} from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import { taskApi, listApi } from '../utils/api'
import TaskEditor from '../components/TaskEditor.vue'
import ListFilter from '../components/ListFilter.vue'
import ChecklistInvoke from '../components/ChecklistInvoke.vue'
import DateTimePanel from '../components/DateTimePanel.vue'
import { filterState, setListFilter, setInboxOnly, getDefaultListId, matchesTaskFilter } from '../utils/filter'
import { timeFieldsFromValue } from '../utils/timePanel'

const router = useRouter()

const mode = ref('date')
const activeListId = ref(null)
const selectedDate = ref(dayjs().format('YYYY-MM-DD'))
const lists = ref([])
const loading = ref(false)
const quickAddText = ref('')

// 快速添加的附加配置
const quickTimeOpen = ref(false)
const quickTimeValue = ref(null)
const quickPriority = ref('P2')
const quickListValue = ref(null)
const quickTagInput = ref('')
const quickTags = ref([])
const quickMilestone = ref(false)

const priorityOptions = [
  { value: 'P0', text: '紧急' },
  { value: 'P1', text: '高' },
  { value: 'P2', text: '中' },
  { value: 'P3', text: '低' }
]

const taskLists = computed(() => lists.value.filter(l => l.list_type !== 'record'))
const quickTimeActive = computed(() => !!quickTimeValue.value?.date)
const quickDateLabel = computed(() =>
  quickTimeValue.value?.date ? dayjs(quickTimeValue.value.date).format('MM-DD') : ''
)
const quickConfigActive = computed(() =>
  quickPriority.value !== 'P2' ||
  quickListValue.value !== null ||
  quickTags.value.length > 0 ||
  quickMilestone.value
)

function applyQuickTime(value) {
  quickTimeValue.value = value
  quickTimeOpen.value = false
}

function clearQuickTime() {
  quickTimeValue.value = null
  quickTimeOpen.value = false
}

function addQuickTag() {
  const name = quickTagInput.value.trim()
  if (!name) return
  if (!quickTags.value.some(t => t.tag_name === name)) {
    quickTags.value.push({ tag_name: name, tag_color: '#409eff' })
  }
  quickTagInput.value = ''
}

const wbTasks = ref([])
const wbSuspended = ref([])
const overdueTasks = ref([])
const rawOverdue = ref([])
const stats = ref({ total: 0, completed: 0, overdue: 0, suspended: 0, progress: 0 })
const upcomingTasks = ref([])
const rawUpcoming = ref([])
const listTasks = ref([])

// 子任务树
const childrenMap = ref({})
const collapsedIds = ref([])
const childCount = (id) => (childrenMap.value[id] || []).length
const isCollapsed = (id) => collapsedIds.value.includes(id)
function toggleCollapse(id) {
  collapsedIds.value = isCollapsed(id)
    ? collapsedIds.value.filter(x => x !== id)
    : [...collapsedIds.value, id]
}

// 清单排序
const sortMode = ref(localStorage.getItem('todo_sort_mode') || 'default')
watch(sortMode, (val) => {
  localStorage.setItem('todo_sort_mode', val)
  if (mode.value === 'list') load()
})

// 拖拽排序
const dragRow = ref(null)
const dragOverId = ref(null)

const overdueRows = computed(() => buildRows(overdueTasks.value))
const inProgressRows = computed(() => buildRows(inProgressTasks.value))
const partialRows = computed(() => buildRows(partialTasks.value))
const pendingRows = computed(() => buildRows(pendingTasks.value))
const listRows = computed(() => buildRows(listTasks.value))

function buildRows(tasks) {
  const rows = []
  tasks.forEach(t => {
    rows.push({ ...t, __depth: 0 })
    const kids = childrenMap.value[t.id] || []
    if (kids.length && !isCollapsed(t.id)) {
      kids.forEach(c => rows.push({ ...c, __depth: 1 }))
    }
  })
  return rows
}

const editorVisible = ref(false)
const editingTask = ref(null)
const defaultEditorDate = ref(dayjs().format('YYYY-MM-DD'))
const defaultEditorListId = ref(null)
const taskEditorRef = ref(null)

// el-drawer 遮罩/ESC/X 关闭前 → 委托 TaskEditor.tryClose 弹框
async function handleEditorBeforeClose(done) {
  const editor = taskEditorRef.value
  if (!editor) { done(); return }
  // tryClose 内部会根据 dirty 决定是否弹框；弹框里用户"保存/不保存"→ emit close 到父组件
  // 但这里我们要调 done() 来真关 drawer，所以拦截 TaskEditor 的 close emit 不合适
  // 直接调 tryClose()：它内部 dirty=false 时 emit('close') 被父组件接了 editorVisible=false；dirty 时弹框
  // 更直接：判断 dirty 手动弹框，再调 done()
  if (!editor.dirty) { done(); return }
  try {
    await editor.tryClose()
    done()
  } catch {
    // tryClose 内部弹框用户点了"取消"，不关闭 drawer
  }
}

const invokeVisible = ref(false)
const invokeKeyword = ref('')

// 逾期任务快速顺延
const postponeDate = ref(dayjs().format('YYYY-MM-DD'))
const postponing = ref(false)

function resetPostpone() {
  postponeDate.value = dayjs().format('YYYY-MM-DD')
}

async function doPostpone(task) {
  const date = postponeDate.value || dayjs().format('YYYY-MM-DD')
  postponing.value = true
  try {
    await taskApi.updateTask(task.id, {
      status: '顺延',
      planned_time: `${date}T00:00:00`
    })
    ElMessage.success(`已顺延到 ${date}`)
    await load()
  } catch (e) {
    ElMessage.error('顺延失败')
  } finally {
    postponing.value = false
  }
}

// 清单新建/编辑
const listDialogVisible = ref(false)
const editingListId = ref(null)
const listSaving = ref(false)
const listForm = ref({ name: '', color: '#409eff', list_type: 'todo' })

function isRecordTask(task) {
  const target = lists.value.find(l => l.id === task.list_id)
  return !!target && target.list_type === 'record'
}

function openInvoke() {
  invokeKeyword.value = ''
  invokeVisible.value = true
}

const smartViews = computed(() => [
  { key: 'date', label: '今天', icon: Sunny, count: mode.value === 'date' ? stats.value.total : 0 },
  { key: 'upcoming', label: '未来 7 天', icon: Clock },
  { key: 'suspended', label: '挂起', icon: CircleCloseFilled },
  { key: 'inbox', label: '收集箱', icon: Files },
  { key: 'completed', label: '已完成', icon: Finished }
])

const headTitle = computed(() => {
  if (mode.value === 'date') {
    const day = dayjs(selectedDate.value)
    if (day.isSame(dayjs(), 'day')) return '今天'
    if (day.isSame(dayjs().add(1, 'day'), 'day')) return '明天'
    if (day.isSame(dayjs().subtract(1, 'day'), 'day')) return '昨天'
    return day.format('MM月DD日')
  }
  if (mode.value === 'upcoming') return '未来 7 天'
  if (mode.value === 'suspended') return '挂起任务'
  if (mode.value === 'inbox') return '收集箱 · 待排期'
  if (mode.value === 'completed') return '已完成'
  return listName(activeListId.value)
})

const headSub = computed(() => {
  if (mode.value === 'date') return dayjs(selectedDate.value).format('YYYY年MM月DD日 dddd')
  if (mode.value === 'upcoming') return '按日期查看接下来一周的安排'
  if (mode.value === 'inbox') return '还没有安排日期的待办，排期后才会进入日历'
  if (mode.value === 'completed') return '最近完成的任务'
  return '清单内的任务'
})

const inProgressTasks = computed(() => {
  const fromTasks = wbTasks.value.filter(t => t.status === '进行中')
  const fromOverdue = rawOverdue.value.filter(t => t.status === '进行中')
  const seen = new Set()
  const merged = []
  for (const t of [...fromTasks, ...fromOverdue]) {
    if (!seen.has(t.id)) { seen.add(t.id); merged.push(t) }
  }
  return sortTasks(merged)
})

// 休眠中：status=进行中 但 timer_started_at 为空（上次正在做，因退出/切换/暂停中断）
const sleepingTasks = computed(() =>
  inProgressTasks.value.filter(t => !t.timer_started_at)
)

const partialTasks = computed(() =>
  sortTasks(wbSuspended.value.filter(
    t => t.status === '完成部分（挂起）' || t.status === '已挂起（停滞）'
  ))
)
const pendingTasks = computed(() =>
  sortTasks(wbTasks.value.filter(
    t => t.status !== '已完成' &&
         t.status !== '完成部分（挂起）' &&
         t.status !== '已挂起（停滞）' &&
         t.status !== '进行中'
  ))
)
const completedTasks = computed(() =>
  sortTasks(wbTasks.value.filter(t => t.status === '已完成'))
)

// === 全局计时 tick：每秒刷新进行中任务的计时显示 ===
const tick = ref(0)
let tickTimer = null
function startTickTimer() {
  stopTickTimer()
  tickTimer = setInterval(() => { tick.value++ }, 1000)
}
function stopTickTimer() {
  if (tickTimer) { clearInterval(tickTimer); tickTimer = null }
}

// 全局计时 tick 变化时强制重新计算 elapsed（通过访问 tick.value）
// 任何用到 elapsed 的 computed 都要依赖 tick
// === 全局自动挂起：页面关闭/隐藏时停计时 ===
function flushTimingOnUnload() {
  const reg = window.__timingRegistry
  if (!reg || typeof reg !== 'object') return
  const entries = Object.entries(reg)
  if (!entries.length) return
  // 清空注册表，防止重复提交
  window.__timingRegistry = {}

  // 批量发送停计时 + 切挂起（用 keepalive 确保页面关闭也能送达）
  for (const [taskId, info] of entries) {
    try {
      const start = dayjs(info.timer_started_at)
      const elapsed = Math.max(0, Math.floor((Date.now() - start.valueOf()) / 1000))
      const newDuration = (info.duration || 0) + elapsed
      fetch(`/api/todo/tasks/${taskId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          duration: newDuration,
          timer_started_at: null,
          status: '已挂起（停滞）'
        }),
        keepalive: true
      })
    } catch (e) { /* ignore network error on unload */ }
  }
}

onMounted(() => {
  loadLists()
  load()
  startTickTimer()
  window.addEventListener('beforeunload', flushTimingOnUnload)
  document.addEventListener('visibilitychange', flushTimingOnVisibility)
})
onUnmounted(() => {
  stopTickTimer()
  window.removeEventListener('beforeunload', flushTimingOnUnload)
  document.removeEventListener('visibilitychange', flushTimingOnVisibility)
})

function flushTimingOnVisibility() {
  if (document.visibilityState === 'hidden') {
    flushTimingOnUnload()
    // 隐藏后自动刷新，回来时看到最新的挂起状态
    setTimeout(() => load(), 0)
  }
}

function getTaskElapsed(task) {
  if (!task.timer_started_at) return task.duration || 0
  const base = task.duration || 0
  const start = dayjs(task.timer_started_at)
  const running = Math.max(0, Math.floor((Date.now() - start.valueOf()) / 1000))
  // 依赖 tick 触发重算
  void tick.value
  return base + running
}

function formatTimer(totalSeconds) {
  if (!totalSeconds || totalSeconds < 0) totalSeconds = 0
  const h = Math.floor(totalSeconds / 3600)
  const m = Math.floor((totalSeconds % 3600) / 60)
  const s = totalSeconds % 60
  const pad = (n) => String(n).padStart(2, '0')
  return h > 0 ? `${pad(h)}:${pad(m)}:${pad(s)}` : `${pad(m)}:${pad(s)}`
}

function isTaskRunning(task) {
  return task.status === '进行中' && !!task.timer_started_at
}

// 挂起页面：分两组
const partialSuspended = computed(() =>
  sortTasks(listTasks.value.filter(t => t.status === '完成部分（挂起）'))
)
const fullSuspended = computed(() =>
  sortTasks(listTasks.value.filter(t => t.status === '已挂起（停滞）'))
)
const partialSuspendedRows = computed(() => buildRows(partialSuspended.value))
const fullSuspendedRows = computed(() => buildRows(fullSuspended.value))

// 未来7天：挂起任务（完成部分挂起）
const upcomingSuspended = computed(() =>
  sortTasks(rawUpcoming.value.filter(t => t.status === '完成部分（挂起）'))
)
const upcomingSuspendedRows = computed(() => buildRows(upcomingSuspended.value))

// 排序：关键事项置顶 → 有时间按时间升序 → 无时间排最下 → 同组按优先级
function sortTasks(list) {
  return [...list].sort((a, b) => {
    if (a.is_milestone && !b.is_milestone) return -1
    if (!a.is_milestone && b.is_milestone) return 1
    const tA = a.planned_time ? dayjs(a.planned_time) : null
    const tB = b.planned_time ? dayjs(b.planned_time) : null
    if (tA && tB) return tA.valueOf() - tB.valueOf()
    if (tA && !tB) return -1
    if (!tA && tB) return 1
    const rank = { P0: 0, P1: 1, P2: 2, P3: 3 }
    return (rank[a.priority] ?? 3) - (rank[b.priority] ?? 3)
  })
}

const emptyText = computed(() => {
  if (mode.value === 'completed') return '还没有已完成的任务'
  if (mode.value === 'inbox') return '收集箱是空的，没有待排期任务'
  if (mode.value === 'list') return '这个清单还没有任务'
  return '今天还没有任务，点击左上角新建'
})

const upcomingGroups = computed(() => {
  const groups = {}
  upcomingTasks.value.forEach(task => {
    if (!task.planned_time) return
    const key = dayjs(task.planned_time).format('YYYY-MM-DD')
    if (!groups[key]) groups[key] = []
    groups[key].push(task)
  })
  return Object.keys(groups).sort().map(key => {
    const sorted = sortTasks(groups[key])
    return {
      date: key,
      label: groupLabel(key),
      tasks: sorted,
      rows: buildRows(sorted)
    }
  })
})

function groupLabel(dateStr) {
  const day = dayjs(dateStr)
  const today = dayjs().startOf('day')
  const diff = day.diff(today, 'day')
  const week = day.format('MM月DD日')
  if (diff === 0) return `今天 · ${week}`
  if (diff === 1) return `明天 · ${week}`
  if (diff === 2) return `后天 · ${week}`
  return `${week} ${day.format('ddd')}`
}

function listName(id) {
  return lists.value.find(l => l.id === id)?.name || '收集箱'
}

function formatTime(value) {
  return value ? dayjs(value).format('HH:mm') : ''
}

function formatDay(value) {
  return value ? dayjs(value).format('MM-DD') : ''
}

// 相对逾期时长：1天前/几天前/一周前/几周前/一月前/几个月前/半年前/一年前
function relDays(date) {
  if (!date) return ''
  const days = dayjs().startOf('day').diff(dayjs(date).startOf('day'), 'day')
  if (days <= 0) return ''
  if (days === 1) return '(一天前)'
  if (days < 7) return `(${days}天前)`
  const weeks = Math.round(days / 7)
  if (weeks === 1) return '(一周前)'
  if (weeks < 5) return `(${weeks}周前)`
  const months = Math.round(days / 30)
  if (months === 1) return '(一月前)'
  if (months < 6) return `(${months}个月前)`
  if (months < 12) return '(半年前)'
  const years = Math.round(days / 365)
  if (years === 1) return '(一年前)'
  return `(${years}年前)`
}

async function loadLists() {
  try {
    lists.value = await listApi.list()
  } catch (e) {
    // 清单加载失败不阻塞主流程
  }
}

async function load() {
  loading.value = true
  try {
    // 合并顶部筛选和侧栏清单：顶部多选优先
    let list_ids = null
    if (filterState.selectedListIds.length > 0) {
      list_ids = filterState.selectedListIds
    } else if (mode.value === 'list' && activeListId.value) {
      list_ids = [activeListId.value]
    }

    if (mode.value === 'date') {
      const params = list_ids ? { list_id: list_ids } : {}
      const data = await taskApi.getWorkbench(selectedDate.value, params)
      wbTasks.value = data.tasks.filter(matchesTaskFilter)
      wbSuspended.value = data.suspended.filter(matchesTaskFilter)
      rawOverdue.value = data.overdue.filter(matchesTaskFilter)
      overdueTasks.value = sortTasks(
        rawOverdue.value.filter(t => t.status !== '进行中')
      )
      stats.value = data.stats
    } else if (mode.value === 'upcoming') {
      const start = dayjs().format('YYYY-MM-DD')
      const end = dayjs().add(7, 'day').format('YYYY-MM-DD')
      const params = { only_parent: true }
      if (list_ids && !filterState.inboxOnly) params.list_id = list_ids
      const tasks = await taskApi.getRange(start, end, params)
      rawUpcoming.value = tasks.filter(matchesTaskFilter)
      upcomingTasks.value = rawUpcoming.value.filter(
        t => t.status !== '已完成' && t.status !== '完成部分（挂起）'
      )
    } else if (mode.value === 'suspended') {
      // 查所有挂起任务（完成部分挂起 + 已挂起停滞）
      const res = await taskApi.getTasks({
        is_archived: false, only_parent: true,
        page_size: 500, sort_by: 'planned_time', order: 'asc'
      })
      const all = res.tasks.filter(t =>
        (t.status === '完成部分（挂起）' || t.status === '已挂起（停滞）') &&
        matchesTaskFilter(t)
      )
      listTasks.value = all
    } else if (mode.value === 'inbox') {
      const res = await taskApi.getTasks({
        unscheduled: true, is_archived: false, only_parent: true,
        page_size: 300, sort_by: 'created_at', order: 'desc'
      })
      listTasks.value = res.tasks
    } else if (mode.value === 'completed') {
      const params = {
        status: '已完成', is_archived: false, only_parent: true,
        page_size: 300, sort_by: 'end_time', order: 'desc'
      }
      if (list_ids && !filterState.inboxOnly) params.list_id = list_ids
      const res = await taskApi.getTasks(params)
      listTasks.value = res.tasks.filter(matchesTaskFilter)
    } else if (mode.value === 'list') {
      const params = {
        list_id: activeListId.value, is_archived: false, only_parent: true,
        page_size: 300,
        sort_by: sortMode.value === 'default' ? 'default' : sortMode.value,
        order: 'asc'
      }
      const res = await taskApi.getTasks(params)
      listTasks.value = res.tasks
    }
    await loadChildren()

    // === 自动启动计时：status=进行中 但 timer_started_at 为空的任务，自动补 now ===
    if (mode.value === 'date') {
      const allShown = [
        ...wbTasks.value, ...wbSuspended.value, ...overdueTasks.value
      ].filter(t => t.status === '进行中' && !t.timer_started_at)
      if (allShown.length) {
        const now = dayjs().format('YYYY-MM-DDTHH:mm:ss')
        for (const t of allShown) {
          try {
            await taskApi.updateTask(t.id, { timer_started_at: now })
            t.timer_started_at = now // 本地同步
          } catch (e) { /* 静默失败 */ }
        }
      }
    }
  } catch (e) {
    ElMessage.error('加载任务失败')
  } finally {
    loading.value = false
  }
}

watch(() => [filterState.selectedListIds, filterState.inboxOnly], () => load(), { deep: true })

// 批量加载当前展示任务的子任务，用于树形展示
async function loadChildren() {
  const parents = [
    ...wbTasks.value, ...wbSuspended.value, ...overdueTasks.value,
    ...upcomingTasks.value, ...rawUpcoming.value, ...listTasks.value
  ].filter(t => !t.parent_id)
  const ids = [...new Set(parents.map(t => t.id))]
  if (!ids.length) {
    childrenMap.value = {}
    return
  }
  try {
    const res = await taskApi.getTasks({
      parent_ids: ids.join(','), is_archived: false,
      page_size: 500, sort_by: 'default', order: 'asc'
    })
    const map = {}
    res.tasks.forEach(c => {
      if (!map[c.parent_id]) map[c.parent_id] = []
      map[c.parent_id].push(c)
    })
    childrenMap.value = map
  } catch (e) {
    childrenMap.value = {}
  }
}

function siblingsOf(row) {
  if (!row.parent_id) return listTasks.value
  return childrenMap.value[row.parent_id] || []
}

function startDrag(row) {
  if (sortMode.value !== 'default') return
  dragRow.value = row
}

function dropOn(row) {
  const src = dragRow.value
  dragRow.value = null
  dragOverId.value = null
  if (!src || src.id === row.id) return
  if ((src.parent_id || null) !== (row.parent_id || null)) return
  const arr = siblingsOf(row)
  const from = arr.findIndex(t => t.id === src.id)
  const to = arr.findIndex(t => t.id === row.id)
  if (from < 0 || to < 0 || from === to) return
  const [moved] = arr.splice(from, 1)
  arr.splice(to, 0, moved)
  arr.forEach((t, idx) => { t.sort_order = idx })
  persistOrder(arr)
}

async function persistOrder(arr) {
  try {
    await Promise.all(arr.map(t => taskApi.updateTask(t.id, { sort_order: t.sort_order })))
  } catch (e) {
    ElMessage.error('排序保存失败')
    load()
  }
}

function switchMode(next) {
  mode.value = next
  activeListId.value = null
  load()
}

function switchList(item) {
  mode.value = 'list'
  activeListId.value = item.id
  load()
}

function shiftDate(delta) {
  selectedDate.value = dayjs(selectedDate.value).add(delta, 'day').format('YYYY-MM-DD')
  load()
}

function goToday() {
  selectedDate.value = dayjs().format('YYYY-MM-DD')
  load()
}

function openCreate() {
  editingTask.value = null
  // 新建待办默认不排期；只有从日历/日期入口才带日期
  defaultEditorDate.value = ''
  // 默认 list_id：清单视图取侧栏；否则取顶部筛选中唯一一个清单（多选/收集箱/全部都留空）
  defaultEditorListId.value = mode.value === 'list'
    ? activeListId.value
    : getDefaultListId()
  editorVisible.value = true
}

function openTask(task) {
  editingTask.value = task
  defaultEditorDate.value = ''
  defaultEditorListId.value = task.list_id || null
  editorVisible.value = true
}

// 从详情里的子任务列表点入子任务
function openSubtaskInEditor(child) {
  editingTask.value = child
}

async function quickAdd() {
  const title = quickAddText.value.trim()
  if (!title) return
  // 输入 / 开头：调用检查单模板
  if (title.startsWith('/')) {
    quickAddText.value = ''
    openInvoke()
    return
  }
  try {
    const payload = { title, priority: quickPriority.value }

    // 归属：显式选择优先（收集箱=null），否则沿用当前清单/顶部筛选
    if (quickListValue.value === 'inbox') {
      payload.list_id = null
    } else if (quickListValue.value) {
      payload.list_id = quickListValue.value
    } else {
      payload.list_id = mode.value === 'list' ? activeListId.value : getDefaultListId()
    }

    // 日期 / 时间段 / 提醒 / 重复：日期由面板显式设置，未设置时日期视图用当前选中日期
    const timeFields = timeFieldsFromValue(quickTimeValue.value)
    if (timeFields.planned_time) {
      Object.assign(payload, timeFields)
    } else if (mode.value === 'date') {
      payload.planned_time = `${selectedDate.value}T00:00:00`
    }

    if (quickMilestone.value) payload.is_milestone = true
    if (quickTags.value.length) {
      payload.tags = quickTags.value.map(t => ({ tag_name: t.tag_name, tag_color: t.tag_color }))
    }

    await taskApi.createTask(payload)
    quickAddText.value = ''
    quickTags.value = []
    quickTagInput.value = ''
    load()
  } catch (e) {
    ElMessage.error('添加失败')
  }
}

async function toggleComplete(task, completed) {
  try {
    // 勾选完成：如果计时中，先停计时并累加时长
    if (completed && task.timer_started_at) {
      const start = dayjs(task.timer_started_at)
      const elapsed = Math.max(0, Math.floor((Date.now() - start.valueOf()) / 1000))
      const newDuration = (task.duration || 0) + elapsed
      await taskApi.updateTask(task.id, {
        duration: newDuration,
        timer_started_at: null
      })
    }
    await taskApi.complete(task.id, completed)
    load()
    if (editorVisible.value && editingTask.value?.id === task.id) {
      editingTask.value = { ...editingTask.value, status: completed ? '已完成' : '未开始' }
    }
  } catch (e) {
    ElMessage.error('更新失败')
  }
}

// 休眠任务：继续进行 → 开始计时
async function resumeTask(task) {
  try {
    await taskApi.updateTask(task.id, {
      status: '进行中',
      timer_started_at: dayjs().format('YYYY-MM-DDTHH:mm:ss')
    })
    // 注册到全局计时注册表，让后续 beforeunload 能捕获
    if (!window.__timingRegistry) window.__timingRegistry = {}
    window.__timingRegistry[task.id] = {
      duration: task.duration || 0,
      timer_started_at: dayjs().format('YYYY-MM-DDTHH:mm:ss')
    }
    ElMessage.success('已开始计时')
    load()
  } catch (e) {
    ElMessage.error('操作失败')
  }
}

// 休眠任务：确定挂起 → 改成已挂起停滞
async function suspendTask(task) {
  try {
    await taskApi.updateTask(task.id, {
      status: '已挂起（停滞）',
      timer_started_at: null
    })
    ElMessage.success('已挂起')
    load()
  } catch (e) {
    ElMessage.error('操作失败')
  }
}

async function archiveTask(task) {
  try {
    await taskApi.archive(task.id)
    ElMessage.success('已归档')
    load()
  } catch (e) {
    ElMessage.error('归档失败')
  }
}

function onSaved(saved) {
  editingTask.value = saved
  load()
}

function onArchived() {
  editorVisible.value = false
  load()
}

function onDeleted() {
  editorVisible.value = false
  load()
}

async function createList() {
  editingListId.value = null
  const colors = ['#409eff', '#52c41a', '#fa8c16', '#f5222d', '#722ed1', '#13c2c2']
  listForm.value = {
    name: '',
    color: colors[lists.value.length % colors.length],
    list_type: 'todo'
  }
  listDialogVisible.value = true
}

function editList(item) {
  editingListId.value = item.id
  listForm.value = {
    name: item.name,
    color: item.color,
    list_type: item.list_type || 'todo'
  }
  listDialogVisible.value = true
}

async function saveList() {
  const name = listForm.value.name.trim()
  if (!name) {
    ElMessage.warning('请填写清单名称')
    return
  }
  listSaving.value = true
  try {
    if (editingListId.value) {
      await listApi.update(editingListId.value, {
        name,
        color: listForm.value.color,
        list_type: listForm.value.list_type
      })
      ElMessage.success('清单已更新')
    } else {
      await listApi.create({
        name,
        color: listForm.value.color,
        list_type: listForm.value.list_type
      })
      ElMessage.success('清单已创建')
    }
    listDialogVisible.value = false
    await loadLists()
    if (editingListId.value) load()
  } catch (e) {
    ElMessage.error('保存清单失败')
  } finally {
    listSaving.value = false
  }
}

async function removeList(item) {
  try {
    await ElMessageBox.confirm(
      `删除清单「${item.name}」？清单里的任务会回到收集箱。`,
      '删除清单',
      { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning' }
    )
    await listApi.delete(item.id)
    if (activeListId.value === item.id) switchMode('date')
    await loadLists()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('删除失败')
  }
}
</script>

<style scoped>
.workbench {
  display: grid;
  grid-template-columns: 236px minmax(0, 1fr);
  min-height: calc(100vh - 56px);
  max-width: 1440px;
  margin: 0 auto;
}

/* 侧栏 */
.sidebar {
  border-right: 1px solid var(--border-color);
  background: var(--card-bg);
  padding: 18px 12px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.sidebar-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 12px;
  color: var(--text-secondary);
  padding: 8px 10px 4px;
}

.lists-title {
  margin-top: 16px;
}

.add-list {
  cursor: pointer;
  font-size: 14px;
}

.add-list:hover {
  color: var(--primary-color);
}

.side-nav {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.side-item {
  position: relative;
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

.side-count {
  font-size: 12px;
  color: var(--text-secondary);
}

.list-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex: none;
}

.list-remove {
  display: none;
  font-size: 13px;
  color: var(--text-secondary);
}

.side-item:hover .list-remove {
  display: inline-flex;
}

.list-remove:hover {
  color: var(--danger-color);
}

.sidebar-footer {
  margin-top: auto;
  padding: 12px 8px 0;
  border-top: 1px solid var(--border-color);
}

/* 主区 */
.workspace {
  display: flex;
  flex-direction: column;
  padding: 22px 28px 24px;
  min-width: 0;
}

.workspace-head {
  display: flex;
  align-items: center;
  gap: 16px;
}

.head-text {
  flex: 1;
  min-width: 0;
}

.head-title {
  margin: 0;
  font-size: 24px;
  font-weight: 600;
}

.head-sub {
  margin: 3px 0 0;
  font-size: 13px;
  color: var(--text-secondary);
}

.date-nav {
  display: flex;
  align-items: center;
  gap: 6px;
}

.current-date {
  font-size: 13px;
  color: var(--text-secondary);
  min-width: 84px;
  text-align: center;
}

/* 休眠任务面板 */
.sleeping-card {
  margin-top: 16px;
  background: linear-gradient(135deg, rgba(245,158,11,0.08) 0%, rgba(245,158,11,0.02) 100%);
  border: 1px solid rgba(245,158,11,0.25);
  border-radius: 10px;
  padding: 12px 16px;
}
.sleeping-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}
.sleeping-title {
  font-weight: 600;
  font-size: 14px;
  color: #d97706;
}
.sleeping-hint {
  font-size: 12px;
  color: #909399;
}
.sleeping-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.sleeping-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 8px 10px;
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  transition: all .15s;
}
.sleeping-row:hover {
  border-color: rgba(245,158,11,0.45);
}
.sleeping-title-cell {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 13px;
  color: var(--text-primary);
}
.sleeping-actions {
  display: flex;
  align-items: center;
  gap: 2px;
  flex-shrink: 0;
}

.progress-card {
  margin-top: 16px;
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 10px;
  padding: 14px 16px;
}

.progress-info {
  display: flex;
  align-items: baseline;
  gap: 8px;
  margin-bottom: 8px;
}

.progress-num {
  font-size: 18px;
  font-weight: 600;
}

.progress-label {
  font-size: 12px;
  color: var(--text-secondary);
}

.overdue-hint {
  margin-left: auto;
  font-size: 12px;
  color: var(--danger-color);
}

.quick-add {
  margin-top: 14px;
}

.quick-add :deep(.el-input__wrapper) {
  border-radius: 8px;
}

.quick-add :deep(.el-input-group__append) {
  padding: 0;
  background: var(--bg-subtle);
  border-color: var(--border-color);
  border-radius: 0 8px 8px 0;
  overflow: hidden;
}

.quick-icon-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 3px;
  height: 30px;
  min-width: 34px;
  padding: 0 8px;
  border: none;
  border-left: 1px solid var(--border-color);
  background: transparent;
  color: var(--text-secondary);
  font-size: 14px;
  cursor: pointer;
  transition: all 0.15s;
}

.quick-icon-btn:hover {
  color: var(--primary-color);
  background: var(--bg-hover);
}

.quick-icon-btn.active {
  color: var(--primary-color);
  background: var(--primary-soft);
}

.quick-icon-text {
  font-size: 11px;
  font-weight: 500;
}

.quick-add :deep(.el-input-group__append .el-button) {
  height: 30px;
  margin: 0;
  border: none;
  border-left: 1px solid var(--border-color);
  border-radius: 0;
  background: transparent;
  color: var(--primary-color);
}

.quick-pop {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.quick-pop .pop-block {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.quick-pop .pop-block.inline {
  flex-direction: row;
  align-items: center;
}

.quick-pop .pop-label {
  font-size: 12px;
  color: var(--text-secondary);
}

.quick-pop .pop-tip {
  font-size: 11px;
  color: var(--text-faint);
  line-height: 1.5;
}

.quick-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 2px;
}

.task-scroll {
  flex: 1;
  margin-top: 8px;
  overflow-y: auto;
  padding-bottom: 20px;
}

.task-group {
  margin-top: 18px;
}

.group-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary);
  padding: 0 2px 6px;
}

.group-title span {
  font-weight: 400;
}

.group-title.danger {
  color: var(--danger-color);
}

.group-title.warning {
  color: #d48806;
}

.group-title.muted {
  color: var(--text-faint);
}

.group-title.in-progress {
  color: var(--primary-color);
}

.task-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 11px 12px;
  background: var(--card-bg);
  border: 1px solid transparent;
  border-bottom: 1px solid var(--border-light);
  cursor: pointer;
  transition: background 0.15s;
}

.task-row:first-of-type {
  border-radius: 8px 8px 0 0;
}

.task-row:last-of-type {
  border-radius: 0 0 8px 8px;
}

.task-row:hover {
  background: var(--bg-subtle);
}

.task-row.done .row-title {
  color: var(--text-secondary);
  text-decoration: line-through;
}

/* 关键事项行样式 */
.task-row.milestone {
  background: var(--milestone-bg-soft);
  border-left: 3px solid var(--milestone-flag);
}

.task-row.milestone:hover {
  background: var(--milestone-bg);
}

.task-row.milestone .row-title {
  color: var(--milestone-text);
  font-weight: 500;
}

.row-check {
  flex: none;
}

.row-main {
  flex: 1;
  min-width: 0;
}

.row-title {
  font-size: 14px;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.row-meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 3px;
  font-size: 12px;
  color: var(--text-secondary);
}

.row-time {
  color: var(--text-secondary);
}

.overdue-date {
  color: var(--danger-color);
}
.overdue-rel {
  font-size: 11px;
  color: var(--danger-color);
  opacity: 0.7;
  margin-left: 2px;
}

.row-chip {
  background: var(--bg-hover);
  border-radius: 4px;
  padding: 1px 6px;
  font-size: 11px;
}

.row-chip.milestone {
  background: var(--milestone-bg);
  color: var(--milestone-text);
  border: 1px solid var(--milestone-border);
  font-weight: 500;
}

.row-chip.checklist {
  background: var(--primary-soft);
  color: var(--primary-color);
}

.row-chip.record {
  background: var(--record-bg);
  color: var(--record-text);
}

.row-chip.in-progress-chip {
  background: rgba(64, 158, 255, 0.12);
  color: var(--primary-color);
  border: 1px solid rgba(64, 158, 255, 0.3);
  font-weight: 500;
}

.row-timer {
  font-family: 'SF Mono', Consolas, Monaco, monospace;
  font-size: 12px;
  color: var(--text-faint);
  padding: 1px 6px;
  background: var(--bg-sunken);
  border-radius: 4px;
}

.row-timer.active {
  color: #52c41a;
  background: rgba(82, 196, 26, 0.1);
  font-weight: 600;
  animation: row-timer-pulse 2s ease-in-out infinite;
}

@keyframes row-timer-pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.7; }
}

.task-row.timer-active {
  border-left: 3px solid var(--primary-color);
}

.record-badge {
  font-size: 10px;
  padding: 0 4px;
  border-radius: 6px;
  background: var(--record-bg);
  color: var(--record-text);
  flex: none;
}

.record-mark {
  width: 16px;
  flex: none;
  color: var(--text-faint);
  text-align: center;
}

.list-edit {
  opacity: 0;
  font-size: 13px;
  color: var(--text-secondary);
}

.side-item:hover .list-edit {
  opacity: 1;
}

.dialog-field {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 14px;
}

.dialog-label {
  width: 40px;
  flex: none;
  font-size: 13px;
  color: var(--text-secondary);
}

.dialog-hint {
  margin: -4px 0 14px;
  padding-left: 52px;
  font-size: 12px;
  line-height: 1.6;
  color: var(--text-faint);
}

.row-tag {
  color: var(--primary-color);
  font-size: 11px;
}

.row-priority {
  font-size: 12px;
  font-weight: 600;
  flex: none;
}

.row-action {
  opacity: 0;
  flex: none;
}

.task-row:hover .row-action {
  opacity: 1;
}

.tree-toggle {
  flex: none;
  width: 18px;
  height: 18px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: none;
  background: transparent;
  color: var(--text-secondary);
  font-size: 12px;
  cursor: pointer;
  padding: 0;
  border-radius: 4px;
}

.tree-toggle:hover {
  background: var(--bg-hover);
  color: var(--primary-color);
}

.tree-toggle.placeholder {
  display: inline-block;
  visibility: hidden;
}

.task-row.subtask {
  margin-left: 26px;
  background: transparent;
}

.task-row.subtask .row-title {
  color: var(--text-secondary);
  font-size: 13px;
}

.drag-handle {
  flex: none;
  color: var(--text-faint);
  font-size: 13px;
  cursor: grab;
  opacity: 0.6;
}

.drag-handle.placeholder {
  display: inline-block;
  width: 13px;
  visibility: hidden;
}

.task-row.drag-over {
  border-top: 2px solid var(--primary-color);
}

.task-row .postpone-btn {
  opacity: 1;
  color: var(--status-delay);
  font-size: 12px;
}

.postpone-panel {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.postpone-tip {
  font-size: 12px;
  color: var(--text-secondary);
}

.postpone-confirm {
  width: 100%;
}

.empty-state {
  text-align: center;
  padding: 48px 0;
  color: var(--text-secondary);
  background: var(--card-bg);
  border-radius: 10px;
}

.empty-icon {
  font-size: 32px;
  margin-bottom: 8px;
}

.empty-state p {
  margin: 0;
  font-size: 13px;
}

/* 移动端 */
@media (max-width: 768px) {
  .workbench {
    grid-template-columns: 1fr;
    min-height: auto;
  }

  .sidebar {
    border-right: none;
    border-bottom: 1px solid var(--border-color);
    padding: 10px;
  }

  .sidebar-title,
  .sidebar-footer {
    display: none;
  }

  .side-nav {
    flex-direction: row;
    overflow-x: auto;
    gap: 6px;
  }

  .lists-title {
    margin-top: 10px;
  }

  .side-item {
    width: auto;
    white-space: nowrap;
    padding: 7px 12px;
  }

  .side-count {
    display: none;
  }

  .list-remove {
    display: none !important;
  }

  .workspace {
    padding: 16px 12px 20px;
  }

  .workspace-head {
    flex-wrap: wrap;
  }

  .head-title {
    font-size: 20px;
  }
}
</style>
