/**
 * FieldProof AI — Rapport documentaire & bibliométrique
 * Focus: gaps existants face aux défis modernes
 * Appelé par: node docs/reports/generate_rapport_gaps.js
 * Produit: FieldProof_AI_Rapport_Documentaire_Gaps_Defis_Modernes.docx
 */
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  HeadingLevel, BorderStyle, WidthType, AlignmentType, Header, Footer,
  PageNumber, PageBreak, ShadingType,
} = require("docx");
const fs = require("fs");
const path = require("path");

const GREEN = "173D35";
const LEAF = "2F6B55";
const MUTED = "555555";
const LINE = "D0D0D0";

const thin = { style: BorderStyle.SINGLE, size: 4, color: LINE };
const borders = { top: thin, bottom: thin, left: thin, right: thin };

function p(text, opts = {}) {
  const {
    bold = false, italics = false, size = 22, color = "222222",
    align = AlignmentType.JUSTIFIED, spacingAfter = 140, spacingBefore = 0,
  } = opts;
  return new Paragraph({
    alignment: align,
    spacing: { after: spacingAfter, before: spacingBefore, line: 276 },
    children: [new TextRun({ text, bold, italics, size, color, font: "Calibri" })],
  });
}

function mixed(runs, opts = {}) {
  const { align = AlignmentType.JUSTIFIED, spacingAfter = 140 } = opts;
  return new Paragraph({
    alignment: align,
    spacing: { after: spacingAfter, line: 276 },
    children: runs.map((r) => new TextRun({
      text: r.text,
      bold: !!r.bold,
      italics: !!r.italics,
      size: r.size || 22,
      color: r.color || "222222",
      font: "Calibri",
    })),
  });
}

function h1(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_1,
    spacing: { before: 320, after: 160 },
    children: [new TextRun({ text, bold: true, size: 32, color: GREEN, font: "Calibri" })],
  });
}

function h2(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_2,
    spacing: { before: 260, after: 120 },
    children: [new TextRun({ text, bold: true, size: 26, color: LEAF, font: "Calibri" })],
  });
}

function bullet(text, ref = "bullets") {
  return new Paragraph({
    numbering: { reference: ref, level: 0 },
    spacing: { after: 80, line: 276 },
    children: [new TextRun({ text, size: 21, font: "Calibri" })],
  });
}

function cell(text, opts = {}) {
  const {
    bold = false, fill = null, width = 2000, color = null, align = AlignmentType.LEFT, size = 18,
  } = opts;
  return new TableCell({
    borders,
    width: { size: width, type: WidthType.DXA },
    shading: fill ? { type: ShadingType.CLEAR, fill } : undefined,
    children: [new Paragraph({
      alignment: align,
      spacing: { after: 40, before: 40 },
      children: [new TextRun({
        text: String(text),
        bold,
        color: color || (fill ? "FFFFFF" : "222222"),
        font: "Calibri",
        size,
      })],
    })],
  });
}

function makeTable(headers, rows, widths) {
  return new Table({
    width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA },
    columnWidths: widths,
    rows: [
      new TableRow({
        children: headers.map((h, i) => cell(h, { bold: true, fill: GREEN, width: widths[i], size: 18 })),
      }),
      ...rows.map((row, ri) => new TableRow({
        children: row.map((c, i) => cell(c, {
          width: widths[i],
          fill: ri % 2 === 0 ? "F4F8F5" : null,
          size: 17,
        })),
      })),
    ],
  });
}

const doc = new Document({
  styles: {
    default: {
      document: { run: { font: "Calibri", size: 22 } },
      heading1: {
        run: { font: "Calibri", size: 32, bold: true, color: GREEN },
        paragraph: { spacing: { before: 320, after: 160 }, keepNext: true },
      },
      heading2: {
        run: { font: "Calibri", size: 26, bold: true, color: LEAF },
        paragraph: { spacing: { before: 260, after: 120 }, keepNext: true },
      },
      heading3: {
        run: { font: "Calibri", size: 24, bold: true, color: "1A342C" },
        paragraph: { spacing: { before: 200, after: 100 }, keepNext: true },
      },
      title: {
        run: { font: "Calibri", size: 44, bold: true, color: GREEN },
        paragraph: { spacing: { before: 0, after: 200 } },
      },
    },
  },
  numbering: {
    config: [
      {
        reference: "bullets",
        levels: [{
          level: 0, format: "bullet", text: "•", alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 420, hanging: 280 } } },
        }],
      },
      {
        reference: "reco",
        levels: [{
          level: 0, format: "decimal", text: "%1.", alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 420, hanging: 280 } } },
        }],
      },
      {
        reference: "method",
        levels: [{
          level: 0, format: "decimal", text: "%1.", alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 420, hanging: 280 } } },
        }],
      },
    ],
  },
  sections: [{
    properties: {
      page: { margin: { top: 1200, bottom: 1000, left: 1100, right: 1100 } },
    },
    headers: {
      default: new Header({
        children: [new Paragraph({
          children: [
            new TextRun({ text: "FieldProof AI  ·  Rapport gaps & défis modernes", size: 16, color: "888888", font: "Calibri" }),
          ],
        })],
      }),
    },
    footers: {
      default: new Footer({
        children: [new Paragraph({
          alignment: AlignmentType.CENTER,
          children: [
            new TextRun({ text: "Page ", size: 16, color: "888888", font: "Calibri" }),
            new TextRun({ children: [PageNumber.CURRENT], size: 16, color: "888888", font: "Calibri" }),
            new TextRun({ text: " / ", size: 16, color: "888888", font: "Calibri" }),
            new TextRun({ children: [PageNumber.TOTAL_PAGES], size: 16, color: "888888", font: "Calibri" }),
          ],
        })],
      }),
    },
    children: [
      new Paragraph({
        alignment: AlignmentType.CENTER,
        spacing: { after: 120 },
        children: [new TextRun({ text: "FIELDPROOF AI", bold: true, size: 28, color: LEAF, font: "Calibri" })],
      }),
      new Paragraph({
        alignment: AlignmentType.CENTER,
        border: { bottom: { style: BorderStyle.SINGLE, size: 18, color: GREEN, space: 8 } },
        spacing: { after: 400 },
        children: [new TextRun({ text: "Laboratoire hebdomadaire · Projet n°01", size: 20, color: MUTED, font: "Calibri" })],
      }),
      new Paragraph({
        alignment: AlignmentType.CENTER,
        spacing: { before: 400, after: 200 },
        children: [new TextRun({
          text: "RAPPORT DOCUMENTAIRE ET ANALYSE BIBLIOMÉTRIQUE",
          bold: true, size: 34, color: GREEN, font: "Calibri",
        })],
      }),
      new Paragraph({
        alignment: AlignmentType.CENTER,
        spacing: { after: 80 },
        children: [new TextRun({
          text: "Suivi terrain, preuves d'activités et vérification intelligente",
          size: 24, color: "333333", font: "Calibri",
        })],
      }),
      new Paragraph({
        alignment: AlignmentType.CENTER,
        spacing: { after: 400 },
        children: [new TextRun({
          text: "dans les projets de développement — Afrique et monde",
          size: 24, color: "333333", font: "Calibri",
        })],
      }),
      new Paragraph({
        alignment: AlignmentType.CENTER,
        shading: { type: ShadingType.CLEAR, fill: "E8F2EC" },
        spacing: { before: 200, after: 200 },
        children: [new TextRun({
          text: "  FOCUS : GAPS EXISTANTS FACE AUX DÉFIS MODERNES  ",
          bold: true, size: 26, color: GREEN, font: "Calibri",
        })],
      }),
      new Paragraph({
        alignment: AlignmentType.CENTER,
        spacing: { before: 500, after: 80 },
        children: [new TextRun({
          text: "Document stratégique pour cadrer FieldProof AI",
          italics: true, size: 22, color: MUTED, font: "Calibri",
        })],
      }),
      new Paragraph({
        alignment: AlignmentType.CENTER,
        spacing: { after: 40 },
        children: [new TextRun({ text: "Version 1.0  ·  30 décembre 2026", size: 20, color: MUTED, font: "Calibri" })],
      }),
      new Paragraph({
        alignment: AlignmentType.CENTER,
        children: [new TextRun({
          text: "Continuité des actions · Construction d'une solution adaptée",
          size: 18, color: MUTED, font: "Calibri",
        })],
      }),
      new Paragraph({ children: [new PageBreak()] }),

      h1("1. Résumé exécutif"),
      p("Ce rapport synthétise une revue documentaire approfondie et une analyse bibliométrique orientée des réalisations passées et actuelles dans le domaine du suivi-évaluation (S&E / M&E) digitalisé, de la collecte mobile de données terrain, et de la vérification des preuves (photos, GPS, justificatifs) dans les projets de développement — en Afrique et dans le monde."),
      p("Le constat central est le suivant : la digitalisation de la collecte a largement progressé (ODK, KoboToolbox, SurveyCTO, CommCare, DHIS2, TaroWorks, etc.), mais la vérification intelligente et traçable des preuves reste un gap structurel. La plupart des outils enregistrent ; peu d'entre eux prouvent, détectent les incohérences, ou distinguent explicitement les états « collecté → synchronisé → validé »."),
      p("FieldProof AI se positionne dans la continuité de ces acquis, en comblant précisément ce vide : plateforme offline-first pour ONG, centralisation des preuves, détection d'anomalies (doublons d'images, GPS incohérents, OCR), sans certification automatique — avec revue humaine obligatoire."),
      mixed([
        { text: "Message clé pour le produit : ", bold: true },
        { text: "ne pas réinventer la collecte mobile, mais industrialiser la chaîne de confiance des preuves face aux défis modernes (fraude documentaire, connectivité intermittente, contextes fragiles, pression donateurs, IA générative)." },
      ]),

      h1("2. Méthodologie documentaire et bibliométrique"),
      h2("2.1 Objectif et périmètre"),
      p("L'objectif n'est pas une méta-analyse statistique exhaustive de toutes les bases payantes (Scopus/WoS sans abonnement institutionnel), mais une analyse bibliométrique appliquée et documentaire approfondie, reproductible, orientée décision produit :"),
      bullet("Cartographier les familles d'outils et d'approches (collecte, S&E, géovérification, agri-tech, RMMV)."),
      bullet("Identifier les clusters de littérature et de pratique (MERL Tech, DX4D, Big Data M&E, RBF verification)."),
      bullet("Extraire les gaps récurrents face aux défis 2020–2026."),
      bullet("En déduire des exigences de conception pour FieldProof AI."),

      h2("2.2 Corpus et sources"),
      new Paragraph({
        numbering: { reference: "method", level: 0 },
        spacing: { after: 80, line: 276 },
        children: [new TextRun({ text: "Littérature grise opérationnelle : CartONG/Tdh (MDC lessons, benchmarking UNHCR), KfW RMMV Guidebook, ADB Proactive Integrity Reviews, PRDP geotagging (Philippines), Abyrint geo-financial reconciliation.", size: 21, font: "Calibri" })],
      }),
      new Paragraph({
        numbering: { reference: "method", level: 0 },
        spacing: { after: 80, line: 276 },
        children: [new TextRun({ text: "Revues et scoping reviews : MERL Tech scoping review (Tilton et al., 2020 — 3 054 titres, 256 textes complets) ; DX4D Manchester GDI (75 papiers) ; revue systématique Big Data & M&E (2024) ; bibliométrie digital government × ODD (WoS, 447 pubs).", size: 21, font: "Calibri" })],
      }),
      new Paragraph({
        numbering: { reference: "method", level: 0 },
        spacing: { after: 80, line: 276 },
        children: [new TextRun({ text: "Cas Afrique : ODK EPI East/Southern Africa ; Evidence Action (Kenya/Malawi) ; Khulisa/Kobo (Afrique australe, 9 pays) ; Hivos/TaroWorks (biodigesteurs SSA) ; CropIn×AGRA ; digitalisation campagnes malaria/NTD Bénin ; RBF verification Bénin ; capacité S&E ONG VIH/sida Bénin.", size: 21, font: "Calibri" })],
      }),
      new Paragraph({
        numbering: { reference: "method", level: 0 },
        spacing: { after: 80, line: 276 },
        children: [new TextRun({ text: "Solutions agri/scouting : FarmQA, CropIn, Plantix — pour comparer les pratiques de geotagging et offline dans un domaine voisin.", size: 21, font: "Calibri" })],
      }),

      h2("2.3 Indicateurs bibliométriques synthétiques (proxy)"),
      p("En l'absence d'export Scopus complet, les indicateurs suivants sont construits comme proxies robustes à partir des revues systématiques et scoping reviews :"),
      makeTable(
        ["Indicateur", "Valeur / observation", "Implication"],
        [
          ["Volume MERL Tech (2015–2019)", "3 054 titres → 256 full-text", "Activité réelle >> littérature indexée"],
          ["Biais de publication", "~90 % résultats positifs/neutres", "Sous-documentation des échecs"],
          ["Ratio ODA / étude", "1 étude pour ~787 M$ d'aide", "Faible capitalisation savante"],
          ["DX4D (échantillon)", "75 papiers (Google Scholar)", "Afrique sur-représentée dans les titres"],
          ["Digital gov. × ODD", "447 pubs WoS", "Lien SDG encore sous-théorisé"],
          ["Barrières top-5 MERL", "Capacité, qualité données, silos…", "Gaps organisationnels > gadgets"],
        ],
        [2200, 3200, 3200],
      ),
      p("Ces chiffres confirment un paradoxe : beaucoup de déploiement terrain, peu de connaissances cumulatives sur la vérification des preuves et les échecs de confiance.", { spacingBefore: 160 }),

      new Paragraph({ children: [new PageBreak()] }),

      h1("3. Cartographie mondiale des réalisations"),
      h2("3.1 Famille A — Collecte mobile (MDC)"),
      p("Depuis ~2010, l'écosystème ODK a structuré la collecte humanitaire et développement :"),
      bullet("Open Data Kit (Université de Washington) : standard de facto, offline, formulaires XForms."),
      bullet("KoboToolbox : variante grand public humanitaire, adoption massive ; limitations de sécurité/granularité des droits (retour Tdh/CartONG)."),
      bullet("SurveyCTO : couche enterprise/sécurité sur ODK ; privilégié pour données sensibles."),
      bullet("CommCare (Dimagi) : case management (santé communautaire) ; courbe d'apprentissage élevée."),
      bullet("ActivityInfo : pont entre formulaires mobiles et bases relationnelles M&E."),
      p("Bénéfices documentés : réduction des coûts (jusqu'à ~60 % dans des études de cas NGO), meilleure complétude/timeliness (>95 % dans des revues EPI Afrique de l'Est/Australe), validation à la saisie."),

      h2("3.2 Famille B — Systèmes nationaux et sectoriels"),
      bullet("DHIS2 : backbone santé publique ; écarts fréquents registres papier ↔ DHIS2 (concordance parfois <40 % dans des études Afrique), transcription manuelle fragile."),
      bullet("Digitalisation campagnes (ex. Bénin malaria/NTD) : géo-référentiel national, traçabilité commodities — mais smartphones insuffisants, big data lent, justification éthique pour données individuelles."),

      h2("3.3 Famille C — Vérification à distance et intégrité (RMMV / geotagging)"),
      p("La pandémie et les contextes fragiles ont accéléré le Remote Management, Monitoring & Verification (RMMV) :"),
      bullet("KfW : KoBo + Fieldbuzz ; photos géoréférencées horodatées pour réduire la substitution de photos de chantiers (Sahel)."),
      bullet("PRDP (Philippines) : Applied Geotagging Tool + geovideo pour validation virtuelle d'infrastructures."),
      bullet("ADB Proactive Integrity Reviews : geotagging pour ghost projects et écarts de spécifications."),
      bullet("Abyrint (2024) : cadre de triangulation finance + GPS + photos/métadonnées + satellites — chaîne de preuve « asset verified »."),
      p("Ces approches montrent que la confiance naît de la triangulation, jamais d'un seul flux (photo OU GPS OU paiement)."),

      h2("3.4 Famille D — Agri-tech / scouting (voisinage fonctionnel)"),
      bullet("FarmQA : scouting offline, photos geotaggées, rapports ; orientation agronomie commerciale."),
      bullet("CropIn × AGRA : >2 M petits producteurs, geotagging parcelles, monitoring."),
      bullet("Plantix : diagnostic maladies par photo (IA) — preuve agronomique, pas preuve de projet de développement."),
      p("Leçons pour FieldProof : l'offline et le geotagging sont matures en agri ; ce qui manque côté ONG développement, c'est la couche « preuve d'activité + audit + anomalies » intégrée au cycle projet."),

      new Paragraph({ children: [new PageBreak()] }),

      h1("4. Réalisations et enseignements en Afrique"),
      h2("4.1 Afrique de l'Est et Australe"),
      bullet("Evidence Action (Kenya, Malawi) : ODK améliore vitesse et qualité ; persistance du papier à très grande échelle ; perte de données en mauvaise connectivité ; méfiance locale face aux photos."),
      bullet("Khulisa : migration ODK → Kobo pour Schools2030 (9 pays) ; Tangerine offline en zones rurales d'Afrique du Sud."),
      bullet("Hivos ABPP + TaroWorks : GPS, photos, signatures pour vérification biodigesteurs ; réduction drastique des délais papier."),

      h2("4.2 Afrique de l'Ouest et Bénin"),
      bullet("RBF au Bénin : la vérification est coûteuse, chronophage (~67 % du temps staff dans une étude), et s'écarte du design théorique — moins d'analyse/feedback, retards de paiement."),
      bullet("ONG locales VIH/sida (Bénin) : conditions minimales de S&E souvent absentes."),
      bullet("Digitalisation campagnes malaria/NTD (Bénin) : succès du géo-référentiel multi-campagnes ; défis équipements et volume de données."),
      bullet("KfW RMMV Sahel (Burkina, Mali) : photos geotaggées pour contrôle à distance en contexte fragile."),

      h2("4.3 Synthèse régionale"),
      p("L'Afrique n'est pas « en retard » sur la collecte mobile — elle est souvent pionnière. Le retard relatif porte sur : (i) l'intégration systèmes, (ii) la capacité organisationnelle locale, (iii) la vérification automatisée assistée, (iv) la protection des données, (v) la durabilité post-pilote."),

      h1("5. Analyse bibliométrique — clusters et dynamiques"),
      h2("5.1 Clusters thématiques identifiés"),
      makeTable(
        ["Cluster", "Mots-clés / objets", "Maturité", "Lien FieldProof"],
        [
          ["C1 MDC/XForms", "ODK, Kobo, SurveyCTO", "Élevée", "Socle à ne pas dupliquer"],
          ["C2 HMIS/DHIS2", "Indicateurs santé", "Élevée", "Interop future"],
          ["C3 MERL Tech", "ICT4M&E, dashboards", "Moyenne", "Contexte produit"],
          ["C4 RMMV / geotag", "Photos, GPS, satellites", "Croissante", "Cœur preuve"],
          ["C5 Integrity", "Ghost projects, PIR", "Croissante", "Anomalies IA"],
          ["C6 DX4D / SDG", "Transformation digitale", "Émergente", "Cadre impact"],
          ["C7 Agri-intelligence", "Scouting, Plantix", "Élevée agri", "Patterns UX/offline"],
          ["C8 Evidence AI", "OCR, hash, duplicates", "Faible en S&E ONG", "Gap à combler"],
        ],
        [2000, 2800, 1600, 2200],
      ),

      h2("5.2 Dynamique temporelle"),
      p("2010–2015 : explosion MDC, papier → mobile. 2015–2019 : consolidation MERL Tech, doutes (capacité, qualité, silos). 2020–2022 : COVID → RMMV et geotagging. 2023–2026 : triangulation geo-financière, Big Data M&E, IA générative comme risque nouveau (preuves synthétiques), pression accrue des bailleurs sur l'intégrité."),

      h2("5.3 Institutions pivots"),
      bullet("Communauté ODK / Kobo / CartONG / ALNAP : standards opérationnels MDC."),
      bullet("MERL Tech Initiative / Raftree & Bamberger : cadre des défis ICT4M&E."),
      bullet("Banque mondiale, KfW, ADB, PRDP : pratiques geotagging & integrity."),
      bullet("GDI Manchester : principes DX4D."),
      bullet("Centres africains (Khulisa, Evidence Action, NMCP Bénin) : ancrage terrain."),

      new Paragraph({ children: [new PageBreak()] }),

      h1("6. FOCUS — Gaps existants face aux défis modernes"),
      p("Cette section constitue le cœur stratégique du rapport. Elle formalise les écarts entre l'état de l'art et les besoins d'une vérification crédible des activités de projets de développement en 2026–2027."),

      h2("6.1 Gap 1 — Collecter ≠ Vérifier"),
      mixed([
        { text: "Constat : ", bold: true },
        { text: "les plateformes dominantes excellent à capturer formulaires, photos et GPS. Elles n'offrent généralement pas de moteur d'anomalies (réutilisation de photos, hash, cohérence site/date/activité, OCR) ni de workflow de revue humaine explicite." },
      ]),
      bullet("Défi moderne : fraude documentaire sophistiquée + IA générative (images synthétiques)."),
      bullet("Exigence FieldProof : statuts collecté / synchronisé / en revue / validé / conflit ; jamais de validation auto."),

      h2("6.2 Gap 2 — Offline réel vs offline marketing"),
      mixed([
        { text: "Constat : ", bold: true },
        { text: "plusieurs outils annoncent l'offline, mais pertes de données, files non durables et sync non idempotente restent des points de douleur." },
      ]),
      bullet("Défi moderne : couverture intermittente en zones rurales et frontalières ; appareils bas de gamme."),
      bullet("Exigence FieldProof : IndexedDB/file durable, UUID client, opérations idempotentes, reprise, conflit visible."),

      h2("6.3 Gap 3 — Métadonnées GPS/photo manipulables"),
      mixed([
        { text: "Constat : ", bold: true },
        { text: "le geotagging réduit la fraude grossière mais n'est pas une preuve absolue (spoofing, photos anciennes). KfW/PRDP/Abyrint insistent sur la triangulation." },
      ]),
      bullet("Défi moderne : spoofing GPS ; réutilisation d'archives ; EXIF effaçable."),
      bullet("Exigence FieldProof : hash SHA-256 + (phase 2) perceptual hash ; alertes, pas verdicts."),

      h2("6.4 Gap 4 — Chaîne finance ↔ terrain cassée"),
      mixed([
        { text: "Constat : ", bold: true },
        { text: "un paiement prouve un décaissement, pas un actif. Une photo prouve une image, pas un lieu. Un GPS prouve un point, pas un ouvrage (Abyrint 2024)." },
      ]),
      bullet("Défi moderne : reporting bailleur sous pression ; ghost projects documentés (ADB/PIR)."),
      bullet("Exigence FieldProof : lier preuves à activités/projets/organisations ; préparer l'interop finance."),

      h2("6.5 Gap 5 — Capacité organisationnelle et gouvernance"),
      mixed([
        { text: "Constat : ", bold: true },
        { text: "MERL Tech : barrière n°1 = capacity gap. Au Bénin, ONG locales souvent sans conditions minimales S&E ; RBF verification consomme le temps d'analyse." },
      ]),
      bullet("Défi moderne : turnover agents, formation courte, outils imposés (tool-driven M&E)."),
      bullet("Exigence FieldProof : UX terrain simple ; rôles RBAC ; audit ; formation courte."),

      h2("6.6 Gap 6 — Silos et non-intégration"),
      mixed([
        { text: "Constat : ", bold: true },
        { text: "données dans Kobo, indicateurs dans Excel, photos sur WhatsApp/Drive, dashboards déconnectés. Lack of systems integration = top-3 barrière MERL Tech." },
      ]),
      bullet("Défi moderne : multi-bailleurs = multi-outils ; fatigue numérique."),
      bullet("Exigence FieldProof : API ouverte, export, architecture sync claire."),

      h2("6.7 Gap 7 — Protection des données et confiance locale"),
      mixed([
        { text: "Constat : ", bold: true },
        { text: "méfiance face aux photos ; risques en zones insécures ; justification lourde pour données individuelles (campagnes Bénin)." },
      ]),
      bullet("Défi moderne : lois data protection africaines émergentes ; minimisation ; chiffrement offline."),
      bullet("Exigence FieldProof : minimisation PII ; consentement ; chiffrement local (roadmap)."),

      h2("6.8 Gap 8 — Durabilité post-pilote"),
      mixed([
        { text: "Constat : ", bold: true },
        { text: "nombreux pilotes s'éteignent (licences, consultants, devices non renouvelés)." },
      ]),
      bullet("Défi moderne : budgets ONG serrés ; dette technique ; lock-in SaaS."),
      bullet("Exigence FieldProof : stack ouverte ; Docker ; propriété des données."),

      h2("6.9 Gap 9 — Sous-capitalisation du « evidence verification »"),
      mixed([
        { text: "Constat : ", bold: true },
        { text: "la littérature indexée sous-couvre OCR / détection de doublons d'images dans le S&E ONG (cluster C8 immature)." },
      ]),
      bullet("Défi moderne : besoin de standards ouverts de « proof quality »."),
      bullet("Exigence FieldProof : instrumenter le produit (métriques d'anomalies, faux positifs)."),

      h2("6.10 Matrice de criticité des gaps"),
      makeTable(
        ["Gap", "Impact terrain", "Urgence 2027", "Priorité MVP FieldProof"],
        [
          ["Collecter ≠ vérifier", "Très élevé", "Critique", "P0 — anomalies + statuts"],
          ["Offline réel", "Très élevé", "Critique", "P0 — sync idempotente"],
          ["Métadonnées manipulables", "Élevé", "Haute", "P0/P1 — hash + alertes GPS"],
          ["Finance ↔ terrain", "Élevé", "Moyenne", "P2 — modèle données prêt"],
          ["Capacité / UX", "Élevé", "Haute", "P0 — formulaires simples"],
          ["Silos", "Moyen-élevé", "Haute", "P1 — API / export"],
          ["Data protection", "Élevé", "Haute", "P1 — minimisation + audit"],
          ["Durabilité", "Élevé", "Haute", "P0 — stack ouverte"],
          ["Capitalisation science", "Moyen", "Moyenne", "P2 — métriques produit"],
        ],
        [2400, 1800, 1800, 2600],
      ),

      new Paragraph({ children: [new PageBreak()] }),

      h1("7. Continuité des actions — positionnement FieldProof AI"),
      h2("7.1 Ce que nous ne refaisons pas"),
      bullet("Nous ne cherchons pas à remplacer Kobo/ODK comme outil générique d'enquête de masse."),
      bullet("Nous ne promettons pas une IA qui « certifie » automatiquement la réalité d'une activité."),
      bullet("Nous n'ignorons pas les leçons RMMV / geotagging déjà prouvées (KfW, PRDP, Abyrint)."),

      h2("7.2 Ce que nous ajoutons"),
      bullet("Couche de confiance sur les preuves : photos, GPS, documents, hash, détection de réutilisation."),
      bullet("Offline-first pensé pour agents ONG en zones à connectivité intermittente."),
      bullet("Sémantique d'états claire : collecté → synchronisé → (revue) → validé / conflit."),
      bullet("Architecture ouverte (React/Capacitor, FastAPI, PostgreSQL/PostGIS, Docker)."),
      bullet("Cible ONG développement avec chemin mobile + web."),

      h2("7.3 Continuité avec l'écosystème"),
      p("FieldProof AI doit s'inscrire en complémentarité : import/export vers outils MDC existants, alignement sur bonnes pratiques RMMV, préparation d'une triangulation finance-terrain, et respect des contraintes africaines documentées (devices, formation, confiance communautaire)."),

      h1("8. Implications pour le développement produit"),
      new Paragraph({
        numbering: { reference: "reco", level: 0 },
        spacing: { after: 80, line: 276 },
        children: [new TextRun({ text: "Ancrer le MVP sur offline + sync idempotente + preuves (photo/GPS/hash) — déjà engagé.", size: 21, font: "Calibri" })],
      }),
      new Paragraph({
        numbering: { reference: "reco", level: 0 },
        spacing: { after: 80, line: 276 },
        children: [new TextRun({ text: "Prioriser le moteur d'anomalies explicable (doublons SHA-256, puis perceptual hash ; alertes GPS ; OCR phase 2).", size: 21, font: "Calibri" })],
      }),
      new Paragraph({
        numbering: { reference: "reco", level: 0 },
        spacing: { after: 80, line: 276 },
        children: [new TextRun({ text: "Concevoir le workflow de revue humaine avant toute automatisation « intelligente ».", size: 21, font: "Calibri" })],
      }),
      new Paragraph({
        numbering: { reference: "reco", level: 0 },
        spacing: { after: 80, line: 276 },
        children: [new TextRun({ text: "Piloter avec une ONG réelle (formulaires, zones, volume preuves, appareils).", size: 21, font: "Calibri" })],
      }),
      new Paragraph({
        numbering: { reference: "reco", level: 0 },
        spacing: { after: 80, line: 276 },
        children: [new TextRun({ text: "Mesurer les gaps comblés : taux de sync, % preuves en conflit, faux positifs doublons, temps de revue.", size: 21, font: "Calibri" })],
      }),
      new Paragraph({
        numbering: { reference: "reco", level: 0 },
        spacing: { after: 80, line: 276 },
        children: [new TextRun({ text: "Documenter les échecs (anti-biais de publication MERL Tech) comme actif de confiance du produit.", size: 21, font: "Calibri" })],
      }),

      h1("9. Conclusion"),
      p("Les réalisations passées — surtout africaines — ont prouvé que la collecte digitale terrain est possible et souvent supérieure au papier. Les défis modernes exigent désormais une couche de vérification et de traçabilité que l'écosystème actuel ne couvre que partiellement, souvent via des procédures humaines coûteuses (RBF) ou des geotagging isolés."),
      p("FieldProof AI s'inscrit dans cette continuité : capitaliser sur l'offline et le geotagging, combler le gap « preuve vérifiable + anomalies + revue », et traiter la problématique de façon systémique plutôt que gadgetaire."),
      p("Le présent rapport servira de boussole pour les sprints 2027 : chaque fonctionnalité devra tracer clairement le gap qu'elle réduit."),

      h1("10. Références principales (sélection)"),
      p("Tilton et al. (2020). What We Know About Traditional MERL Tech: Insights from a Scoping Review. MERL Tech Initiative.", { size: 18, spacingAfter: 60 }),
      p("Heeks et al. / GDI Manchester (2023). Principles of Digital Transformation for Development (DX4D), Working Paper 104.", { size: 18, spacingAfter: 60 }),
      p("CartONG / Terre des hommes (2019). Lessons learned — five years of Mobile Data Collection.", { size: 18, spacingAfter: 60 }),
      p("CartONG / UNHCR / Tdh (2017). Benchmarking of Mobile Data Collection Solutions.", { size: 18, spacingAfter: 60 }),
      p("KfW Entwicklungsbank. Remote Management, Monitoring & Verification (RMMV) Guidebook.", { size: 18, spacingAfter: 60 }),
      p("Abyrint (2024). Geo-Financial Reconciliation — Linking Financial Data to Spatial Reality.", { size: 18, spacingAfter: 60 }),
      p("ADB. Proactive Integrity Reviews: A Preventive Mechanism Against Corruption.", { size: 18, spacingAfter: 60 }),
      p("PRDP / DA Philippines (2020). Applied Geotagging Tool — virtual monitoring of project progress.", { size: 18, spacingAfter: 60 }),
      p("Paul et al. (2021). Mobile phone data collection in EPI reviews — East and Southern Africa. PMC.", { size: 18, spacingAfter: 60 }),
      p("Evidence Action. Going Paperless — opportunities and challenges of large-scale electronic data collection.", { size: 18, spacingAfter: 60 }),
      p("Khulisa (2023). Bringing Data Science to Designing Data Collection (Kobo/ODK/Tangerine).", { size: 18, spacingAfter: 60 }),
      p("Paul et al. / RBF Benin (2017). Exploring implementation practices — verification in Benin. BMC Health Services Research.", { size: 18, spacingAfter: 60 }),
      p("Agonnoude et al. Evaluation involvement of local HIV/AIDS NGOs in Benin. African Evaluation Journal.", { size: 18, spacingAfter: 60 }),
      p("NMCP Benin / AMP (2023). Digitalizing malaria and NTD campaigns — national geo-repository.", { size: 18, spacingAfter: 60 }),
      p("CropIn × AGRA (2025). Reimagining Farmer Enablement with Digital.", { size: 18, spacingAfter: 60 }),
      p("Systematic review (2024). Challenges and opportunities integrating Big Data for M&E in global development. IEEE ZCICT.", { size: 18, spacingAfter: 60 }),
      p("MDPI Sustainability (2024). Digital Government Transformation and SDGs — bibliometric analysis (WoS, 447).", { size: 18, spacingAfter: 60 }),
      p("FieldProof AI (2026). Cahier des charges technique MVP 0.1 — docs/CAHIER_DES_CHARGES.md.", { size: 18, spacingAfter: 60 }),

      new Paragraph({ spacing: { before: 400 }, children: [] }),
      new Paragraph({
        alignment: AlignmentType.CENTER,
        border: { top: { style: BorderStyle.SINGLE, size: 12, color: GREEN, space: 10 } },
        spacing: { before: 200 },
        children: [new TextRun({
          text: "Fin du rapport — FieldProof AI · Continuité · Gaps · Construction",
          italics: true, size: 18, color: MUTED, font: "Calibri",
        })],
      }),
    ],
  }],
});

const out = path.join(__dirname, "FieldProof_AI_Rapport_Documentaire_Gaps_Defis_Modernes.docx");
Packer.toBuffer(doc).then((buffer) => {
  fs.writeFileSync(out, buffer);
  console.log("OK", out);
}).catch((err) => {
  console.error(err);
  process.exit(1);
});
