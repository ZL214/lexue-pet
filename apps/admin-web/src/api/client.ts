const API_BASE =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) ||
  'http://127.0.0.1:8000/api/v1'

const TOKEN_KEY = 'lexue_admin_token'
const ADMIN_KEY = 'lexue_admin_info'

export class ApiError extends Error {
  code: string
  status: number

  constructor(code: string, message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.code = code
    this.status = status
  }
}

export function getToken(): string {
  return localStorage.getItem(TOKEN_KEY) || ''
}

export function setToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token)
}

export function clearToken(): void {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(ADMIN_KEY)
}

export function setAdminInfo(info: unknown): void {
  localStorage.setItem(ADMIN_KEY, JSON.stringify(info))
}

export function getAdminInfo<T>(): T | null {
  const raw = localStorage.getItem(ADMIN_KEY)
  if (!raw) return null
  try {
    return JSON.parse(raw) as T
  } catch {
    return null
  }
}

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
}

export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  }
  const token = getToken()
  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  const response = await fetch(API_BASE + path, {
    method: options.method || 'GET',
    headers,
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  })

  let body: any = null
  try {
    body = await response.json()
  } catch {
    body = null
  }

  if (response.status === 401) {
    clearToken()
    if (window.location.hash !== '#/login') {
      window.location.hash = '#/login'
    }
  }

  if (!response.ok || body?.code !== 'OK') {
    throw new ApiError(
      body?.code || 'NETWORK_ERROR',
      body?.message || `请求失败（${response.status}）`,
      response.status,
    )
  }

  return body.data as T
}

export function toQuery(params: Record<string, string | number | undefined | null>): string {
  const pairs = Object.entries(params)
    .filter(([, value]) => value !== undefined && value !== null && value !== '')
    .map(([key, value]) => `${encodeURIComponent(key)}=${encodeURIComponent(String(value))}`)
  return pairs.length ? `?${pairs.join('&')}` : ''
}

export function formatDateTime(value?: string | null): string {
  if (!value) return '—'
  const date = new Date(/Z$|[+-]\d{2}:\d{2}$/.test(value) ? value : `${value}Z`)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString('zh-CN', { hour12: false })
}
