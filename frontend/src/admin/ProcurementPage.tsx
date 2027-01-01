import { useCallback, useEffect, useState } from 'react'
import { apiDelete, apiGet, apiGetBlob, apiPatch, apiPost } from '../api'
import { IconDownload, IconScale } from '../components/Icons'

type ProcurementItem = {
  id: string
  code: string
  title: string
  category: 'works' | 'goods' | 'services' | 'consulting'
  method: 'AOO' | 'AOR' | 'AMI' | 'DP' | 'CF' | 'DC' | 'GG'
  estimated_amount: number
  awarded_amount: number | null
  currency: string
  donor_ano_required: boolean
  donor_ano_status: 'not_required' | 'pending' | 'granted' | 'refused'
  status:
    | 'planned'
    | 'dao_prep'
    | 'published'
    | 'evaluating'
    | 'awarded'
    | 'contracted'
    | 'completed'
    | 'cancelled'
  target_date: string | null
  contract_ref: string | null
  supplier_name: string | null
  manual_ref: string | null
  notes: string | null
}

type ProcurementSummary = {
  total_count: number
  planned_total: number
  awarded_total: number
  savings_total: number
  ano_pending_count: number
  overdue_count: number
  currency: string
}

type MethodRef = {
  code: string
  label: string
  scope: string
  description: string
}

const CATEGORY_LABELS: Record<string, string> = {
  works: 'Travaux',
  goods: 'Fournitures',
  services: 'Services courants',
  consulting: 'Consultants',
}

const STATUS_META: Record<string, { label: string; cls: string }> = {
  planned: { label: 'Planifié', cls: 'fp-badge--neutral' },
  dao_prep: { label: 'Préparation DAO', cls: 'fp-badge--info' },
  published: { label: 'Publié', cls: 'fp-badge--info' },
  evaluating: { label: 'Évaluation', cls: 'fp-badge--warn' },
  awarded: { label: 'Attribué', cls: 'fp-badge--ok' },
  contracted: { label: 'Contractualisé', cls: 'fp-badge--ok' },
  completed: { label: 'Exécuté', cls: 'fp-badge--ok' },
  cancelled: { label: 'Annulé', cls: 'fp-badge--danger' },
}

const ANO_META: Record<string, { label: string; cls: string }> = {
  not_required: { label: 'Non requis', cls: 'fp-badge--neutral' },
  pending: { label: 'ANO en attente', cls: 'fp-badge--warn' },
  granted: { label: 'ANO accordé', cls: 'fp-badge--ok' },
  refused: { label: 'ANO refusé', cls: 'fp-badge--danger' },
}

function fmtMoney(v: number | null | undefined, cur = 'XOF') {
  if (v == null || Number.isNaN(v)) return '—'
  return `${Math.round(v).toLocaleString('fr-FR')} ${cur}`
}

export default function ProcurementPage() {
  const [items, setItems] = useState<ProcurementItem[]>([])
  const [summary, setSummary] = useState<ProcurementSummary | null>(null)
  const [methods, setMethods] = useState<MethodRef[]>([])
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [msg, setMsg] = useState('')
  const [showGuide, setShowGuide] = useState(false)

  // Filters
  const [search, setSearch] = useState('')
  const [filterStatus, setFilterStatus] = useState('')
  const [filterMethod, setFilterMethod] = useState('')
  const [filterCat, setFilterCat] = useState('')

  // Form
  const [editingId, setEditingId] = useState<string | null>(null)
  const [code, setCode] = useState('')
  const [title, setTitle] = useState('')
  const [category, setCategory] = useState<ProcurementItem['category']>('goods')
  const [method, setMethod] = useState<ProcurementItem['method']>('CF')
  const [estimated, setEstimated] = useState('')
  const [awarded, setAwarded] = useState('')
  const [currency, setCurrency] = useState('XOF')
  const [anoRequired, setAnoRequired] = useState(false)
  const [anoStatus, setAnoStatus] =
    useState<ProcurementItem['donor_ano_status']>('not_required')
  const [status, setStatus] = useState<ProcurementItem['status']>('planned')
  const [targetDate, setTargetDate] = useState('')
  const [contractRef, setContractRef] = useState('')
  const [supplierName, setSupplierName] = useState('')
  const [manualRef, setManualRef] = useState('')
  const [notes, setNotes] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const qs = new URLSearchParams()
      if (filterStatus) qs.set('status', filterStatus)
      if (filterMethod) qs.set('method', filterMethod)
      if (filterCat) qs.set('category', filterCat)
      if (search.trim()) qs.set('q', search.trim())
      const [listRes, sumRes, metRes] = await Promise.all([
        apiGet(`/api/v1/procurement${qs.toString() ? `?${qs.toString()}` : ''}`),
        apiGet('/api/v1/procurement/summary'),
        apiGet('/api/v1/procurement/methods'),
      ])
      setItems(((listRes as { items: ProcurementItem[] }).items ?? []))
      setSummary(sumRes as ProcurementSummary)
      setMethods(((metRes as { items: MethodRef[] }).items ?? []))
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setLoading(false)
    }
  }, [filterStatus, filterMethod, filterCat, search])

  useEffect(() => {
    void load()
  }, [load])

  function resetForm() {
    setEditingId(null)
    setCode('')
    setTitle('')
    setCategory('goods')
    setMethod('CF')
    setEstimated('')
    setAwarded('')
    setCurrency('XOF')
    setAnoRequired(false)
    setAnoStatus('not_required')
    setStatus('planned')
    setTargetDate('')
    setContractRef('')
    setSupplierName('')
    setManualRef('')
    setNotes('')
  }

  function startEdit(it: ProcurementItem) {
    setEditingId(it.id)
    setCode(it.code)
    setTitle(it.title)
    setCategory(it.category)
    setMethod(it.method)
    setEstimated(String(it.estimated_amount ?? ''))
    setAwarded(it.awarded_amount != null ? String(it.awarded_amount) : '')
    setCurrency(it.currency || 'XOF')
    setAnoRequired(Boolean(it.donor_ano_required))
    setAnoStatus(it.donor_ano_status)
    setStatus(it.status)
    setTargetDate(it.target_date ? it.target_date.slice(0, 10) : '')
    setContractRef(it.contract_ref ?? '')
    setSupplierName(it.supplier_name ?? '')
    setManualRef(it.manual_ref ?? '')
    setNotes(it.notes ?? '')
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError('')
    setMsg('')
    try {
      const payload = {
        code: code.trim(),
        title: title.trim(),
        category,
        method,
        estimated_amount: Number(estimated) || 0,
        awarded_amount: awarded.trim() === '' ? null : Number(awarded),
        currency: currency.trim().toUpperCase() || 'XOF',
        donor_ano_required: anoRequired,
        donor_ano_status: anoRequired
          ? anoStatus === 'not_required'
            ? 'pending'
            : anoStatus
          : 'not_required',
        status,
        target_date: targetDate || null,
        contract_ref: contractRef.trim() || null,
        supplier_name: supplierName.trim() || null,
        manual_ref: manualRef.trim() || null,
        notes: notes.trim() || null,
      }
      if (editingId) {
        await apiPatch(`/api/v1/procurement/${editingId}`, payload)
        setMsg(`Marché « ${payload.code} » mis à jour et tracé dans le journal d'audit.`)
      } else {
        await apiPost('/api/v1/procurement', payload)
        setMsg(`Marché « ${payload.code} » ajouté au PPM et tracé dans le journal d'audit.`)
      }
      resetForm()
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setBusy(false)
    }
  }

  async function onDelete(it: ProcurementItem) {
    if (!window.confirm(`Supprimer le marché « ${it.code} — ${it.title} » ?`)) return
    setBusy(true)
    setError('')
    setMsg('')
    try {
      await apiDelete(`/api/v1/procurement/${it.id}`)
      setMsg(`Marché « ${it.code} » supprimé (action journalisée).`)
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setBusy(false)
    }
  }

  async function onExport() {
    setError('')
    try {
      const blob = await apiGetBlob('/api/v1/procurement/export')
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = 'fieldproof_ppm_marches.csv'
      a.click()
      URL.revokeObjectURL(url)
      setMsg('Export CSV du PPM téléchargé et journalisé.')
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    }
  }

  return (
    <>
      <section className="panel">
        <div className="row">
          <div>
            <small>PASSATION DE MARCHÉS · PPM &amp; ANO</small>
            <h2>Plan de Passation de Marchés</h2>
            <p className="muted" style={{ margin: 0 }}>
              Aligné procédures coopératives, codes nationaux (UEMOA/CEMAC) et
              bailleurs internationaux (Banque mondiale, AFD, BAD, UE, ONU).
            </p>
          </div>
          <div className="row actions">
            <button
              type="button"
              className="secondary"
              onClick={() => setShowGuide((v) => !v)}
            >
              <IconScale size={15} /> {showGuide ? 'Masquer' : 'Référentiel'} méthodes
            </button>
            <button type="button" onClick={() => void onExport()}>
              <IconDownload size={15} /> Exporter CSV
            </button>
          </div>
        </div>

        {summary && (
          <div className="kpi-grid">
            <div className="kpi">
              <b>{summary.total_count}</b>
              <small>Lignes PPM</small>
            </div>
            <div className="kpi">
              <b>{fmtMoney(summary.planned_total, summary.currency)}</b>
              <small>Total estimé</small>
            </div>
            <div className="kpi">
              <b>{fmtMoney(summary.awarded_total, summary.currency)}</b>
              <small>Total attribué</small>
            </div>
            <div className="kpi kpi--accent">
              <b>{fmtMoney(summary.savings_total, summary.currency)}</b>
              <small>Écart / Économie</small>
            </div>
            <div className={`kpi ${summary.ano_pending_count > 0 ? 'kpi--warn' : ''}`}>
              <b>{summary.ano_pending_count}</b>
              <small>ANO en attente</small>
            </div>
            <div className={`kpi ${summary.overdue_count > 0 ? 'kpi--danger' : ''}`}>
              <b>{summary.overdue_count}</b>
              <small>En retard</small>
            </div>
          </div>
        )}

        {showGuide && methods.length > 0 && (
          <div className="fp-method-grid" aria-label="Référentiel des méthodes de passation">
            {methods.map((m) => (
              <article key={m.code} className="fp-method-card" style={{ borderTop: '1px solid var(--line)' }}>
                <div className="fp-control-head">
                  <b>{m.code}</b>
                  <span className="fp-badge fp-badge--info">{m.scope}</span>
                </div>
                <small style={{ fontWeight: 700, color: 'var(--ink)' }}>{m.label}</small>
                <p>{m.description}</p>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="panel">
        <small>{editingId ? 'MODIFICATION' : 'NOUVELLE LIGNE PPM'}</small>
        <h2>{editingId ? `Modifier le marché ${code}` : 'Planifier un marché / achat'}</h2>
        <form onSubmit={onSubmit}>
          <div className="fp-form-grid">
            <label>
              Code PPM *
              <input
                required
                value={code}
                onChange={(e) => setCode(e.target.value)}
                placeholder="Ex. PPM-2027-F01"
              />
            </label>
            <label className="fp-form-span-2">
              Intitulé du marché / prestation *
              <input
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Ex. Acquisition de 120 kits de pesée et séchage pour coopératives"
              />
            </label>
            <label>
              Catégorie
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value as ProcurementItem['category'])}
              >
                <option value="goods">Fournitures / Biens</option>
                <option value="works">Travaux</option>
                <option value="services">Services courants</option>
                <option value="consulting">Consultants / Études</option>
              </select>
            </label>
            <label>
              Méthode de passation
              <select
                value={method}
                onChange={(e) => setMethod(e.target.value as ProcurementItem['method'])}
              >
                <option value="DC">DC — Demande de cotation</option>
                <option value="CF">CF — Consultation fournisseurs</option>
                <option value="AOO">AOO — Appel d&apos;offres ouvert</option>
                <option value="AOR">AOR — Appel d&apos;offres restreint</option>
                <option value="AMI">AMI — Manifestation d&apos;intérêt</option>
                <option value="DP">DP — Demande de propositions</option>
                <option value="GG">GG — Entente directe / Gré à gré</option>
              </select>
            </label>
            <label>
              Montant estimé
              <input
                type="number"
                min={0}
                step="any"
                value={estimated}
                onChange={(e) => setEstimated(e.target.value)}
                placeholder="0"
              />
            </label>
            <label>
              Montant attribué
              <input
                type="number"
                min={0}
                step="any"
                value={awarded}
                onChange={(e) => setAwarded(e.target.value)}
                placeholder="Optionnel"
              />
            </label>
            <label>
              Devise
              <select value={currency} onChange={(e) => setCurrency(e.target.value)}>
                <option value="XOF">XOF (FCFA)</option>
                <option value="XAF">XAF (FCFA)</option>
                <option value="EUR">EUR (€)</option>
                <option value="USD">USD ($)</option>
                <option value="CAD">CAD ($)</option>
              </select>
            </label>
            <label>
              Statut du marché
              <select
                value={status}
                onChange={(e) => setStatus(e.target.value as ProcurementItem['status'])}
              >
                {Object.entries(STATUS_META).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v.label}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Date cible d&apos;attribution
              <input
                type="date"
                value={targetDate}
                onChange={(e) => setTargetDate(e.target.value)}
              />
            </label>
            <label>
              Fournisseur / Attributaire
              <input
                value={supplierName}
                onChange={(e) => setSupplierName(e.target.value)}
                placeholder="Nom de l'entreprise ou consultant"
              />
            </label>
            <label>
              Réf. contrat / BC
              <input
                value={contractRef}
                onChange={(e) => setContractRef(e.target.value)}
                placeholder="Ex. CTR-2027-014"
              />
            </label>
            <label>
              Réf. manuel de procédures
              <input
                value={manualRef}
                onChange={(e) => setManualRef(e.target.value)}
                placeholder="Ex. Manuel UGP §4.2 / Règlement BM"
              />
            </label>
            <label className="check" style={{ alignSelf: 'end', paddingBottom: 10 }}>
              <input
                type="checkbox"
                checked={anoRequired}
                onChange={(e) => {
                  const checked = e.target.checked
                  setAnoRequired(checked)
                  setAnoStatus(checked ? 'pending' : 'not_required')
                }}
              />
              Revue préalable bailleur (ANO requis)
            </label>
            {anoRequired && (
              <label>
                Statut ANO
                <select
                  value={anoStatus}
                  onChange={(e) =>
                    setAnoStatus(e.target.value as ProcurementItem['donor_ano_status'])
                  }
                >
                  <option value="pending">ANO en attente</option>
                  <option value="granted">ANO accordé</option>
                  <option value="refused">ANO refusé</option>
                </select>
              </label>
            )}
          </div>
          <label>
            Notes / justification de la procédure
            <textarea
              rows={2}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Justification en cas de gré à gré, critères techniques, lien PTBA..."
            />
          </label>
          <div className="row actions">
            <button type="submit" disabled={busy}>
              {busy ? 'Enregistrement…' : editingId ? 'Mettre à jour' : 'Ajouter au PPM'}
            </button>
            {editingId && (
              <button type="button" className="secondary" onClick={resetForm}>
                Annuler
              </button>
            )}
          </div>
        </form>
        {msg && <p className="message">{msg}</p>}
        {error && <p className="error">{error}</p>}
      </section>

      <section className="panel">
        <small>REGISTRE PPM</small>
        <h2>Marchés &amp; contrats ({items.length})</h2>
        <div className="fp-toolbar">
          <input
            type="search"
            className="fp-grow"
            placeholder="Rechercher par code, intitulé, fournisseur ou contrat…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <select value={filterCat} onChange={(e) => setFilterCat(e.target.value)}>
            <option value="">Toutes catégories</option>
            <option value="goods">Fournitures</option>
            <option value="works">Travaux</option>
            <option value="services">Services</option>
            <option value="consulting">Consultants</option>
          </select>
          <select value={filterMethod} onChange={(e) => setFilterMethod(e.target.value)}>
            <option value="">Toutes méthodes</option>
            <option value="AOO">AOO</option>
            <option value="AOR">AOR</option>
            <option value="AMI">AMI</option>
            <option value="DP">DP</option>
            <option value="CF">CF</option>
            <option value="DC">DC</option>
            <option value="GG">GG</option>
          </select>
          <select value={filterStatus} onChange={(e) => setFilterStatus(e.target.value)}>
            <option value="">Tous statuts</option>
            {Object.entries(STATUS_META).map(([k, v]) => (
              <option key={k} value={k}>
                {v.label}
              </option>
            ))}
          </select>
        </div>

        {loading ? (
          <p className="muted loading-hint">Chargement du plan de passation…</p>
        ) : items.length === 0 ? (
          <p className="muted">
            Aucun marché enregistré pour l&apos;instant. Utilisez le formulaire
            ci-dessus pour démarrer votre PPM 2027.
          </p>
        ) : (
          <div className="table-wrap">
            <table className="fp-table-ppm">
              <thead>
                <tr>
                  <th>Code / Intitulé</th>
                  <th>Méthode &amp; Type</th>
                  <th>Estimé / Attribué</th>
                  <th>ANO bailleur</th>
                  <th>Statut</th>
                  <th>Échéance</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {items.map((it) => {
                  const st = STATUS_META[it.status] ?? {
                    label: it.status,
                    cls: 'fp-badge--neutral',
                  }
                  const ano = ANO_META[it.donor_ano_status] ?? {
                    label: it.donor_ano_status,
                    cls: 'fp-badge--neutral',
                  }
                  return (
                    <tr key={it.id}>
                      <td className="fp-ppm-title-col">
                        <code className="mono">{it.code}</code>
                        <div style={{ fontWeight: 600, marginTop: 4, lineHeight: 1.35 }}>
                          {it.title}
                        </div>
                        {(it.supplier_name || it.contract_ref) && (
                          <small>
                            {it.supplier_name ?? ''}
                            {it.contract_ref ? ` · ${it.contract_ref}` : ''}
                          </small>
                        )}
                      </td>
                      <td style={{ whiteSpace: 'nowrap' }}>
                        <span className="fp-badge fp-badge--clay">{it.method}</span>
                        <div style={{ marginTop: 4 }}>
                          <small>{CATEGORY_LABELS[it.category] ?? it.category}</small>
                        </div>
                      </td>
                      <td className="mono fp-money">
                        <div style={{ fontWeight: 600, color: 'var(--forest-950)' }}>
                          {fmtMoney(it.estimated_amount, it.currency)}
                        </div>
                        <small style={{ color: 'var(--muted)' }}>
                          {it.awarded_amount != null
                            ? `Attr. ${fmtMoney(it.awarded_amount, it.currency)}`
                            : 'Non attribué'}
                        </small>
                      </td>
                      <td>
                        <span className={`fp-badge ${ano.cls}`}>{ano.label}</span>
                      </td>
                      <td>
                        <span className={`fp-badge ${st.cls}`}>{st.label}</span>
                      </td>
                      <td className="mono" style={{ whiteSpace: 'nowrap' }}>
                        {it.target_date ? it.target_date.slice(0, 10) : '—'}
                      </td>
                      <td className="actions">
                        <button
                          type="button"
                          className="secondary"
                          onClick={() => startEdit(it)}
                        >
                          Modifier
                        </button>
                        <button
                          type="button"
                          className="danger"
                          disabled={busy}
                          onClick={() => void onDelete(it)}
                        >
                          Supprimer
                        </button>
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
