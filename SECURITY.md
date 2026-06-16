# Security Model

This document describes the production security posture of JobsConfirmed. It is the canonical reference for SOC, deployment engineers, and security auditors.

## Trust Boundaries

```
Browser  ────► nginx (TLS) ────► Express (JC backend) ────► MongoDB / Redis / MinIO / RabbitMQ
                                       ▲
                          Python workers (scrapers) ───────┘
```

- **Browser ↔ nginx**: TLS 1.2+ only. HTTP traffic is 301'd to HTTPS in production.
- **nginx ↔ Express**: in-cluster, on a private docker network (`jc_net`). Never exposed to the host.
- **Express ↔ Mongo/Redis/MinIO**: in-cluster only. Host ports for these services are **not** published in the default compose profile.

## Authentication

- **Login flow**: client posts email + password (client-side base64-wrapped — wire obfuscation only; treat the connection as the real protection). Server `bcrypt.compare`s against the stored hash.
- **Tokens**: HS256 JWT, 12h TTL. Returned in JSON for backward compatibility AND set as an `httpOnly` cookie (`jc_token`) so future calls can rely on the cookie alone.
- **Cookie attributes**: `httpOnly: true`, `secure` in production, `sameSite: "strict"` in production (`"lax"` in dev).
- **Force-logout**: writes to `User.forceLogout = true` cause subsequent authed requests to 403 and the client to clear local storage. Admin actions (permission changes, blocking, etc.) trigger this flag.
- **Account lockout**: 8 consecutive failed logins lock the account for 15 minutes. Counters reset on success.

## Authorization

- **Roles**: `student | college | admin` on the `User` record.
- **Granular permissions**: catalog in the `permissions` collection (`Permission` model). Each user carries a `permissions[]` array of keys. Frontend gates UI, backend gates routes.
- **Team scoping (per branch)**: `User.team_scope[]` references `Branch` ids; college admins use this to restrict a subordinate's view (e.g. CSE TPO sees only CSE branch metrics).
- **Cross-college access prevention**: every controller that takes a `:collegeId` runs `ensureCollegeAccess()` against `req.user.dbUser.college` (admin role bypasses).

## Defense in Depth

- **Helmet**: strict CSP (`default-src 'self'`, `frame-ancestors 'none'`), Referrer-Policy `strict-origin-when-cross-origin`, HSTS in prod (1y, includeSubDomains).
- **CORS**: explicit allow-list (`FRONTEND_URI`, `FRONTEND_URI_LOCALHOST`). Other origins are rejected.
- **Rate limiting** (per IP, 15-min window):
  - Global: 300 req prod / 1000 dev
  - `/api/auth/*`: 10 prod / 50 dev (skips successful logins)
  - `/api/files/*`: 30 prod / 200 dev
  - `/api/contact-requests/*`: 5 req/hr prod (anti-spam)
- **Request sanitization**: every request body/query/params is recursively stripped of keys starting with `$` or containing `.` to prevent MongoDB operator injection.
- **Body size limits**: JSON 1 MiB; file uploads 10 MiB (configurable via env).
- **Upload MIME allowlist**: pdf, doc/docx, jpeg/png/webp. Everything else is rejected pre-write.
- **File access**: `/api/files/get-file/:id` now requires a valid auth token. (Previously open — closed in 1.1.0.)
- **Job endpoints**: both `/api/jobs` reads and writes require auth; writes additionally require `role=admin`. Reads paginate (default 25, max 100).
- **MongoDB indexes**: enforced unique indexes on `User.email`, `Branch.{college,code}` and `Branch.{college,name}`, `Permission.key`, `Permission.name`.

## Secrets Management

| Secret | Source | Notes |
|---|---|---|
| `JWT_SECRET` | env | 64+ random bytes. Generate with `openssl rand -base64 64`. |
| `MONGO_URI` | env | Includes credentials. |
| `AES_ENCRYPTION_KEY` | env | 32-byte base64. Used to wrap LinkedIn creds. |
| `UPDATES_EMAIL_APP_PASS` | env | Gmail App Password (not the account password). Rotate annually. |
| `VAPID_PRIVATE_KEY` | env | Web-push signer. Regenerate if leaked; subscriptions need re-registration. |
| `MINIO_SECRET_KEY` | env | Object storage admin. |
| `RABBITMQ_PASSWORD` | env | Queue broker password. |

**Rotation policy**: rotate `JWT_SECRET` whenever a user-token leak is suspected. All sessions invalidate (this is a feature, not a bug).

## Known Limitations

- **JWT in `localStorage`**: backward-compatible legacy path used by older frontend code. Server now also issues an `httpOnly` cookie; new frontend code should prefer cookie-based session and never touch the JSON-returned `token`. Plan: remove `token` from the login response once all clients migrate.
- **Client-side base64 password obfuscation**: provides no security, but does prevent shoulder-snooping casual `tcpdump` viewers from reading the password in cleartext. The real protection is TLS. Plan: replace with the existing RSA-AES envelope used elsewhere in the codebase.
- **No 2FA yet**: planned for v1.2.0.
- **No anti-CSRF token**: while we use `sameSite: "strict"` cookies in production (which mitigates most CSRF), critical state-changing endpoints should still gain a CSRF token in v1.2.0.
- **Schema drift**: Python workers write fields not declared in Mongoose models (e.g. `Profile.referral_messaged`). Backend writes in Mongoose strict mode would drop these. Workaround: keep Python writes as additive only; never rename or delete a field without updating the Mongoose model in the same change.

## Incident Response

1. Rotate `JWT_SECRET` (kicks all sessions).
2. Set `forceLogout=true` on the affected user(s) (defense in depth in case rotation hasn't propagated).
3. Review `logins` (LoginHistory collection) for the affected window.
4. If a compromised admin, set `isBlocked=true` and remove from `permissions` immediately.
5. Audit MongoDB write logs and MinIO access logs.
6. Notify affected colleges within 72 hours per DPDP requirements.

## Data Protection (DPDP-aligned)

- **PII at rest**: encrypted via storage-engine encryption on the deployment VM (LUKS or similar). MongoDB-level field encryption is on the roadmap.
- **PII in transit**: TLS-only.
- **Retention**: login history has a TTL index (12 months default — configurable). Resumes are retained per college policy; default unlimited.
- **Right to erasure**: deleting a `User` cascades to `Student` (manual cleanup of orphan `LoginHistory`/`JobClick`/`ProfileClick` records still required — automated cleanup is on the roadmap).
- **Data residency**: on-prem deployments keep all data inside the customer perimeter. Hosted SaaS data is held in `ap-south-1` only.

## Hardening Checklist (per deployment)

- [ ] Replace every `CHANGE ME` value in `.env`
- [ ] Generate fresh `JWT_SECRET` (`openssl rand -base64 64`)
- [ ] Generate fresh `AES_ENCRYPTION_KEY` (`openssl rand -base64 32`)
- [ ] Generate fresh VAPID keys (`npx web-push generate-vapid-keys`)
- [ ] Set strong `MONGO_INITDB_ROOT_PASSWORD`, `RABBITMQ_PASSWORD`, `MINIO_SECRET_KEY`
- [ ] Issue a real TLS certificate (Let's Encrypt or commercial CA) and disable the self-signed bootstrap cert
- [ ] Set `NODE_ENV=production` and `TRUST_PROXY=true`
- [ ] Restrict MongoDB / Redis / RabbitMQ / MinIO ports at the firewall (compose default profile already keeps them off the host)
- [ ] Enable encrypted-at-rest storage on the VM
- [ ] Configure the daily backup script (`jc_deployment/backup/backup.sh`) on cron
- [ ] Verify `nginx` security headers via `curl -I https://your.domain`
