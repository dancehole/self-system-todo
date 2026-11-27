<template>
  <div class="settings-page">
    <header class="page-head">
      <div class="head-left">
        <h1 class="page-title">设置</h1>
        <span class="page-sub">个人资料与外观偏好</span>
      </div>
    </header>

    <!-- 个人资料 -->
    <section class="card">
      <div class="card-head">
        <span class="card-title">个人资料</span>
        <span class="card-tip">仅保存在本设备浏览器</span>
      </div>

      <div class="profile-row">
        <div class="avatar-preview">
          <span class="avatar-emoji">{{ form.avatar }}</span>
          <span class="avatar-name">{{ form.nickname || '未命名用户' }}</span>
        </div>
        <div class="avatar-picker">
          <span class="picker-label">选择头像</span>
          <div class="emoji-list">
            <button
              v-for="emoji in avatars"
              :key="emoji"
              class="emoji-btn"
              :class="{ active: form.avatar === emoji }"
              @click="form.avatar = emoji"
            >
              {{ emoji }}
            </button>
          </div>
        </div>
      </div>

      <div class="field-row">
        <span class="field-label">昵称</span>
        <el-input v-model="form.nickname" maxlength="16" show-word-limit placeholder="输入昵称" class="field-input" />
      </div>
    </section>

    <!-- 外观 -->
    <section class="card">
      <div class="card-head">
        <span class="card-title">外观</span>
        <span class="card-tip">切换白天 / 黑夜视图</span>
      </div>

      <div class="theme-options">
        <button
          class="theme-opt"
          :class="{ active: theme === 'light' }"
          @click="setTheme('light')"
        >
          <span class="theme-thumb light">
            <i class="bar w60"></i>
            <i class="bar w40"></i>
            <i class="bar w80"></i>
          </span>
          <span class="theme-name">白天</span>
        </button>
        <button
          class="theme-opt"
          :class="{ active: theme === 'dark' }"
          @click="setTheme('dark')"
        >
          <span class="theme-thumb dark">
            <i class="bar w60"></i>
            <i class="bar w40"></i>
            <i class="bar w80"></i>
          </span>
          <span class="theme-name">黑夜</span>
        </button>
      </div>
    </section>

    <div class="actions">
      <el-button type="primary" @click="save">保存设置</el-button>
    </div>
  </div>
</template>

<script setup>
import { reactive } from 'vue'
import { ElMessage } from 'element-plus'
import { theme, profile, setTheme, saveProfile } from '../utils/settings'

const avatars = ['🐱', '🐼', '🦊', '🐧', '🐳', '🌻', '🌙', '⚡', '🍀', '🚀', '🌵', '🍎']

const form = reactive({
  nickname: profile.nickname,
  avatar: profile.avatar
})

function save() {
  saveProfile(form)
  ElMessage.success('设置已保存')
}
</script>

<style scoped>
.settings-page {
  max-width: 720px;
  margin: 0 auto;
  padding: 20px 24px 32px;
}

.page-head {
  margin-bottom: 16px;
}

.head-left {
  display: flex;
  align-items: baseline;
  gap: 12px;
}

.page-title {
  margin: 0;
  font-size: 22px;
  font-weight: 600;
}

.page-sub {
  font-size: 13px;
  color: var(--text-secondary);
}

.card {
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 10px;
  padding: 16px 18px 18px;
  margin-bottom: 14px;
}

.card-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin-bottom: 14px;
}

.card-title {
  font-size: 14px;
  font-weight: 600;
}

.card-tip {
  font-size: 12px;
  color: var(--text-secondary);
}

.profile-row {
  display: flex;
  align-items: center;
  gap: 20px;
  flex-wrap: wrap;
}

.avatar-preview {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  border: 1px solid var(--border-color);
  border-radius: 10px;
  background: var(--bg-subtle);
}

.avatar-emoji {
  width: 46px;
  height: 46px;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--primary-color), #7bb8ff);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
}

.avatar-name {
  font-size: 14px;
  font-weight: 600;
  max-width: 120px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.avatar-picker {
  flex: 1;
  min-width: 220px;
}

.picker-label {
  display: block;
  font-size: 12px;
  color: var(--text-secondary);
  margin-bottom: 8px;
}

.emoji-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.emoji-btn {
  width: 32px;
  height: 32px;
  border: 1px solid var(--border-color);
  border-radius: 8px;
  background: var(--card-bg);
  font-size: 17px;
  line-height: 1;
  cursor: pointer;
  transition: all 0.15s;
}

.emoji-btn:hover {
  border-color: var(--primary-border);
  background: var(--primary-soft);
}

.emoji-btn.active {
  border-color: var(--primary-color);
  background: var(--primary-soft);
  box-shadow: 0 0 0 2px rgba(64, 158, 255, 0.12);
}

.field-row {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-top: 16px;
  padding-top: 14px;
  border-top: 1px solid var(--border-light);
}

.field-label {
  width: 48px;
  flex: none;
  font-size: 13px;
  color: var(--text-secondary);
}

.field-input {
  max-width: 320px;
}

.theme-options {
  display: flex;
  gap: 12px;
}

.theme-opt {
  flex: 1;
  max-width: 180px;
  border: 1px solid var(--border-color);
  border-radius: 10px;
  background: var(--card-bg);
  padding: 10px;
  cursor: pointer;
  transition: all 0.15s;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}

.theme-opt:hover {
  border-color: var(--primary-border);
}

.theme-opt.active {
  border-color: var(--primary-color);
  box-shadow: 0 0 0 2px rgba(64, 158, 255, 0.12);
}

.theme-thumb {
  width: 100%;
  height: 62px;
  border-radius: 7px;
  padding: 10px;
  display: flex;
  flex-direction: column;
  gap: 5px;
  justify-content: center;
}

.theme-thumb.light {
  background: var(--bg-sunken);
  border: 1px solid #ebedf0;
}

.theme-thumb.dark {
  background: #151b25;
  border: 1px solid #2a3242;
}

.theme-thumb .bar {
  height: 7px;
  border-radius: 4px;
  display: block;
}

.theme-thumb.light .bar {
  background: #d7dce4;
}

.theme-thumb.dark .bar {
  background: #3a4557;
}

.w40 { width: 40%; }
.w60 { width: 60%; }
.w80 { width: 80%; }

.theme-name {
  font-size: 13px;
  color: var(--text-regular);
}

.actions {
  display: flex;
  justify-content: flex-end;
}

@media (max-width: 768px) {
  .settings-page {
    padding: 14px 12px 24px;
  }

  .theme-options {
    flex-direction: column;
  }

  .theme-opt {
    max-width: none;
  }
}
</style>
