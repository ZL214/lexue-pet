export function newIdempotencyKey(prefix = 'k'): string {
  const rand = () => Math.random().toString(36).slice(2, 10)
  return `${prefix}-${Date.now().toString(36)}-${rand()}-${rand()}`
}

export function parseUtc(value?: string | null): Date | null {
  if (!value) return null
  const hasTimezone = /Z$|[+-]\d{2}:\d{2}$/.test(value)
  return new Date(hasTimezone ? value : `${value}Z`)
}

function pad(value: number): string {
  return value < 10 ? `0${value}` : `${value}`
}

export function formatDateTime(value?: string | null): string {
  const date = parseUtc(value)
  if (!date) return ''
  return `${date.getMonth() + 1}月${date.getDate()}日 ${pad(date.getHours())}:${pad(date.getMinutes())}`
}

export function formatTaskDate(value?: string | null): string {
  if (!value) return ''
  const parts = value.split('-')
  if (parts.length !== 3) return value
  return `${Number(parts[1])}月${Number(parts[2])}日`
}

export function todayText(): string {
  const now = new Date()
  return `${now.getMonth() + 1}月${now.getDate()}日`
}

export function percent(part: number, total: number): number {
  if (total <= 0) return 0
  return Math.min(100, Math.round((part / total) * 100))
}

export function formatAnswer(
  answer: string,
  questionType?: string,
  options?: Record<string, string> | null,
): string {
  if (!answer) return ''
  if (questionType === 'judge') {
    if (answer === 'true') return '对'
    if (answer === 'false') return '错'
    return answer
  }
  if (questionType === 'choice' && options && options[answer]) {
    return `${answer}（${options[answer]}）`
  }
  return answer
}

export const SOURCE_LABELS: Record<string, string> = {
  base_reward: '基础奖励',
  extra_reward: '额外奖励',
  badge: '徽章奖励',
  feed: '喂养宠物',
  skin: '更换外观',
  adjustment: '积分调整',
}

export const TYPE_LABELS: Record<string, string> = {
  practice: '练习',
  review: '复习',
}

export const QUESTION_LABELS: Record<string, string> = {
  oral: '口算',
  choice: '选择',
  judge: '判断',
  vertical: '竖式',
  application: '应用题',
}

export const STAGE_NAMES: Record<number, string> = {
  1: '幼崽期',
  2: '成长期',
  3: '成熟期',
}

export function toast(title: string, icon: 'none' | 'success' = 'none') {
  uni.showToast({ title, icon, duration: 1800 })
}

export function toastError(error: unknown) {
  const message = error instanceof Error ? error.message : '操作失败，请稍后重试'
  uni.showToast({ title: message, icon: 'none', duration: 2400 })
}
