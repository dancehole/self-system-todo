import dayjs from 'dayjs'

export const REMINDER_PRESETS = [
  { value: 60, text: '提前1小时' },
  { value: 1440, text: '提前1天' }
]

export const REPEAT_FREQS = [
  { value: 'daily', text: '每天' },
  { value: 'weekly', text: '每周' },
  { value: 'monthly', text: '每月' },
  { value: 'yearly', text: '每年' }
]

export function emptyTimeValue() {
  return {
    date: '',
    time: '',
    timeEnd: '',
    isRange: false,
    reminder: false,
    reminderOffset: 60,
    reminderAt: '',
    repeatFreq: '',
    repeatEndType: 'never',
    repeatUntil: '',
    repeatCount: 3
  }
}

/** 从任务对象还原面板值 */
export function timeValueFromTask(task) {
  const base = emptyTimeValue()
  if (!task || !task.planned_time) return base
  const start = dayjs(task.planned_time)
  const end = task.time_end ? dayjs(task.time_end) : null
  return {
    ...base,
    date: start.format('YYYY-MM-DD'),
    time: start.hour() === 0 && start.minute() === 0 ? '' : start.format('HH:mm'),
    timeEnd: end ? end.format('HH:mm') : '',
    isRange: !!end,
    reminder: task.reminder_offset !== null || !!task.reminder_at,
    reminderOffset: task.reminder_offset !== null && task.reminder_offset !== undefined
      ? task.reminder_offset
      : null,
    reminderAt: task.reminder_at ? dayjs(task.reminder_at).format('YYYY-MM-DD HH:mm') : '',
    repeatFreq: task.repeat_freq || '',
    repeatEndType: task.repeat_end_type || 'never',
    repeatUntil: task.repeat_until ? dayjs(task.repeat_until).format('YYYY-MM-DD') : '',
    repeatCount: task.repeat_count || 3
  }
}

/** 面板值 → 任务接口字段（时间段模式不允许重复） */
export function timeFieldsFromValue(value) {
  const fields = {
    planned_time: null,
    time_end: null,
    reminder_offset: null,
    reminder_at: null,
    repeat_freq: null,
    repeat_end_type: null,
    repeat_until: null,
    repeat_count: null
  }
  if (!value || !value.date) return fields

  const startTime = value.time || '00:00'
  fields.planned_time = `${value.date}T${startTime}:00`

  if (value.isRange && value.timeEnd) {
    fields.time_end = `${value.date}T${value.timeEnd}:00`
  }

  if (value.reminder) {
    if (value.reminderOffset !== null && value.reminderOffset !== undefined) {
      fields.reminder_offset = value.reminderOffset
    } else if (value.reminderAt) {
      const at = value.reminderAt.length === 16 ? `${value.reminderAt}:00` : value.reminderAt
      fields.reminder_at = at.replace(' ', 'T')
    }
  }

  if (value.repeatFreq && !value.isRange) {
    fields.repeat_freq = value.repeatFreq
    fields.repeat_end_type = value.repeatEndType || 'never'
    if (fields.repeat_end_type === 'until' && value.repeatUntil) {
      fields.repeat_until = `${value.repeatUntil}T23:59:59`
    }
    if (fields.repeat_end_type === 'count') {
      fields.repeat_count = value.repeatCount || 0
    }
  }
  return fields
}

/** 面板值 → 展示文案 */
export function formatTimeValue(value) {
  if (!value || !value.date) return ''
  const date = dayjs(value.date).format('MM-DD')
  let text = date
  if (value.isRange && value.timeEnd) {
    text += ` ${value.time || '00:00'}-${value.timeEnd}`
  } else if (value.time) {
    text += ` ${value.time}`
  }
  const freq = REPEAT_FREQS.find(f => f.value === value.repeatFreq)
  if (freq && !value.isRange) text += ` · ${freq.text}`
  return text
}
