# Hyperframes Composition Brief: JobsConfirmed — Three Engines, Machine Speed

## Objective
Create a short, fast-paced launch-style brag video for JobsConfirmed's three parallel automation pipelines: job fetching, Easy Apply drafting, and referral outreach.

## Output
- Composition directory: `brag-output-2026-09-17-183824/composition/`
- Rendered video: `brag-output-2026-09-17-183824/brag.mp4`
- Format: landscape — 1920x1080
- Duration: ~20.5 seconds (hard bounds: 15-25s)

## Source Material
- Project root: `/Users/amishsingh/jobsconfirmed`
- Primary files read: `jc_scripts/core/linkedin/jobs/export_jobs_by_keyword.py`, `jc_scripts/core/linkedin/peoples/people_scanner.py` (KEYWORDS list), `jc_scripts/core/linkedin/peoples/referral_messenger.py` (connect/follow/message cascade), `jc_scripts/core/linkedin/apply/llm_drafter.py`, `jc_frontend/src/components/ApplicationReviewQueue.jsx`, `jc_backend/models/ApplicantProfile.js`, `jc_frontend/src/components/HomePage.jsx` (real metrics + tagline), `jc_frontend/src/index.css` (palette)
- Product name: **JobsConfirmed**
- Tagline / strongest claim: "Aggregate. Match. Refer. Place." (real typewriter line from the landing page)
- Key UI or visual moment to recreate: (1) a streaming job-card feed with source tags (LinkedIn/Indeed/InstaHyre) and a live counter, (2) the real `ApplicationReviewQueue` card — question, instant answer, confidence badge, Approve click, (3) a LinkedIn-style post card with a highlighted referral-signal phrase, followed by three cascade stamps.
- Copy that must appear verbatim:
  - "FETCH." / "APPLY." / "REFER." (hook words)
  - "247 jobs found"
  - "Notice period?" / "15 days" / "high confidence"
  - "DM me for referral" (real keyword from `people_scanner.KEYWORDS`)
  - "CONNECT." / "FOLLOW." / "MESSAGE."
  - "10× OUTREACH." / "60% LESS WORKLOAD." / "3× MORE REFERRALS." (condensed from the real landing-page METRICS array — values unchanged: 10×/60%/3×)
  - "JobsConfirmed"
  - "Aggregate. Match. Refer. Place."

## Creative Direction
- Tone preset: chaotic
- Creative direction: a real, machine-speed product montage — not absurd or joke-based. Channel chaotic-tone pacing (hard cuts, short scenes, rapid-fire one-word/one-number beats) into speed and real stats rather than gags. The UI-recreation beats (Fetch/Apply/Refer) stay closer to the product's real Mulish/mixed-case typography so they still read as the actual product; ALL-CAPS full-bleed treatment is reserved for the hook words and the metrics payoff.
- Angle: three real subsystems — job aggregation, LLM-drafted Easy Apply, and the referral-signal-detection → outreach cascade — intercut at speed. The pace itself is the pitch: this is what the product's cron jobs do continuously, compressed into ~20 seconds.
- Hook: "FETCH." → "APPLY." → "REFER." — three word-slams, hard flash-cuts, full speed from frame 1, no build-up.
- Outro / punchline: navy full-bleed logo lockup — "JobsConfirmed" — with the real tagline "Aggregate. Match. Refer. Place." underneath.
- Avoid:
  - Generic SaaS language
  - Fabricated metrics — the three numbers (10×, 60%, 3×) must match `HomePage.jsx`'s real `METRICS` array; only the surrounding label wording may be condensed for pacing
  - Slow builds or fades in the first half — chaotic tone starts at full energy, not a wind-up
  - Making the Fetch/Apply/Refer beats *look* like the ALL-CAPS hook/payoff treatment — they should look like the real product UI, intercut with the chaotic full-bleed beats, not blended into one uniform style

## Visual Identity
- Background: `#EBECF2` (light card/UI surface), `#282E3F` (navy full-bleed/dark surface)
- Text: `#1a1f2e` on light surfaces; white / `rgba(255,255,255,0.85)` on navy; muted `#5b6479`
- Accent: `#DEDA6A` (primary), `#c5c14e` (accent-dark / hover-active)
- Display font: Mulish (800 weight for hook words, metric numerals, logo)
- Body font: Mulish
- Visual references from the project: `ApplicationReviewQueue.jsx` card styling (navy header treatment, light card, colored badge) for the Apply beat; the landing page's navy outcomes-metrics band (`HomePage.jsx` METRICS section, `var(--jc-navy)` background with accent numerals) for the Payoff and Result beats.

## Storyboard
Use the storyboard in `brag-plan.md` as the creative contract — full per-scene audio-coupled/sequential-reveal detail lives there; read it before authoring.

Scene summary:
1. **FETCH. APPLY. REFER.** — 2.5s — three word-slams, hard flash-cuts, full energy from frame 1.
2. **Fetch** — 3s — job-card feed streams in with source tags (LinkedIn/Indeed/InstaHyre), counter ticks to "247 jobs found."
3. **Apply** — 3s — real review-queue card: "Notice period?" → "15 days" answers instantly, green "high confidence" badge snaps in, cursor clicks Approve.
4. **Refer** — 3.5s — LinkedIn-style post card highlights "DM me for referral," then three cascade stamps fire: CONNECT. → FOLLOW. → MESSAGE.
5. **Payoff** — 3s — three real metrics slam in one per beat: 10× OUTREACH. / 60% LESS WORKLOAD. / 3× MORE REFERRALS.
6. **Result** — 2.5s — small analytics counters tick upward against the navy outcomes-band styling.
7. **Outro** — 3s — navy logo lockup "JobsConfirmed" + real tagline "Aggregate. Match. Refer. Place."

## Audio
- Audio role: dense rhythmic layer — most beats carry a sound, stacked/layered at the metrics payoff
- Audio arc: full energy from frame 1 (no build), steady through the middle, peak density at the Payoff scene, one final heavier hit under the outro logo, then a clean fade to silence
- Music: `happy-beats-business-moves-vol-10-by-ende-dot-app.mp3` (punchy compact loop, chaotic-tone fit per the audio reference) at ~0.35 volume — copy into `composition/assets/music/`
- Music treatment: full energy from the first frame, no slow fade-in; slight lift into the Payoff scene; clean fade out over the final ~1s of the Outro
- Music cue guidance: detect at composition time via `analyze_music_cues.py` or `npx hyperframes beats` once the track is wired in. Target 2-3 strong-cue locks: the third hook-word slam ("REFER."), the Approve click in the Apply scene, and the first metric slam ("10× OUTREACH.") in the Payoff scene. Snap the sequential cascade stamps (Refer scene) and the sequential metric slams (Payoff scene) to consecutive beats-grid points rather than only natural timing — chaotic tone explicitly wants rapid-fire beats synced to the music's pulse, within the ±0.10s beat-grid tolerance, and never so tight it outruns the reading floor for each word/number.
- Audio-reactive treatment: subtle — bass/RMS may add a slight presence pulse to the navy full-bleed background during the Payoff scene only; no waveform/equalizer visuals, no strobing, no reactivity elsewhere
- Audio-coupled moments:
  - Scene 1 — one punchy impact hit per hook word (3 total), synced to each flash-cut
  - Scene 2 — rapid soft tick per job-card arrival, slightly harder tick on the counter's final increment
  - Scene 3 — quick key-tick burst under the instant answer, a chime on the badge snap, a clean click on Approve
  - Scene 4 — a detection/glitch-style accent on the keyword highlight, then three quick stamp/impact hits (one per cascade word), each slightly heavier than the last
  - Scene 5 — one heavy punch/impact hit per metric slam (3 total) — the densest stacking in the video
  - Scene 6 — a soft rapid tick-up sound under the counters
  - Scene 7 — one heavier impact hit under the logo settle; music fades fully by the last frame
- SFX selection guidance: pull from the `impact/` family for the hook words, cascade stamps, and metric slams (heavier variants for the payoff, e.g. `impactPunch_heavy_*` or `impactMetal_heavy_*`); `interface/click_*` or `ui/mouseclick1` for the Approve click; `keyboard/keypress-*.wav` (randomized) for the instant-answer tick burst; `interface/glitch_002` or `_004` for the keyword-highlight accent; soft `interface/drop_*`/`casino/card-slide-*` for the job-card stream-in. Chaotic tone permits denser stacking than other tones — still keep each individual hit legible against the music, not mud.
- SFX analysis guidance: consult the SFX library's `sfx-analysis.md`/`sfx-analysis.json` — for the repeated job-card ticks and keyboard bursts prefer low/medium high-frequency-risk files; the payoff's heavy hits can use higher-risk/louder files since they're isolated, non-repeated accents.
- Exact SFX choice: Hyperframes chooses filenames, timestamps, density, and volume based on the implemented animation.
- Audio files: copy the chosen music and any selected SFX into `composition/assets/`.

## Hyperframes Instructions
Load the composition-building Hyperframes domain skills — `hyperframes-core`, `hyperframes-animation`, `hyperframes-creative`, `hyperframes-keyframes` (if any punch-in/zoom is used, e.g. on the metrics payoff), `hyperframes-audio`, and `hyperframes-cli`. `/brag` is its own workflow: do not enter the `hyperframes` entry-point intent interview and do not route into its generic promo / launch-video workflow. Prefer native Hyperframes conventions over anything in `/brag`.

Requirements:
- Show at least one real UI/copy element from the source project (the Apply review-queue card and the real landing-page metrics/tagline both qualify — use both).
- Keep all text readable even at chaotic pace — respect the reading-time floors in `brag-plan.md`: short hook words/cascade stamps get ~0.7-0.8s minimum hold each; the metric lines get their full floor before the next slams in.
- Keep the video within 15-25 seconds.
- Include the planned music/SFX layer (not disabled here) — dense per chaotic-tone guidance, but never so dense it buries readability.
- Treat `/brag` audio notes as guidance, not a fixed cue sheet; choose exact SFX filenames after the visual animation exists.
- Treat music cue metadata as optional timing hints; ignore cues that hurt readability, scene pacing, or the product story, but do lean into beat-synced rapid-fire reveals here since the tone explicitly wants it.
- Use local assets for audio and any required runtime/media dependencies.
- Run `npx hyperframes check` before render — it is brag's single gate.
