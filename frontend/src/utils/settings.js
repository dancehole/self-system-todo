import { reactive, ref } from 'vue'

const THEME_KEY = 'todo_theme'
const PROFILE_KEY = 'todo_profile'

const prefersDark = () =>
  typeof window !== 'undefined' &&
  window.matchMedia &&
  window.matchMedia('(prefers-color-scheme: dark)').matches

// 主题：'light' | 'dark'
export const theme = ref(localStorage.getItem(THEME_KEY) || (prefersDark() ? 'dark' : 'light'))

// 用户信息
const savedProfile = (() => {
  try {
    return JSON.parse(localStorage.getItem(PROFILE_KEY)) || {}
  } catch {
    return {}
  }
})()

export const profile = reactive({
  nickname: savedProfile.nickname || '未命名用户',
  avatar: savedProfile.avatar || '🐱'
})

export function applyTheme(value) {
  document.documentElement.classList.toggle('dark', value === 'dark')
}

export function setTheme(value) {
  theme.value = value
  localStorage.setItem(THEME_KEY, value)
  applyTheme(value)
}

export function toggleTheme() {
  setTheme(theme.value === 'dark' ? 'light' : 'dark')
}

export function initTheme() {
  applyTheme(theme.value)
}

export function saveProfile(data) {
  profile.nickname = (data.nickname || '').trim() || '未命名用户'
  profile.avatar = data.avatar || '🐱'
  localStorage.setItem(PROFILE_KEY, JSON.stringify({ ...profile }))
}
