# JobsConfirmed

End-to-end placement-acceleration platform for college placement cells. Aggregates jobs from LinkedIn / Indeed / InstaHyre, identifies referral signals among employees of the hiring company, and runs automated Connect → Follow → Message + Resume outreach. Multi-tenant by college; team-scoped per branch.

```
┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐
│  React + Vite    │◄──►│  Express API     │◄──►│  MongoDB         │
│  (jc_frontend)   │    │  (jc_backend)    │    │  Redis · MinIO   │
└──────────────────┘    └────────┬─────────┘    └──────────────────┘
                                 │ RabbitMQ
                        ┌────────▼─────────┐
                        │ Python workers   │
                        │  (jc_scripts)    │
                        └──────────────────┘
```

## Repository layout

| Path | What lives here |
|---|---|
| `jc_backend/` | Express + Mongoose API. Routes, controllers, middleware, models, services. |
| `jc_frontend/` | React 19 + Vite SPA. Bootstrap 5, react-bootstrap, Recharts. |
| `jc_scripts/` | Python scrapers + outreach workers (LinkedIn, Indeed, InstaHyre, daily digest). |
| `jc_deployment/` | Docker Compose + Dockerfiles + init scripts + backup/restore + nginx config. |
| `jc_initial_setup/` | Python seed scripts for reference data (countries, states, cities, etc.). |
| `docs/` | Sales kit (pitch deck, one-pager, ROI calculator, objection handling, email sequences) + architecture diagrams. |

## Getting started

- **Run it on your laptop:** [`LOCAL_DEV.md`](LOCAL_DEV.md) — end-to-end Docker walkthrough, ~10 min from clone to logged-in dashboard.
- **Deploy on-prem:** [`jc_deployment/deployment.md`](jc_deployment/deployment.md) — production install, TLS, day-2 ops.
- **Security model:** [`SECURITY.md`](SECURITY.md) — auth, RBAC, defense-in-depth, secrets, DPDP alignment.
- **What changed recently:** [`CHANGELOG.md`](CHANGELOG.md).
- **Architecture diagrams:** [`docs/architecture-diagram.md`](docs/architecture-diagram.md) (Mermaid).

## Sell it

- **Pitch deck** (open in browser): [`docs/sales/pitch-deck.html`](docs/sales/pitch-deck.html) — Reveal.js, 15 slides.
- **One-pager**: [`docs/sales/one-pager.html`](docs/sales/one-pager.html) + [`docs/sales/one-pager.md`](docs/sales/one-pager.md).
- **ROI calculator**: [`docs/sales/roi-calculator.html`](docs/sales/roi-calculator.html) — single-file interactive.
- **Objection handling**: [`docs/sales/objection-handling.md`](docs/sales/objection-handling.md).
- **Cold-outreach sequence**: [`docs/sales/email-sequences.md`](docs/sales/email-sequences.md).

## Tooling versions

- Node 22 LTS (22.19.0 verified)
- Vite 7 / React 19
- MongoDB 8
- Redis 8
- RabbitMQ 4.2
- Python 3.11 (workers)
- Docker Compose v2

## Project status

Active. See [`CHANGELOG.md`](CHANGELOG.md) for the latest release.
