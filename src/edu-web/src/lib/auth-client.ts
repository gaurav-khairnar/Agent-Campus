import { Effect } from 'effect'

export interface AuthUser {
  id: string
  email: string | null
  name: string | null
  role: string
  institution_id: string | null
}

export interface AuthSession {
  access_token: string
  token_type: string
  user: AuthUser
}

const STORAGE_KEY = 'agentcampus_auth_session'
const listeners = new Set<(session: AuthSession | null) => void>()

export const getApiBaseUrl = (): string => {
  const configured = import.meta.env.VITE_SERVER_URL
  return (configured ?? '').replace(/\/+$/, '')
}

export const getStoredSession = (): AuthSession | null => {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return null
    const parsed = JSON.parse(raw) as AuthSession
    if (!parsed?.access_token || !parsed?.user?.id) return null
    return parsed
  } catch {
    return null
  }
}

const setStoredSession = (session: AuthSession | null) => {
  if (session) {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(session))
  } else {
    localStorage.removeItem(STORAGE_KEY)
  }
  listeners.forEach((cb) => cb(session))
}

export const onAuthChange = (cb: (session: AuthSession | null) => void) => {
  listeners.add(cb)
  return () => {
    listeners.delete(cb)
  }
}

export const getAccessToken = (): string | null => {
  return getStoredSession()?.access_token ?? null
}

export const getAccessTokenEffect = Effect.sync(() => getAccessToken())

export const loginWithPassword = async (
  email: string,
  password: string,
): Promise<AuthSession> => {
  const res = await fetch(`${getApiBaseUrl()}/api/v1/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    throw new Error(data?.detail || `Login failed (${res.status})`)
  }
  const session = data as AuthSession
  setStoredSession(session)
  return session
}

export const registerWithPassword = async (
  email: string,
  password: string,
  name?: string,
): Promise<AuthSession> => {
  const res = await fetch(`${getApiBaseUrl()}/api/v1/auth/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password, name }),
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    throw new Error(data?.detail || `Registration failed (${res.status})`)
  }
  const session = data as AuthSession
  setStoredSession(session)
  return session
}

export const logoutSession = () => {
  sessionStorage.removeItem('agentcampus_demo_user')
  setStoredSession(null)
}
