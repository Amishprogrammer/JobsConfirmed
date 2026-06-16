# JobsConfirmed — Placement-Acceleration Platform for Colleges

**Place every student. Not just the toppers.**

An automated placement-acceleration platform for India's engineering colleges. Aggregates jobs across LinkedIn + Indeed + InstaHyre and runs referral outreach for every enrolled student.

---

## How it works (4 stages)

1. **Aggregate** — Continuously scrape LinkedIn, Indeed, and InstaHyre. Normalize and dedupe.
2. **Match** — Per-student keyword subscriptions trigger personalized alerts via email + web push.
3. **Discover Referrers** — Walk company pages, scan LinkedIn employee activity for "DM for referral" signals.
4. **Auto-Outreach** — Cascade per LinkedIn profile: connect request → follow → personalized message + resume PDF attached.

---

## Why placement officers buy

- **Recover 120+ hours/month.** Manual outreach by your placement team becomes scheduled background work. One operator runs what previously took 3-5 staff. [ESTIMATE]
- **10x outreach volume.** Multi-account LinkedIn outreach scales beyond what a single team can do manually, with per-account safety throttles built in.
- **NIRF/NAAC-ready data.** Every job surfaced, every alert sent, every outreach attempt logged. Date-range export to CSV/PDF for accreditation reports.

---

## The math for a 1,500-student college

| Metric | Value |
|---|---|
| Silver tier cost | **₹1,50,000 / month** |
| Staff time recovered | **~120 hours / month** [ESTIMATE] |
| Outreach volume vs manual baseline | **~10x** [ESTIMATE] |
| First placement attribution | **4-6 weeks** |
| Effective replacement | 1 operator + platform replaces 3-5 person-days/week of placement-team outreach |

---

## What's included

- Job aggregation: LinkedIn + Indeed + InstaHyre
- Per-student keyword subscriptions (up to 25 keywords)
- Email + web push notifications (VAPID)
- Automated referral discovery on LinkedIn
- Connect / Follow / Message cascade with resume attached
- Resume storage (MinIO, presigned URLs)
- College admin portal with role-based access control
- Bulk student onboarding (range-based imports)
- Per-student & per-branch analytics dashboards
- Audit logs + complete outreach history
- On-prem deployment option (Gold tier)
- Custom college home page (CKEditor inline editor)

---

## Pricing

| Tier | Cost (₹/mo) | Students | Keywords | Includes |
|---|---|---|---|---|
| **Bronze** | 1,25,000 | up to 1,000 | 25 | Core platform, email support |
| **Silver** | 1,50,000 | up to 1,500 | 25 | Branch-scoped team roles, NIRF/NAAC export, priority support |
| **Gold** | 2,00,000 | up to 2,000 | 25 | On-prem option, custom reporting, dedicated success manager |

Annual contracts available at ~10% discount. Pilot pricing on request for institutions >5,000 students.

---

## Security & compliance

- **On-prem option** — deploy on your own infrastructure (Docker-compose stack: MongoDB + Redis + RabbitMQ + MinIO + Express + React).
- **Encryption** — TLS in transit, MongoDB at-rest encryption supported.
- **RBAC** — super admin, college admin, team member (scoped per branch), student.
- **Audit trail** — every outreach attempt logged in `consumer_logs` with timestamp, account, outcome.
- **DPDP-ready** — student opt-out from outreach configurable today; data export/delete endpoints on roadmap.

---

## Implementation timeline

- **Week 1.** Account setup, student CSV import, LinkedIn admin account warm-up begins, college home page branding.
- **Week 2.** First cohort live. Keywords assigned. First matched alerts dispatched. Operator training complete.
- **Week 3.** Outreach scales. Referral cascade running daily. First 500-1,000 connect requests + messages.
- **Week 4.** First placements attributable to platform-discovered referrals. First analytics export for leadership.

---

## Next step

**Run a 4-week pilot.** One branch. 200-300 students. Measure the lift. No annual commitment for the pilot — just one batch to prove the model.

- Email: **hello@jobsconfirmed.com**
- Phone: **+91 [REPLACE]**
- Web: **jobsconfirmed.com**

---

*All currency in INR. Numbers marked [ESTIMATE] are illustrative pending pilot validation. JobsConfirmed Pvt Ltd · 2026*
