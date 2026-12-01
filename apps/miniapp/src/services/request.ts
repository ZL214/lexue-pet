export const API_BASE_URL =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) ||
  'http://127.0.0.1:8000/api/v1'

export interface ValidationDetail {
  field: string
  reason: string
}

export interface ApiEnvelope<T> {
  code: string
  message: string
  data: T
  request_id?: string
  details?: ValidationDetail[]
}

export class ApiError extends Error {
  code: string
  status: number
  details?: ValidationDetail[]

  constructor(code: string, message: string, status: number, details?: ValidationDetail[]) {
    super(message)
    this.name = 'ApiError'
    this.code = code
    this.status = status
    this.details = details
  }
}

interface RequestOptions {
  url: string
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  data?: unknown
  header?: Record<string, string>
  auth?: boolean
  authMode?: 'student' | 'parent'
}

const TOKEN_KEYS = {
  student: 'lexue_token',
  parent: 'lexue_parent_token',
} as const

export function getParentToken(): string {
  return (uni.getStorageSync(TOKEN_KEYS.parent) as string) || ''
}

export function clearParentToken(): void {
  uni.removeStorageSync(TOKEN_KEYS.parent)
}

export function mediaUrl(path: string): string {
  return API_BASE_URL + path
}

export function uploadFile<T>(
  path: string,
  filePath: string,
  name: string,
  formData: Record<string, string> = {},
): Promise<T> {
  return new Promise((resolve, reject) => {
    const token = uni.getStorageSync(TOKEN_KEYS.student) as string
    uni.uploadFile({
      url: API_BASE_URL + path,
      filePath,
      name,
      formData,
      header: token ? { Authorization: `Bearer ${token}` } : {},
      success: (res) => {
        let body: ApiEnvelope<T> | undefined
        try {
          body = JSON.parse(res.data) as ApiEnvelope<T>
        } catch {
          reject(new ApiError('NETWORK_ERROR', '服务端返回格式异常', res.statusCode))
          return
        }
        if (res.statusCode >= 200 && res.statusCode < 300 && body.code === 'OK') {
          resolve(body.data)
          return
        }
        reject(
          new ApiError(
            body.code || 'NETWORK_ERROR',
            body.message || `请求失败（${res.statusCode}）`,
            res.statusCode,
          ),
        )
      },
      fail: (error) => {
        reject(new ApiError('NETWORK_ERROR', error.errMsg || '上传失败', 0))
      },
    })
  })
}

export function requestForm<T>(
  path: string,
  data: Record<string, string>,
): Promise<T> {
  return new Promise((resolve, reject) => {
    const token = uni.getStorageSync(TOKEN_KEYS.student) as string
    uni.request({
      url: API_BASE_URL + path,
      method: 'POST',
      header: {
        'Content-Type': 'application/x-www-form-urlencoded',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      data,
      success: (res) => {
        const body = res.data as ApiEnvelope<T> | undefined
        if (res.statusCode >= 200 && res.statusCode < 300 && body?.code === 'OK') {
          resolve(body.data)
          return
        }
        reject(
          new ApiError(
            body?.code || 'NETWORK_ERROR',
            body?.message || `请求失败（${res.statusCode}）`,
            res.statusCode,
          ),
        )
      },
      fail: (error) => {
        reject(new ApiError('NETWORK_ERROR', error.errMsg || '网络异常', 0))
      },
    })
  })
}

export function downloadMedia(path: string): Promise<string> {
  return new Promise((resolve, reject) => {
    const token = uni.getStorageSync(TOKEN_KEYS.student) as string
    uni.downloadFile({
      url: mediaUrl(path),
      header: token ? { Authorization: `Bearer ${token}` } : {},
      success: (res) => {
        if (res.statusCode >= 200 && res.statusCode < 300) {
          resolve(res.tempFilePath)
          return
        }
        reject(new ApiError('NETWORK_ERROR', '媒体加载失败', res.statusCode))
      },
      fail: (error) => {
        reject(new ApiError('NETWORK_ERROR', error.errMsg || '媒体加载失败', 0))
      },
    })
  })
}

export function request<T>(options: RequestOptions): Promise<T> {
  return new Promise((resolve, reject) => {
    const authMode = options.authMode || 'student'
    const tokenKey = TOKEN_KEYS[authMode]
    const token = uni.getStorageSync(tokenKey) as string
    uni.request({
      url: API_BASE_URL + options.url,
      method: (options.method || 'GET') as any,
      data: options.data as any,
      timeout: 20000,
      header: {
        'Content-Type': 'application/json',
        ...(options.auth !== false && token ? { Authorization: `Bearer ${token}` } : {}),
        ...(options.header || {}),
      },
      success: (res) => {
        const body = res.data as ApiEnvelope<T> | undefined
        if (res.statusCode >= 200 && res.statusCode < 300 && body?.code === 'OK') {
          resolve(body.data)
          return
        }
        if (res.statusCode === 401) {
          uni.removeStorageSync(tokenKey)
        }
        reject(
          new ApiError(
            body?.code || 'NETWORK_ERROR',
            body?.message || `请求失败（${res.statusCode}）`,
            res.statusCode,
            body?.details,
          ),
        )
      },
      fail: (error) => {
        reject(new ApiError('NETWORK_ERROR', error.errMsg || '网络异常，请稍后重试', 0))
      },
    })
  })
}

export function isApiCode(error: unknown, code: string): boolean {
  return error instanceof ApiError && error.code === code
}
