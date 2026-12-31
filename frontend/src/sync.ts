/**
 * Offline sync queue. Caller: App.tsx CollectPage / sync button.
 * Existing sole sync client. Writes Dexie activities/evidences syncStatus;
 * posts ActivitySyncIn/EvidenceSyncIn ISO datetimes to /api/v1/sync/*.
 * User: « on a installer des agent claude… si les agents cursor echoe » + P0 silent sync.
 */

import { getAccessToken } from './auth'
import { db } from './db'

/** Align with api.ts — same host the browser uses (CORS + timeout). */
const API = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'
const FETCH_TIMEOUT_MS = 25_000

export type SyncResult = 'synced' | 'error' | 'already_processed'

function abortSignal(ms: number): AbortSignal {
  if (typeof AbortSignal !== 'undefined' && 'timeout' in AbortSignal) {
    return AbortSignal.timeout(ms)
  }
  const ctrl = new AbortController()
  setTimeout(() => ctrl.abort(), ms)
  return ctrl.signal
}

async function postJson(path: string, body: unknown) {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  }
  const token = getAccessToken()
  if (token) headers.Authorization = `Bearer ${token}`

  let response: Response
  try {
    response = await fetch(`${API}${path}`, {
      method: 'POST',
      headers,
      body: JSON.stringify(body),
      signal: abortSignal(FETCH_TIMEOUT_MS),
    })
  } catch (e) {
    if (
      e instanceof Error &&
      (e.name === 'AbortError' || e.name === 'TimeoutError')
    ) {
      throw new Error(
        `API timeout (${FETCH_TIMEOUT_MS / 1000}s) — sync interrompu.`,
      )
    }
    throw e
  }
  if (!response.ok) {
    const detail = await response.text()
    throw new Error(`API ${response.status}: ${detail}`)
  }
  return response.json()
}

export async function syncPending(): Promise<SyncResult[]> {
  const results: SyncResult[] = []

  const activities = await db.activities
    .where('syncStatus')
    .anyOf('pending', 'error')
    .toArray()

  for (const activity of activities) {
    try {
      if (!activity.ptbaNodeId) {
        await db.activities.update(activity.id, {
          syncStatus: 'error',
          lastError: 'ptba_node_id manquant — relier à une activité PTBA',
        })
        results.push('error')
        continue
      }
      const payload = {
        operation_id: activity.operationId,
        activity_id: activity.id,
        organization_id: activity.organizationId,
        project_id: activity.projectId ?? null,
        ptba_node_id: activity.ptbaNodeId,
        title: activity.title,
        description: activity.description || null,
        activity_date: activity.activityDate,
        client_created_at: activity.clientCreatedAt,
        device_id: activity.deviceId,
        latitude: activity.latitude ?? null,
        longitude: activity.longitude ?? null,
        gps_accuracy_m: activity.gpsAccuracyM ?? null,
      }
      const data = await postJson('/api/v1/sync/activities', payload)
      await db.activities.update(activity.id, {
        syncStatus: 'synced',
        lastError: undefined,
      })
      results.push(
        data.status === 'already_processed' ? 'already_processed' : 'synced',
      )
    } catch (error) {
      await db.activities.update(activity.id, {
        syncStatus: 'error',
        lastError: String(error),
      })
      results.push('error')
    }
  }

  const evidences = await db.evidences
    .where('syncStatus')
    .anyOf('pending', 'error')
    .toArray()

  for (const evidence of evidences) {
    const parent = await db.activities.get(evidence.activityId)
    if (!parent || parent.syncStatus !== 'synced') {
      await db.evidences.update(evidence.id, {
        syncStatus: 'error',
        lastError: 'Activité parente non synchronisée — sync activité d’abord',
      })
      results.push('error')
      continue
    }
    try {
      const payload = {
        operation_id: evidence.operationId,
        evidence_id: evidence.id,
        activity_id: evidence.activityId,
        organization_id: evidence.organizationId,
        file_name: evidence.fileName,
        mime_type: evidence.mimeType,
        size_bytes: evidence.sizeBytes,
        content_sha256: evidence.contentSha256,
        captured_at: evidence.capturedAt,
        client_created_at: evidence.clientCreatedAt,
        device_id: evidence.deviceId,
        latitude: evidence.latitude ?? null,
        longitude: evidence.longitude ?? null,
        gps_accuracy_m: evidence.gpsAccuracyM ?? null,
        content_base64: evidence.blobBase64 ?? null,
      }
      const data = await postJson('/api/v1/sync/evidences', payload)
      const already = data.status === 'already_processed'
      // already_processed = server has the row; do not block the queue on blob flag
      if (
        evidence.blobBase64 &&
        data.blob_stored !== true &&
        !already
      ) {
        await db.evidences.update(evidence.id, {
          syncStatus: 'error',
          lastError:
            'Métadonnées OK mais blob non stocké — renvoyer content_base64',
        })
        results.push('error')
        continue
      }
      await db.evidences.update(evidence.id, {
        syncStatus: 'synced',
        lastError: undefined,
      })
      results.push(already ? 'already_processed' : 'synced')
    } catch (error) {
      await db.evidences.update(evidence.id, {
        syncStatus: 'error',
        lastError: String(error),
      })
      results.push('error')
    }
  }

  return results
}
