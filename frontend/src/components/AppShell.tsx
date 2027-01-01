import { useEffect, useMemo, useState, type ReactNode } from 'react'
import {
  IconClose,
  IconHelp,
  IconLock,
  IconLogOut,
  IconMenu,
  IconSearch,
} from './Icons'

export type NavItem = {
  id: string
  label: string
  group: string
  icon: ReactNode
  badge?: string
  keywords?: string
  mode?: 'field' | 'admin'
  onSelect: () => void
}

type AppShellProps = {
  mode: 'field' | 'admin'
  canAdmin: boolean
  userName: string
  userRoles: string[]
  online: boolean
  activeId: string
  activeLabel: string
  activeGroup: string
  navItems: NavItem[]
  paletteItems: NavItem[]
  onSwitchMode: (mode: 'field' | 'admin') => void
  onOpenPurpose: () => void
  onLogout: () => void
  children: ReactNode
}

export default function AppShell({
  mode,
  canAdmin,
  userName,
  userRoles,
  online,
  activeId,
  activeLabel,
  activeGroup,
  navItems,
  paletteItems,
  onSwitchMode,
  onOpenPurpose,
  onLogout,
  children,
}: AppShellProps) {
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [paletteOpen, setPaletteOpen] = useState(false)
  const [query, setQuery] = useState('')

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        setPaletteOpen((v) => !v)
        setQuery('')
      } else if (e.key === 'Escape') {
        setPaletteOpen(false)
        setDrawerOpen(false)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  const groupedNav = useMemo(() => {
    const order: string[] = []
    const map = new Map<string, NavItem[]>()
    for (const item of navItems) {
      if (!map.has(item.group)) {
        map.set(item.group, [])
        order.push(item.group)
      }
      map.get(item.group)!.push(item)
    }
    return order.map((group) => ({ group, items: map.get(group)! }))
  }, [navItems])

  const filteredPalette = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return paletteItems
    return paletteItems.filter((it) =>
      `${it.label} ${it.group} ${it.keywords ?? ''}`.toLowerCase().includes(q),
    )
  }, [paletteItems, query])

  function handleSelect(item: NavItem) {
    item.onSelect()
    setDrawerOpen(false)
    setPaletteOpen(false)
    setQuery('')
  }

  return (
    <div className="fp-shell">
      {drawerOpen && (
        <div
          className="fp-backdrop"
          onClick={() => setDrawerOpen(false)}
          aria-hidden
        />
      )}

      <aside
        className={`fp-sidebar ${drawerOpen ? 'is-open' : ''}`}
        aria-label="Navigation principale"
      >
        <div className="fp-sidebar-brand">
          <img
            src="/fieldproof_ai_logo.png"
            alt="FieldProof AI"
            className="brand-logo"
            width={40}
            height={40}
          />
          <div className="fp-brand-text">
            <b>FieldProof AI</b>
            <small>GAR · S&E · Marchés · Audit</small>
          </div>
          <button
            type="button"
            className="fp-icon-btn fp-mobile-only"
            aria-label="Fermer le menu"
            onClick={() => setDrawerOpen(false)}
          >
            <IconClose size={18} />
          </button>
        </div>

        <div className="fp-workspace-switch" role="group" aria-label="Espace de travail">
          <button
            type="button"
            className={mode === 'field' ? 'is-active' : ''}
            onClick={() => {
              onSwitchMode('field')
              setDrawerOpen(false)
            }}
          >
            Terrain
          </button>
          <button
            type="button"
            className={mode === 'admin' ? 'is-active' : ''}
            disabled={!canAdmin}
            title={canAdmin ? 'Espace Pilotage Admin' : 'Rôle admin requis'}
            onClick={() => {
              if (!canAdmin) return
              onSwitchMode('admin')
              setDrawerOpen(false)
            }}
          >
            Admin HQ
          </button>
        </div>

        <nav className="fp-nav-scroll">
          {groupedNav.map(({ group, items }) => (
            <div className="fp-nav-group" key={group}>
              <div className="fp-nav-group-label">{group}</div>
              {items.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  className={`fp-nav-item ${activeId === item.id ? 'is-active' : ''}`}
                  aria-current={activeId === item.id ? 'page' : undefined}
                  onClick={() => handleSelect(item)}
                >
                  <span className="fp-nav-icon">{item.icon}</span>
                  <span className="fp-nav-label">{item.label}</span>
                  {item.badge && <span className="fp-nav-badge">{item.badge}</span>}
                </button>
              ))}
            </div>
          ))}
        </nav>

        <div className="fp-sidebar-footer">
          <div className="fp-user-chip">
            <span className="fp-user-avatar" aria-hidden>
              {(userName || 'U').trim().charAt(0).toUpperCase()}
            </span>
            <div className="fp-user-meta">
              <b>{userName}</b>
              <small>{userRoles.slice(0, 2).join(' · ') || 'membre'}</small>
            </div>
          </div>
          <div className="fp-sidebar-actions">
            <button
              type="button"
              className="fp-ghost-btn"
              onClick={onOpenPurpose}
              title="Vision & Guide FieldProof"
            >
              <IconHelp size={15} /> Guide
            </button>
            <button
              type="button"
              className="fp-ghost-btn"
              onClick={onLogout}
              title="Se déconnecter"
            >
              <IconLogOut size={15} /> Quitter
            </button>
          </div>
        </div>
      </aside>

      <div className="fp-main-col">
        <header className="fp-topbar">
          <div className="fp-topbar-left">
            <button
              type="button"
              className="fp-icon-btn fp-mobile-only"
              aria-label="Ouvrir le menu"
              onClick={() => setDrawerOpen(true)}
            >
              <IconMenu size={20} />
            </button>
            <div className="fp-breadcrumb">
              <span>{mode === 'admin' ? 'Pilotage Admin' : 'Espace Terrain'}</span>
              <span className="fp-bc-sep">/</span>
              <span>{activeGroup}</span>
              <span className="fp-bc-sep">/</span>
              <b>{activeLabel}</b>
            </div>
          </div>

          <div className="fp-topbar-right">
            <button
              type="button"
              className="fp-search-trigger"
              onClick={() => {
                setPaletteOpen(true)
                setQuery('')
              }}
              aria-label="Recherche rapide (Ctrl+K)"
            >
              <IconSearch size={15} />
              <span>Aller à un module…</span>
              <kbd>Ctrl K</kbd>
            </button>

            <span
              className={`fp-status-pill ${online ? 'is-online' : 'is-offline'}`}
              title={
                online
                  ? 'Connexion active — synchronisation disponible'
                  : 'Mode hors ligne — les saisies restent sécurisées sur l’appareil'
              }
            >
              <span className="fp-status-dot" />
              {online ? 'En ligne' : 'Hors ligne'}
            </span>

            <a
              className="fp-topbar-link"
              href="/didacticiel.html"
              target="_blank"
              rel="noreferrer"
            >
              Didacticiel
            </a>
          </div>
        </header>

        <main className="fp-content">
          {children}
          <footer className="fp-footer">
            <span>
              <IconLock size={13} /> FieldProof AI 1.0 RC · Traçabilité SHA-256 ·
              Isolation multi-tenant · Validation humaine obligatoire
            </span>
            <span>Coopératives → Programmes nationaux → Bailleurs internationaux</span>
          </footer>
        </main>
      </div>

      {paletteOpen && (
        <div
          className="fp-palette-overlay"
          role="dialog"
          aria-modal="true"
          aria-label="Navigation rapide"
          onClick={() => setPaletteOpen(false)}
        >
          <div className="fp-palette" onClick={(e) => e.stopPropagation()}>
            <div className="fp-palette-input">
              <IconSearch size={18} />
              <input
                autoFocus
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Rechercher un module (marchés, audit, PTBA, budget, preuves, IA…)"
              />
              <button
                type="button"
                className="fp-icon-btn"
                onClick={() => setPaletteOpen(false)}
                aria-label="Fermer"
              >
                <IconClose size={16} />
              </button>
            </div>
            <div className="fp-palette-list">
              {filteredPalette.length === 0 ? (
                <p className="muted fp-palette-empty">
                  Aucun module trouvé pour « {query} ».
                </p>
              ) : (
                filteredPalette.map((item) => (
                  <button
                    key={`${item.mode ?? mode}-${item.id}`}
                    type="button"
                    className="fp-palette-row"
                    onClick={() => handleSelect(item)}
                  >
                    <span className="fp-nav-icon">{item.icon}</span>
                    <div>
                      <b>{item.label}</b>
                      <small>
                        {item.mode === 'admin' ? 'Admin HQ' : 'Espace Terrain'} ·{' '}
                        {item.group}
                      </small>
                    </div>
                  </button>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
