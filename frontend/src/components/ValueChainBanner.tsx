import { IconGlobe, IconLayers, IconUsers } from './Icons'

type Props = {
  onGoField?: () => void
  onGoProcurement?: () => void
  onGoGovernance?: () => void
}

export default function ValueChainBanner({
  onGoField,
  onGoProcurement,
  onGoGovernance,
}: Props) {
  return (
    <section className="fp-continuum" aria-label="Continuum local à international">
      <div className="fp-continuum-card">
        <span className="fp-cont-icon fp-cont-icon--coop">
          <IconUsers size={18} />
        </span>
        <div>
          <small>NIVEAU LOCAL · TOUTES FILIÈRES</small>
          <b>Coopératives & équipes terrain</b>
          <p>
            Collecte hors ligne, photos horodatées, GPS et présences pour toute
            filière (cacao, anacarde, riz, maïs, maraîchage, élevage, santé…).
          </p>
          {onGoField && (
            <button type="button" className="linkish" onClick={onGoField}>
              Ouvrir la collecte →
            </button>
          )}
        </div>
      </div>

      <div className="fp-continuum-card">
        <span className="fp-cont-icon fp-cont-icon--nat">
          <IconLayers size={18} />
        </span>
        <div>
          <small>NIVEAU NATIONAL · UGP / ONG</small>
          <b>Pilotage, PTBA & marchés</b>
          <p>
            Cadre logique, budgets (prévu → engagé → payé), plan de passation
            de marchés (PPM) et consolidation des indicateurs.
          </p>
          {onGoProcurement && (
            <button type="button" className="linkish" onClick={onGoProcurement}>
              Voir les marchés (PPM) →
            </button>
          )}
        </div>
      </div>

      <div className="fp-continuum-card">
        <span className="fp-cont-icon fp-cont-icon--intl">
          <IconGlobe size={18} />
        </span>
        <div>
          <small>NIVEAU INTERNATIONAL · BAILLEURS</small>
          <b>Redevabilité, ANO & audit</b>
          <p>
            Preuves scellées SHA-256, revues humaines, contrôles ANO, livrables
            et journal d&apos;audit exportable pour les bailleurs.
          </p>
          {onGoGovernance && (
            <button type="button" className="linkish" onClick={onGoGovernance}>
              Audit & sécurité →
            </button>
          )}
        </div>
      </div>
    </section>
  )
}
