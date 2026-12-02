export interface User {
  id: string
  name: string
  email: string
}

export interface DebugSession {
  id: string
  organization_id?: string | null
  project_name: string
  title: string
  language: string
  error_text: string
  stack_trace?: string
  environment?: string
  notes?: string
  category: string
  status: 'open' | 'resolved' | 'closed'
  verification_status: 'unverified' | 'verified' | 'failed'
  root_cause_summary?: string
  created_at: string
  resolved_at?: string
}

const API_URL = import.meta.env.VITE_API_URL || ''

export function getToken() {
  return localStorage.getItem('devreplay_access') || ''
}

export function setSession(accessToken: string, refreshToken: string) {
  localStorage.setItem('devreplay_access', accessToken)
  localStorage.setItem('devreplay_refresh', refreshToken)
}

export function clearSession() {
  localStorage.removeItem('devreplay_access')
  localStorage.removeItem('devreplay_refresh')
}

export async function api<T>(path: string, options: RequestInit = {}, canRefresh = true): Promise<T> {
  const token = getToken()
  const response = await fetch(`${API_URL}/api/v1${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  })
  if (response.status === 401 && canRefresh && !path.startsWith('/auth/')) {
    const refreshToken = localStorage.getItem('devreplay_refresh')
    if (refreshToken) {
      const refreshResponse = await fetch(`${API_URL}/api/v1/auth/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token: refreshToken }),
      })
      if (refreshResponse.ok) {
        const tokens = await refreshResponse.json()
        setSession(tokens.access_token, tokens.refresh_token)
        return api<T>(path, options, false)
      }
    }
    clearSession()
  }
  if (!response.ok) {
    const body = await response.json().catch(() => ({ detail: 'Request failed' }))
    throw new Error(body.detail || 'Request failed')
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}
