# jc_desktop

The JobsConfirmed desktop shell (Electron). See the "Desktop shell" and
"Phased rollout" sections of the JobsConfirmed Desktop App Plan for the
full architecture and roadmap this implements incrementally.

## What's here (Phase 0)

A secure, minimal Electron shell:

- `main.js` — the main process. Creates the window with `contextIsolation`,
  `sandbox`, and `nodeIntegration: false` all on, and is the **only** place
  in this app that makes a network call (health check, login, runtime
  config). The renderer never talks to the internet directly.
- `preload.js` — the narrow `window.jc` bridge the renderer is allowed to
  call (`checkHealth`, `login`, `getRuntimeConfig`).
- `renderer/` — a plain HTML/CSS/JS page for now: connection status, a
  real login form against the live backend, and a disabled "Automation"
  panel. This is a stand-in for the trimmed React UI the plan calls for
  (`jc_frontend`'s components, cut down to the screens a desktop user
  needs) — that port hasn't happened yet.

**Not built yet, on purpose:** the Python automation sidecar (job
aggregation, referral discovery, outreach, gemma4 auto-apply), the
bundled Ollama runtime, auto-update, license/device-binding checks, and
code signing/notarization. Each is its own phase in the plan and needs
work this shell doesn't touch yet (e.g. the sidecar needs `jc_scripts`'
apply engine refactored into a callable service and compiled with Nuitka
before there's anything for `main.js` to spawn and supervise).

## Running it

```
npm install
npm start
```

Requires `jc_backend` running locally (defaults to `http://localhost:5000`
— override with `JC_API_BASE_URL` if yours runs elsewhere). Sign in with
any real account from that backend; a `role: "student"` account is needed
for the runtime-config row to populate, since that endpoint is
student-scoped (see `jc_backend/routes/clientRoutes.js`).

## Packaging

`build` config in `package.json` is a stub (unsigned `dmg`/`nsis` targets)
for later — actual code signing and notarization are a separate phase
(see the plan's "Code protection" and "Updates and distribution").
