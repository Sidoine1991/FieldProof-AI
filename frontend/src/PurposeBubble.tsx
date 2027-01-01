/**
 * Page d’accueil éditoriale FieldProof — traçabilité & pilotage.
 * Called by: App.tsx (auth landing ~L84, module why ~L966, PurposeBubble FAB).
 * Overwrites existing PurposeBubble.tsx (same purpose — editorial rewrite only).
 * Schemas: none (static copy + /hero/* image paths). No DB.
 * User: « on reravaille la page d'acceuile » + plan Accueil traçabilité.
 */
import { useEffect, useId, useState } from 'react'

const CHAIN = [
  {
    step: '01',
    title: 'Prévu',
    detail:
      'Convention, objectifs, indicateurs et PTBA : le cadre de ce qui doit être fait et suivi.',
  },
  {
    step: '02',
    title: 'Réalisé',
    detail:
      'Activités et interventions terrain, même hors ligne, avec photos, documents et GPS.',
  },
  {
    step: '03',
    title: 'Vérifié',
    detail:
      'Justificatifs contrôlés et validés par le S&E ou la coordination — rien n’est accepté tout seul.',
  },
  {
    step: '04',
    title: 'Rapporté',
    detail:
      'Indicateurs, budgets et résultats reliés pour éclairer les décisions et les rapports partenaires.',
  },
] as const

const DIMENSIONS = [
  {
    n: '01',
    title: 'Plan et engagements',
    text: 'Conventions, projets, objectifs, indicateurs (baseline, cibles) et PTBA, avec le budget de référence associé.',
    img: '/hero/planning_gantt.jpg',
    alt: 'Planification et calendrier de projet',
  },
  {
    n: '02',
    title: 'Collecte terrain',
    text: 'Saisie mobile hors ligne : observations, photos, documents, GPS. Synchronisation dès que le réseau revient.',
    img: '/hero/field_devices.jpg',
    alt: 'Équipes terrain avec appareils mobiles',
  },
  {
    n: '03',
    title: 'Preuves documentaires',
    text: 'Collectée → associée à une activité → contrôlée → validée (ou rejetée / à compléter). L’IA peut signaler un doute ; la validation reste humaine. Une preuve validée documente une pièce — elle ne certifie pas à elle seule toute la réalité du terrain.',
    img: '/hero/evidence_review.jpg',
    alt: 'Revue de preuves et justificatifs',
  },
  {
    n: '04',
    title: 'Budget & passation de marchés (PPM)',
    text: 'Référence budgétaire, engagements et paiements rapprochés de l’avancement physique, plus suivi du Plan de Passation de Marchés (DC, CF, AOO, AOR, AMI, DP, gré à gré) et des ANO bailleurs.',
    img: '/hero/budget_overview.png',
    alt: 'Vue budget prévu, engagé et payé',
  },
  {
    n: '05',
    title: 'Pilotage, sécurité & journal d’audit',
    text: 'Indicateurs, retards, alertes, matrice RBAC, vie privée et journal d’audit immuable exportable pour la direction, les comités d’audit et les bailleurs.',
    img: '/hero/admin_dashboard.jpg',
    alt: 'Pilotage et tableaux de bord',
  },
  {
    n: '06',
    title: 'Rapports et capitalisation',
    text: 'Synthèses, pièces attendues par le bailleur, décisions et leçons retenues — avec lien vers les sources.',
    img: '/hero/reports_capitalization.jpg',
    alt: 'Rapports et capitalisation des résultats',
  },
] as const

const AI_USES = [
  {
    title: 'Contrôle documentaire assisté',
    text: 'Repérage de pièces manquantes, doublons ou incohérences signalées à l’équipe.',
  },
  {
    title: 'Analyse intelligente',
    text: 'Mise en évidence de retards, écarts et tendances à partir des données du projet.',
  },
  {
    title: 'Assistants conversationnels',
    text: 'Interrogation des données en langage naturel, avec références aux sources.',
  },
  {
    title: 'Production assistée de rapports',
    text: 'Brouillons de synthèses et d’analyses périodiques — toujours soumis à relecture humaine.',
  },
] as const

const REFS = [
  {
    label: 'OCDE — gestion axée sur les résultats',
    note: 'Cadre d’inspiration pour relier objectifs, réalisations et redevabilité.',
  },
  {
    label: 'IATI — transparence de l’aide',
    note: 'Référence pour la traçabilité des informations de projet et de financement.',
  },
  {
    label: 'PNUD — qualité des données',
    note: 'Principes de fiabilité et de documentation des informations de suivi.',
  },
  {
    label: 'OCDE — critères d’évaluation',
    note: 'Grille méthodologique pour lire pertinence, efficacité et impact.',
  },
  {
    label: 'OCDE — gouvernance de l’IA (2024)',
    note: 'Posture : l’IA assiste, la décision reste humaine.',
  },
  {
    label: 'KoboToolbox et outils de collecte',
    note: 'La collecte hors ligne est un maillon ; FieldProof la relie au reste de la chaîne.',
  },
] as const

type PurposeBubbleProps = {
  open?: boolean
  onOpenChange?: (open: boolean) => void
  embedded?: boolean
  onGoCollect?: () => void
  onGoAdmin?: () => void
}

function PurposeCtas({
  onGoCollect,
  onGoAdmin,
}: {
  onGoCollect?: () => void
  onGoAdmin?: () => void
}) {
  if (!onGoCollect && !onGoAdmin) return null
  return (
    <div className="purpose-cta">
      {onGoCollect && (
        <button type="button" onClick={onGoCollect}>
          Découvrir l’Espace Terrain
        </button>
      )}
      {onGoAdmin && (
        <button type="button" className="secondary" onClick={onGoAdmin}>
          Ouvrir l’Espace Admin
        </button>
      )}
    </div>
  )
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
        FieldProof AI — la traçabilité intelligente des projets de
        développement.
      </p>
      <p className="purpose-lead">
        De la planification à la réalisation, des preuves aux résultats :
        centralisez vos activités, sécurisez leur traçabilité et pilotez vos
        projets avec des données vérifiables.
      </p>
      <p className="purpose-promise">
        Ce n’est ni « encore une appli de formulaires », ni un remplacement de
        votre S&E ou de votre compta :{' '}
        <strong>c’est le lien entre les deux</strong>.
      </p>
      <PurposeCtas onGoCollect={onGoCollect} onGoAdmin={onGoAdmin} />

      <div className="purpose-hero-grid" aria-hidden={false}>
        <figure>
          <img src="/hero/field_tablet.jpg" alt="Collecte terrain sur tablette" />
          <figcaption>Terrain — documenter les réalisations</figcaption>
        </figure>
        <figure>
          <img
            src="/hero/admin_dashboard.jpg"
            alt="Pilotage et tableaux de bord"
          />
          <figcaption>Admin — contrôler et décider</figcaption>
        </figure>
      </div>

      <h3>Pourquoi FieldProof ?</h3>
      <p>
        Entre la convention signée et le rapport final, formations, listes de
        présence, photos, dépenses et indicateurs vivent souvent dans des Excel,
        dossiers photo et Word séparés. Les écarts entre prévu et réalisé sont
        difficiles à expliquer ; les preuves sont longues à retrouver.
      </p>

      <h3>Une chaîne de traçabilité</h3>
      <p className="muted">
        Plateforme intégrée de gestion opérationnelle, de suivi-évaluation et de
        traçabilité — le S&E est un pilier, pas la seule identité du produit.
      </p>
      <ol className="purpose-journey purpose-journey--chain">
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

      <ul className="purpose-pillars" aria-label="Promesse centrale">
        <li>
          <b>Planifier</b>
          <span>Engagements et objectifs</span>
        </li>
        <li>
          <b>Documenter</b>
          <span>Activités et preuves terrain</span>
        </li>
        <li>
          <b>Vérifier</b>
          <span>Contrôle et validation</span>
        </li>
        <li>
          <b>Piloter</b>
          <span>Analyse et décisions</span>
        </li>
      </ul>

      <h3>Six modules fonctionnels</h3>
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

      <h3>Deux espaces de travail</h3>
      <div className="purpose-spaces">
        <div>
          <b>Espace Terrain</b>
          <p>
            Agents et animateurs : saisir une activité, joindre une photo ou un
            justificatif, synchroniser quand le réseau revient.
          </p>
        </div>
        <div>
          <b>Espace Admin</b>
          <p>
            S&E, coordination et direction : contrôler les preuves, suivre le
            budget opérationnel, piloter les indicateurs et préparer les
            rapports.
          </p>
        </div>
      </div>

      <h3>L’intelligence artificielle assiste — elle ne décide pas</h3>
      <div className="purpose-ai-grid">
        {AI_USES.map((a) => (
          <article key={a.title}>
            <b>{a.title}</b>
            <p>{a.text}</p>
          </article>
        ))}
      </div>
      <p className="muted">
        Chaque aide indique ses sources. La validation finale reste à l’équipe.
      </p>

      <h3>Gouvernance et fiabilité</h3>
      <ul>
        <li>Validation humaine des preuves et des décisions</li>
        <li>
          Contrôle d’intégrité des fichiers (hash) : la pièce n’a pas été
          altérée après coup — sans certifier à lui seul le contenu de la scène
        </li>
        <li>Traçabilité des statuts et des accès selon les rôles</li>
      </ul>

      <h3>Pour quelles organisations ?</h3>
      <p>
        De la base locale jusqu&apos;aux financements internationaux :{' '}
        <strong>coopératives agricoles (toutes filières)</strong>, associations
        et ONG de terrain, unités de gestion de projets (UGP), ministères
        techniques, fonds nationaux et{' '}
        <strong>bailleurs / organisations internationales</strong>.
      </p>

      <h3>Ce que FieldProof relie — sans tout remplacer</h3>
      <p>
        KoboToolbox collecte. Power BI visualise. La comptabilité gère les
        opérations financières. FieldProof relie engagement, activité, preuve,
        validation, dépense et résultat dans une même chaîne de traçabilité
        opérationnelle.
      </p>
      <ul>
        <li>Vous gardez cadre logique, méthodes S&E et outils comptables</li>
        <li>Vous centralisez le fil prévu → réalisé → vérifié → rapporté</li>
      </ul>

      <h3>Cadres méthodologiques d’inspiration</h3>
      <p className="muted">
        Ces références inspirent l’approche ; elles ne certifient ni ne
        recommandent FieldProof.
      </p>
      <ul className="purpose-refs">
        {REFS.map((r) => (
          <li key={r.label}>
            <strong>{r.label}</strong>
            <span className="muted"> — {r.note}</span>
          </li>
        ))}
      </ul>

      <p className="purpose-close">
        <strong>Promesse centrale :</strong> chaque engagement doit pouvoir être
        suivi ; chaque réalisation documentée ; chaque preuve examinée ; chaque
        résultat expliqué.
      </p>
      <p className="purpose-slogan">
        FieldProof AI — du terrain à la preuve, de la preuve à la décision.
      </p>

      <h3>Démo publique &amp; contact du concepteur</h3>
      <p className="muted">
        Plateforme en démonstration ouverte pour évaluation et retours
        partenaires. Conception &amp; architecture :{' '}
        <strong>YEBADOKPO Sidoine Kolaole</strong> (Bohicon, Bénin) ·{' '}
        <a href="mailto:syebadokpo@gmail.com">syebadokpo@gmail.com</a> ·{' '}
        <a
          href="https://www.linkedin.com/in/sidoineko"
          target="_blank"
          rel="noreferrer"
        >
          LinkedIn
        </a>{' '}
        ·{' '}
        <a
          href="https://github.com/Sidoine1991/FieldProof-AI"
          target="_blank"
          rel="noreferrer"
        >
          GitHub
        </a>
      </p>

      <PurposeCtas onGoCollect={onGoCollect} onGoAdmin={onGoAdmin} />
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
        <small>ACCUEIL</small>
        <h2>Traçabilité intelligente des projets</h2>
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
        title="FieldProof — traçabilité des projets"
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
                <h2 id={`${panelId}-title`}>
                  FieldProof AI — traçabilité intelligente
                </h2>
                <p className="muted">
                  De la planification aux résultats vérifiables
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
