// Layer 1 PII pre-check. Mirrors the server regexes in
// apps/api/rag/guardrails.py. This is UX defence-in-depth, not the
// security boundary: the API still scans every request.

const PAN_RE = /\b[A-Z]{5}[0-9]{4}[A-Z]\b/i;
const AADHAAR_RE = /(?<!\d)\d{4}[\s-]?\d{4}[\s-]?\d{4}(?!\d)/;
const EMAIL_RE = /\b[\w.+-]+@[\w-]+\.[\w.-]+\b/i;
const PHONE_RE = /(?<!\d)(?:\+91[\s-]?|0)?[6-9]\d{9}(?!\d)/;
const OTP_RE =
  /(?:\botp\b|one[\s-]?time\s+password|verification\s+code).{0,24}\b\d{4,8}\b|\b\d{4,8}\b.{0,24}(?:\botp\b|one[\s-]?time\s+password|verification\s+code)/i;
const ACCOUNT_RE =
  /\b(?:account|folio|client\s*id|arn)\b[^\d]{0,20}\d{6,20}\b/i;

export const PII_COPY =
  "Please don't share PAN, Aadhaar, account or folio numbers, OTPs, emails or phone numbers — I can't process personal data. Ask me a scheme fact instead.";

export function hasPii(message: string): boolean {
  return [PAN_RE, AADHAAR_RE, EMAIL_RE, PHONE_RE, OTP_RE, ACCOUNT_RE].some(
    (pattern) => pattern.test(message),
  );
}
