/**
 * Google Apps Script — HTTPS Gmail OTP relay for Render.
 *
 * Called by: backend/app/mailer.py `_send_via_webhook` (POST JSON to EMAIL_WEBHOOK_URL).
 * No other file provides Gmail-over-HTTPS; SMTP alone fails on Render (Errno 101).
 * Schemas: reads POST JSON {to, subject, body, secret?} + header X-FieldProof-Secret;
 * writes outbound Gmail via GmailApp.sendEmail (no DB).
 * User: « aucun code de verificaion n'es arrivé apres inscripion »
 *
 * Deploy: script.google.com → new project → paste → Deploy → Web app
 * (Execute as: Me, Who has access: Anyone) → set EMAIL_WEBHOOK_URL + EMAIL_WEBHOOK_SECRET.
 */
var WEBHOOK_SECRET = "CHANGE_ME_FIELDPROOF_SECRET";

function doPost(e) {
  try {
    var secret = e.parameter.secret
      || (e.headers && (e.headers["X-FieldProof-Secret"] || e.headers["x-fieldproof-secret"]))
      || "";
    var data = JSON.parse(e.postData.contents || "{}");
    if (!secret) secret = data.secret || "";
    if (secret !== WEBHOOK_SECRET) {
      return ContentService.createTextOutput(
        JSON.stringify({ ok: false, error: "unauthorized" })
      ).setMimeType(ContentService.MimeType.JSON);
    }
    var to = data.to;
    var subject = data.subject || "FieldProof AI — code de vérification";
    var body = data.body || "";
    if (!to || !body) {
      return ContentService.createTextOutput(
        JSON.stringify({ ok: false, error: "missing to/body" })
      ).setMimeType(ContentService.MimeType.JSON);
    }
    GmailApp.sendEmail(to, subject, body);
    return ContentService.createTextOutput(
      JSON.stringify({ ok: true })
    ).setMimeType(ContentService.MimeType.JSON);
  } catch (err) {
    return ContentService.createTextOutput(
      JSON.stringify({ ok: false, error: String(err) })
    ).setMimeType(ContentService.MimeType.JSON);
  }
}

function doGet() {
  return ContentService.createTextOutput("FieldProof OTP webhook OK");
}
