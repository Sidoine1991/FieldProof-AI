/**
 * REST helpers. Used by App.tsx / AdminApp. Sends Bearer when session exists.
 * User: « CONTINU » — timeout fetch anti-hang backend.
 */

/* Caller: AdminApp/App. Existing api helper. User: CONTINU anti-hang. */
import { clearSession, getAccessToken } from './auth'

const API = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'
/** Fail before the UI hangs forever when uvicorn/SQLite is wedged. */
const FETCH_TIMEOUT_MS = 25_000
/** Auth register/resend may hit a cold free-tier wake; keep a longer client budget. */
const AUTH_MUTATION_TIMEOUT_MS = 45_000

function authHeaders(): HeadersInit {
  const token = getAccessToken()
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  }
  if (token) headers.Authorization = `Bearer ${token}`
  return headers
}

function abortSignal(ms: number): AbortSignal {
  if (typeof AbortSignal !== 'undefined' && 'timeout' in AbortSignal) {
    return AbortSignal.timeout(ms)
  }
  const ctrl = new AbortController()
  setTimeout(() => ctrl.abort(), ms)
  return ctrl.signal
}

function raiseApiError(status: number, detail: string): never {
  if (status === 401) clearSession()
  const safe =
    detail.length > 280 ? `${detail.slice(0, 280)}…` : detail || status.toString()
  throw new Error(`API ${status}: ${safe}`)
}

async function apiFetch(
  path: string,
  init: RequestInit = {},
  timeoutMs = FETCH_TIMEOUT_MS,
): Promise<Response> {
  try {
    return await fetch(`${API}${path}`, {
      ...init,
      headers: { ...authHeaders(), ...(init.headers ?? {}) },
      signal: init.signal ?? abortSignal(timeoutMs),
    })
  } catch (e) {
    if (e instanceof DOMException && e.name === 'TimeoutError') {
      throw new Error(
        `API timeout (${timeoutMs / 1000}s) — backend indisponible ou saturé.`,
      )
    }
    if (e instanceof Error && e.name === 'AbortError') {
      throw new Error(
        `API timeout (${timeoutMs / 1000}s) — backend indisponible ou saturé.`,
      )
    }
    const msg = e instanceof Error ? e.message : String(e)
    if (/failed to fetch|networkerror|load failed/i.test(msg)) {
      throw new Error(
        "Impossible de joindre l’API (réseau ou serveur). Réessayez dans un instant.",
      )
    }
    throw e
  }
}

export async function apiGet(path: string): Promise<unknown> {
  const response = await apiFetch(path)
  if (!response.ok) {
    raiseApiError(response.status, await response.text())
  }
  return response.json()
}

export async function apiPost(
  path: string,
  body: unknown,
  timeoutMs = FETCH_TIMEOUT_MS,
): Promise<unknown> {
  // Assistants / AI enrich can wait on LLM + DB; allow a longer budget.
  const isAi =
    path.includes('/ai/assistants/') || path.includes('/ai-enrich')
  const budget = isAi ? Math.max(timeoutMs, 60_000) : timeoutMs
  const response = await apiFetch(
    path,
    {
      method: 'POST',
      body: JSON.stringify(body),
    },
    budget,
  )
  if (!response.ok) {
    raiseApiError(response.status, await response.text())
  }
  return response.json()
}

export async function apiPatch(path: string, body: unknown): Promise<unknown> {
  const response = await apiFetch(path, {
    method: 'PATCH',
    body: JSON.stringify(body),
  })
  if (!response.ok) {
    raiseApiError(response.status, await response.text())
  }
  return response.json()
}

export async function apiDelete(path: string): Promise<unknown> {
  const response = await apiFetch(path, { method: 'DELETE' })
  if (!response.ok) {
    raiseApiError(response.status, await response.text())
  }
  const text = await response.text()
  if (!text) return { ok: true }
  try {
    return JSON.parse(text) as unknown
  } catch {
    return { ok: true }
  }
}

export type ListResponse = { items: Record<string, unknown>[]; count: number }

export async function fetchList(path: string): Promise<ListResponse> {
  const data = (await apiGet(path)) as ListResponse
  return { items: data.items ?? [], count: data.count ?? 0 }
}

export type LoginResponse = {
  access_token: string
  token_type: string
  user_id: string
  email: string
  full_name: string
  organization_id: string
  roles: string[]
}

export async function loginApi(
  email: string,
  password: string,
): Promise<LoginResponse> {
  return (await apiPost('/api/v1/auth/login', { email, password })) as LoginResponse
}

export type RegisterPayload = {
  first_name: string
  last_name: string
  address: string
  email: string
  password: string
  job_title: string
  organization_name: string
  birth_year: number
  phone: string
  country_code: string
  /** admin = Espace Admin ; field = Espace Terrain */
  account_type: 'admin' | 'field'
}

export type RegisterResponse = {
  email: string
  message: string
}

export async function registerApi(
  payload: RegisterPayload,
): Promise<RegisterResponse> {
  return (await apiPost(
    '/api/v1/auth/register',
    payload,
    AUTH_MUTATION_TIMEOUT_MS,
  )) as RegisterResponse
}

export async function verifyEmailApi(
  email: string,
  code: string,
): Promise<{ ok: boolean; message: string }> {
  return (await apiPost('/api/v1/auth/verify-email', {
    email,
    code,
  })) as { ok: boolean; message: string }
}

export async function confirmSupabaseApi(
  accessToken: string,
): Promise<{ ok: boolean; email: string; message: string }> {
  return (await apiPost('/api/v1/auth/confirm-supabase', {
    access_token: accessToken,
  })) as { ok: boolean; email: string; message: string }
}

export async function resendCodeApi(
  email: string,
): Promise<RegisterResponse> {
  return (await apiPost(
    '/api/v1/auth/resend-code',
    { email },
    AUTH_MUTATION_TIMEOUT_MS,
  )) as RegisterResponse
}

/** Fetch binary (ex. preuve photo) with JWT — for <img> blob URLs. */
export async function apiGetBlob(path: string): Promise<Blob> {
  const response = await apiFetch(path)
  if (!response.ok) {
    raiseApiError(response.status, await response.text())
  }
  return response.blob()
}
