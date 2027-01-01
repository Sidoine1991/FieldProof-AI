/**
 * Mode Admin HQ. Called by App.tsx when mode === 'admin'.
 * No prior admin/ folder. Reads/writes /api/v1/admin/* JSON.
 * Plan: Espace Admin FieldProof + pipeline rapports/IA.
 */
import { useEffect, useState } from 'react'
import {
  apiDelete,
  apiGet,
  apiGetBlob,
  apiPatch,
  apiPost,
  fetchList,
} from '../api'

type AdminAppProps = { organizationId: string }

type AdminTab =
  | 'dashboard'
  | 'pilotage'
  | 'finance'
  | 'beneficiaries'
  | 'imports'
  | 'review'
  | 'indicators'
  | 'documents'
  | 'reports'
  | 'aiKeys'
  | 'alerts'
  | 'intelligence'

const TABS: { id: AdminTab; label: string }[] = [
  { id: 'dashboard', label: 'Tableau de bord' },
  { id: 'pilotage', label: 'Pilotage org' },
  { id: 'finance', label: 'Budget' },
  { id: 'beneficiaries', label: 'Bénéficiaires' },
  { id: 'imports', label: 'Imports' },
  { id: 'review', label: 'Revue preuves' },
  { id: 'indicators', label: 'Suivi indicateurs' },
  { id: 'documents', label: 'Documents' },
  { id: 'reports', label: 'Rapports' },
  { id: 'aiKeys', label: 'IA / Clés' },
  { id: 'alerts', label: 'Alertes' },
  { id: 'intelligence', label: 'Assistants IA' },
]

type Dashboard = {
  kpis: Record<string, number>
  alerts: { level: string; message: string }[]
  recent_activities: Record<string, unknown>[]
  recent_evidences?: {
    id: string
    file_name?: string
    review_status?: string
    activity_title?: string
    captured_at?: string
    latitude?: number
    longitude?: number
    has_file?: boolean
    preview_url?: string | null
  }[]
  charts?: {
    evidence_by_status: { status: string; count: number }[]
    indicators: {
      code?: string
      name?: string
      unit?: string
      target?: number
      actual?: number
      pct?: number | null
      status?: string
      rag?: string
    }[]
    activities_by_month?: { month: string; count: number }[]
    finance: {
      planned: number
      committed: number
      paid: number
      currency?: string
    }
  }
  scope?: {
    convention?: { code?: string; title?: string } | null
    project?: { code?: string; title?: string } | null
    note?: string
  }
}

function EvidenceThumb({
  previewUrl,
  label,
}: {
  previewUrl: string | null | undefined
  label: string
}) {
  const [src, setSrc] = useState<string | null>(null)

  useEffect(() => {
    if (!previewUrl) {
      setSrc(null)
      return
    }
    let revoked: string | null = null
    let cancelled = false
    void apiGetBlob(previewUrl)
      .then((blob) => {
        if (cancelled) return
        const url = URL.createObjectURL(blob)
        revoked = url
        setSrc(url)
      })
      .catch(() => {
        if (!cancelled) setSrc(null)
      })
    return () => {
      cancelled = true
      if (revoked) URL.revokeObjectURL(revoked)
    }
  }, [previewUrl])

  if (!src) {
    return (
      <div className="evidence-thumb evidence-thumb--empty" aria-hidden>
        <span>Sans fichier</span>
      </div>
    )
  }
  return <img className="evidence-thumb" src={src} alt={label} />
}

function DashboardPage() {
  // Retry UI for dashboard load failures (user: Failed to fetch tableau de bord).
  const [data, setData] = useState<Dashboard | null>(null)
  const [error, setError] = useState('')
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    let cancelled = false
    setError('')
    setData(null)
    void apiGet('/api/v1/admin/dashboard')
      .then((res) => {
        if (!cancelled) setData(res as Dashboard)
      })
      .catch((e: Error) => {
        if (!cancelled) setError(e.message)
      })
    return () => {
      cancelled = true
    }
  }, [reloadKey])

  if (error) {
    return (
      <div>
        <p className="error">{error}</p>
        <button
          type="button"
          className="secondary"
          onClick={() => setReloadKey((k) => k + 1)}
        >
          Réessayer
        </button>
      </div>
    )
  }
  if (!data) return <p className="muted">Chargement du tableau de bord…</p>

  const k = data.kpis
  const charts = data.charts
  const cards = [
    { label: 'Activités sync', value: k.activities },
    { label: 'Preuves totales', value: k.evidences_total },
    { label: 'En revue', value: k.evidences_pending_review },
    { label: 'Validées', value: k.evidences_validated },
    { label: 'Projets', value: k.projects },
    { label: 'Conventions', value: k.conventions },
    { label: 'PTBA', value: k.ptbas },
    { label: 'Indicateurs', value: k.indicators },
    { label: 'Rapports brouillon', value: k.reports_draft },
  ]

  const evidenceStatus = charts?.evidence_by_status ?? []
  const evidenceMax = Math.max(1, ...evidenceStatus.map((s) => s.count))
  const indicators = charts?.indicators ?? []
  const byMonth = charts?.activities_by_month ?? []
  const monthMax = Math.max(1, ...byMonth.map((m) => m.count))
  const finance = charts?.finance
  const financeCurrency = finance?.currency || 'EUR'
  const financeMax = Math.max(
    1,
    finance?.planned ?? 0,
    finance?.committed ?? 0,
    finance?.paid ?? 0,
  )
  const evidences = data.recent_evidences ?? []
  const scope = data.scope
  const ragClass = (rag?: string) =>
    rag === 'green'
      ? 'bar-fill--rag-green'
      : rag === 'amber'
        ? 'bar-fill--rag-amber'
        : rag === 'red'
          ? 'bar-fill--rag-red'
          : 'bar-fill--collected'

  return (
    <>
      <section className="panel">
        <small>ADMIN · PILOTAGE</small>
        <h2>Tableau de bord</h2>
        <p className="muted">
          Vue d&apos;ensemble : preuves, indicateurs et budget. Une preuve
          n&apos;est validée que par l&apos;équipe S&E.
        </p>
        {(scope?.convention || scope?.project) && (
          <p className="scope-line">
            {scope.convention
              ? `Convention ${scope.convention.code} — ${scope.convention.title}`
              : null}
            {scope.convention && scope.project ? ' · ' : null}
            {scope.project
              ? `Projet ${scope.project.code} — ${scope.project.title}`
              : null}
          </p>
        )}
        {scope?.note && <p className="muted">{scope.note}</p>}
        <div className="kpi-grid">
          {cards.map((c) => (
            <div key={c.label} className="kpi">
              <b>{c.value ?? 0}</b>
              <small>{c.label}</small>
            </div>
          ))}
        </div>
        {data.alerts.map((a, i) => (
          <p key={i} className={a.level === 'warn' ? 'message warn' : 'message'}>
            {a.message}
          </p>
        ))}
      </section>

      <section className="panel">
        <small>GRAPHIQUES</small>
        <h2>Preuves, indicateurs, activité et finance</h2>
        <div className="dash-charts">
          {evidenceStatus.length > 0 && (
            <div className="dash-chart">
              <h3>Preuves par statut</h3>
              <ul className="bar-list">
                {evidenceStatus.map((s) => (
                  <li key={s.status}>
                    <div className="bar-meta">
                      <span>{s.status}</span>
                      <b>{s.count}</b>
                    </div>
                    <div className="bar-track">
                      <div
                        className={`bar-fill bar-fill--${s.status}`}
                        style={{
                          width: `${Math.round((s.count / evidenceMax) * 100)}%`,
                        }}
                      />
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {indicators.length > 0 && (
            <div className="dash-chart">
              <h3>Indicateurs (réalisé / cible)</h3>
              <ul className="bar-list">
                {indicators.map((ind) => {
                  const pct = Math.min(120, Math.max(0, Number(ind.pct ?? 0)))
                  return (
                    <li key={String(ind.code)}>
                      <div className="bar-meta">
                        <span>
                          <span className={`rag-dot rag-dot--${ind.rag ?? 'grey'}`} />
                          {ind.code} · {ind.name}
                        </span>
                        <b>
                          {ind.actual ?? '—'}
                          {ind.target != null ? ` / ${ind.target}` : ''}
                          {ind.pct != null
                            ? ` (${Math.round(Number(ind.pct))} %)`
                            : ''}
                        </b>
                      </div>
                      <div className="bar-track">
                        <div
                          className={`bar-fill ${ragClass(ind.rag)}`}
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    </li>
                  )
                })}
              </ul>
            </div>
          )}

          {byMonth.length > 0 && (
            <div className="dash-chart">
              <h3>Activités par mois</h3>
              <ul className="bar-list">
                {byMonth.map((m) => (
                  <li key={m.month}>
                    <div className="bar-meta">
                      <span>{m.month}</span>
                      <b>{m.count}</b>
                    </div>
                    <div className="bar-track">
                      <div
                        className="bar-fill bar-fill--planned"
                        style={{
                          width: `${Math.round((m.count / monthMax) * 100)}%`,
                        }}
                      />
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="dash-chart">
            <h3>Finance (prévu → engagé → payé)</h3>
            {!finance ? (
              <p className="muted">Pas de budget.</p>
            ) : (
              <ul className="bar-list">
                {(
                  [
                    ['Prévu', finance.planned, 'bar-fill--planned'],
                    ['Engagé', finance.committed, 'bar-fill--committed'],
                    ['Payé', finance.paid, 'bar-fill--validated'],
                  ] as const
                ).map(([label, value, cls]) => (
                  <li key={label}>
                    <div className="bar-meta">
                      <span>{label}</span>
                      <b>
                        {Number(value).toLocaleString('fr-FR', {
                          maximumFractionDigits: 0,
                        })}{' '}
                        {financeCurrency}
                      </b>
                    </div>
                    <div className="bar-track">
                      <div
                        className={`bar-fill ${cls}`}
                        style={{
                          width: `${Math.round((Number(value) / financeMax) * 100)}%`,
                        }}
                      />
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </section>

      <section className="panel">
        <small>PREUVES TERRAIN</small>
        <h2>Photos et pièces récentes</h2>
        <p className="muted">
          Aperçu des preuves reçues après synchronisation. Seules les preuves
          validées comptent dans le réalisé officiel.
        </p>
        {evidences.length === 0 ? (
          <p className="muted">
            Aucune preuve pour l&apos;instant. Collectez depuis Terrain, puis
            synchronisez.
          </p>
        ) : (
          <div className="evidence-gallery">
            {evidences.map((ev) => (
              <article key={ev.id} className="evidence-card">
                <EvidenceThumb
                  previewUrl={ev.preview_url}
                  label={ev.file_name || 'preuve'}
                />
                <div className="evidence-card-body">
                  <b>{ev.file_name || 'Sans nom'}</b>
                  <small>{ev.activity_title || 'Activité —'}</small>
                  <small>
                    {ev.review_status}
                    {ev.latitude != null && ev.longitude != null
                      ? ` · GPS ${Number(ev.latitude).toFixed(3)}, ${Number(
                          ev.longitude,
                        ).toFixed(3)}`
                      : ''}
                  </small>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="panel">
        <small>ACTIVITÉS RÉCENTES (SERVEUR)</small>
        <h2>Dernières réalisations synchronisées</h2>
        {data.recent_activities.length === 0 ? (
          <p className="muted">Aucune activité synchronisée pour l&apos;instant.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Titre</th>
                  <th>Date</th>
                  <th>Revue</th>
                  <th>Sync</th>
                </tr>
              </thead>
              <tbody>
                {data.recent_activities.map((row) => (
                  <tr key={String(row.id)}>
                    <td>{String(row.title ?? '—')}</td>
                    <td>
                      {row.activity_date
                        ? new Date(String(row.activity_date)).toLocaleString('fr-FR')
                        : '—'}
                    </td>
                    <td>{String(row.review_status ?? '—')}</td>
                    <td>{String(row.sync_status ?? '—')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  )
}

const IFRIZ_IMPORT_SAMPLES: Record<string, string> = {
  convention: `[
  {
    "code": "CONV-IFRIZ-PADAAM-2026",
    "title": "Convention IFRIZ-Bénin — appui filière riz (forme PADAAM)",
    "currency": "XOF",
    "notes": "Canevas structurel IFRIZ/PADAAM (démo architecture)"
  }
]`,
  project: `[
  {
    "code": "PRJ-IFRIZ-PTBA-2026",
    "title": "PTBA IFRIZ-Bénin 2026 — gouvernance, productivité, relations d'affaires",
    "sector": "Agriculture — filière riz",
    "location_label": "Bénin (pôles rizicoles 4–7)",
    "description": "Aligné OS du PTBA IFRIZ-Bénin 2026"
  }
]`,
  framework: `[
  {
    "name": "Cadre de résultats IFRIZ-Bénin 2026 (forme PTBA)",
    "scope": "project",
    "vocabulary_json": "{\\"levels\\":[\\"impact\\",\\"outcome\\",\\"output\\",\\"activity\\"]}"
  }
]`,
  ptba: `[
  {
    "year": 2026,
    "title": "PTBA IFRIZ-Bénin 2026 (import canevas)",
    "total_budget": 81233000,
    "status": "draft",
    "nodes": [
      {
        "code": "OS2",
        "level_key": "os",
        "title": "Renforcer les capacités productives des familles professionnelles",
        "children": [
          {
            "code": "R2.2",
            "level_key": "result",
            "title": "Accès aux facteurs de production amélioré",
            "children": [
              {
                "code": "A2.1.3",
                "level_key": "action",
                "title": "Faciliter l'accès au conseil agricole",
                "children": [
                  {
                    "code": "ACT-2.1.3.1",
                    "level_key": "activity",
                    "title": "Accompagner le CCR-B — conseil agricole CEP",
                    "iov": "1500 producteurs renforcés",
                    "unit": "sessions",
                    "amount": 23400000,
                    "funding_source": "PADAAM / PTFs"
                  }
                ]
              }
            ]
          }
        ]
      }
    ]
  }
]`,
  indicators: `[
  {
    "framework_id": "REMPLACER_PAR_FRAMEWORK_ID",
    "code": "IND-PROD-FORMES",
    "name": "Nombre de producteurs/trices formé(e)s (conseil agricole / CEP)",
    "indicator_type": "quantitative",
    "unit": "personnes",
    "baseline_value": 0,
    "definition": "Agrégat type PADAAM — sans listes nominatives"
  }
]`,
}

function ImportsPage({ organizationId }: { organizationId: string }) {
  const [kind, setKind] = useState('convention')
  const [text, setText] = useState(IFRIZ_IMPORT_SAMPLES.convention)
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setBusy(true)
    setMessage('')
    try {
      let rows: Record<string, unknown>[] | undefined
      let csv_text: string | undefined
      let format = 'json'
      const trimmed = text.trim()
      if (trimmed.startsWith('[')) {
        rows = JSON.parse(trimmed) as Record<string, unknown>[]
      } else {
        format = 'csv'
        csv_text = trimmed
      }
      const res = (await apiPost(`/api/v1/admin/imports/${kind}`, {
        organization_id: organizationId,
        format,
        rows,
        csv_text,
      })) as { imported: number; note: string }
      setMessage(`${res.imported} importé(s). ${res.note}`)
    } catch (err) {
      setMessage((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="panel">
      <small>ADMIN · IMPORTS</small>
      <h2>Importer la structure du projet</h2>

      <div className="import-guide">
        <h3>Comment préparer un import ?</h3>
        <ol>
          <li>
            <b>Pas de PDF, Word ou Excel brut ici.</b> On importe la structure
            (convention, projet, cadre, PTBA, indicateurs), pas le fichier
            original du bailleur.
          </li>
          <li>
            À partir de votre document (ex. PTBA Excel IFRIZ), préparez un
            fichier <b>JSON ou CSV</b>. Un modèle se charge quand vous changez
            le type ci-dessous.
          </li>
          <li>
            Ordre utile : Convention → Projet → Cadre logique → Indicateurs →
            PTBA (avec les niveaux Objectif → Résultat → Action → Activité).
          </li>
          <li>
            N&apos;importez pas de listes nominatives ni de pièces
            d&apos;identité. Gardez seulement les lignes de plan utiles au
            suivi.
          </li>
          <li>
            Les photos arrivent par le mode Terrain (collecte puis sync), pas
            par cet écran.
          </li>
        </ol>
        <p className="muted">
          La démo contient déjà <code>CONV-IFRIZ-PADAAM-2026</code> et le PTBA
          2026. Utilisez cet écran pour ajouter d&apos;autres conventions ou
          projets.
        </p>
      </div>

      <form onSubmit={submit}>
        <label>
          Type
          <select
            value={kind}
            onChange={(e) => {
              const next = e.target.value
              setKind(next)
              if (IFRIZ_IMPORT_SAMPLES[next]) {
                setText(IFRIZ_IMPORT_SAMPLES[next])
              }
            }}
          >
            <option value="convention">Convention</option>
            <option value="project">Projet</option>
            <option value="framework">Cadre logique</option>
            <option value="ptba">PTBA</option>
            <option value="indicators">Indicateurs (framework_id requis)</option>
          </select>
        </label>
        <label>
          Payload JSON ou CSV
          <textarea
            rows={10}
            value={text}
            onChange={(e) => setText(e.target.value)}
            spellCheck={false}
          />
        </label>
        <button disabled={busy}>{busy ? 'Import…' : 'Importer'}</button>
      </form>
      {message && <p className="message">{message}</p>}
    </section>
  )
}

function ReviewPage() {
  const [items, setItems] = useState<Record<string, unknown>[]>([])
  const [filter, setFilter] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function load() {
    setError('')
    const path = filter
      ? `/api/v1/admin/evidences?status=${encodeURIComponent(filter)}`
      : '/api/v1/admin/evidences'
    try {
      const res = await fetchList(path)
      setItems(res.items)
    } catch (e) {
      setError((e as Error).message)
    }
  }

  useEffect(() => {
    void load()
  }, [filter])

  async function review(id: string, review_status: string) {
    setBusy(true)
    try {
      await apiPost(`/api/v1/admin/evidences/${id}/review`, {
        review_status,
        notes: 'Revue admin UI',
      })
      await load()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="panel">
      <small>ADMIN · REVUE S&E</small>
      <h2>Revue des preuves</h2>
      <p className="muted">
        Seules les preuves validées entrent dans le réalisé officiel et les
        rapports.
      </p>
      <label>
        Filtrer par statut
        <select value={filter} onChange={(e) => setFilter(e.target.value)}>
          <option value="">Tous</option>
          <option value="collected">Collectée</option>
          <option value="duplicate_suspect">Doublon possible</option>
          <option value="validated">Validée</option>
          <option value="rejected">Rejetée</option>
          <option value="needs_info">À compléter</option>
        </select>
      </label>
      {error && <p className="error">{error}</p>}
      {items.length === 0 ? (
        <p className="muted">Aucune preuve sur ce filtre.</p>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Fichier</th>
                <th>Activité</th>
                <th>Statut</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {items.map((ev) => (
                <tr key={String(ev.id)}>
                  <td>{String(ev.file_name ?? '—')}</td>
                  <td>{String(ev.activity_title ?? ev.activity_id ?? '—')}</td>
                  <td>{String(ev.review_status ?? '—')}</td>
                  <td className="actions">
                    <button
                      type="button"
                      className="secondary"
                      disabled={busy}
                      onClick={() => void review(String(ev.id), 'validated')}
                    >
                      Valider
                    </button>
                    <button
                      type="button"
                      className="secondary"
                      disabled={busy}
                      onClick={() => void review(String(ev.id), 'rejected')}
                    >
                      Rejeter
                    </button>
                    <button
                      type="button"
                      className="secondary"
                      disabled={busy}
                      onClick={() => void review(String(ev.id), 'needs_info')}
                    >
                      Info
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}

function IndicatorsPage({ organizationId }: { organizationId: string }) {
  const [items, setItems] = useState<Record<string, unknown>[]>([])
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const [period, setPeriod] = useState('2026-T1')
  const [editId, setEditId] = useState('')
  const [editActual, setEditActual] = useState('')

  async function refresh() {
    const res = await fetchList('/api/v1/admin/indicator-tracking')
    setItems(res.items)
  }

  useEffect(() => {
    void refresh().catch((e: Error) => setError(e.message))
  }, [])

  async function recompute() {
    setBusy(true)
    setError('')
    setMessage('')
    try {
      const res = (await apiPost('/api/v1/indicators/compute', {
        organization_id: organizationId,
        period_label: period,
      })) as { count: number; inputs?: Record<string, number> }
      setMessage(
        `${res.count} indicateur(s) recalculé(s) · présents=${res.inputs?.beneficiaries_reached ?? 0} · activités=${res.inputs?.activities_count ?? 0}`,
      )
      await refresh()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }

  async function saveActual(id: string) {
    const n = Number(editActual)
    if (Number.isNaN(n)) {
      setError('Valeur réalisé invalide.')
      return
    }
    setBusy(true)
    setError('')
    try {
      await apiPatch(`/api/v1/admin/indicators/${id}/actual`, {
        actual_value: n,
        period_label: period,
        notes: 'Correction admin',
      })
      setEditId('')
      setEditActual('')
      setMessage(`Réalisé mis à jour pour ${period}.`)
      await refresh()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="panel">
      <small>ADMIN · INDICATEURS</small>
      <h2>Suivi des indicateurs</h2>
      <p className="muted">
        Baseline, cible, réalisé et écart. Corrigez un réalisé mal saisi /
        importé via Modifier.
      </p>
      <div className="row form-row">
        <label>
          Période
          <input value={period} onChange={(e) => setPeriod(e.target.value)} />
        </label>
        <button type="button" disabled={busy} onClick={() => void recompute()}>
          Recalculer indicateurs
        </button>
      </div>
      {message && <p className="message">{message}</p>}
      {error && <p className="error">{error}</p>}
      {items.length === 0 && !error ? (
        <p className="muted">Aucun indicateur.</p>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Code</th>
                <th>Nom</th>
                <th>Baseline</th>
                <th>Cible</th>
                <th>Réalisé</th>
                <th>Écart</th>
                <th>%</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {items.map((row) => {
                const id = String(row.id)
                const editing = editId === id
                return (
                  <tr key={id}>
                    <td>{String(row.code ?? '—')}</td>
                    <td>{String(row.name ?? '—')}</td>
                    <td>{String(row.baseline_value ?? '—')}</td>
                    <td>{String(row.target_value ?? '—')}</td>
                    <td>
                      {editing ? (
                        <input
                          value={editActual}
                          onChange={(e) => setEditActual(e.target.value)}
                          style={{ width: '6rem' }}
                        />
                      ) : (
                        String(row.actual_value ?? '—')
                      )}
                    </td>
                    <td>{row.gap != null ? String(row.gap) : '—'}</td>
                    <td>
                      {row.achievement_pct != null
                        ? `${Number(row.achievement_pct).toFixed(0)}%`
                        : '—'}
                    </td>
                    <td>
                      {editing ? (
                        <div className="row actions">
                          <button
                            type="button"
                            disabled={busy}
                            onClick={() => void saveActual(id)}
                          >
                            Enregistrer
                          </button>
                          <button
                            type="button"
                            className="secondary"
                            onClick={() => {
                              setEditId('')
                              setEditActual('')
                            }}
                          >
                            Annuler
                          </button>
                        </div>
                      ) : (
                        <button
                          type="button"
                          className="secondary"
                          disabled={busy}
                          onClick={() => {
                            setEditId(id)
                            setEditActual(
                              row.actual_value != null
                                ? String(row.actual_value)
                                : '',
                            )
                          }}
                        >
                          Modifier
                        </button>
                      )}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}

function AdminDocumentsPage() {
  const [items, setItems] = useState<
    {
      slug: string
      title: string
      file_name: string
      download_path: string
    }[]
  >([])
  const [error, setError] = useState('')
  const [busySlug, setBusySlug] = useState('')

  useEffect(() => {
    void apiGet('/api/v1/org-documents')
      .then((res) => {
        const data = res as { items?: typeof items }
        setItems(data.items ?? [])
      })
      .catch((e: Error) => setError(e.message))
  }, [])

  async function download(slug: string, fileName: string, path: string) {
    setBusySlug(slug)
    setError('')
    try {
      const blob = await apiGetBlob(path)
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = fileName
      a.click()
      URL.revokeObjectURL(url)
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusySlug('')
    }
  }

  return (
    <section className="panel">
      <small>ADMIN · DOCUMENTS</small>
      <h2>Documents à télécharger</h2>
      <p className="muted">
        Pack projet PMSF (convention, PTBA, cadre logique, modèles). Aussi
        accessible en mode Terrain → onglet <b>Documents</b>.
      </p>
      {error && <p className="error">{error}</p>}
      {items.length === 0 && !error ? (
        <p className="muted">
          Aucun document pour cette organisation (pack PMSF uniquement).
        </p>
      ) : (
        <ul className="doc-list">
          {items.map((doc) => (
            <li key={doc.slug}>
              <div>
                <strong>{doc.title}</strong>
                <div className="muted">{doc.file_name}</div>
              </div>
              <button
                type="button"
                disabled={busySlug === doc.slug}
                onClick={() =>
                  void download(doc.slug, doc.file_name, doc.download_path)
                }
              >
                {busySlug === doc.slug ? 'Téléchargement…' : 'Télécharger'}
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

type AiProviderItem = {
  provider: string
  label: string
  hint?: string
  configured: boolean
  last4?: string | null
  validated_at?: string | null
  status: string
  byok?: boolean
}

function AiKeysPage() {
  const [items, setItems] = useState<AiProviderItem[]>([])
  const [activeProvider, setActiveProvider] = useState<string | null>(null)
  const [keySource, setKeySource] = useState<string>('none')
  const [serverFallback, setServerFallback] = useState<string | null>(null)
  const [note, setNote] = useState('')
  const [provider, setProvider] = useState('groq')
  const [apiKey, setApiKey] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)

  async function refresh() {
    const raw = (await apiGet('/api/v1/ai/providers')) as {
      items?: AiProviderItem[]
      active_provider?: string | null
      key_source?: string
      server_fallback_provider?: string | null
      note?: string
    }
    setItems((raw.items ?? []).filter((i) => i.provider !== 'freellm'))
    setActiveProvider(raw.active_provider ?? null)
    setKeySource(raw.key_source ?? 'none')
    setServerFallback(raw.server_fallback_provider ?? null)
    setNote(raw.note ?? '')
  }

  useEffect(() => {
    void refresh().catch((e) => setMessage((e as Error).message))
  }, [])

  async function validate() {
    if (!apiKey.trim()) {
      setMessage('Collez une clé API.')
      return
    }
    setBusy(true)
    setMessage('')
    try {
      const res = (await apiPost('/api/v1/ai/providers/validate', {
        provider,
        api_key: apiKey.trim(),
      })) as { provider: string; last4: string; status: string }
      setApiKey('')
      setMessage(
        `Clé ${res.provider} validée (…${res.last4}). Stockée chiffrée.`,
      )
      await refresh()
    } catch (e) {
      setMessage((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  async function revoke(p: string) {
    setBusy(true)
    setMessage('')
    try {
      await apiDelete(`/api/v1/ai/providers/${encodeURIComponent(p)}`)
      setMessage(`Clé ${p} révoquée.`)
      await refresh()
    } catch (e) {
      setMessage((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="panel">
      <small>ADMIN · IA</small>
      <h2>Clés API (BYOK)</h2>
      <p className="muted">
        Branchez votre clé Groq (recommandé), Anthropic (Claude) ou Google
        Gemini pour enrichir les rapports. La clé n&apos;est jamais stockée en
        clair ni dans le navigateur.
      </p>
      {note && <p className="muted">{note}</p>}
      {keySource === 'server_fallback' && serverFallback && (
        <p className="message">
          Démo : fallback serveur actif (<b>{serverFallback}</b>). En prod,
          chaque org utilisera sa propre clé BYOK.
        </p>
      )}
      {keySource === 'byok' && activeProvider && (
        <p className="message">
          Clé BYOK active pour les rapports : <b>{activeProvider}</b>
        </p>
      )}
      <div className="row form-row">
        <label>
          Provider
          <select
            value={provider}
            onChange={(e) => setProvider(e.target.value)}
          >
            <option value="groq">Groq</option>
            <option value="anthropic">Anthropic (Claude)</option>
            <option value="gemini">Google Gemini</option>
          </select>
        </label>
        <label style={{ flex: 1 }}>
          Clé API
          <input
            type="password"
            autoComplete="off"
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
            placeholder="Collez la clé puis Valider"
          />
        </label>
      </div>
      <div className="row actions">
        <button type="button" disabled={busy} onClick={() => void validate()}>
          Valider et enregistrer
        </button>
      </div>
      {message && <p className="message">{message}</p>}
      <div className="table-wrap" style={{ marginTop: '1rem' }}>
        <table>
          <thead>
            <tr>
              <th>Provider</th>
              <th>Statut</th>
              <th>last4</th>
              <th>Validée</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {items.map((it) => (
              <tr key={it.provider}>
                <td>
                  {it.label}
                  {it.hint ? (
                    <div className="muted">
                      <small>{it.hint}</small>
                    </div>
                  ) : null}
                </td>
                <td>{it.configured ? 'valide' : 'absente'}</td>
                <td>{it.configured ? `…${it.last4 ?? ''}` : '—'}</td>
                <td>
                  {it.validated_at
                    ? String(it.validated_at).slice(0, 19)
                    : '—'}
                </td>
                <td>
                  {it.configured ? (
                    <button
                      type="button"
                      className="secondary"
                      disabled={busy}
                      onClick={() => void revoke(it.provider)}
                    >
                      Supprimer
                    </button>
                  ) : null}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}

type ReportChart = {
  id: string
  title: string
  type: string
  labels: string[]
  series: { name: string; values: number[] }[]
}

function ReportCharts({ charts }: { charts: ReportChart[] }) {
  if (!charts.length) return null
  return (
    <div className="dash-charts" style={{ marginTop: '1rem' }}>
      {charts.map((chart) => {
        const allValues = chart.series.flatMap((s) => s.values)
        const max = Math.max(1, ...allValues)
        const primary = chart.series[0]
        return (
          <div key={chart.id} className="dash-chart">
            <h3>{chart.title}</h3>
            {chart.series.length <= 1 || chart.id === 'finance_execution' ? (
              <ul className="bar-list">
                {(chart.labels ?? []).map((label, i) => {
                  const value = Number(primary?.values?.[i] ?? 0)
                  return (
                    <li key={`${chart.id}-${label}`}>
                      <div className="bar-meta">
                        <span>{label}</span>
                        <b>
                          {value.toLocaleString('fr-FR', {
                            maximumFractionDigits: 1,
                          })}
                          {primary?.name && chart.id === 'finance_execution'
                            ? ` ${primary.name}`
                            : ''}
                        </b>
                      </div>
                      <div className="bar-track">
                        <div
                          className="bar-fill bar-fill--planned"
                          style={{
                            width: `${Math.round((value / max) * 100)}%`,
                          }}
                        />
                      </div>
                    </li>
                  )
                })}
              </ul>
            ) : (
              <ul className="bar-list">
                {chart.series.map((s) => {
                  const last = Number(s.values[s.values.length - 1] ?? 0)
                  return (
                    <li key={`${chart.id}-${s.name}`}>
                      <div className="bar-meta">
                        <span>
                          {s.name}
                          {chart.labels?.length
                            ? ` · ${chart.labels.join(' → ')}`
                            : ''}
                        </span>
                        <b>
                          {s.values
                            .map((v) =>
                              Number(v).toLocaleString('fr-FR', {
                                maximumFractionDigits: 0,
                              }),
                            )
                            .join(' / ')}
                        </b>
                      </div>
                      <div className="bar-track">
                        <div
                          className="bar-fill bar-fill--validated"
                          style={{
                            width: `${Math.round((last / max) * 100)}%`,
                          }}
                        />
                      </div>
                    </li>
                  )
                })}
              </ul>
            )}
          </div>
        )
      })}
    </div>
  )
}

function ReportsPage({ organizationId }: { organizationId: string }) {
  const [period, setPeriod] = useState('2026-T1')
  const [reportType, setReportType] = useState('quarterly')
  const [conventionId, setConventionId] = useState('')
  const [projectId, setProjectId] = useState('')
  const [conventions, setConventions] = useState<Record<string, unknown>[]>([])
  const [projects, setProjects] = useState<Record<string, unknown>[]>([])
  const [message, setMessage] = useState('')
  const [payload, setPayload] = useState<Record<string, unknown> | null>(null)
  const [reportId, setReportId] = useState('')
  const [list, setList] = useState<Record<string, unknown>[]>([])
  const [busy, setBusy] = useState(false)
  const [hasLlmKey, setHasLlmKey] = useState<boolean | null>(null)
  const [activeProvider, setActiveProvider] = useState<string | null>(null)
  const [keySource, setKeySource] = useState<string>('none')

  async function refreshList() {
    const res = await fetchList(
      `/api/v1/reports?organization_id=${organizationId}`,
    )
    setList(res.items)
  }

  useEffect(() => {
    void refreshList().catch(() => undefined)
    void fetchList(
      `/api/v1/conventions?organization_id=${encodeURIComponent(organizationId)}`,
    )
      .then((r) => setConventions(r.items))
      .catch(() => undefined)
    void fetchList(
      `/api/v1/projects?organization_id=${encodeURIComponent(organizationId)}`,
    )
      .then((r) => setProjects(r.items))
      .catch(() => undefined)
    void apiGet('/api/v1/ai/providers')
      .then((raw) => {
        const res = raw as {
          items?: { configured?: boolean; byok?: boolean }[]
          active_provider?: string | null
          key_source?: string
        }
        const byok = (res.items ?? []).some((i) => i.byok && i.configured)
        const source = res.key_source ?? 'none'
        setKeySource(source)
        setHasLlmKey(byok || source === 'server_fallback' || !!res.active_provider)
        setActiveProvider(res.active_provider ?? null)
      })
      .catch(() => setHasLlmKey(false))
  }, [organizationId])

  const projectsFiltered = conventionId
    ? projects.filter((p) => String(p.convention_id ?? '') === conventionId)
    : projects

  async function generate() {
    setBusy(true)
    setMessage('')
    try {
      const res = (await apiPost('/api/v1/admin/reports/generate', {
        organization_id: organizationId,
        report_type: reportType,
        period_label: period,
        run_ai: true,
        convention_id: conventionId || null,
        project_id: projectId || null,
      })) as { id: string; title: string; payload: Record<string, unknown> }
      setReportId(res.id)
      setPayload(res.payload)
      setMessage(`Brouillon créé : ${res.title}`)
      await refreshList()
    } catch (e) {
      setMessage((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  async function enrich() {
    if (!reportId) {
      setMessage('Générez d’abord un rapport.')
      return
    }
    setBusy(true)
    try {
      const res = (await apiPost(
        `/api/v1/admin/reports/${reportId}/ai-enrich`,
        {},
      )) as { payload: Record<string, unknown> }
      setPayload(res.payload)
      setMessage(
        hasLlmKey
          ? `Enrichissement LLM (${activeProvider ?? 'clé'}) + graphiques.`
          : 'Enrichissement heuristique (ajoutez une clé dans IA / Clés pour le LLM).',
      )
    } catch (e) {
      setMessage((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  async function transition(toStatus: string) {
    if (!reportId) {
      setMessage('Sélectionnez ou générez un rapport.')
      return
    }
    setBusy(true)
    try {
      const res = (await apiPost(`/api/v1/reports/${reportId}/transition`, {
        to_status: toStatus,
        notes: `Transition UI → ${toStatus}`,
      })) as { from_status: string; to_status: string }
      setMessage(`Workflow : ${res.from_status} → ${res.to_status}`)
      await refreshList()
    } catch (e) {
      setMessage((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  const sections =
    (payload?.sections as {
      title: string
      body: string
      citation_ids?: string[]
    }[]) ?? []
  const citations =
    (payload?.citations as {
      cite_id: string
      kind: string
      ref_id: string
      label: string
      claim: string
    }[]) ?? []
  const charts = (payload?.charts as ReportChart[] | undefined) ?? []

  return (
    <>
      <section className="panel">
        <small>ADMIN · RAPPORTS</small>
        <h2>Préparer un rapport</h2>
        <p className="muted">
          À partir des preuves validées, FieldProof propose un brouillon avec
          citations. Choisissez la convention ou le projet concernés. Une
          personne doit relire avant publication.
        </p>
        {hasLlmKey === false && (
          <p className="message warn">
            Aucune clé LLM (BYOK ni fallback serveur). Synthèse heuristique ;
            graphiques toujours disponibles. Onglet <b>IA / Clés</b> pour une
            clé perso.
          </p>
        )}
        {hasLlmKey === true && (
          <p className="message">
            LLM{' '}
            {keySource === 'server_fallback'
              ? `démo (${activeProvider ?? 'fallback'})`
              : `BYOK${activeProvider ? ` (${activeProvider})` : ''}`}{' '}
            — enrichissement narratif + graphiques indicateurs / finance.
          </p>
        )}
        <div className="row form-row">
          <label>
            Type
            <select
              value={reportType}
              onChange={(e) => setReportType(e.target.value)}
            >
              <option value="activity">Activité</option>
              <option value="quarterly">Trimestriel</option>
              <option value="annual">Annuel</option>
              <option value="convention">Convention</option>
            </select>
          </label>
          <label>
            Période
            <input value={period} onChange={(e) => setPeriod(e.target.value)} />
          </label>
        </div>
        <div className="row form-row">
          <label>
            Convention
            <select
              value={conventionId}
              onChange={(e) => {
                setConventionId(e.target.value)
                setProjectId('')
              }}
            >
              <option value="">Toutes</option>
              {conventions.map((c) => (
                <option key={String(c.id)} value={String(c.id)}>
                  {String(c.code)} — {String(c.title)}
                </option>
              ))}
            </select>
          </label>
          <label>
            Projet affecté
            <select
              value={projectId}
              onChange={(e) => setProjectId(e.target.value)}
            >
              <option value="">Tous / liés à la convention</option>
              {projectsFiltered.map((p) => (
                <option key={String(p.id)} value={String(p.id)}>
                  {String(p.code)} — {String(p.title)}
                </option>
              ))}
            </select>
          </label>
        </div>
        <div className="row actions">
          <button type="button" disabled={busy} onClick={() => void generate()}>
            Générer un brouillon
          </button>
          <button
            type="button"
            className="secondary"
            disabled={busy || !reportId}
            onClick={() => void enrich()}
          >
            Relancer l&apos;aide IA
          </button>
          <button
            type="button"
            className="secondary"
            disabled={busy || !reportId}
            onClick={() => void transition('in_review')}
          >
            Soumettre revue
          </button>
          <button
            type="button"
            className="secondary"
            disabled={busy || !reportId}
            onClick={() => void transition('approved')}
          >
            Approuver
          </button>
          <button
            type="button"
            className="secondary"
            disabled={busy || !reportId}
            onClick={() => void transition('published')}
          >
            Publier
          </button>
        </div>
        {message && <p className="message">{message}</p>}
        {payload && (
          <div className="ai-box">
            <small>
              Mode IA : {String(payload.ai_mode ?? '—')}
              {payload.ai_provider
                ? ` (${String(payload.ai_provider)})`
                : ''}{' '}
              · tags :{' '}
              {Array.isArray(payload.ai_tags)
                ? (payload.ai_tags as string[]).join(', ')
                : '—'}{' '}
              · citations : {citations.length}
            </small>
            <p>{String(payload.ai_summary ?? '')}</p>
            <ReportCharts charts={charts} />
            {sections.map((s) => (
              <article key={s.title}>
                <b>{s.title}</b>
                {s.citation_ids && s.citation_ids.length > 0 && (
                  <small className="muted">
                    {' '}
                    refs {s.citation_ids.join(', ')}
                  </small>
                )}
                <pre className="section-body">{s.body}</pre>
              </article>
            ))}
            {citations.length > 0 && (
              <div className="citations-box">
                <b>Sources citées</b>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Cite</th>
                        <th>Type</th>
                        <th>Libellé</th>
                        <th>ref_id</th>
                        <th>Affirmation</th>
                      </tr>
                    </thead>
                    <tbody>
                      {citations.map((c) => (
                        <tr key={c.cite_id}>
                          <td>{c.cite_id}</td>
                          <td>{c.kind}</td>
                          <td>{c.label}</td>
                          <td>
                            <code>{c.ref_id}</code>
                          </td>
                          <td>{c.claim}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        )}
      </section>
      <section className="panel">
        <small>SUIVI</small>
        <h2>Rapports et statuts</h2>
        <p className="muted">
          Parcours : brouillon → en revue → approuvé → publié.
        </p>
        {list.length === 0 ? (
          <p className="muted">Aucun rapport.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Type</th>
                  <th>Période</th>
                  <th>Titre</th>
                  <th>Statut</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {list.map((r) => (
                  <tr key={String(r.id)}>
                    <td>{String(r.report_type)}</td>
                    <td>{String(r.period_label)}</td>
                    <td>{String(r.title)}</td>
                    <td>{String(r.status)}</td>
                    <td>
                      <div className="row actions">
                        <button
                          type="button"
                          className="secondary"
                          onClick={() => {
                            setReportId(String(r.id))
                            setMessage(
                              `Rapport sélectionné : ${String(r.title)}`,
                            )
                          }}
                        >
                          Sélectionner
                        </button>
                        <button
                          type="button"
                          className="secondary"
                          disabled={busy}
                          onClick={() => {
                            if (
                              !window.confirm(
                                `Supprimer le rapport « ${String(r.title)} » ?`,
                              )
                            ) {
                              return
                            }
                            void (async () => {
                              setBusy(true)
                              try {
                                await apiDelete(`/api/v1/reports/${String(r.id)}`)
                                if (reportId === String(r.id)) {
                                  setReportId('')
                                  setPayload(null)
                                }
                                setMessage('Rapport supprimé.')
                                await refreshList()
                              } catch (e) {
                                setMessage((e as Error).message)
                              } finally {
                                setBusy(false)
                              }
                            })()
                          }}
                        >
                          Supprimer
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  )
}

const Q_LABELS: Record<string, string> = {
  q1_projects_funding: '1. Quels projets / financements ?',
  q2_planned: '2. Qu’avons-nous planifié ?',
  q3_realized: '3. Qu’avons-nous réalisé ?',
  q4_budget_execution: '4. Exécution budgétaire ?',
  q5_verified_evidence: '5. Preuves vérifiées ?',
  q6_results: '6. Résultats / physique ?',
  q7_risks: '7. Risques / alertes ?',
  q8_decisions_now: '8. Décisions maintenant ?',
}

function PilotagePage({ organizationId }: { organizationId: string }) {
  const [intel, setIntel] = useState<Record<string, unknown> | null>(null)
  const [deliverables, setDeliverables] = useState<Record<string, unknown>[]>(
    [],
  )
  const [feedback, setFeedback] = useState<Record<string, unknown>[]>([])
  const [checklist, setChecklist] = useState<Record<string, unknown> | null>(
    null,
  )
  const [selectedDeliv, setSelectedDeliv] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [hasLoaded, setHasLoaded] = useState(false)
  const [checklistLoading, setChecklistLoading] = useState(false)
  const [fbMessage, setFbMessage] = useState('')
  const [fbLocality, setFbLocality] = useState('')

  async function load() {
    const [i, d, f] = await Promise.all([
      apiGet('/api/v1/organization-intelligence'),
      fetchList('/api/v1/donor-deliverables'),
      fetchList('/api/v1/community-feedback'),
    ])
    setIntel(i as Record<string, unknown>)
    setDeliverables(d.items)
    setFeedback(f.items)
    if (d.items.length && !selectedDeliv) {
      setSelectedDeliv(String(d.items[0].id))
    }
    setHasLoaded(true)
  }

  useEffect(() => {
    void load().catch((e: Error) => {
      setError(e.message)
      setHasLoaded(true)
    })
  }, [])

  useEffect(() => {
    if (!selectedDeliv) {
      setChecklist(null)
      setChecklistLoading(false)
      return
    }
    let cancelled = false
    setChecklist(null)
    setChecklistLoading(true)
    void apiGet(`/api/v1/donor-deliverables/${selectedDeliv}/checklist`)
      .then((res) => {
        if (!cancelled) setChecklist(res as Record<string, unknown>)
      })
      .catch((e: Error) => {
        if (!cancelled) setError(e.message)
      })
      .finally(() => {
        if (!cancelled) setChecklistLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [selectedDeliv])

  async function setDeliverableStatus(id: string, status: string) {
    setBusy(true)
    setError('')
    try {
      await apiPatch(`/api/v1/donor-deliverables/${id}`, { status })
      await load()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }

  async function setFeedbackStatus(id: string, status: string) {
    setBusy(true)
    setError('')
    try {
      await apiPatch(`/api/v1/community-feedback/${id}`, { status })
      await load()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }

  async function addFeedback() {
    if (!fbMessage.trim()) return
    setBusy(true)
    setError('')
    try {
      await apiPost('/api/v1/community-feedback', {
        organization_id: organizationId,
        locality: fbLocality || null,
        channel: 'admin',
        category: 'general',
        sentiment: 'neutral',
        message: fbMessage.trim(),
        status: 'open',
      })
      setFbMessage('')
      setFbLocality('')
      await load()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }

  const questions = (intel?.questions ?? {}) as Record<
    string,
    { summary?: string }
  >
  const decisions =
    (
      questions.q8_decisions_now as
        | { recommended_actions?: string[] }
        | undefined
    )?.recommended_actions ?? []

  return (
    <>
      <section className="panel">
        <small>ADMIN · PILOTAGE</small>
        <h2>Vue organisation</h2>
        <p className="muted">
          Huit questions pour situer le projet : avance, preuves, budget,
          risques. Synthèse indicative — à confirmer avec l&apos;équipe.
        </p>
        {error && <p className="error">{error}</p>}
        {!intel ? (
          <p className="muted">Chargement…</p>
        ) : (
          <div className="kpi-grid">
            {Object.keys(Q_LABELS).map((key) => (
              <div key={key} className="kpi" style={{ textAlign: 'left' }}>
                <small>{Q_LABELS[key]}</small>
                <b style={{ fontSize: '0.95rem', fontWeight: 600 }}>
                  {questions[key]?.summary ?? '—'}
                </b>
              </div>
            ))}
          </div>
        )}
        {typeof intel?.disclaimer === 'string' && intel.disclaimer !== '' ? (
          <p className="muted" style={{ marginTop: '0.75rem' }}>
            {intel.disclaimer}
          </p>
        ) : null}
        {decisions.length > 0 && (
          <ul>
            {decisions.map((d) => (
              <li key={d}>{d}</li>
            ))}
          </ul>
        )}
      </section>

      <section className="panel">
        <small>REPORTING BAILLEUR</small>
        <h2>Calendrier des livrables</h2>
        {!hasLoaded ? (
          <p className="muted loading-hint" aria-live="polite">
            Chargement des livrables…
          </p>
        ) : deliverables.length === 0 ? (
          <p className="muted">
            Aucun livrable bailleur pour l&apos;instant.
          </p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Échéance</th>
                  <th>Titre</th>
                  <th>Pièces</th>
                  <th>Statut</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {deliverables.map((row) => (
                  <tr
                    key={String(row.id)}
                    style={
                      selectedDeliv === String(row.id)
                        ? { background: 'rgba(0,0,0,0.04)' }
                        : undefined
                    }
                  >
                    <td>
                      {row.due_date
                        ? new Date(String(row.due_date)).toLocaleDateString(
                            'fr-FR',
                          )
                        : '—'}
                    </td>
                    <td>
                      <b>{String(row.title)}</b>
                      <br />
                      <small className="muted">
                        {String(row.donor_label ?? '')} ·{' '}
                        {String(row.report_type ?? '')}
                      </small>
                    </td>
                    <td>
                      {Number(row.checklist_missing ?? 0) > 0
                        ? `${row.checklist_missing} manquante(s)`
                        : row.checklist_ready
                          ? 'Prêt'
                          : `${row.checklist_count ?? 0} pièce(s)`}
                    </td>
                    <td>{String(row.status)}</td>
                    <td>
                      <button
                        type="button"
                        className="secondary"
                        disabled={busy}
                        onClick={() => setSelectedDeliv(String(row.id))}
                      >
                        Checklist
                      </button>{' '}
                      {String(row.status) !== 'accepted' && (
                        <button
                          type="button"
                          className="secondary"
                          disabled={busy}
                          onClick={() =>
                            void setDeliverableStatus(
                              String(row.id),
                              'submitted',
                            )
                          }
                        >
                          Marquer soumis
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {checklistLoading && (
          <p
            className="muted loading-hint"
            style={{ marginTop: '1rem' }}
            aria-live="polite"
            role="status"
          >
            Chargement de la checklist…
          </p>
        )}
        {checklist && !checklistLoading && (
          <div style={{ marginTop: '1rem' }}>
            <h3 style={{ fontSize: '1rem' }}>
              Checklist —{' '}
              {String(
                (checklist.deliverable as Record<string, unknown> | undefined)
                  ?.title ?? '',
              )}
            </h3>
            <p className="muted">
              {typeof checklist.disclaimer === 'string'
                ? checklist.disclaimer
                : null}
            </p>
            <ul>
              {(
                (checklist.items as
                  | {
                      id: string
                      label: string
                      met: boolean
                      actual_count: number
                      min_count: number
                    }[]
                  | undefined) ?? []
              ).map((it) => (
                <li key={it.id}>
                  {it.met ? '✓' : '○'} {it.label} ({it.actual_count}/
                  {it.min_count})
                </li>
              ))}
            </ul>
            {checklist.ready ? (
              <p className="message">Checklist complète (indicative).</p>
            ) : (
              <p className="message warn">
                {String(checklist.missing_count ?? 0)} pièce(s) manquante(s).
              </p>
            )}
          </div>
        )}
      </section>

      <section className="panel">
        <small>RETOURS</small>
        <h2>Retours communautaires</h2>
        <div className="form-grid" style={{ marginBottom: '1rem' }}>
          <label>
            Localité
            <input
              value={fbLocality}
              onChange={(e) => setFbLocality(e.target.value)}
              placeholder="Commune / quartier"
            />
          </label>
          <label>
            Message
            <input
              value={fbMessage}
              onChange={(e) => setFbMessage(e.target.value)}
              placeholder="Retour terrain…"
            />
          </label>
          <button type="button" disabled={busy} onClick={() => void addFeedback()}>
            Enregistrer
          </button>
        </div>
        {!hasLoaded ? (
          <p className="muted loading-hint" aria-live="polite">
            Chargement des retours…
          </p>
        ) : feedback.length === 0 ? (
          <p className="muted">Aucun feedback enregistré.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Localité</th>
                  <th>Message</th>
                  <th>Sentiment</th>
                  <th>Statut</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {feedback.map((row) => (
                  <tr key={String(row.id)}>
                    <td>{String(row.locality ?? '—')}</td>
                    <td>{String(row.message)}</td>
                    <td>{String(row.sentiment ?? '—')}</td>
                    <td>{String(row.status)}</td>
                    <td>
                      {String(row.status) === 'open' && (
                        <button
                          type="button"
                          className="secondary"
                          disabled={busy}
                          onClick={() =>
                            void setFeedbackStatus(
                              String(row.id),
                              'in_progress',
                            )
                          }
                        >
                          Prendre en charge
                        </button>
                      )}
                      {String(row.status) === 'in_progress' && (
                        <button
                          type="button"
                          className="secondary"
                          disabled={busy}
                          onClick={() =>
                            void setFeedbackStatus(String(row.id), 'resolved')
                          }
                        >
                          Résoudre
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  )
}

function AlertsPage() {
  const [items, setItems] = useState<Record<string, unknown>[]>([])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function load() {
    const res = await fetchList('/api/v1/alerts')
    setItems(res.items)
  }

  useEffect(() => {
    void load().catch((e: Error) => setError(e.message))
  }, [])

  async function scan() {
    setBusy(true)
    setError('')
    try {
      await apiPost('/api/v1/alerts/scan', {})
      await load()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }

  async function ack(id: string, status: string) {
    setBusy(true)
    try {
      await apiPost(`/api/v1/alerts/${id}/ack`, { status })
      await load()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="panel">
      <small>ADMIN · ALERTES</small>
      <h2>Alertes</h2>
      <p className="muted">
        Repérage automatique de points à surveiller : preuves en attente,
        budget, indicateurs, brouillons de rapports.
      </p>
      <button type="button" disabled={busy} onClick={() => void scan()}>
        Lancer un scan
      </button>
      {error && <p className="error">{error}</p>}
      {items.length === 0 ? (
        <p className="muted">Aucune alerte — lancez un scan.</p>
      ) : (
        <div className="table-wrap" style={{ marginTop: '1rem' }}>
          <table>
            <thead>
              <tr>
                <th>Sévérité</th>
                <th>Catégorie</th>
                <th>Titre</th>
                <th>Statut</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {items.map((a) => (
                <tr key={String(a.id)}>
                  <td>{String(a.severity)}</td>
                  <td>{String(a.category)}</td>
                  <td>
                    <b>{String(a.title)}</b>
                    <br />
                    <small className="muted">{String(a.message)}</small>
                  </td>
                  <td>{String(a.status)}</td>
                  <td>
                    {String(a.status) !== 'closed' && (
                      <>
                        <button
                          type="button"
                          className="secondary"
                          disabled={busy}
                          onClick={() => void ack(String(a.id), 'acknowledged')}
                        >
                          Ack
                        </button>{' '}
                        <button
                          type="button"
                          className="secondary"
                          disabled={busy}
                          onClick={() => void ack(String(a.id), 'closed')}
                        >
                          Clore
                        </button>
                      </>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}

function IntelligencePage({ organizationId }: { organizationId: string }) {
  const [assistantsList, setAssistantsList] = useState<
    { key: string; label: string }[]
  >([])
  const [selected, setSelected] = useState('project_analyst')
  const [period, setPeriod] = useState('2026-T1')
  const [query, setQuery] = useState('')
  const [conventionId, setConventionId] = useState('')
  const [projectId, setProjectId] = useState('')
  const [conventions, setConventions] = useState<Record<string, unknown>[]>([])
  const [projects, setProjects] = useState<Record<string, unknown>[]>([])
  const [result, setResult] = useState<Record<string, unknown> | null>(null)
  const [runs, setRuns] = useState<Record<string, unknown>[]>([])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    void apiGet('/api/v1/ai/assistants')
      .then((res) => {
        const items = (res as { items: { key: string; label: string }[] }).items
        setAssistantsList(items)
        if (items[0]) setSelected(items[0].key)
      })
      .catch((e: Error) => setError(e.message))
    void fetchList('/api/v1/ai/runs')
      .then((r) => setRuns(r.items))
      .catch(() => undefined)
    void fetchList(
      `/api/v1/conventions?organization_id=${encodeURIComponent(organizationId)}`,
    )
      .then((r) => setConventions(r.items))
      .catch(() => undefined)
    void fetchList(
      `/api/v1/projects?organization_id=${encodeURIComponent(organizationId)}`,
    )
      .then((r) => setProjects(r.items))
      .catch(() => undefined)
  }, [organizationId])

  const projectsFiltered = conventionId
    ? projects.filter((p) => String(p.convention_id ?? '') === conventionId)
    : projects

  async function run() {
    setBusy(true)
    setError('')
    try {
      const res = (await apiPost(`/api/v1/ai/assistants/${selected}/run`, {
        organization_id: organizationId,
        period_label: period,
        query: query || null,
        convention_id: conventionId || null,
        project_id: projectId || null,
      })) as Record<string, unknown>
      setResult(res)
      const list = await fetchList('/api/v1/ai/runs')
      setRuns(list.items)
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <section className="panel">
        <small>ADMIN · ASSISTANTS</small>
        <h2>Assistants IA</h2>
        <p className="muted">
          Choisissez la <b>convention</b> et le <b>projet</b> concernés. Chaque
          réponse indique ses sources et son niveau de confiance — à vérifier
          avant d&apos;agir.
        </p>
        <div className="row form-row">
          <label>
            Assistant
            <select
              value={selected}
              onChange={(e) => setSelected(e.target.value)}
            >
              {assistantsList.map((a) => (
                <option key={a.key} value={a.key}>
                  {a.label}
                </option>
              ))}
            </select>
          </label>
          <label>
            Période
            <input value={period} onChange={(e) => setPeriod(e.target.value)} />
          </label>
        </div>
        <div className="row form-row">
          <label>
            Convention
            <select
              value={conventionId}
              onChange={(e) => {
                setConventionId(e.target.value)
                setProjectId('')
              }}
            >
              <option value="">Toutes</option>
              {conventions.map((c) => (
                <option key={String(c.id)} value={String(c.id)}>
                  {String(c.code)} — {String(c.title)}
                </option>
              ))}
            </select>
          </label>
          <label>
            Projet affecté
            <select
              value={projectId}
              onChange={(e) => setProjectId(e.target.value)}
            >
              <option value="">Tous / liés à la convention</option>
              {projectsFiltered.map((p) => (
                <option key={String(p.id)} value={String(p.id)}>
                  {String(p.code)} — {String(p.title)}
                </option>
              ))}
            </select>
          </label>
        </div>
        <label>
          Question (optionnel)
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Ex. Où en est l'exécution ?"
          />
        </label>
        <button type="button" disabled={busy} onClick={() => void run()}>
          Exécuter
        </button>
        {error && <p className="error">{error}</p>}
        {result && (
          <div className="ai-box" style={{ marginTop: '1rem' }}>
            <small>
              {String(result.assistant_label)} · confiance{' '}
              {String(result.confidence)} · mode {String(result.mode)}
              {result.ai_provider
                ? ` · provider ${String(result.ai_provider)}`
                : ''}
            </small>
            {String(result.mode) === 'llm' ? (
              <p className="message">
                Enrichissement LLM confirmé
                {result.ai_provider
                  ? ` via ${String(result.ai_provider)}`
                  : ''}
                . Les chiffres restent issus de la base ; le narratif est
                proposé par le modèle.
              </p>
            ) : (
              <p className="message warn">
                Mode heuristique : pas d&apos;appel LLM réussi (clé absente ou
                provider en échec). Synthèse calculée localement à partir des
                agrégats.
              </p>
            )}
            {(conventionId || projectId) && (
              <p className="scope-line">
                Filtre :{conventionId ? ' convention sélectionnée' : ''}
                {projectId ? ' · projet affecté' : ''}
              </p>
            )}
            <p style={{ whiteSpace: 'pre-wrap' }}>{String(result.answer)}</p>
            <small>
              Sources :{' '}
              {Array.isArray(result.sources)
                ? (result.sources as string[]).join(', ')
                : '—'}
            </small>
            <br />
            <small>
              Limites :{' '}
              {Array.isArray(result.limits)
                ? (result.limits as string[]).join(' · ')
                : '—'}
            </small>
            <p className="muted">{String(result.disclaimer)}</p>
          </div>
        )}
      </section>
      <section className="panel">
        <small>HISTORIQUE</small>
        <h2>Dernières demandes</h2>
        {runs.length === 0 ? (
          <p className="muted">Aucune demande pour l&apos;instant.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Assistant</th>
                  <th>Période</th>
                  <th>Confiance</th>
                  <th>Quand</th>
                </tr>
              </thead>
              <tbody>
                {runs.map((r) => (
                  <tr key={String(r.id)}>
                    <td>{String(r.assistant_key)}</td>
                    <td>{String(r.period_label ?? '—')}</td>
                    <td>{String(r.confidence ?? '—')}</td>
                    <td>
                      {r.created_at
                        ? new Date(String(r.created_at)).toLocaleString('fr-FR')
                        : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  )
}

function BeneficiariesPage({ organizationId }: { organizationId: string }) {
  const [items, setItems] = useState<Record<string, unknown>[]>([])
  const [attendance, setAttendance] = useState<Record<string, unknown>[]>([])
  const [forms, setForms] = useState<Record<string, unknown>[]>([])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [name, setName] = useState('')
  const [code, setCode] = useState('')
  const [editId, setEditId] = useState('')
  const [editName, setEditName] = useState('')
  const [editCode, setEditCode] = useState('')
  const [editLocality, setEditLocality] = useState('')

  async function load() {
    setError('')
    try {
      const [b, a, f] = await Promise.all([
        fetchList('/api/v1/beneficiaries'),
        fetchList('/api/v1/attendance'),
        fetchList('/api/v1/form-templates'),
      ])
      setItems(b.items)
      setAttendance(a.items)
      setForms(f.items)
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    }
  }

  useEffect(() => {
    void load()
  }, [])

  async function create() {
    if (name.trim().length < 2) return
    setBusy(true)
    try {
      await apiPost('/api/v1/beneficiaries', {
        organization_id: organizationId,
        full_name: name.trim(),
        external_code: code.trim() || null,
        status: 'active',
      })
      setName('')
      setCode('')
      await load()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }

  async function saveEdit(id: string) {
    if (editName.trim().length < 2) return
    setBusy(true)
    try {
      await apiPatch(`/api/v1/beneficiaries/${id}`, {
        full_name: editName.trim(),
        external_code: editCode.trim() || null,
        locality: editLocality.trim() || null,
      })
      setEditId('')
      await load()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }

  async function remove(id: string, label: string) {
    if (!window.confirm(`Supprimer « ${label} » et ses présences ?`)) return
    setBusy(true)
    try {
      await apiDelete(`/api/v1/beneficiaries/${id}`)
      await load()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }

  async function removeAttendance(id: string) {
    if (!window.confirm('Supprimer cette présence ?')) return
    setBusy(true)
    try {
      await apiDelete(`/api/v1/attendance/${id}`)
      await load()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <section className="panel">
        <small>ADMIN · BÉNÉFICIAIRES</small>
        <h2>Bénéficiaires</h2>
        <p className="muted">
          Liste des personnes suivies. Modifiez ou supprimez en cas de saisie /
          import incorrect.
        </p>
        <div className="row form-row">
          <label>
            Nom
            <input value={name} onChange={(e) => setName(e.target.value)} />
          </label>
          <label>
            Code
            <input value={code} onChange={(e) => setCode(e.target.value)} />
          </label>
        </div>
        <button type="button" disabled={busy} onClick={() => void create()}>
          Ajouter
        </button>
        {error && <p className="error">{error}</p>}
        {items.length === 0 ? (
          <p className="muted">
            Aucun bénéficiaire. Lancez le jeu de démo ou ajoutez-en un.
          </p>
        ) : (
          <div className="table-wrap" style={{ marginTop: '1rem' }}>
            <table>
              <thead>
                <tr>
                  <th>Code</th>
                  <th>Nom</th>
                  <th>Localité</th>
                  <th>Statut</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {items.map((b) => {
                  const id = String(b.id)
                  const editing = editId === id
                  return (
                    <tr key={id}>
                      <td>
                        {editing ? (
                          <input
                            value={editCode}
                            onChange={(e) => setEditCode(e.target.value)}
                          />
                        ) : (
                          String(b.external_code ?? '—')
                        )}
                      </td>
                      <td>
                        {editing ? (
                          <input
                            value={editName}
                            onChange={(e) => setEditName(e.target.value)}
                          />
                        ) : (
                          String(b.full_name)
                        )}
                      </td>
                      <td>
                        {editing ? (
                          <input
                            value={editLocality}
                            onChange={(e) => setEditLocality(e.target.value)}
                          />
                        ) : (
                          String(b.locality ?? '—')
                        )}
                      </td>
                      <td>{String(b.status)}</td>
                      <td>
                        {editing ? (
                          <div className="row actions">
                            <button
                              type="button"
                              disabled={busy}
                              onClick={() => void saveEdit(id)}
                            >
                              Enregistrer
                            </button>
                            <button
                              type="button"
                              className="secondary"
                              onClick={() => setEditId('')}
                            >
                              Annuler
                            </button>
                          </div>
                        ) : (
                          <div className="row actions">
                            <button
                              type="button"
                              className="secondary"
                              disabled={busy}
                              onClick={() => {
                                setEditId(id)
                                setEditName(String(b.full_name ?? ''))
                                setEditCode(String(b.external_code ?? ''))
                                setEditLocality(String(b.locality ?? ''))
                              }}
                            >
                              Modifier
                            </button>
                            <button
                              type="button"
                              className="secondary"
                              disabled={busy}
                              onClick={() =>
                                void remove(id, String(b.full_name ?? id))
                              }
                            >
                              Supprimer
                            </button>
                          </div>
                        )}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>
      <section className="panel">
        <small>PRÉSENCES</small>
        <h2>Dernières présences</h2>
        {attendance.length === 0 ? (
          <p className="muted">Aucune présence enregistrée.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Bénéficiaire</th>
                  <th>Activité</th>
                  <th>Présent</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {attendance.slice(0, 20).map((row) => (
                  <tr key={String(row.id)}>
                    <td>{String(row.beneficiary_name ?? row.beneficiary_id)}</td>
                    <td>{String(row.activity_id).slice(0, 8)}…</td>
                    <td>{Number(row.present) ? 'oui' : 'non'}</td>
                    <td>
                      <button
                        type="button"
                        className="secondary"
                        disabled={busy}
                        onClick={() => void removeAttendance(String(row.id))}
                      >
                        Supprimer
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
      <section className="panel">
        <small>FORMULAIRES</small>
        <h2>Modèles actifs</h2>
        {forms.length === 0 ? (
          <p className="muted">Aucun modèle de formulaire.</p>
        ) : (
          <ul>
            {forms.map((f) => (
              <li key={String(f.id)}>
                <b>{String(f.code)}</b> — {String(f.title)} (v
                {String(f.version_label)})
              </li>
            ))}
          </ul>
        )}
      </section>
    </>
  )
}

function FinancePage({ organizationId }: { organizationId: string }) {
  const [budgets, setBudgets] = useState<Record<string, unknown>[]>([])
  const [selectedId, setSelectedId] = useState('')
  const [summary, setSummary] = useState<{
    totals?: Record<string, number | null>
    lines?: Record<string, unknown>[]
    note?: string
  } | null>(null)
  const [overview, setOverview] = useState<Record<string, unknown> | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [hasLoaded, setHasLoaded] = useState(false)
  const [summaryLoading, setSummaryLoading] = useState(false)
  const [year, setYear] = useState(2026)
  const [title, setTitle] = useState('Budget analytique')
  const [editLineId, setEditLineId] = useState('')
  const [editLineTitle, setEditLineTitle] = useState('')
  const [editLineAmount, setEditLineAmount] = useState('')

  async function load(preferredId?: string) {
    setError('')
    try {
      const list = await fetchList('/api/v1/budgets')
      setBudgets(list.items)
      const ov = (await apiGet('/api/v1/execution-overview')) as Record<
        string,
        unknown
      >
      setOverview(ov)
      const next =
        preferredId ||
        selectedId ||
        (list.items.length ? String(list.items[0].id) : '')
      if (next) setSelectedId(next)
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setHasLoaded(true)
    }
  }

  useEffect(() => {
    void load()
  }, [])

  useEffect(() => {
    if (!selectedId) {
      setSummary(null)
      setSummaryLoading(false)
      return
    }
    let cancelled = false
    setSummary(null)
    setSummaryLoading(true)
    void apiGet(`/api/v1/budgets/${selectedId}/summary`)
      .then((res) => {
        if (!cancelled) setSummary(res as typeof summary)
      })
      .catch((e: Error) => {
        if (!cancelled) setError(e.message)
      })
      .finally(() => {
        if (!cancelled) setSummaryLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [selectedId])

  async function createBudget() {
    setBusy(true)
    setError('')
    try {
      const res = (await apiPost('/api/v1/budgets', {
        organization_id: organizationId,
        year,
        title,
        currency: 'XOF',
        status: 'draft',
      })) as { id: string }
      await load(res.id)
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }

  const totals = summary?.totals
  const fmt = (n: number | null | undefined) =>
    n == null
      ? '—'
      : Number(n).toLocaleString('fr-FR', { maximumFractionDigits: 0 })

  return (
    <>
      <section className="panel">
        <small>ADMIN · BUDGET</small>
        <h2>Budget : prévu → engagé → payé</h2>
        <p className="muted">
          Suivi analytique lié au PTBA — ce n&apos;est pas la comptabilité
          générale.
          {overview?.note ? ` ${String(overview.note)}` : ''}
        </p>
        {!hasLoaded && !overview ? (
          <p className="muted loading-hint" aria-live="polite">
            Chargement de l&apos;exécution budgétaire…
          </p>
        ) : null}
        {overview && (
          <div className="kpi-grid">
            <div className="kpi">
              <b>{fmt(Number(overview.budget_planned))}</b>
              <small>Prévu ({String(overview.currency || 'EUR')})</small>
            </div>
            <div className="kpi">
              <b>{fmt(Number(overview.payments_paid))}</b>
              <small>Payé ({String(overview.currency || 'EUR')})</small>
            </div>
            <div className="kpi">
              <b>
                {overview.financial_execution_pct == null
                  ? '—'
                  : `${Number(overview.financial_execution_pct).toFixed(1)} %`}
              </b>
              <small>Exécution financière</small>
            </div>
            <div className="kpi">
              <b>{String(overview.activities_count ?? 0)}</b>
              <small>Activités sync</small>
            </div>
          </div>
        )}
      </section>

      <section className="panel">
        <small>NOUVEAU BUDGET</small>
        <h2>Créer une enveloppe</h2>
        <div className="row form-row">
          <label>
            Année
            <input
              type="number"
              value={year}
              onChange={(e) => setYear(Number(e.target.value))}
            />
          </label>
          <label>
            Titre
            <input value={title} onChange={(e) => setTitle(e.target.value)} />
          </label>
        </div>
        <button type="button" disabled={busy} onClick={() => void createBudget()}>
          Créer budget
        </button>
        {error && <p className="error">{error}</p>}
      </section>

      <section className="panel">
        <small>BUDGETS</small>
        <h2>Enveloppes de l&apos;organisation</h2>
        {!hasLoaded ? (
          <p className="muted loading-hint" aria-live="polite">
            Chargement des enveloppes…
          </p>
        ) : budgets.length === 0 ? (
          <p className="muted">
            Aucun budget. Lancez le jeu de démo ou créez une enveloppe.
          </p>
        ) : (
          <label>
            Budget
            <select
              value={selectedId}
              onChange={(e) => setSelectedId(e.target.value)}
            >
              {budgets.map((b) => (
                <option key={String(b.id)} value={String(b.id)}>
                  {String(b.year)} — {String(b.title)} ({String(b.status)})
                </option>
              ))}
            </select>
          </label>
        )}
        {summaryLoading && (
          <p
            className="muted loading-hint"
            style={{ marginTop: '1rem' }}
            aria-live="polite"
            role="status"
          >
            Chargement du détail budgétaire…
          </p>
        )}
        {totals && (
          <div className="kpi-grid" style={{ marginTop: '1rem' }}>
            <div className="kpi">
              <b>{fmt(totals.planned)}</b>
              <small>Prévu</small>
            </div>
            <div className="kpi">
              <b>{fmt(totals.committed)}</b>
              <small>Engagé</small>
            </div>
            <div className="kpi">
              <b>{fmt(totals.expended)}</b>
              <small>Dépensé</small>
            </div>
            <div className="kpi">
              <b>{fmt(totals.paid)}</b>
              <small>Payé</small>
            </div>
          </div>
        )}
        {summary?.lines && summary.lines.length > 0 && (
          <div className="table-wrap" style={{ marginTop: '1rem' }}>
            <table>
              <thead>
                <tr>
                  <th>Code</th>
                  <th>Ligne</th>
                  <th>Prévu</th>
                  <th>Engagé</th>
                  <th>Dépensé</th>
                  <th>Payé</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {summary.lines.map((line) => {
                  const id = String(line.id)
                  const editing = editLineId === id
                  return (
                    <tr key={id}>
                      <td>{String(line.code ?? '—')}</td>
                      <td>
                        {editing ? (
                          <input
                            value={editLineTitle}
                            onChange={(e) => setEditLineTitle(e.target.value)}
                          />
                        ) : (
                          String(line.title)
                        )}
                      </td>
                      <td>
                        {editing ? (
                          <input
                            value={editLineAmount}
                            onChange={(e) => setEditLineAmount(e.target.value)}
                            style={{ width: '7rem' }}
                          />
                        ) : (
                          fmt(Number(line.amount_planned))
                        )}
                      </td>
                      <td>{fmt(Number(line.committed))}</td>
                      <td>{fmt(Number(line.expended))}</td>
                      <td>{fmt(Number(line.paid))}</td>
                      <td>
                        {editing ? (
                          <div className="row actions">
                            <button
                              type="button"
                              disabled={busy}
                              onClick={() => {
                                const amount = Number(editLineAmount)
                                if (Number.isNaN(amount) || amount < 0) {
                                  setError('Montant prévu invalide.')
                                  return
                                }
                                void (async () => {
                                  setBusy(true)
                                  try {
                                    await apiPatch(
                                      `/api/v1/budget-lines/${id}`,
                                      {
                                        title: editLineTitle.trim(),
                                        amount_planned: amount,
                                      },
                                    )
                                    setEditLineId('')
                                    await load(selectedId)
                                  } catch (e) {
                                    setError(
                                      e instanceof Error
                                        ? e.message
                                        : String(e),
                                    )
                                  } finally {
                                    setBusy(false)
                                  }
                                })()
                              }}
                            >
                              Enregistrer
                            </button>
                            <button
                              type="button"
                              className="secondary"
                              onClick={() => setEditLineId('')}
                            >
                              Annuler
                            </button>
                          </div>
                        ) : (
                          <div className="row actions">
                            <button
                              type="button"
                              className="secondary"
                              disabled={busy}
                              onClick={() => {
                                setEditLineId(id)
                                setEditLineTitle(String(line.title ?? ''))
                                setEditLineAmount(
                                  String(line.amount_planned ?? ''),
                                )
                              }}
                            >
                              Modifier
                            </button>
                            <button
                              type="button"
                              className="secondary"
                              disabled={busy}
                              onClick={() => {
                                if (
                                  !window.confirm(
                                    `Supprimer la ligne « ${String(line.title)} » (engagements/paiements liés) ?`,
                                  )
                                ) {
                                  return
                                }
                                void (async () => {
                                  setBusy(true)
                                  try {
                                    await apiDelete(
                                      `/api/v1/budget-lines/${id}`,
                                    )
                                    await load(selectedId)
                                  } catch (e) {
                                    setError(
                                      e instanceof Error
                                        ? e.message
                                        : String(e),
                                    )
                                  } finally {
                                    setBusy(false)
                                  }
                                })()
                              }}
                            >
                              Supprimer
                            </button>
                          </div>
                        )}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  )
}

export default function AdminApp({ organizationId }: AdminAppProps) {
  const [tab, setTab] = useState<AdminTab>('dashboard')

  return (
    <div className="admin-shell">
      <section className="hero admin-hero">
        <small>MODE ADMIN</small>
        <h1>
          Revue et pilotage,
          <br />
          <i>avec les preuves sous contrôle.</i>
        </h1>
        <p>
          Validez les preuves, suivez le budget (prévu → engagé → payé), les
          indicateurs et les livrables bailleur. Documents téléchargeables :
          onglet <b>Documents</b>. Corrigez une saisie/import via Modifier /
          Supprimer dans les tableaux.
        </p>
      </section>

      <nav
        className="modules admin-tabs"
        aria-label="Modules admin"
        role="tablist"
      >
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            aria-selected={tab === t.id}
            className={tab === t.id ? 'mod active' : 'mod'}
            onClick={() => setTab(t.id)}
          >
            {t.label}
          </button>
        ))}
      </nav>

      {tab === 'dashboard' && <DashboardPage />}
      {tab === 'pilotage' && <PilotagePage organizationId={organizationId} />}
      {tab === 'finance' && <FinancePage organizationId={organizationId} />}
      {tab === 'beneficiaries' && (
        <BeneficiariesPage organizationId={organizationId} />
      )}
      {tab === 'imports' && <ImportsPage organizationId={organizationId} />}
      {tab === 'review' && <ReviewPage />}
      {tab === 'indicators' && (
        <IndicatorsPage organizationId={organizationId} />
      )}
      {tab === 'documents' && <AdminDocumentsPage />}
      {tab === 'reports' && <ReportsPage organizationId={organizationId} />}
      {tab === 'aiKeys' && <AiKeysPage />}
      {tab === 'alerts' && <AlertsPage />}
      {tab === 'intelligence' && (
        <IntelligencePage organizationId={organizationId} />
      )}
    </div>
  )
}
