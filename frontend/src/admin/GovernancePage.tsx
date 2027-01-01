import { useCallback, useEffect, useState } from 'react'
import { apiGet, apiGetBlob } from '../api'
import { IconCheckShield, IconDownload, IconLock } from '../components/Icons'

type Control = {
  key: string
  title: string
  status: 'ok' | 'warn' | 'info'
  detail: string
}

type PrivacyItem = {
  title: string
  text: string
}

type Posture = {
  environment: string
  app_version: string
  metrics: {
    evidences_total: number
    evidences_hashed: number
    evidences_validated: number
    evidences_duplicates: number
    hash_coverage_pct: number
    users_total: number
    users_verified: number
    audit_events_count: number
    procurement_total: number
    procurement_ano_pending: number
  }
  controls: Control[]
  privacy_commitments: PrivacyItem[]
}

type RbacRow = {
  resource: string
  org_admin: string
  director: string
  se_coord: string
  project_lead: string
  finance: string
  field_agent: string
  donor_readonly: string
}

type AuditItem = {
  id: string
  created_at: string
  action: string
  entity_type: string | null
  entity_id: string | null
  user_email: string
  user_name: string
  detail: Record<string, unknown>
}

const CONTROL_BADGE: Record<string, { label: string; cls: string }> = {
  ok: { label: 'Actif', cls: 'fp-badge--ok' },
  warn: { label: 'À vérifier', cls: 'fp-badge--warn' },
  info: { label: 'Info', cls: 'fp-badge--info' },
}

export default function GovernancePage() {
  const [posture, setPosture] = useState<Posture | null>(null)
  const [rbac, setRbac] = useState<RbacRow[]>([])
  const [legend, setLegend] = useState<Record<string, string>>({})
  const [logs, setLogs] = useState<AuditItem[]>([])
  const [actions, setActions] = useState<string[]>([])
  const [filterAction, setFilterAction] = useState('')
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [msg, setMsg] = useState('')

  const loadAudit = useCallback(async () => {
    const qs = new URLSearchParams()
    qs.set('limit', '150')
    if (filterAction) qs.set('action', filterAction)
    if (search.trim()) qs.set('q', search.trim())
    const res = (await apiGet(`/api/v1/governance/audit-log?${qs.toString()}`)) as {
      items: AuditItem[]
      available_actions: string[]
    }
    setLogs(res.items ?? [])
    setActions(res.available_actions ?? [])
  }, [filterAction, search])

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    setError('')
    void Promise.all([
      apiGet('/api/v1/governance/security-posture'),
      apiGet('/api/v1/governance/rbac-matrix'),
      loadAudit(),
    ])
      .then(([p, r]) => {
        if (cancelled) return
        setPosture(p as Posture)
        const rb = r as { items: RbacRow[]; legend: Record<string, string> }
        setRbac(rb.items ?? [])
        setLegend(rb.legend ?? {})
      })
      .catch((e: Error) => {
        if (!cancelled) setError(e.message)
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [loadAudit])

  async function onExportAudit() {
    setError('')
    try {
      const blob = await apiGetBlob('/api/v1/governance/audit-log/export')
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = 'fieldproof_audit_log.csv'
      a.click()
      URL.revokeObjectURL(url)
      setMsg("Journal d'audit exporté en CSV (export également journalisé).")
      await loadAudit()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    }
  }

  return (
    <>
      <section className="panel">
        <div className="row">
          <div>
            <small>CONFIANCE · SÉCURITÉ &amp; CONFORMITÉ</small>
            <h2>
              <IconCheckShield size={20} style={{ verticalAlign: '-3px', marginRight: 6, color: 'var(--leaf)' }} />
              Gouvernance, Sécurité &amp; Vie Privée
            </h2>
            <p className="muted" style={{ margin: 0 }}>
              Tableau de contrôle vérifiable pour la direction, les comités
              d&apos;audit, les autorités nationales et les bailleurs de fonds.
            </p>
          </div>
          {posture && (
            <span className="fp-badge fp-badge--info">
              Env : {posture.environment.toUpperCase()} · v{posture.app_version}
            </span>
          )}
        </div>

        {error && <p className="error">{error}</p>}
        {msg && <p className="message">{msg}</p>}

        {posture && (
          <>
            <div className="kpi-grid">
              <div className="kpi">
                <b>{posture.metrics.hash_coverage_pct}%</b>
                <small>Preuves scellées SHA-256</small>
              </div>
              <div className="kpi">
                <b>
                  {posture.metrics.evidences_validated}/{posture.metrics.evidences_total}
                </b>
                <small>Preuves validées</small>
              </div>
              <div className={`kpi ${posture.metrics.evidences_duplicates > 0 ? 'kpi--warn' : ''}`}>
                <b>{posture.metrics.evidences_duplicates}</b>
                <small>Doublons suspects</small>
              </div>
              <div className="kpi">
                <b>
                  {posture.metrics.users_verified}/{posture.metrics.users_total}
                </b>
                <small>Comptes vérifiés</small>
              </div>
              <div className="kpi kpi--accent">
                <b>{posture.metrics.audit_events_count}</b>
                <small>Événements d&apos;audit</small>
              </div>
              <div className={`kpi ${posture.metrics.procurement_ano_pending > 0 ? 'kpi--warn' : ''}`}>
                <b>{posture.metrics.procurement_ano_pending}</b>
                <small>ANO marchés en attente</small>
              </div>
            </div>

            <div className="fp-controls-grid">
              {posture.controls.map((c) => {
                const badge = CONTROL_BADGE[c.status] ?? CONTROL_BADGE.info
                return (
                  <div className="fp-control-card" key={c.key}>
                    <div className="fp-control-head">
                      <b>{c.title}</b>
                      <span className={`fp-badge ${badge.cls}`}>{badge.label}</span>
                    </div>
                    <p>{c.detail}</p>
                  </div>
                )
              })}
            </div>
          </>
        )}
      </section>

      {posture && (
        <section className="panel">
          <small>VIE PRIVÉE &amp; PROTECTION DES DONNÉES</small>
          <h2>
            <IconLock size={18} style={{ verticalAlign: '-2px', marginRight: 6, color: 'var(--slate-blue)' }} />
            Engagements de confidentialité &amp; souveraineté
          </h2>
          <div className="fp-privacy-grid">
            {posture.privacy_commitments.map((p) => (
              <div className="fp-privacy-card" key={p.title}>
                <b>{p.title}</b>
                <p>{p.text}</p>
              </div>
            ))}
          </div>
        </section>
      )}

      <section className="panel">
        <div className="row">
          <div>
            <small>JOURNAL D&apos;AUDIT IMMUABLE</small>
            <h2>Traçabilité des opérations ({logs.length})</h2>
          </div>
          <button type="button" onClick={() => void onExportAudit()}>
            <IconDownload size={15} /> Exporter le journal (CSV)
          </button>
        </div>

        <div className="fp-toolbar">
          <input
            type="search"
            className="fp-grow"
            placeholder="Filtrer par acteur, action, entité ou détail…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <select value={filterAction} onChange={(e) => setFilterAction(e.target.value)}>
            <option value="">Toutes les actions</option>
            {actions.map((a) => (
              <option key={a} value={a}>
                {a}
              </option>
            ))}
          </select>
        </div>

        {loading ? (
          <p className="muted loading-hint">Chargement du journal d&apos;audit…</p>
        ) : logs.length === 0 ? (
          <p className="muted">
            Aucun événement enregistré pour ce filtre. Les créations, revues de
            preuves, transitions de rapports, marchés et exports CSV apparaissent
            automatiquement ici.
          </p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Horodatage</th>
                  <th>Acteur</th>
                  <th>Action</th>
                  <th>Entité</th>
                  <th>Détails</th>
                </tr>
              </thead>
              <tbody>
                {logs.map((ev) => (
                  <tr key={ev.id}>
                    <td className="mono" style={{ whiteSpace: 'nowrap' }}>
                      {ev.created_at
                        ? new Date(ev.created_at).toLocaleString('fr-FR')
                        : '—'}
                    </td>
                    <td>
                      <div style={{ fontWeight: 600 }}>{ev.user_name}</div>
                      <small>{ev.user_email}</small>
                    </td>
                    <td>
                      <span className="fp-badge fp-badge--neutral mono">
                        {ev.action}
                      </span>
                    </td>
                    <td>
                      <div>{ev.entity_type ?? '—'}</div>
                      {ev.entity_id && (
                        <small className="mono">{ev.entity_id.slice(0, 8)}…</small>
                      )}
                    </td>
                    <td>
                      <pre className="fp-detail-pre">
                        {JSON.stringify(ev.detail, null, 0)}
                      </pre>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {rbac.length > 0 && (
        <section className="panel">
          <small>CONTRÔLE D&apos;ACCÈS RBAC</small>
          <h2>Matrice des habilitations par rôle</h2>
          <p className="muted" style={{ marginTop: 0 }}>
            {Object.entries(legend)
              .map(([k, v]) => `${k} = ${v}`)
              .join(' · ')}
          </p>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Ressource</th>
                  <th>Admin org</th>
                  <th>Direction</th>
                  <th>Coord. S&amp;E</th>
                  <th>Chef projet</th>
                  <th>Finance</th>
                  <th>Terrain</th>
                  <th>Bailleur</th>
                </tr>
              </thead>
              <tbody>
                {rbac.map((row) => (
                  <tr key={row.resource}>
                    <td style={{ fontWeight: 600 }}>{row.resource}</td>
                    <td><code className="mono">{row.org_admin}</code></td>
                    <td><code className="mono">{row.director}</code></td>
                    <td><code className="mono">{row.se_coord}</code></td>
                    <td><code className="mono">{row.project_lead}</code></td>
                    <td><code className="mono">{row.finance}</code></td>
                    <td><code className="mono">{row.field_agent}</code></td>
                    <td><code className="mono">{row.donor_readonly}</code></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </>
  )
}
