import Dexie, { type Table } from 'dexie'

export type SyncStatus = 'pending' | 'synced' | 'error'

export type Activity = {
  id: string
  operationId: string
  organizationId: string
  projectId?: string
  ptbaNodeId?: string
  title: string
  description: string
  activityDate: string
  clientCreatedAt: string
  deviceId: string
  latitude?: number
  longitude?: number
  gpsAccuracyM?: number
  syncStatus: SyncStatus
  lastError?: string
}

export type Evidence = {
  id: string
  operationId: string
  activityId: string
  organizationId: string
  fileName: string
  mimeType: string
  sizeBytes: number
  contentSha256: string
  blobBase64?: string
  capturedAt: string
  clientCreatedAt: string
  deviceId: string
  latitude?: number
  longitude?: number
  gpsAccuracyM?: number
  syncStatus: SyncStatus
  lastError?: string
}

class LocalDB extends Dexie {
  activities!: Table<Activity, string>
  evidences!: Table<Evidence, string>

  constructor() {
    super('FieldProofAI')
    this.version(1).stores({
      activities: 'id, operationId, syncStatus, activityDate',
    })
    this.version(2).stores({
      activities: 'id, operationId, syncStatus, activityDate',
      evidences: 'id, operationId, activityId, syncStatus, contentSha256',
    })
    this.version(3).stores({
      activities: 'id, operationId, syncStatus, activityDate, ptbaNodeId',
      evidences: 'id, operationId, activityId, syncStatus, contentSha256',
    })
  }
}

export const db = new LocalDB()
