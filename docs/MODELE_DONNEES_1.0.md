# Modèle de données FieldProof AI 1.0 (cible)

**Supersedes :** schéma 0.2 (`db.py`) pour finance / gouvernance (extension, pas remplacement).  
**Liens :** VISION_FIELDPROOF_1.0.md, AUDIT_ECARTS, adr/README.md (ADR-0004).  
**User :** « Continu » — pack architecture Phase 0 suite analyse ChatGPT.

**Principe :** étendre 0.2. Finance = **analytique** (pilotage), pas partie double.

## Conservé 0.2

Organization, OrgUnit, Donor, Convention, Project, ResultsFramework, RfNode, Indicator*, Ptba*, ActivityRealization, Evidence, SyncReceipt, Report.

## Gouvernance (A)

User · Membership · Role · MembershipRole · AuditEvent

## Finance (D)

Budget · BudgetVersion · BudgetLine · Commitment · Expense · Payment · FundingSource · ExchangeRate · FinancialDocument · FinancialApproval

Relations : BudgetLine→BudgetVersion→Budget→Project ; Commitment/Expense→BudgetLine ; Payment→Expense|Commitment. Conserver devise d’origine + taux daté.

## Extensions terrain / reporting

Beneficiary, Attendance, FormTemplate/Submission, EvidenceReview, ReportApproval, Risk, CorrectiveAction, CommunityFeedback (plus tard).

## Multi-tenant

`organization_id` obligatoire (ou dérivé) ; filtre JWT systématique.

## Migration

Alembic tables nouvelles → backfill depuis ptba budgets → seed admin démo.
