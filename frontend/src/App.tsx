import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import AdminApp, { type AdminTab } from './admin/AdminApp'
import AppShell, { type NavItem } from './components/AppShell'
import {
  IconBell,
  IconBriefcase,
  IconCalendar,
  IconCamera,
  IconCheckShield,
  IconCompass,
  IconDashboard,
  IconFileSignature,
  IconFolder,
  IconHome,
  IconKey,
  IconLayers,
  IconLock,
  IconReport,
  IconScale,
  IconSparkles,
  IconTrending,
  IconUpload,
  IconUsers,
  IconWallet,
} from './components/Icons'
import ValueChainBanner from './components/ValueChainBanner'
import {
  apiGet,
  apiGetBlob,
  confirmSupabaseApi,
  fetchList,
  loginApi,
  registerApi,
  resendCodeApi,
  verifyEmailApi,
  type ListResponse,
} from './api'
import {
  clearSession,
  getDeviceId,
  isAdminRole,
  loadSession,
  saveSession,
  type Session,
} from './auth'
import { listCountries } from './countries'
import { db, type Activity, type Evidence } from './db'
import PurposeBubble, { PurposeContent } from './PurposeBubble'
import { syncPending } from './sync'
import { captureGps } from './gps'
import { fileToBase64, sha256Hex } from './hash'

type AuthView = 'login' | 'register' | 'verify'

type AppMode = 'field' | 'admin'

const uid = () => crypto.randomUUID()

type ModuleId =
  | 'why'
  | 'collect'
  | 'projects'
  | 'conventions'
  | 'framework'
  | 'indicators'
  | 'ptba'
  | 'reports'
  | 'documents'

function BrandMark() {
  return (
    <img
      src="/fieldproof_ai_logo.png"
      alt="FieldProof AI"
      className="brand-logo"
      width={44}
      height={44}
    />
  )
}

function AuthShell({
  title,
  children,
}: {
  title: string
  children: ReactNode
}) {
  return (
    <main className="auth-landing">
      <header>
        <BrandMark />
        <div>
          <b>FieldProof AI</b>
          <small>Traçabilité · S&E · pilotage des projets</small>
        </div>
      </header>
      <div className="auth-landing-grid">
        <section
          className="panel purpose-panel auth-why"
          aria-label="FieldProof — traçabilité des projets"
        >
          <small>ACCUEIL</small>
          <h2>Traçabilité intelligente des projets</h2>
          <PurposeContent />
        </section>
        <section className="panel auth-panel">
          <small>COMPTE</small>
          <h2>{title}</h2>
          {children}
        </section>
      </div>
    </main>
  )
}

function LoginScreen({ onLogin }: { onLogin: (s: Session) => void }) {
  const [view, setView] = useState<AuthView>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [pendingEmail, setPendingEmail] = useState('')
  const [error, setError] = useState('')
  const [info, setInfo] = useState('')
  const [busy, setBusy] = useState(false)

  const [firstName, setFirstName] = useState('')
  const [lastName, setLastName] = useState('')
  const [address, setAddress] = useState('')
  const [jobTitle, setJobTitle] = useState('')
  const [orgName, setOrgName] = useState('')
  const [birthYear, setBirthYear] = useState('')
  const [phone, setPhone] = useState('')
  const [country, setCountry] = useState('BJ')
  const [password2, setPassword2] = useState('')
  const [otp, setOtp] = useState('')
  const [accountType, setAccountType] = useState<'admin' | 'field'>('admin')

  const countries = useMemo(() => listCountries('fr'), [])

  useEffect(() => {
    const raw = window.location.hash.replace(/^#/, '')
    if (!raw) return
    const params = new URLSearchParams(raw)
    const type = params.get('type')
    const accessToken = params.get('access_token')
    if (!accessToken) return
    if (type !== 'signup' && type !== 'email' && type !== 'magiclink') return

    let cancelled = false
    ;(async () => {
      setBusy(true)
      setError('')
      setInfo('Confirmation email en cours…')
      try {
        const res = await confirmSupabaseApi(accessToken)
        if (cancelled) return
        setEmail(res.email || '')
        setPendingEmail(res.email || '')
        setInfo(res.message)
        setView('login')
      } catch (err) {
        if (!cancelled) setError((err as Error).message)
      } finally {
        window.history.replaceState(
          null,
          '',
          `${window.location.pathname}${window.location.search}`,
        )
        if (!cancelled) setBusy(false)
      }
    })()
    return () => {
      cancelled = true
    }
  }, [])

  async function submitLogin(e: React.FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError('')
    setInfo('')
    try {
      const res = await loginApi(email.trim(), password)
      const session: Session = {
        access_token: res.access_token,
        user_id: res.user_id,
        email: res.email,
        full_name: res.full_name,
        organization_id: res.organization_id,
        roles: res.roles,
      }
      saveSession(session)
      onLogin(session)
    } catch (err) {
      const msg = (err as Error).message
      setError(msg)
      if (msg.includes('non vérifié') || msg.includes('403')) {
        setPendingEmail(email.trim())
        setView('verify')
      }
    } finally {
      setBusy(false)
    }
  }

  async function submitRegister(e: React.FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError('')
    setInfo('')
    if (password !== password2) {
      setError('Les mots de passe ne correspondent pas.')
      setBusy(false)
      return
    }
    try {
      const res = await registerApi({
        first_name: firstName.trim(),
        last_name: lastName.trim(),
        address: address.trim(),
        email: email.trim().toLowerCase(),
        password,
        job_title: jobTitle.trim(),
        organization_name: orgName.trim(),
        birth_year: Number(birthYear),
        phone: phone.trim(),
        country_code: country,
        account_type: accountType,
      })
      setPendingEmail(res.email)
      setInfo(res.message)
      setView('verify')
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  async function submitVerify(e: React.FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError('')
    setInfo('')
    try {
      const res = await verifyEmailApi(pendingEmail || email.trim(), otp.trim())
      setInfo(res.message)
      setView('login')
      setPassword('')
      setOtp('')
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  async function resend() {
    setBusy(true)
    setError('')
    try {
      const res = await resendCodeApi(pendingEmail || email.trim())
      setInfo(res.message)
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  if (view === 'register') {
    return (
      <AuthShell title="Créer un compte">
        <p className="muted">
          Renseignez vos informations. Un code de vérification sera envoyé
          à votre adresse email.
        </p>
        <form onSubmit={submitRegister}>
          <label>
            Prénom
            <input required value={firstName} onChange={(e) => setFirstName(e.target.value)} />
          </label>
          <label>
            Nom
            <input required value={lastName} onChange={(e) => setLastName(e.target.value)} />
          </label>
          <label>
            Adresse
            <input required value={address} onChange={(e) => setAddress(e.target.value)} />
          </label>
          <label>
            Email
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </label>
          <label>
            Mot de passe
            <input
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </label>
          <label>
            Confirmer le mot de passe
            <input
              type="password"
              required
              minLength={8}
              value={password2}
              onChange={(e) => setPassword2(e.target.value)}
            />
          </label>
          <label>
            Métier / fonction
            <input required value={jobTitle} onChange={(e) => setJobTitle(e.target.value)} />
          </label>
          <label>
            Organisation
            <input required value={orgName} onChange={(e) => setOrgName(e.target.value)} />
          </label>
          <label>
            Année de naissance
            <input
              type="number"
              required
              min={1920}
              max={2015}
              value={birthYear}
              onChange={(e) => setBirthYear(e.target.value)}
            />
          </label>
          <label>
            Téléphone
            <input required value={phone} onChange={(e) => setPhone(e.target.value)} />
          </label>
          <label>
            Pays
            <select required value={country} onChange={(e) => setCountry(e.target.value)}>
              {countries.map((c) => (
                <option key={c.code} value={c.code}>
                  {c.name}
                </option>
              ))}
            </select>
          </label>
          <fieldset className="account-type">
            <legend>Type de compte</legend>
            <label className="radio-row">
              <input
                type="radio"
                name="account_type"
                checked={accountType === 'admin'}
                onChange={() => setAccountType('admin')}
              />
              <span>
                <b>Responsable / Admin</b>
                <small className="muted">
                  {' '}
                  — revue des preuves, budget, indicateurs, rapports
                </small>
              </span>
            </label>
            <label className="radio-row">
              <input
                type="radio"
                name="account_type"
                checked={accountType === 'field'}
                onChange={() => setAccountType('field')}
              />
              <span>
                <b>Agent terrain</b>
                <small className="muted">
                  {' '}
                  — collecte d’activités et de preuves sur le terrain
                </small>
              </span>
            </label>
          </fieldset>
          <button disabled={busy}>{busy ? 'Inscription…' : "S'inscrire"}</button>
        </form>
        <p className="muted">
          Déjà un compte ?{' '}
          <button type="button" className="linkish" onClick={() => { setView('login'); setError('') }}>
            Se connecter
          </button>
        </p>
        {error && <p className="error">{error}</p>}
        {info && <p className="muted">{info}</p>}
      </AuthShell>
    )
  }

  if (view === 'verify') {
    return (
      <AuthShell title="Vérifier votre email">
        <p className="muted">
          Un code à 6 chiffres a été envoyé à{' '}
          <code>{pendingEmail || email}</code>. Saisissez-le pour activer
          votre compte.
        </p>
        <form onSubmit={submitVerify}>
          <label>
            Code
            <input
              required
              inputMode="numeric"
              pattern="[0-9]{6}"
              maxLength={6}
              value={otp}
              onChange={(e) => setOtp(e.target.value)}
            />
          </label>
          <button disabled={busy}>{busy ? 'Validation…' : 'Valider'}</button>
        </form>
        <p className="muted">
          <button type="button" className="linkish" disabled={busy} onClick={() => void resend()}>
            Renvoyer le code
          </button>
          {' · '}
          <button type="button" className="linkish" onClick={() => { setView('login'); setError('') }}>
            Retour connexion
          </button>
        </p>
        {error && <p className="error">{error}</p>}
        {info && <p className="muted">{info}</p>}
      </AuthShell>
    )
  }

  return (
    <AuthShell title="Se connecter">
      <p className="muted">
        FieldProof relie les activités de terrain, les preuves et le suivi
        du projet. Créez un compte ou connectez-vous avec vos identifiants.
      </p>
      <p className="muted" style={{ fontSize: '0.9rem' }}>
        Démo Paix du Monde (données multi-pays) :{' '}
        <code>admin.pmsf@demo.fieldproof.local</code> /{' '}
        <code>demo-pmsf-change-me</code>
        <br />
        Démo IFRIZ (autre org) :{' '}
        <code>admin@demo.fieldproof.local</code>
      </p>
      <form onSubmit={submitLogin}>
        <label>
          Email
          <input
            type="email"
            required
            autoComplete="username"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </label>
        <label>
          Mot de passe
          <input
            type="password"
            required
            minLength={6}
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </label>
        <button disabled={busy}>{busy ? 'Connexion…' : 'Entrer'}</button>
      </form>
      <p className="muted">
        Pas encore de compte ?{' '}
        <button type="button" className="linkish" onClick={() => { setView('register'); setError('') }}>
          S&apos;inscrire
        </button>
      </p>
      {error && <p className="error">{error}</p>}
      {info && <p className="muted">{info}</p>}
    </AuthShell>
  )
}

function IndicatorsEvolutionPage() {
  const [rows, setRows] = useState<
    {
      code: string
      name: string
      unit: string
      target: number | null
      t1: number | null
      t2: number | null
      t3: number | null
      t4: number | null
    }[]
  >([])
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false
    setError('')
    void (async () => {
      try {
        const [inds, vals, targets] = await Promise.all([
          fetchList('/api/v1/indicators'),
          apiGet('/api/v1/indicator-values') as Promise<ListResponse>,
          apiGet('/api/v1/indicator-targets').catch(() => ({
            items: [],
          })) as Promise<{ items: Record<string, unknown>[] }>,
        ])
        if (cancelled) return
        const values = (vals.items ?? []) as Record<string, unknown>[]
        const tgs = (targets.items ?? []) as Record<string, unknown>[]
        const byIndPeriod = new Map<string, number>()
        for (const v of values) {
          const key = `${String(v.indicator_id)}::${String(v.period_label)}`
          byIndPeriod.set(key, Number(v.actual_value))
        }
        const targetByInd = new Map<string, number>()
        for (const t of tgs) {
          if (String(t.period_label) === '2026') {
            targetByInd.set(String(t.indicator_id), Number(t.target_value))
          }
        }
        setRows(
          inds.items.map((ind) => {
            const id = String(ind.id)
            const pick = (period: string) => {
              const n = byIndPeriod.get(`${id}::${period}`)
              return n === undefined || Number.isNaN(n) ? null : n
            }
            return {
              code: String(ind.code ?? ''),
              name: String(ind.name ?? ''),
              unit: String(ind.unit ?? ''),
              target: targetByInd.get(id) ?? null,
              t1: pick('2026-T1'),
              t2: pick('2026-T2'),
              t3: pick('2026-T3'),
              t4: pick('2026-T4'),
            }
          }),
        )
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : String(err))
      }
    })()
    return () => {
      cancelled = true
    }
  }, [])

  const fmt = (n: number | null) => (n === null ? '—' : String(n))

  return (
    <section className="panel">
      <small>MODULE M&E</small>
      <h2>Indicateurs — évolution 2026</h2>
      <p className="muted">
        Valeurs cumulatives trimestrielles (T1–T4) face à la cible annuelle.
      </p>
      {error && <p className="error">{error}</p>}
      {!error && rows.length === 0 && <p className="muted">Chargement…</p>}
      {rows.length > 0 && (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Code</th>
                <th>Nom</th>
                <th>Unité</th>
                <th>Cible 2026</th>
                <th>T1</th>
                <th>T2</th>
                <th>T3</th>
                <th>T4</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.code}>
                  <td>{r.code}</td>
                  <td>{r.name}</td>
                  <td>{r.unit || '—'}</td>
                  <td>{fmt(r.target)}</td>
                  <td>{fmt(r.t1)}</td>
                  <td>{fmt(r.t2)}</td>
                  <td>{fmt(r.t3)}</td>
                  <td>{fmt(r.t4)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <small className="muted">{rows.length} indicateur(s)</small>
        </div>
      )}
    </section>
  )
}

function DocumentsPage() {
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
    let cancelled = false
    void apiGet('/api/v1/org-documents')
      .then((res) => {
        if (cancelled) return
        const data = res as { items?: typeof items }
        setItems(data.items ?? [])
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message)
      })
    return () => {
      cancelled = true
    }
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
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setBusySlug('')
    }
  }

  return (
    <section className="panel">
      <small>MODULE M&E</small>
      <h2>Documents à télécharger</h2>
      <p className="muted">
        Onglet <b>Documents</b> (mode Terrain / M&E) — document de projet, PTBA
        2026, convention, cadre logique et modèles du pack Paix du Monde
        (fiction démo). Aussi disponible dans Admin → Documents.
      </p>
      {error && <p className="error">{error}</p>}
      {!error && items.length === 0 && (
        <p className="muted">Aucun document pour cette organisation.</p>
      )}
      {items.length > 0 && (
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

function ModuleList({
  title,
  subtitle,
  path,
  columns,
}: {
  title: string
  subtitle: string
  path: string
  columns: { key: string; label: string }[]
}) {
  const [data, setData] = useState<ListResponse | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false
    setError('')
    setData(null)
    void fetchList(path)
      .then((res) => {
        if (!cancelled) setData(res)
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message)
      })
    return () => {
      cancelled = true
    }
  }, [path])

  return (
    <section className="panel">
      <small>MODULE M&E</small>
      <h2>{title}</h2>
      <p className="muted">{subtitle}</p>
      {error && <p className="error">{error}</p>}
      {!error && !data && <p className="muted">Chargement…</p>}
      {data && data.items.length === 0 && (
        <p className="muted">Aucune donnée.</p>
      )}
      {data && data.items.length > 0 && (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                {columns.map((c) => (
                  <th key={c.key}>{c.label}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.items.map((row, i) => (
                <tr key={String(row.id ?? i)}>
                  {columns.map((c) => (
                    <td key={c.key}>{String(row[c.key] ?? '—')}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
          <small className="muted">{data.count} élément(s)</small>
        </div>
      )}
    </section>
  )
}

type PtbaNodeOpt = { id: string; code: string; title: string; level_key: string }

function CollectPage({ orgId }: { orgId: string }) {
  const deviceId = getDeviceId()
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [ptbaNodeId, setPtbaNodeId] = useState('')
  const [ptbaNodes, setPtbaNodes] = useState<PtbaNodeOpt[]>([])
  const [ptbaStatus, setPtbaStatus] = useState<'loading' | 'ready' | 'error'>(
    'loading',
  )
  const [photo, setPhoto] = useState<File | null>(null)
  const [includeGps, setIncludeGps] = useState(true)
  const [rows, setRows] = useState<Activity[]>([])
  const [evidences, setEvidences] = useState<Evidence[]>([])
  const [online, setOnline] = useState(navigator.onLine)
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const ptbaLoadGen = useRef(0)

  async function refresh() {
    setRows(await db.activities.orderBy('activityDate').reverse().toArray())
    setEvidences(await db.evidences.orderBy('capturedAt').reverse().toArray())
  }

  async function loadPtbaNodes() {
    const gen = ++ptbaLoadGen.current
    setPtbaStatus('loading')
    try {
      const ptbas = await fetchList(
        `/api/v1/ptbas?organization_id=${encodeURIComponent(orgId)}`,
      )
      const all: PtbaNodeOpt[] = []
      for (const p of ptbas.items) {
        const nodes = await fetchList(`/api/v1/ptbas/${String(p.id)}/nodes`)
        for (const n of nodes.items) {
          if (String(n.level_key) === 'activity') {
            all.push({
              id: String(n.id),
              code: String(n.code ?? ''),
              title: String(n.title ?? ''),
              level_key: String(n.level_key),
            })
          }
        }
      }
      if (gen !== ptbaLoadGen.current) return
      setPtbaNodes(all)
      setPtbaNodeId((prev) =>
        prev && all.some((n) => n.id === prev) ? prev : (all[0]?.id ?? ''),
      )
      setPtbaStatus('ready')
    } catch {
      if (gen !== ptbaLoadGen.current) return
      setPtbaStatus(navigator.onLine ? 'error' : 'ready')
    }
  }

  async function sync() {
    if (!navigator.onLine) {
      setMessage('Hors connexion : les données restent sur cet appareil.')
      return
    }
    setBusy(true)
    try {
      const results = await syncPending()
      const synced = results.filter(
        (x) => x === 'synced' || x === 'already_processed',
      ).length
      const errors = results.filter((x) => x === 'error').length
      setMessage(
        errors
          ? `${synced} élément(s) synchronisé(s), ${errors} erreur(s).`
          : `${synced} élément(s) synchronisé(s).`,
      )
      await refresh()
    } finally {
      setBusy(false)
    }
  }

  useEffect(() => {
    void refresh()
    void loadPtbaNodes()
    const onOnline = () => {
      setOnline(true)
      void loadPtbaNodes()
      void sync()
    }
    const onOffline = () => setOnline(false)
    window.addEventListener('online', onOnline)
    window.addEventListener('offline', onOffline)
    return () => {
      window.removeEventListener('online', onOnline)
      window.removeEventListener('offline', onOffline)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [orgId])

  async function add(e: React.FormEvent) {
    e.preventDefault()
    if (ptbaStatus === 'loading' || !ptbaNodeId) {
      setMessage(
        ptbaStatus === 'loading'
          ? 'PTBA en cours de chargement — réessayez dans un instant.'
          : 'Sélectionnez une activité PTBA avant d’enregistrer.',
      )
      return
    }
    setBusy(true)
    try {
      const now = new Date().toISOString()
      const activityId = uid()
      let latitude: number | undefined
      let longitude: number | undefined
      let gpsAccuracyM: number | undefined

      if (includeGps) {
        const gps = await captureGps()
        if (gps) {
          latitude = gps.latitude
          longitude = gps.longitude
          gpsAccuracyM = gps.accuracyM
        }
      }

      await db.activities.add({
        id: activityId,
        operationId: uid(),
        organizationId: orgId,
        ptbaNodeId,
        title: title.trim(),
        description,
        activityDate: now,
        clientCreatedAt: now,
        deviceId,
        latitude,
        longitude,
        gpsAccuracyM,
        syncStatus: 'pending',
      })

      if (photo) {
        const buffer = await photo.arrayBuffer()
        const hash = await sha256Hex(buffer)
        const blobBase64 = await fileToBase64(photo)
        await db.evidences.add({
          id: uid(),
          operationId: uid(),
          activityId,
          organizationId: orgId,
          fileName: photo.name || `photo-${activityId}.jpg`,
          mimeType: photo.type || 'image/jpeg',
          sizeBytes: photo.size,
          contentSha256: hash,
          blobBase64,
          capturedAt: now,
          clientCreatedAt: now,
          deviceId,
          latitude,
          longitude,
          gpsAccuracyM,
          syncStatus: 'pending',
        })
      }

      setTitle('')
      setDescription('')
      setPhoto(null)
      setMessage(
        photo
          ? 'Activité et photo sauvegardées localement (non vérifiées).'
          : 'Activité sauvegardée localement (non vérifiée).',
      )
      await refresh()
    } finally {
      setBusy(false)
    }
  }

  const pendingCount =
    rows.filter((x) => x.syncStatus !== 'synced').length +
    evidences.filter((x) => x.syncStatus !== 'synced').length

  return (
    <>
      <section className="hero">
        <small>ESPACE TERRAIN · HORS LIGNE</small>
        <h1>
          Noter l&apos;activité,
          <br />
          <i>joindre la preuve.</i>
        </h1>
        <p>
          Saisissez une activité, une photo et le GPS même sans réseau. La
          validation S&E se fait plus tard, en Admin — jamais automatiquement.
        </p>
        <span className={online ? 'online' : 'offline'}>
          {online ? 'En ligne' : 'Hors ligne'}
        </span>
      </section>

      <section className="stats">
        <div>
          <b>{rows.length}</b>
          <small>Activités locales</small>
        </div>
        <div>
          <b>{pendingCount}</b>
          <small>En attente de sync</small>
        </div>
        <div>
          <b>{evidences.length}</b>
          <small>Preuves photos</small>
        </div>
      </section>

      <section className="panel">
        <small>NOUVELLE COLLECTE</small>
        <h2>Enregistrer une activité</h2>
        <form onSubmit={add}>
          <label>
            Activité PTBA
            <select
              required
              value={ptbaNodeId}
              onChange={(e) => setPtbaNodeId(e.target.value)}
              disabled={ptbaStatus === 'loading' || ptbaNodes.length === 0}
            >
              {ptbaNodes.length === 0 ? (
                <option value="">
                  {ptbaStatus === 'loading'
                    ? 'Chargement PTBA…'
                    : 'Aucun nœud PTBA (seed démo / hors ligne)'}
                </option>
              ) : (
                ptbaNodes.map((n) => (
                  <option key={n.id} value={n.id}>
                    {n.code} — {n.title}
                  </option>
                ))
              )}
            </select>
          </label>
          {ptbaStatus === 'loading' && ptbaNodes.length > 0 && (
            <p className="muted loading-hint" aria-live="polite" role="status">
              Actualisation PTBA…
            </p>
          )}
          {ptbaStatus === 'error' && (
            <p className="message warn">
              Impossible de charger le PTBA.{' '}
              <button
                type="button"
                className="secondary"
                disabled={busy}
                onClick={() => void loadPtbaNodes()}
              >
                Réessayer
              </button>
            </p>
          )}
          <label>
            Titre
            <input
              required
              minLength={2}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Ex. Formation des producteurs"
            />
          </label>
          <label>
            Description
            <textarea
              rows={3}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Lieu, participants, observations..."
            />
          </label>
          <label className="check">
            <input
              type="checkbox"
              checked={includeGps}
              onChange={(e) => setIncludeGps(e.target.checked)}
            />
            Capturer la position GPS
          </label>
          <label>
            Photographie (preuve)
            <input
              type="file"
              accept="image/*"
              capture="environment"
              onChange={(e) => setPhoto(e.target.files?.[0] ?? null)}
            />
          </label>
          <button disabled={busy}>
            {busy ? 'Enregistrement…' : "Enregistrer sur l'appareil"}
          </button>
        </form>
        {message && <p className="message">{message}</p>}
      </section>

      <section className="panel">
        <div className="row">
          <div>
            <small>CARNET DE TERRAIN</small>
            <h2>Activités récentes</h2>
          </div>
          <button className="secondary" onClick={sync} disabled={busy || !online}>
            {busy ? 'Synchronisation…' : 'Synchroniser'}
          </button>
        </div>
        {rows.length === 0 ? (
          <p className="muted">Aucune activité pour le moment.</p>
        ) : (
          rows.map((a) => {
            const photos = evidences.filter((ev) => ev.activityId === a.id)
            return (
              <article key={a.id}>
                <b>{a.title}</b>
                <p>{a.description || 'Sans description'}</p>
                <small>
                  {new Date(a.activityDate).toLocaleString('fr-FR')} · {a.syncStatus}
                  {a.ptbaNodeId ? ` · PTBA ${a.ptbaNodeId.slice(0, 8)}…` : ' · PTBA manquant'}
                  {a.latitude != null && a.longitude != null
                    ? ` · GPS ${a.latitude.toFixed(5)}, ${a.longitude.toFixed(5)}`
                    : ' · GPS absent'}
                  {photos.length > 0 ? ` · ${photos.length} photo(s)` : ''}
                </small>
                {!a.ptbaNodeId && ptbaNodes.length > 0 && (
                  <label>
                    Relier au PTBA
                    <select
                      defaultValue=""
                      onChange={(e) => {
                        const id = e.target.value
                        if (!id) return
                        void db.activities.update(a.id, {
                          ptbaNodeId: id,
                          syncStatus: 'pending',
                          lastError: undefined,
                        }).then(() => refresh())
                      }}
                    >
                      <option value="">Choisir…</option>
                      {ptbaNodes.map((n) => (
                        <option key={n.id} value={n.id}>
                          {n.code} — {n.title}
                        </option>
                      ))}
                    </select>
                  </label>
                )}
                {a.lastError && <p className="error">{a.lastError}</p>}
              </article>
            )
          })
        )}
      </section>
    </>
  )
}

export default function App() {
  const [session, setSession] = useState<Session | null>(() => loadSession())
  const [mode, setMode] = useState<AppMode>('field')
  const [module, setModule] = useState<ModuleId>(() => {
    try {
      return localStorage.getItem('fp_purpose_seen') ? 'collect' : 'why'
    } catch {
      return 'why'
    }
  })
  const [adminTab, setAdminTab] = useState<AdminTab>('dashboard')
  const [purposeOpen, setPurposeOpen] = useState(false)
  const [online, setOnline] = useState<boolean>(() =>
    typeof navigator !== 'undefined' ? navigator.onLine : true,
  )

  useEffect(() => {
    const up = () => setOnline(true)
    const down = () => setOnline(false)
    window.addEventListener('online', up)
    window.addEventListener('offline', down)
    return () => {
      window.removeEventListener('online', up)
      window.removeEventListener('offline', down)
    }
  }, [])

  if (!session) {
    return <LoginScreen onLogin={setSession} />
  }

  const orgId = session.organization_id
  const canAdmin = isAdminRole(session.roles)

  const fieldNavItems: NavItem[] = [
    {
      id: 'why',
      label: 'Accueil & Vision',
      group: 'Vue d’ensemble',
      icon: <IconHome size={17} />,
      keywords: 'accueil vision guide pourquoi coopérative bailleur',
      mode: 'field',
      onSelect: () => {
        setMode('field')
        setModule('why')
      },
    },
    {
      id: 'collect',
      label: 'Collecte terrain',
      group: 'Opérations terrain',
      icon: <IconCamera size={17} />,
      badge: 'Offline',
      keywords: 'saisie photo gps hors ligne sync activité',
      mode: 'field',
      onSelect: () => {
        setMode('field')
        setModule('collect')
      },
    },
    {
      id: 'conventions',
      label: 'Conventions',
      group: 'Cadre de projet',
      icon: <IconFileSignature size={17} />,
      keywords: 'bailleur financement accord contrat',
      mode: 'field',
      onSelect: () => {
        setMode('field')
        setModule('conventions')
      },
    },
    {
      id: 'projects',
      label: 'Projets',
      group: 'Cadre de projet',
      icon: <IconBriefcase size={17} />,
      keywords: 'programme filière portefeuille',
      mode: 'field',
      onSelect: () => {
        setMode('field')
        setModule('projects')
      },
    },
    {
      id: 'framework',
      label: 'Cadre logique',
      group: 'Cadre de projet',
      icon: <IconLayers size={17} />,
      keywords: 'résultats gar objectifs effets',
      mode: 'field',
      onSelect: () => {
        setMode('field')
        setModule('framework')
      },
    },
    {
      id: 'ptba',
      label: 'PTBA annuel',
      group: 'Cadre de projet',
      icon: <IconCalendar size={17} />,
      keywords: 'planning activités budget annuel',
      mode: 'field',
      onSelect: () => {
        setMode('field')
        setModule('ptba')
      },
    },
    {
      id: 'indicators',
      label: 'Indicateurs',
      group: 'Suivi & Capitalisation',
      icon: <IconTrending size={17} />,
      keywords: 'cible réalisation baseline rag performance',
      mode: 'field',
      onSelect: () => {
        setMode('field')
        setModule('indicators')
      },
    },
    {
      id: 'documents',
      label: 'Documents',
      group: 'Suivi & Capitalisation',
      icon: <IconFolder size={17} />,
      keywords: 'modèles fiches procédures téléchargement',
      mode: 'field',
      onSelect: () => {
        setMode('field')
        setModule('documents')
      },
    },
    {
      id: 'reports',
      label: 'Rapports',
      group: 'Suivi & Capitalisation',
      icon: <IconReport size={17} />,
      keywords: 'trimestriel annuel capitalisation',
      mode: 'field',
      onSelect: () => {
        setMode('field')
        setModule('reports')
      },
    },
  ]

  const adminNavItems: NavItem[] = [
    {
      id: 'dashboard',
      label: 'Tableau de bord',
      group: 'Vue d’ensemble',
      icon: <IconDashboard size={17} />,
      keywords: 'kpi synthèse graphiques pilotage',
      mode: 'admin',
      onSelect: () => {
        setMode('admin')
        setAdminTab('dashboard')
      },
    },
    {
      id: 'pilotage',
      label: 'Pilotage org',
      group: 'Vue d’ensemble',
      icon: <IconCompass size={17} />,
      keywords: 'livrables bailleur feedback communauté questions',
      mode: 'admin',
      onSelect: () => {
        setMode('admin')
        setAdminTab('pilotage')
      },
    },
    {
      id: 'review',
      label: 'Revue des preuves',
      group: 'Opérations & Qualité',
      icon: <IconCheckShield size={17} />,
      keywords: 'validation rejet doublon photo sha256',
      mode: 'admin',
      onSelect: () => {
        setMode('admin')
        setAdminTab('review')
      },
    },
    {
      id: 'beneficiaries',
      label: 'Bénéficiaires',
      group: 'Opérations & Qualité',
      icon: <IconUsers size={17} />,
      keywords: 'coopérative producteurs présences participants',
      mode: 'admin',
      onSelect: () => {
        setMode('admin')
        setAdminTab('beneficiaries')
      },
    },
    {
      id: 'imports',
      label: 'Imports CSV / Excel',
      group: 'Opérations & Qualité',
      icon: <IconUpload size={17} />,
      keywords: 'importer données ptba budget indicateurs',
      mode: 'admin',
      onSelect: () => {
        setMode('admin')
        setAdminTab('imports')
      },
    },
    {
      id: 'finance',
      label: 'Budget & Exécution',
      group: 'Finances & Marchés',
      icon: <IconWallet size={17} />,
      keywords: 'prévu engagé payé dépenses paiements',
      mode: 'admin',
      onSelect: () => {
        setMode('admin')
        setAdminTab('finance')
      },
    },
    {
      id: 'procurement',
      label: 'Passation de marchés',
      group: 'Finances & Marchés',
      icon: <IconScale size={17} />,
      badge: 'PPM',
      keywords: 'dao ami dp aoo gré à gré ano bailleur contrat fournisseur',
      mode: 'admin',
      onSelect: () => {
        setMode('admin')
        setAdminTab('procurement')
      },
    },
    {
      id: 'indicators',
      label: 'Suivi indicateurs',
      group: 'S&E & Reporting',
      icon: <IconTrending size={17} />,
      keywords: 'rag performance cibles réalisations',
      mode: 'admin',
      onSelect: () => {
        setMode('admin')
        setAdminTab('indicators')
      },
    },
    {
      id: 'documents',
      label: 'Documents & Manuels',
      group: 'S&E & Reporting',
      icon: <IconFolder size={17} />,
      keywords: 'manuel procédures modèle pv présence',
      mode: 'admin',
      onSelect: () => {
        setMode('admin')
        setAdminTab('documents')
      },
    },
    {
      id: 'reports',
      label: 'Rapports bailleurs',
      group: 'S&E & Reporting',
      icon: <IconReport size={17} />,
      keywords: 'générer ia enrichir validation export',
      mode: 'admin',
      onSelect: () => {
        setMode('admin')
        setAdminTab('reports')
      },
    },
    {
      id: 'alerts',
      label: 'Alertes & Qualité',
      group: 'Intelligence IA',
      icon: <IconBell size={17} />,
      keywords: 'anomalies retards écarts qualité données',
      mode: 'admin',
      onSelect: () => {
        setMode('admin')
        setAdminTab('alerts')
      },
    },
    {
      id: 'intelligence',
      label: 'Assistants IA',
      group: 'Intelligence IA',
      icon: <IconSparkles size={17} />,
      keywords: 'llm assistant questions sources citations',
      mode: 'admin',
      onSelect: () => {
        setMode('admin')
        setAdminTab('intelligence')
      },
    },
    {
      id: 'aiKeys',
      label: 'IA & Clés BYOK',
      group: 'Intelligence IA',
      icon: <IconKey size={17} />,
      keywords: 'groq gemini claude api key chiffrée',
      mode: 'admin',
      onSelect: () => {
        setMode('admin')
        setAdminTab('aiKeys')
      },
    },
    {
      id: 'governance',
      label: 'Audit & Sécurité',
      group: 'Confiance & Conformité',
      icon: <IconLock size={17} />,
      badge: 'RGPD',
      keywords: 'sécurité vie privée rbac journal audit export sha256 conformité',
      mode: 'admin',
      onSelect: () => {
        setMode('admin')
        setAdminTab('governance')
      },
    },
  ]

  const activeItems = mode === 'admin' && canAdmin ? adminNavItems : fieldNavItems
  const activeId = mode === 'admin' && canAdmin ? adminTab : module
  const activeMeta =
    activeItems.find((i) => i.id === activeId) ?? activeItems[0]
  const paletteItems = canAdmin
    ? [...adminNavItems, ...fieldNavItems]
    : fieldNavItems

  return (
    <>
      <AppShell
        mode={mode === 'admin' && canAdmin ? 'admin' : 'field'}
        canAdmin={canAdmin}
        userName={session.full_name}
        userRoles={session.roles}
        online={online}
        activeId={activeId}
        activeLabel={activeMeta.label}
        activeGroup={activeMeta.group}
        navItems={activeItems}
        paletteItems={paletteItems}
        onSwitchMode={(next) => {
          if (next === 'admin' && !canAdmin) return
          setMode(next)
        }}
        onOpenPurpose={() => setPurposeOpen(true)}
        onLogout={() => {
          clearSession()
          setSession(null)
        }}
      >
        {mode === 'admin' && canAdmin ? (
          <AdminApp
            organizationId={orgId}
            activeTab={adminTab}
            onTabChange={setAdminTab}
            onGoField={() => {
              setMode('field')
              setModule('collect')
            }}
          />
        ) : (
          <>
            {module === 'why' && (
              <>
                <ValueChainBanner
                  onGoField={() => {
                    localStorage.setItem('fp_purpose_seen', '1')
                    setModule('collect')
                  }}
                  onGoProcurement={
                    canAdmin
                      ? () => {
                          setMode('admin')
                          setAdminTab('procurement')
                        }
                      : undefined
                  }
                  onGoGovernance={
                    canAdmin
                      ? () => {
                          setMode('admin')
                          setAdminTab('governance')
                        }
                      : undefined
                  }
                />
                <PurposeBubble
                  embedded
                  onGoCollect={() => {
                    localStorage.setItem('fp_purpose_seen', '1')
                    setModule('collect')
                  }}
                  onGoAdmin={
                    canAdmin
                      ? () => {
                          localStorage.setItem('fp_purpose_seen', '1')
                          setMode('admin')
                        }
                      : undefined
                  }
                />
              </>
            )}
            {module === 'collect' && <CollectPage orgId={orgId} />}
            {module === 'projects' && (
              <ModuleList
                title="Projets"
                subtitle="Les projets rattachés à votre organisation (toutes filières)."
                path={`/api/v1/projects?organization_id=${orgId}`}
                columns={[
                  { key: 'code', label: 'Code' },
                  { key: 'title', label: 'Titre' },
                  { key: 'status', label: 'Statut' },
                  { key: 'sector', label: 'Secteur' },
                ]}
              />
            )}
            {module === 'conventions' && (
              <ModuleList
                title="Conventions et financements"
                subtitle="Accords, bailleurs et montants contractualisés."
                path={`/api/v1/conventions?organization_id=${orgId}`}
                columns={[
                  { key: 'code', label: 'Code' },
                  { key: 'title', label: 'Titre' },
                  { key: 'status', label: 'Statut' },
                  { key: 'amount_total', label: 'Montant' },
                  { key: 'currency', label: 'Devise' },
                ]}
              />
            )}
            {module === 'framework' && (
              <ModuleList
                title="Cadre de résultats"
                subtitle="Objectifs, effets et résultats suivis (GAR)."
                path={`/api/v1/frameworks?organization_id=${orgId}`}
                columns={[
                  { key: 'name', label: 'Nom' },
                  { key: 'scope', label: 'Périmètre' },
                ]}
              />
            )}
            {module === 'indicators' && <IndicatorsEvolutionPage />}
            {module === 'documents' && <DocumentsPage />}
            {module === 'ptba' && (
              <ModuleList
                title="PTBA annuel"
                subtitle="De l’objectif stratégique jusqu’à l’activité."
                path={`/api/v1/ptbas?organization_id=${orgId}`}
                columns={[
                  { key: 'year', label: 'Année' },
                  { key: 'title', label: 'Titre' },
                  { key: 'total_budget', label: 'Budget' },
                  { key: 'status', label: 'Statut' },
                ]}
              />
            )}
            {module === 'reports' && (
              <ModuleList
                title="Rapports"
                subtitle="Brouillons et livrables trimestriels ou annuels."
                path={`/api/v1/reports?organization_id=${orgId}`}
                columns={[
                  { key: 'report_type', label: 'Type' },
                  { key: 'period_label', label: 'Période' },
                  { key: 'title', label: 'Titre' },
                  { key: 'status', label: 'Statut' },
                ]}
              />
            )}
          </>
        )}
      </AppShell>

      <PurposeBubble
        open={purposeOpen}
        onOpenChange={setPurposeOpen}
        onGoCollect={() => {
          setMode('field')
          setModule('collect')
        }}
        onGoAdmin={() => {
          if (canAdmin) setMode('admin')
        }}
      />
    </>
  )
}
