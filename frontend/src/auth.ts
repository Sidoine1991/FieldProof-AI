/**
 * Session auth (JWT + org). Callers: App.tsx, AdminApp.tsx, api.ts.
 * No prior auth.ts. Replaces hardcoded ORG_ID. User: « CONTINU » Phase 1.
 */

const TOKEN_KEY = 'fp_access_token'
const SESSION_KEY = 'fp_session'
const DEVICE_KEY = 'fp_device_id'

export type Session = {
  access_token: string
  user_id: string
  email: string
  full_name: string
  organization_id: string
  roles: string[]
}

export function getDeviceId(): string {
  let id = localStorage.getItem(DEVICE_KEY)
  if (!id) {
    id = crypto.randomUUID()
    localStorage.setItem(DEVICE_KEY, id)
  }
  return id
}

export function loadSession(): Session | null {
  const raw = localStorage.getItem(SESSION_KEY)
  if (!raw) return null
  try {
    return JSON.parse(raw) as Session
  } catch {
    return null
  }
}

export function saveSession(session: Session): void {
  localStorage.setItem(SESSION_KEY, JSON.stringify(session))
  localStorage.setItem(TOKEN_KEY, session.access_token)
}

export function clearSession(): void {
  localStorage.removeItem(SESSION_KEY)
  localStorage.removeItem(TOKEN_KEY)
}

export function getAccessToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function getOrganizationId(): string | null {
  return loadSession()?.organization_id ?? null
}

export function isAdminRole(roles: string[]): boolean {
  const admin = new Set([
    'org_admin',
    'director',
    'se_coord',
    'project_lead',
    'finance',
  ])
  return roles.some((r) => admin.has(r))
}
