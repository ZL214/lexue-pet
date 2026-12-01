import { reactive } from 'vue'
import { api, type AccountBrief, type Child, type ConsentStatus, type LoginResult } from '../services/api'

export const session = reactive({
  token: '',
  account: null as AccountBrief | null,
  children: [] as Child[],
  consent: null as ConsentStatus | null,
  currentChildId: '',
  ready: false,
})

export function currentChild(): Child | null {
  return (
    session.children.find((child) => child.id === session.currentChildId) ||
    session.children[0] ||
    null
  )
}

function applyLogin(data: LoginResult) {
  session.token = data.access_token
  session.account = data.account
  session.children = data.children
  session.consent = data.consent
  session.currentChildId = data.children[0]?.id || ''
  session.ready = true
}

function wxLogin(): Promise<{ code?: string }> {
  return new Promise((resolve, reject) => {
    uni.login({
      provider: 'weixin',
      success: (res) => resolve(res as { code?: string }),
      fail: (error) => reject(error),
    })
  })
}

async function doLogin() {
  const stored = uni.getStorageSync('lexue_token') as string
  if (stored) {
    session.token = stored
    try {
      await refreshMe()
      return
    } catch {
      session.token = ''
      uni.removeStorageSync('lexue_token')
    }
  }

  let code = 'dev'
  try {
    const result = await wxLogin()
    if (result.code) {
      code = result.code
    }
  } catch {
    // 开发者工具/H5 下拿不到 code 时，后端模拟登录仍可使用
  }

  const data = await api.login(code)
  uni.setStorageSync('lexue_token', data.access_token)
  applyLogin(data)
}

let pending: Promise<void> | null = null

export function ensureSession(): Promise<void> {
  if (session.ready && session.token) {
    return Promise.resolve()
  }
  if (pending) {
    return pending
  }
  pending = doLogin().finally(() => {
    pending = null
  })
  return pending
}

export async function refreshMe() {
  const data = await api.me()
  session.account = data.account
  session.children = data.children
  session.consent = data.consent
  if (!session.currentChildId) {
    session.currentChildId = data.children[0]?.id || ''
  }
  session.ready = true
}

export async function setupChild(nickname: string, agree: boolean) {
  if (agree && !session.consent?.agreed) {
    await api.consentAgree(session.consent?.version || 'v1.0')
  }
  const child = await api.createChild(nickname)
  await refreshMe()
  session.currentChildId = child.id
}

export async function agreeConsent() {
  await api.consentAgree(session.consent?.version || 'v1.0')
  await refreshMe()
}
