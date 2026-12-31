/**
 * Rapport bibliométrique FieldProof AI v2 — méthode claire + figures OpenAlex
 * Appelé par: node generate_rapport_biblio_v2.js
 * Lit: biblio_openalex/figures/*.png
 * Écrit: FieldProof_AI_Rapport_Bibliometrique_OpenAlex_v2.docx
 */
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  HeadingLevel, BorderStyle, WidthType, AlignmentType, Header, Footer,
  PageNumber, PageBreak, ShadingType, ImageRun,
} = require("docx");
const fs = require("fs");
const path = require("path");

const GREEN = "173D35";
const LEAF = "2F6B55";
const MUTED = "555555";
const LINE = "CCCCCC";
const thin = { style: BorderStyle.SINGLE, size: 4, color: LINE };
const borders = { top: thin, bottom: thin, left: thin, right: thin };
const FIG = path.join(__dirname, "biblio_openalex", "figures");

function p(text, opts = {}) {
  const { bold = false, italics = false, size = 22, color = "222222", align = AlignmentType.JUSTIFIED, after = 140, before = 0 } = opts;
  return new Paragraph({
    alignment: align,
    spacing: { after, before, line: 276 },
    children: [new TextRun({ text, bold, italics, size, color, font: "Times New Roman" })],
  });
}
function mixed(runs, after = 140) {
  return new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    spacing: { after, line: 276 },
    children: runs.map((r) => new TextRun({
      text: r.text, bold: !!r.bold, italics: !!r.italics,
      size: r.size || 22, color: r.color || "222222", font: "Times New Roman",
    })),
  });
}
function h1(t) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_1,
    spacing: { before: 300, after: 140 },
    children: [new TextRun({ text: t, bold: true, size: 28, color: GREEN, font: "Arial" })],
  });
}
function h2(t) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_2,
    spacing: { before: 240, after: 100 },
    children: [new TextRun({ text: t, bold: true, size: 24, color: LEAF, font: "Arial" })],
  });
}
function bullet(text) {
  return new Paragraph({
    numbering: { reference: "bullets", level: 0 },
    spacing: { after: 70, line: 276 },
    children: [new TextRun({ text, size: 21, font: "Times New Roman" })],
  });
}
function cell(text, opts = {}) {
  const { bold = false, fill = null, width = 1800, size = 17 } = opts;
  return new TableCell({
    borders,
    width: { size: width, type: WidthType.DXA },
    shading: fill ? { type: ShadingType.CLEAR, fill } : undefined,
    children: [new Paragraph({
      spacing: { after: 30, before: 30 },
      children: [new TextRun({
        text: String(text), bold, size,
        color: fill ? "FFFFFF" : "222222", font: "Arial",
      })],
    })],
  });
}
function table(headers, rows, widths) {
  return new Table({
    width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA },
    columnWidths: widths,
    rows: [
      new TableRow({ children: headers.map((h, i) => cell(h, { bold: true, fill: GREEN, width: widths[i], size: 16 })) }),
      ...rows.map((row, ri) => new TableRow({
        children: row.map((c, i) => cell(c, { width: widths[i], fill: ri % 2 === 0 ? "F3F7F4" : null, size: 16 })),
      })),
    ],
  });
}
function fig(file, caption, width = 520, height = 250) {
  const full = path.join(FIG, file);
  const buf = fs.readFileSync(full);
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 160, after: 80 },
      children: [new ImageRun({
        type: "png", data: buf,
        transformation: { width, height },
        altText: { title: caption, description: caption, name: file },
      })],
    }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 200 },
      children: [new TextRun({ text: caption, italics: true, size: 18, font: "Arial", color: MUTED })],
    }),
  ];
}

const doc = new Document({
  styles: {
    default: {
      document: { run: { font: "Times New Roman", size: 22 } },
      heading1: { run: { font: "Arial", size: 28, bold: true, color: GREEN }, paragraph: { spacing: { before: 300, after: 140 }, keepNext: true } },
      heading2: { run: { font: "Arial", size: 24, bold: true, color: LEAF }, paragraph: { spacing: { before: 240, after: 100 }, keepNext: true } },
    },
  },
  numbering: {
    config: [
      { reference: "bullets", levels: [{ level: 0, format: "bullet", text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 420, hanging: 280 } } } }] },
      { reference: "rq", levels: [{ level: 0, format: "decimal", text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 420, hanging: 280 } } } }] },
      { reference: "steps", levels: [{ level: 0, format: "decimal", text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 420, hanging: 280 } } } }] },
    ],
  },
  sections: [{
    properties: { page: { margin: { top: 1000, bottom: 1000, left: 1100, right: 1100 } } },
    headers: {
      default: new Header({ children: [new Paragraph({
        children: [new TextRun({ text: "FieldProof AI — Analyse bibliométrique OpenAlex (v2)", size: 16, color: "888888", font: "Arial" })],
      })] }),
    },
    footers: {
      default: new Footer({ children: [new Paragraph({
        alignment: AlignmentType.CENTER,
        children: [
          new TextRun({ text: "Page ", size: 16, color: "888888", font: "Arial" }),
          new TextRun({ children: [PageNumber.CURRENT], size: 16, color: "888888", font: "Arial" }),
          new TextRun({ text: " / ", size: 16, color: "888888", font: "Arial" }),
          new TextRun({ children: [PageNumber.TOTAL_PAGES], size: 16, color: "888888", font: "Arial" }),
        ],
      })] }),
    },
    children: [
      new Paragraph({
        alignment: AlignmentType.CENTER,
        spacing: { after: 80 },
        children: [new TextRun({ text: "FIELDPROOF AI", bold: true, size: 26, color: LEAF, font: "Arial" })],
      }),
      new Paragraph({
        alignment: AlignmentType.CENTER,
        border: { bottom: { style: BorderStyle.SINGLE, size: 16, color: GREEN, space: 6 } },
        spacing: { after: 280 },
        children: [new TextRun({ text: "Projet n°01 — Offline-first Field Monitoring & Evidence Verification", size: 18, color: MUTED, font: "Arial" })],
      }),
      new Paragraph({
        alignment: AlignmentType.CENTER,
        spacing: { before: 200, after: 160 },
        children: [new TextRun({
          text: "Analyse bibliométrique des réalisations en suivi terrain, preuves d'activités et vérification digitale dans les projets de développement",
          bold: true, size: 30, color: GREEN, font: "Arial",
        })],
      }),
      new Paragraph({
        alignment: AlignmentType.CENTER,
        shading: { type: ShadingType.CLEAR, fill: "E8F2EC" },
        spacing: { before: 120, after: 200 },
        children: [new TextRun({
          text: "  FOCUS : GAPS EXISTANTS FACE AUX DÉFIS MODERNES  ",
          bold: true, size: 24, color: GREEN, font: "Arial",
        })],
      }),
      p("Corpus OpenAlex 2000–2026 · 8 requêtes · 800 documents bruts · 779 après déduplication · 565 dans le corpus final", {
        align: AlignmentType.CENTER, italics: true, size: 18, color: MUTED, after: 80,
      }),
      p("Version 2.0 — 30 décembre 2026 · Méthode inspirée de Yevide et al. (IJB 2024)", {
        align: AlignmentType.CENTER, size: 18, color: MUTED, after: 40,
      }),
      p("Base Excel jointe : biblio_openalex/FieldProof_AI_Base_Bibliometrique_OpenAlex.xlsx", {
        align: AlignmentType.CENTER, size: 18, color: MUTED, after: 200,
      }),

      new Paragraph({ children: [new PageBreak()] }),

      h1("1. Introduction et questions de recherche"),
      p("La digitalisation du suivi-évaluation (S&E / M&E) des projets de développement a produit un corpus abondant d'outils (ODK, KoboToolbox, DHIS2, SurveyCTO, etc.) et de pratiques (geotagging, remote monitoring, MERL Tech). Pour construire FieldProof AI sans rupture artificielle avec cet héritage, une analyse bibliométrique quantitative est nécessaire : elle permet de cartographier la production scientifique, d'identifier les acteurs et thèmes dominants, et surtout de localiser les gaps de connaissance face aux défis modernes (fraude documentaire, offline réel, triangulation des preuves, IA générative)."),
      p("À l'instar de Yevide et al. (2024) qui structurent une analyse bibliométrique autour de questions de recherche explicites, de protocoles de collecte multi-sources, de déduplication, d'export Excel et de figures, le présent travail applique ce canevas au domaine « preuves terrain / vérification / M&E digital »."),
      p("Questions de recherche :"),
      new Paragraph({ numbering: { reference: "rq", level: 0 }, spacing: { after: 60 }, children: [new TextRun({ text: "Quelle est l'évolution temporelle des publications sur la collecte mobile, le geotagging et la vérification dans le développement (2000–2026) ?", size: 21, font: "Times New Roman" })] }),
      new Paragraph({ numbering: { reference: "rq", level: 0 }, spacing: { after: 60 }, children: [new TextRun({ text: "Quelles sont les sources, pays et thématiques les plus productifs ?", size: 21, font: "Times New Roman" })] }),
      new Paragraph({ numbering: { reference: "rq", level: 0 }, spacing: { after: 60 }, children: [new TextRun({ text: "Quels aspects sont sur-couverts (collecte) versus sous-couverts (vérification intelligente des preuves) ?", size: 21, font: "Times New Roman" })] }),
      new Paragraph({ numbering: { reference: "rq", level: 0 }, spacing: { after: 140 }, children: [new TextRun({ text: "Quels gaps structurants doivent orienter la conception de FieldProof AI ?", size: 21, font: "Times New Roman" })] }),

      h1("2. Matériels et méthodes"),
      h2("2.1 Source de données"),
      p("La collecte a été réalisée via l'API OpenAlex (https://api.openalex.org), base ouverte de métadonnées scientifiques. OpenAlex a été choisi pour sa transparence, son accès programmatique libre et sa couverture large (articles et revues). Contrairement à Yevide et al. (2024) qui combinent Web of Science, Scopus, Research4Life, PubMed et Google Scholar, la présente version s'appuie sur OpenAlex comme source primaire unique, avec documentation explicite des limites (section 2.5). Une extension multi-bases reste recommandée pour une version journal."),

      h2("2.2 Stratégie de recherche (8 requêtes)"),
      p("Huit requêtes booléennes ont été définies pour couvrir le périmètre FieldProof sans diluer le signal :"),
      table(
        ["ID", "Thème", "Requête (résumé)"],
        [
          ["Q1", "MDC & M&E", "mobile data collection AND (M&E OR humanitarian OR NGO)"],
          ["Q2", "ODK/Kobo/SurveyCTO", "Open Data Kit OR KoboToolbox OR SurveyCTO OR ODK Collect"],
          ["Q3", "Geotagging vérification", "geotagging AND (monitoring|verification) AND (project|development)"],
          ["Q4", "Remote monitoring", "remote monitoring AND verification AND (humanitarian|aid|fragile)"],
          ["Q5", "MERL Tech", "MERL Tech OR digital monitoring and evaluation"],
          ["Q6", "DHIS2 Afrique", "DHIS2 AND (data quality|concordance|verification) AND Africa"],
          ["Q7", "Preuves photo/GPS", "(geotagged|GPS photo) AND (verification|monitoring) AND (aid|NGO|project)"],
          ["Q8", "Offline field", "offline AND data collection AND (ODK|Kobo|mobile) AND (health|humanitarian|agriculture)"],
        ],
        [900, 2200, 5500],
      ),
      p("Filtres API : publication_year:2000-2026 ; type:article|review ; per-page=100. En pratique, 1 page / requête a été retenue (voir limites).", { before: 120 }),

      h2("2.3 Protocole de nettoyage et déduplication"),
      new Paragraph({ numbering: { reference: "steps", level: 0 }, spacing: { after: 60 }, children: [new TextRun({ text: "Extraction JSON brute par requête (dossier biblio_openalex/raw/).", size: 21, font: "Times New Roman" })] }),
      new Paragraph({ numbering: { reference: "steps", level: 0 }, spacing: { after: 60 }, children: [new TextRun({ text: "Normalisation : OpenAlex ID, DOI, titre, année, type, langue, citations, OA, source, auteurs, pays, institutions, concepts, abstract.", size: 21, font: "Times New Roman" })] }),
      new Paragraph({ numbering: { reference: "steps", level: 0 }, spacing: { after: 60 }, children: [new TextRun({ text: "Déduplication : clé DOI prioritaire, sinon OpenAlex ID ; fusion des query_ids ; max(cited_by_count).", size: 21, font: "Times New Roman" })] }),
      new Paragraph({ numbering: { reference: "steps", level: 0 }, spacing: { after: 60 }, children: [new TextRun({ text: "Filtre de pertinence : conservation si au moins 1 mot-clé domaine (odk, kobo, geotag, offline, verification, m&e, gps, photo, africa, ngo).", size: 21, font: "Times New Roman" })] }),
      new Paragraph({ numbering: { reference: "steps", level: 0 }, spacing: { after: 120 }, children: [new TextRun({ text: "Export Excel multi-feuilles + 6 figures matplotlib.", size: 21, font: "Times New Roman" })] }),

      h2("2.4 Diagramme de sélection"),
      table(
        ["Étape", "N", "Règle"],
        [
          ["Somme des hits bruts (8 × 100)", "800", "1re page API / requête"],
          ["Après déduplication DOI/ID", "779", "19 doublons DOI + 2 ID"],
          ["Exclus (pertinence < 1 mot-clé)", "214", "Bruit thématique"],
          ["Corpus final analysé", "565", "Articles/reviews retenus"],
        ],
        [4200, 1200, 3200],
      ),
      p("Indicateurs d'impact du corpus final : 12 144 citations cumulées ; moyenne 21,49 citations / document ; maximum 565 citations.", { before: 120 }),

      h2("2.5 Limites méthodologiques (transparence)"),
      bullet("Pagination OpenAlex : les curseurs page 2 ont renvoyé HTTP 401 ; seule la 1re page (classement de pertinence) a été retenue par requête. L'univers API est plus large (ex. Q2 environ 13 593)."),
      bullet("Sur-représentation possible des années récentes (2025–2026) dans le top pertinence."),
      bullet("Une seule base (OpenAlex) : pas encore de croisement Scopus/WoS/Research4Life comme chez Yevide et al."),
      bullet("Pas de retrait manuel des revues prédatrices (à faire avant publication académique)."),
      bullet("Analyse de réseaux (Gephi) et cartographie ArcGIS non encore produites — prévues en v2.1."),

      h2("2.6 Outils d'analyse"),
      bullet("Collecte/nettoyage : Python 3.12 + requests + openpyxl."),
      bullet("Figures : matplotlib."),
      bullet("Base de revue : Excel multi-onglets (méthode, requêtes, corpus, exclus, annuel, sources, pays, mots-clés, top cités)."),
      bullet("Rédaction : docx (Node) avec figures embarquées."),

      new Paragraph({ children: [new PageBreak()] }),

      h1("3. Résultats"),
      h2("3.1 Évolution temporelle"),
      p("Le corpus montre une production faible jusqu'au début des années 2010, puis une accélération marquée à partir de 2015–2019, cohérente avec la diffusion des outils MDC (ODK/Kobo) et des pratiques de geotagging/RMMV. Les citations cumulées par année picent autour de 2015 et 2020 ; la baisse apparente après 2022 reflète le délai de citation des publications récentes."),
      ...fig("fig1_evolution_temporelle.png", "Figure 1. Évolution temporelle des publications et de la somme des citations (OpenAlex, corpus final n=565).", 540, 260),

      h2("3.2 Sources les plus productives"),
      p("PLoS ONE, ISPRS International Journal of Geo-Information, BMC Medical Informatics and Decision Making et BMC Public Health figurent parmi les sources les plus représentées."),
      ...fig("fig2_sources.png", "Figure 2. Top 12 des sources de publication du corpus.", 540, 290),
      table(
        ["Source", "N", "Citations", "Moy. cit./pub"],
        [
          ["PLoS ONE", "18", "1187", "65,94"],
          ["ISPRS IJGI", "13", "414", "31,85"],
          ["BMC Med Inform Decis Mak", "7", "889", "127,00"],
          ["BMC Public Health", "5", "187", "37,40"],
          ["Malaria Journal", "5", "143", "28,60"],
          ["Sustainability", "4", "310", "77,50"],
        ],
        [4200, 1000, 1400, 1800],
      ),

      h2("3.3 Distribution géographique"),
      p("Les affiliations les plus fréquentes concernent les États-Unis, l'Indonésie, le Royaume-Uni, puis plusieurs pays africains (Nigeria, Kenya, Ouganda, Afrique du Sud)."),
      ...fig("fig3_pays.png", "Figure 3. Top 15 des codes pays (au moins une affiliation OpenAlex).", 540, 270),
      table(
        ["Pays", "N docs", "Pays", "N docs"],
        [
          ["US", "81", "KE (Kenya)", "26"],
          ["ID (Indonésie)", "66", "UG (Ouganda)", "20"],
          ["GB", "54", "ZA (Afrique du Sud)", "17"],
          ["NG (Nigeria)", "28", "CN / IN / CH / IT", "21–24"],
        ],
        [2200, 1400, 2800, 1400],
      ),

      h2("3.4 Couverture des mots-clés domaine FieldProof"),
      p("Le scoring lexical montre une forte présence de geotag, africa, photo, ngo, kobo, m&e, verification et odk. Offline apparaît moins fréquemment (31 documents), signalant un gap relatif sur l'offline-first robuste."),
      ...fig("fig4_mots_cles.png", "Figure 4. Fréquence des mots-clés domaine dans le corpus final.", 520, 250),
      table(
        ["Mot-clé", "N docs", "Mot-clé", "N docs"],
        [
          ["geotag", "184", "verification", "75"],
          ["africa", "136", "odk", "72"],
          ["photo", "122", "gps", "62"],
          ["ngo", "97", "offline", "31"],
          ["kobo", "80", "m&e", "77"],
        ],
        [2200, 1400, 2200, 1400],
      ),

      h2("3.5 Distribution des citations et accès ouvert"),
      p("La distribution des citations est asymétrique (longue traîne). La part d'Open Access est substantielle, favorable à un projet open-stack."),
      ...fig("fig5_citations.png", "Figure 5. Histogramme des citations (cited_by_count OpenAlex).", 520, 250),
      ...fig("fig6_open_access.png", "Figure 6. Part d'accès ouvert dans le corpus final.", 360, 360),

      new Paragraph({ children: [new PageBreak()] }),

      h1("4. Discussion — gaps face aux défis modernes"),
      p("En croisant les résultats bibliométriques avec la littérature grise (CartONG, KfW RMMV, MERL Tech, Abyrint, cas Bénin), les gaps suivants orientent FieldProof AI."),

      h2("4.1 Gap 1 — Collecter ≠ vérifier"),
      mixed([
        { text: "Observation : ", bold: true },
        { text: "fort volume sur ODK/Kobo/MDC ; densités plus faibles sur hash, réutilisation photo, OCR." },
      ]),
      bullet("Défi moderne : fraude documentaire + images synthétiques."),
      bullet("Implication : couche de confiance + statuts collecté→synchronisé→revu→validé."),

      h2("4.2 Gap 2 — Offline sous-documenté"),
      mixed([
        { text: "Observation : ", bold: true },
        { text: "seulement 31 documents taggés offline, malgré la criticité connectivité en Afrique." },
      ]),
      bullet("Implication : offline-first en priorité P0."),

      h2("4.3 Gap 3 — Geotag abondant, triangulation rare"),
      mixed([
        { text: "Observation : ", bold: true },
        { text: "geotag = mot-clé le plus fréquent (184), mais GPS/photo seuls ne suffisent pas (KfW, Abyrint)." },
      ]),
      bullet("Implication : hash + alertes + revue humaine ; pas de verdict automatique."),

      h2("4.4 Gap 4 — Capacité et silos"),
      p("MERL Tech : capacity gap et lack of systems integration restent des barrières centrales. Le champ est dispersé (santé, geo, informatics) sans standard unique de proof quality."),

      h2("4.5 Gap 5 — Afrique présente mais inégalement outillée"),
      p("Kenya, Nigeria, Ouganda, Afrique du Sud apparaissent dans le top pays. Le Bénin est surtout documenté en littérature grise (RBF, campagnes digitales). Un pilote ONG africain reste indispensable."),

      h2("4.6 Matrice de priorisation produit"),
      table(
        ["Gap", "Signal biblio", "Priorité MVP"],
        [
          ["Collecter ≠ vérifier", "Fort MDC / faible evidence-AI", "P0"],
          ["Offline réel", "Sous-représenté (n=31)", "P0"],
          ["Triangulation preuves", "Geotag élevé, chaîne faible", "P0/P1"],
          ["Silos / interop", "Sources dispersées", "P1"],
          ["Capacité/UX ONG", "Barrière MERL récurrente", "P0"],
          ["Data protection", "Peu formalisé dans corpus", "P1"],
        ],
        [2800, 3600, 1600],
      ),

      new Paragraph({ children: [new PageBreak()] }),

      h1("5. Continuité pour FieldProof AI"),
      bullet("Ne pas remplacer Kobo/ODK : s'y articuler."),
      bullet("Industrialiser la chaîne de confiance des preuves."),
      bullet("Traiter l'offline comme exigence de conception."),
      bullet("Mesurer les gaps comblés (taux sync, conflits, faux positifs)."),
      bullet("Préparer v2.1 : multi-bases, Gephi, carte pays."),

      h1("6. Conclusion"),
      p("L'analyse OpenAlex (n=565) confirme une maturation rapide depuis ~2015, une présence africaine réelle, et une asymétrie nette : collecte et geotagging bien documentés ; vérification intelligente, offline robuste et triangulation restent des gaps face aux défis modernes. FieldProof AI s'inscrit dans cette continuité."),

      h1("7. Disponibilité des données"),
      bullet("Excel : docs/reports/biblio_openalex/FieldProof_AI_Base_Bibliometrique_OpenAlex.xlsx"),
      bullet("Figures : docs/reports/biblio_openalex/figures/fig1…fig6.png"),
      bullet("JSON bruts : docs/reports/biblio_openalex/raw/Q1…Q8.json"),
      bullet("Script : docs/reports/build_openalex_biblio.py"),

      h1("8. Références (sélection)"),
      p("Yevide S.I.A., Yebadokpo S.K., Gbesso G.H.F. (2024). Scientific Contributions and Gaps in Hura crepitans L. Research… Int. J. Biosci. 25(6):31–50.", { size: 18, after: 60 }),
      p("OpenAlex. API documentation. https://docs.openalex.org", { size: 18, after: 60 }),
      p("Tilton et al. (2020). What We Know About Traditional MERL Tech. MERL Tech Initiative.", { size: 18, after: 60 }),
      p("Heeks et al. (2023). Principles of Digital Transformation for Development (DX4D). GDI Manchester.", { size: 18, after: 60 }),
      p("KfW. Remote Management, Monitoring & Verification (RMMV) Guidebook.", { size: 18, after: 60 }),
      p("Abyrint (2024). Geo-Financial Reconciliation.", { size: 18, after: 60 }),
      p("CartONG / Tdh (2019). Lessons learned — Mobile Data Collection.", { size: 18, after: 60 }),
      p("FieldProof AI (2026). Cahier des charges technique MVP 0.1.", { size: 18, after: 120 }),

      new Paragraph({
        alignment: AlignmentType.CENTER,
        border: { top: { style: BorderStyle.SINGLE, size: 12, color: GREEN, space: 10 } },
        spacing: { before: 200 },
        children: [new TextRun({
          text: "Fin du rapport v2 — méthodologie · OpenAlex · Excel · figures · gaps",
          italics: true, size: 18, color: MUTED, font: "Arial",
        })],
      }),
    ],
  }],
});

const out = path.join(__dirname, "FieldProof_AI_Rapport_Bibliometrique_OpenAlex_v2.docx");
Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync(out, buf);
  console.log("OK", out);
}).catch((e) => { console.error(e); process.exit(1); });
