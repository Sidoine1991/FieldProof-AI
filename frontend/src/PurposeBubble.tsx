/**
 * Page « Pourquoi FieldProof » — présentation claire pour le public.
 * Appelé depuis App.tsx (bouton Pourquoi ?, module why, bulle d’accueil).
 * Images : /hero/* dans public/.
 */
import { useEffect, useId, useState } from 'react'

const CHAIN = [
  {
    step: '01',
    title: 'Cadrer le projet',
    detail:
      'On part de la convention et du projet : objectifs, résultats, indicateurs, PTBA. Chacun sait ce qui est prévu.',
  },
  {
    step: '02',
    title: 'Faire et noter sur le terrain',
    detail:
      'Les équipes enregistrent les activités, les photos et le GPS, même sans Internet. Le carnet reste sur le téléphone jusqu’à la sync.',
  },
  {
    step: '03',
    title: 'Contrôler les preuves',
    detail:
      'Après synchronisation, le S&E revoit les pièces : valider, rejeter ou demander un complément. Rien n’est validé tout seul.',
  },
  {
    step: '04',
    title: 'Comparer prévu et réalisé',
    detail:
      'Activités validées, indicateurs et budget (prévu → engagé → payé) se regardent ensemble pour voir les écarts.',
  },
  {
    step: '05',
    title: 'Rapporter et décider',
    detail:
      'Tableaux de bord, alertes et aides IA pour préparer un rapport. La décision finale reste humaine.',
  },
] as const

const DIMENSIONS = [
  {
    n: '01',
    title: 'Plan et engagements',
    text: 'Conventions, projets, objectifs, indicateurs (baseline, cibles) et PTBA, avec le budget associé.',
    img: '/hero/planning_gantt.jpg',
    alt: 'Planification et suivi de calendrier projet',
  },
  {
    n: '02',
    title: 'Collecte terrain',
    text: 'Saisie mobile hors ligne : observations, photos, documents, GPS. Synchronisation plus tard. Historique par activité.',
    img: '/hero/field_devices.jpg',
    alt: 'Équipes terrain avec appareils mobiles',
  },
  {
    n: '03',
    title: 'Preuves vérifiées',
    text: 'Chaque photo ou pièce est liée à une activité. Statuts : collectée → à revoir → validée, rejetée ou à compléter. L’IA peut signaler un doute ; c’est vous qui validez.',
    img: '/hero/field_tablet.jpg',
    alt: 'Collecte collaborative sur tablette terrain',
  },
  {
    n: '04',
    title: 'Suivi budgétaire simple',
    text: 'Montants prévus, engagés et payés, rapprochés de l’avancement physique. Complète la comptabilité, ne la remplace pas.',
    img: '/hero/budget_overview.png',
    alt: 'Vue d’ensemble budget prévu versus réalisé',
  },
  {
    n: '05',
    title: 'Pilotage au quotidien',
    text: 'Indicateurs, retards, alertes. Des assistants pour interroger les données et préparer une analyse — toujours avec sources.',
    img: '/hero/admin_dashboard.jpg',
    alt: 'Réunion de pilotage devant tableaux de bord',
  },
  {
    n: '06',
    title: 'Rapports et capitalisation',
    text: 'Brouillons de rapports, liste des pièces attendues par le bailleur, décisions et leçons retenues.',
    img: '/hero/admin_dashboard.jpg',
    alt: 'Analyse et capitalisation des résultats',
  },
] as const

const REFS = [
  'OCDE — gestion axée sur les résultats',
  'IATI — transparence de l’aide',
  'KoboToolbox — la collecte hors ligne n’est qu’un outil parmi d’autres',
  'PNUD — qualité des données',
  'OCDE — critères d’évaluation',
  'OCDE — gouvernance de l’IA (2024)',
] as const

type PurposeBubbleProps = {
  open?: boolean
  onOpenChange?: (open: boolean) => void
  embedded?: boolean
  onGoCollect?: () => void
  onGoAdmin?: () => void
}

export function PurposeContent({
  onGoCollect,
  onGoAdmin,
}: {
  onGoCollect?: () => void
  onGoAdmin?: () => void
}) {
  return (
    <div className="purpose-body">
      <p className="purpose-tagline">
        Noter ce qui se passe sur le terrain, vérifier les preuves, piloter le
        projet.
      </p>
      <p className="purpose-lead">
        FieldProof AI aide les organisations à{' '}
        <strong>garder le fil</strong> entre ce qui a été promis, ce qui a été
        fait, et ce qui peut être montré au bailleur. Ce n’est ni « encore une
        appli de formulaires », ni un remplacement de votre S&E ou de votre
        compta : c’est le lien entre les deux.
      </p>

      <div className="purpose-hero-grid" aria-hidden={false}>
        <figure>
          <img src="/hero/field_tablet.jpg" alt="Collecte terrain sur tablette" />
          <figcaption>Terrain — enregistrer les activités</figcaption>
        </figure>
        <figure>
          <img
            src="/hero/admin_dashboard.jpg"
            alt="Pilotage et tableaux de bord"
          />
          <figcaption>Admin — revoir et décider</figcaption>
        </figure>
      </div>

      <p>
        Entre la convention signée et le rapport final, il y a des formations,
        des listes de présence, des photos, des dépenses et des indicateurs.
        Souvent, tout cela vit dans des Excel, des dossiers photo et des Word
        séparés. FieldProof rassemble ces éléments dans un même parcours :
        prévu → réalisé → vérifié → rapporté.
      </p>

      <h3>Ce que vous gardez chez vous</h3>
      <ul>
        <li>Votre cadre logique et vos méthodes S&E</li>
        <li>La comptabilité, la paie et les achats</li>
        <li>Le contrôle interne et la validation humaine</li>
        <li>La responsabilité des décisions</li>
      </ul>

      <h3>Ce que FieldProof relie</h3>
      <ul>
        <li>Conventions, projets, objectifs et PTBA</li>
        <li>Activités prévues et ce qui a vraiment été fait</li>
        <li>Données terrain et justificatifs (preuves)</li>
        <li>Budget prévu, engagé et payé</li>
        <li>Indicateurs et rapports partenaires</li>
      </ul>

      <h3>Six volets</h3>
      <div className="purpose-dim-grid">
        {DIMENSIONS.map((d) => (
          <article key={d.n} className="purpose-dim">
            <img src={d.img} alt={d.alt} />
            <div>
              <small>
                {d.n}. {d.title}
              </small>
              <p>{d.text}</p>
            </div>
          </article>
        ))}
      </div>

      <h3>Le parcours en cinq étapes</h3>
      <ol className="purpose-journey">
        {CHAIN.map((j) => (
          <li key={j.step}>
            <span className="purpose-step" aria-hidden>
              {j.step}
            </span>
            <div>
              <b>{j.title}</b>
              <p>{j.detail}</p>
            </div>
          </li>
        ))}
      </ol>

      <h3>Deux espaces, une organisation</h3>
      <div className="purpose-spaces">
        <div>
          <b>Espace Terrain</b>
          <p>
            Pour les agents et animateurs : saisir une activité, joindre une
            photo, synchroniser quand le réseau revient.
          </p>
        </div>
        <div>
          <b>Espace Admin</b>
          <p>
            Pour le S&E, la coordination et la direction : revoir les preuves,
            suivre le budget, préparer les rapports.
          </p>
        </div>
      </div>

      <h3>L’IA aide, elle ne décide pas</h3>
      <p>
        Les assistants repèrent des manques, résument une période ou proposent
        un brouillon de rapport. Chaque réponse indique ses sources. La
        validation reste à l’équipe (principes OCDE sur la gouvernance de
        l’IA).
      </p>
      <p className="muted">
        Un contrôle d’intégrité du fichier (hash) montre que la photo n’a pas
        été altérée après coup. Il ne prouve pas à lui seul que la scène
        correspond à l’activité déclarée : la revue S&E reste nécessaire.
      </p>

      <h3>Références utiles</h3>
      <ul className="purpose-refs">
        {REFS.map((r) => (
          <li key={r}>{r}</li>
        ))}
      </ul>

      <p className="purpose-close">
        <strong>En résumé :</strong> retrouver l’histoire de chaque
        intervention — pourquoi elle était prévue, comment elle s’est déroulée,
        quelles preuves l’étayent, quelles ressources ont été utilisées, quels
        résultats en découlent.
      </p>
      <p className="purpose-slogan">
        FieldProof AI — du terrain à la preuve, de la preuve à la décision.
      </p>

      <div className="purpose-cta">
        {onGoCollect && (
          <button type="button" onClick={onGoCollect}>
            Aller sur le Terrain
          </button>
        )}
        {onGoAdmin && (
          <button type="button" className="secondary" onClick={onGoAdmin}>
            Ouvrir l’Admin
          </button>
        )}
      </div>
    </div>
  )
}

export default function PurposeBubble({
  open: controlledOpen,
  onOpenChange,
  embedded = false,
  onGoCollect,
  onGoAdmin,
}: PurposeBubbleProps) {
  const [internalOpen, setInternalOpen] = useState(false)
  const open = controlledOpen ?? internalOpen
  const panelId = useId()

  function setOpen(next: boolean) {
    onOpenChange?.(next)
    if (controlledOpen === undefined) setInternalOpen(next)
  }

  useEffect(() => {
    if (embedded) return
    const seen = localStorage.getItem('fp_purpose_seen')
    if (!seen) setOpen(true)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [embedded])

  function dismiss() {
    localStorage.setItem('fp_purpose_seen', '1')
    setOpen(false)
  }

  if (embedded) {
    return (
      <section className="panel purpose-panel">
        <small>À PROPOS</small>
        <h2>Pourquoi FieldProof AI ?</h2>
        <PurposeContent onGoCollect={onGoCollect} onGoAdmin={onGoAdmin} />
      </section>
    )
  }

  return (
    <>
      <button
        type="button"
        className="purpose-fab"
        aria-expanded={open}
        aria-controls={panelId}
        title="Pourquoi FieldProof ?"
        onClick={() => setOpen(!open)}
      >
        ?
      </button>
      {open && (
        <div
          className="purpose-overlay"
          role="dialog"
          aria-modal="true"
          aria-labelledby={`${panelId}-title`}
          id={panelId}
        >
          <div className="purpose-sheet purpose-sheet--wide">
            <div className="purpose-sheet-head">
              <img
                src="/fieldproof_ai_logo.png"
                alt=""
                width={48}
                height={48}
                className="brand-logo"
              />
              <div>
                <h2 id={`${panelId}-title`}>Pourquoi FieldProof AI ?</h2>
                <p className="muted">
                  Preuves terrain, revue S&E, suivi de projet
                </p>
              </div>
              <button type="button" className="secondary" onClick={dismiss}>
                Fermer
              </button>
            </div>
            <PurposeContent
              onGoCollect={() => {
                dismiss()
                onGoCollect?.()
              }}
              onGoAdmin={() => {
                dismiss()
                onGoAdmin?.()
              }}
            />
          </div>
        </div>
      )}
    </>
  )
}
