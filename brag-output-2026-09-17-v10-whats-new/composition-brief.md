# Hyperframes Composition Brief: JobsConfirmed — What's New in 1.1.0

## Objective
Create a clean, credible release-notes-style ad recapping three real changes from JobsConfirmed's actual 1.1.0 changelog.

## Output
- Composition directory: `brag-output-2026-09-17-v10-whats-new/composition/`
- Rendered video: `brag-output-2026-09-17-v10-whats-new/brag.mp4`
- Format: landscape — 1920x1080
- Duration: ~19s (hard bounds: 15-25s)

## Source Material
- Project root: `/Users/amishsingh/jobsconfirmed`
- Primary files referenced: `CHANGELOG.md` (1.1.0 release entry), `jc_frontend/src/index.css` (palette)
- Product name: **JobsConfirmed**
- Tagline / strongest claim: "JobsConfirmed 1.1.0. Out now."
- Key UI or visual moment to recreate: a small, simplified preview of the Branch/Team Analytics dashboard (a stat-tile row or a mini funnel snippet, reusing the visual language from the Command Center video's real components) for the Dashboards beat.
- Copy that must appear verbatim:
  - "Release 1.1.0."
  - "Closed a public resume-URL leak. Added RBAC, rate-limiting, and account lockout."
  - "New: Branch & Team Analytics. Real placement-funnel modeling."
  - "Docker, hardened. Non-root containers. Health checks. TLS by default."
  - "JobsConfirmed 1.1.0"
  - "Out now."

## Creative Direction
- Tone preset: app-store
- Creative direction: clean, feature-card professional — a real changelog entry, not marketing copy. All three feature beats use the identical visual/audio template (icon settles, then detail line) so the video reads as a consistent release-notes rhythm rather than a highlight-building countdown.
- Angle: three genuine 1.1.0 changes, stated plainly, each with real technical specificity.
- Hook: a version-tag stamp — "Release 1.1.0." — lands on a navy card.
- Outro / punchline: navy logo lockup + "JobsConfirmed 1.1.0" + "Out now."
- Avoid:
  - Generic SaaS language
  - Escalating energy across the three feature beats — they must feel like equally-weighted changelog bullets, not a build to a climax
  - Fabricating features not in the real changelog

## Visual Identity
- Background: `#EBECF2` (light card surfaces) for the three feature scenes, `#282E3F` (navy) for hook/outro
- Accent: `#DEDA6A` for icons and the version-tag stamp
- Text: `#1a1f2e` on light, white on navy, muted `#5b6479`
- Display font: Mulish (700-800 for version tag and logo)
- Body font: Mulish
- Visual references: reuse the Command Center video's stat-tile/funnel visual language, simplified, for the Dashboards beat's preview

## Storyboard
Use the storyboard in `brag-plan.md` as the creative contract — full per-scene audio-coupled/sequential-reveal detail lives there; read it before authoring.

Scene summary:
1. **Release 1.1.0** — 3.5s — version-tag stamp lands on navy.
2. **Security** — 4s — lock icon settles, then "Closed a public resume-URL leak. Added RBAC, rate-limiting, and account lockout."
3. **Dashboards** — 4s — small dashboard preview settles, then "New: Branch & Team Analytics. Real placement-funnel modeling."
4. **On-prem** — 4s — container icon settles, then "Docker, hardened. Non-root containers. Health checks. TLS by default."
5. **Outro** — 3.5s — navy logo lockup + version + "Out now."

## Audio
- Audio role: consistent light layer, steady and professional
- Audio arc: steady from frame 1, no build/swell, identical energy across all three feature beats, clean fade under the outro
- Music: `happy-beats-business-moves-vol-1-by-ende-dot-app.mp3` at ~0.32 volume — copy into `composition/assets/music/`
- Music treatment: steady throughout, no build; clean fade over the outro's final ~0.5-1s
- Music cue guidance: detect at composition time; at most one soft strong-cue lock on the version-tag stamp — skip if it would rush any of the three feature reveals
- Audio-reactive treatment: none
- Audio-coupled moments:
  - Scene 1 — one firm stamp sound on the version tag
  - Scenes 2-4 — the SAME "feature card settles" sound reused identically for each icon's arrival (three times, same volume, no escalation), plus a quieter secondary tick on each detail line
  - Scene 5 — one closing hit under the logo settle; music fades fully by the last frame
- SFX selection guidance: `interface/drop_001` or similar for the reused "feature card settles" sound (pick one and reuse it exactly for Scenes 2, 3, and 4); `impact/impactSoft_medium_*` or `interface/bong_001` for the hook stamp and outro hit.
- SFX analysis guidance: consult `sfx-analysis.md`/`sfx-analysis.json`; prefer low/medium high-frequency-risk files, especially for the reused feature-card sound since it plays three times.
- Exact SFX choice: Hyperframes chooses filenames/timestamps/density/volume based on the implemented animation, but the reused feature-card sound must stay identical across all three feature scenes.
- Audio files: copy the chosen music and any selected SFX into `composition/assets/`.

## Hyperframes Instructions
Load `hyperframes-core`, `hyperframes-animation`, `hyperframes-creative`, `hyperframes-cli`, and `hyperframes-audio`. `hyperframes-keyframes` is not required. `/brag` is its own workflow: do not enter the `hyperframes` entry-point intent interview or its generic promo/launch-video workflow.

Requirements:
- Use the SAME visual/audio template for all three feature beats (Scenes 2-4) — icon settles, then detail line, same timing/easing/sound each time. This is a hard requirement: the release-notes framing depends on all three items reading as equally weighted.
- Show a real-looking (if simplified) dashboard preview in Scene 3 rather than an icon alone — satisfies "show the thing" for the Dashboards beat.
- Keep all text readable — each of the three detail lines is a full technical sentence and needs its own settled reading floor.
- Keep the video within 15-25 seconds.
- Include the planned music/SFX layer, kept consistent/non-escalating across the three feature beats per the app-store tone.
- Run `npx hyperframes check` before render — it is brag's single gate.
