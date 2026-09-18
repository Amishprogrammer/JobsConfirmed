# Hyperframes Composition Brief: JobsConfirmed — For the Student

## Objective
Create a warm, relatable, VERTICAL social ad for JobsConfirmed's individual/self-serve tier, aimed at job seekers rather than college buyers.

## Output
- Composition directory: `brag-output-2026-09-17-v9-for-the-student/composition/`
- Rendered video: `brag-output-2026-09-17-v9-for-the-student/brag.mp4`
- Format: **vertical — 1080x1920** (this is the one vertical-format video in the campaign; every other video is landscape)
- Duration: ~17.5s (hard bounds: 15-25s)

## Source Material
- Project root: `/Users/amishsingh/jobsconfirmed`
- Primary files referenced: `PRODUCT.md` §7 (individual job-seeker self-serve pitch), `jc_frontend/src/components/AlertsMetricCard.jsx` (real 4-tile filter UI), `jc_frontend/src/index.css` (palette)
- Product name: **JobsConfirmed**
- Tagline / strongest claim: "Check once a day."
- Key UI or visual moment to recreate: the real `AlertsMetricCard` 4-tile row (LinkedIn/Indeed/InstaHyre/Today, live counts, active-tile dark border) — this is the one authentic product UI in the video; the rest is scene-setting.
- Copy that must appear verbatim:
  - "11:47 PM. Still on LinkedIn."
  - "Hi, I'm interested in opportunities at your company…" (the tired duplicated message)
  - "JobsConfirmed: 3 new matches for 'Frontend Developer'."
  - Tile labels + sample values: "LinkedIn 12" / "Indeed 5" / "InstaHyre 3" / "Today 8"
  - "JobsConfirmed"
  - "Check once a day."

## Creative Direction
- Tone preset: default
- Creative direction: warm, relatable, first-person energy — a real tired-late-night moment resolved by the product, not a hype reel. This is the only vertical/social-native cut in the campaign; pacing should feel native to a social feed (immediate energy, no slow fade-in).
- Angle: manual grind → push notification → the real tile UI → calm resolution.
- Hook: "11:47 PM. Still on LinkedIn." — dim, phone-glow-lit frame.
- Outro / punchline: navy logo lockup + "Check once a day."
- Avoid:
  - Generic SaaS language
  - Presenting this as institutional/college-buyer content — this video's voice is a tired individual, not a placement office
  - Escalating the duplicated-message beat into something absurd/comedic — the tedium should feel real and small, not a joke

## Visual Identity
- Background: `#282E3F` (navy) for the night/hook/outro scenes, `#EBECF2` (light) for the tile scene
- Accent: `#DEDA6A` for the notification highlight and the active-tile border
- Text: white on navy, `#1a1f2e` on light, muted `#5b6479`
- Display font: Mulish
- Body font: Mulish
- Visual references: `AlertsMetricCard.jsx`'s real 4-tile layout and active-border treatment

## Storyboard
Use the storyboard in `brag-plan.md` as the creative contract — full per-scene audio-coupled/sequential-reveal detail lives there; read it before authoring.

Scene summary:
1. **11:47 PM** — 3s — dim navy frame, "11:47 PM. Still on LinkedIn."
2. **The same message, again** — 3s — the tired outreach message duplicates rapidly, piles up, gets crossed out.
3. **The notification** — 3.5s — a push notification slides in: "JobsConfirmed: 3 new matches for 'Frontend Developer'."
4. **The tiles** — 4s — real `AlertsMetricCard` 4-tile row settles, "Today" tile activates with its dark border.
5. **Outro** — 4s — navy logo lockup + "Check once a day."

## Audio
- Audio role: warm bed with sparse professional accents, tuned for immediate vertical/social engagement
- Audio arc: comfortable energy from frame 1 (no slow build), a genuine emotional-turn lift at the notification chime, calm through the tile scene and outro
- Music: `happy-beats-business-moves-vol-10-by-ende-dot-app.mp3` at ~0.33 volume — copy into `composition/assets/music/`
- Music treatment: immediate comfortable energy from frame 1, small lift at the notification, steady through the tile scene, clean fade under the outro
- Music cue guidance: detect at composition time; target one strong-cue lock on the notification's slide-in (the emotional turn) — 1-2 cue locks total is enough
- Audio-reactive treatment: none
- Audio-coupled moments:
  - Scene 1 — none required, or very soft ambient tone
  - Scene 2 — rapid soft ticks as the message duplicates (slight escalation), one "swipe away" sound on the cross-out
  - Scene 3 — a genuine, pleasant phone-notification chime exactly on the slide-in — this is the emotional payoff sound of the video, make it feel real and satisfying
  - Scene 4 — one soft click on the "Today" tile's activation
  - Scene 5 — one warm closing sound under the logo settle; music fades fully by the last frame
- SFX selection guidance: light `keyboard/keypress-*.wav` or `interface/click_*` (randomized) for the duplicating-message ticks; `interface/error_005` is NOT appropriate for the cross-out (too negative/comedic for this tone) — prefer a soft `interface/switch_*` or `ui/rollover*` for the dismissal instead; a genuinely pleasant-sounding notification cue for Scene 3 (check the library for the warmest, least jarring "ding"-adjacent option — this is the one moment in the whole campaign where the sound should feel emotionally rewarding); `interface/bong_001` for the outro.
- SFX analysis guidance: consult `sfx-analysis.md`/`sfx-analysis.json`; the Scene 3 notification sound is the one place in this composition where a slightly brighter/more present file is acceptable since it's a single non-repeated moment meant to feel good.
- Exact SFX choice: Hyperframes chooses filenames/timestamps/density/volume based on the implemented animation.
- Audio files: copy the chosen music and any selected SFX into `composition/assets/`.

## Hyperframes Instructions
Load `hyperframes-core`, `hyperframes-animation`, `hyperframes-creative`, `hyperframes-cli`, and `hyperframes-audio`. `hyperframes-keyframes` is not required. `/brag` is its own workflow: do not enter the `hyperframes` entry-point intent interview or its generic promo/launch-video workflow.

Requirements:
- Build for a 1080x1920 (portrait) canvas — this is different from every other video in the campaign, which are landscape 1920x1080. Double-check the root `data-width`/`data-height` and every full-bleed layout accounts for the portrait aspect ratio.
- Show the real `AlertsMetricCard` UI faithfully in Scene 4 — this is the one authentic product UI moment, don't substitute a generic stat-card look.
- Keep all text readable — Scene 3's notification text is a full short sentence and needs its full reading floor.
- Keep the video within 15-25 seconds.
- Include the planned music/SFX layer — tuned for immediate engagement (no slow fade-in) since this targets a social feed.
- Run `npx hyperframes check` before render — it is brag's single gate.
