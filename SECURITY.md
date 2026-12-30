# Security notes and deployment checklist

## Current prototype boundaries

BHULEKH is a demonstration application, not a production land-record system. The sample personas and officer actions are simulated. The API currently does not authenticate callers or enforce role-based authorization on state-changing routes. The demo tamper and reset endpoints can modify the local database. Do not expose this API to the public internet or load real citizen records.

## Before any real deployment

- [ ] Integrate a trusted identity provider and require authentication on every non-public route.
- [ ] Enforce server-side authorization for each role, parcel, application, and workflow transition. Never trust a role or officer ID supplied only by the browser.
- [ ] Remove hard-coded demo identities and default applicant IDs.
- [ ] Disable or protect /api/ledger/simulate-tamper and /api/ledger/reset-tamper; these are demonstration controls, not operational services.
- [ ] Replace demo signing material with managed keys, rotation, revocation, and auditable signing procedures.
- [ ] Store identity documents in encrypted, access-controlled object storage; keep personal data and raw documents out of ledger payloads and logs.
- [ ] Use a production database with backups, migrations, least-privilege credentials, and tested recovery.
- [ ] Set CORS_ORIGINS to exact trusted frontend origins. CORS is not authentication.
- [ ] Add rate limits, request-size limits, structured security logging, alerting, and retention policies.
- [ ] Review privacy, land-record statutes, records retention, accessibility, and applicable government security requirements with qualified teams.
- [ ] Run dependency, code, infrastructure, and penetration testing before handling real records.

## Reporting a vulnerability

Do not publish real personal data, credentials, or exploitable details in an issue. For a deployed instance, use its designated private security reporting channel. This repository currently contains fictional demonstration data only.
