# Hyperframes Composition Brief: JobsConfirmed — The Command Center

## Objective
Create a clean, credible launch-style ad for JobsConfirmed's real analytics dashboard (`TeamAnalytics.jsx` and its child charts) — the "what do I actually get as a buyer" video.

## Output
- Composition directory: `brag-output-2026-09-17-v2-command-center/composition/`
- Rendered video: `brag-output-2026-09-17-v2-command-center/brag.mp4`
- Format: landscape — 1920x1080
- Duration: ~20s (hard bounds: 15-25s)

## Source Material
- Project root: `/Users/amishsingh/jobsconfirmed`
- Primary files referenced: `jc_frontend/src/components/TeamAnalytics.jsx`, `jc_frontend/src/components/pictorial_components/CollegeSummaryCards.jsx`, `pictorial_components/PlacementFunnelChart.jsx`, `pictorial_components/BranchComparisonChart.jsx`, `pictorial_components/KeywordJobClicksChart.jsx`, `jc_frontend/src/index.css` (palette)
- Product name: **JobsConfirmed**
- Tagline / strongest claim: "Every number your leadership report needs. One screen."
- Key UI or visual moment to recreate: the 8-tile `CollegeSummaryCards` grid, the gradient horizontal `PlacementFunnelChart`, a branch-comparison line chart, a top-5-keywords pie chart — recreated in the real navy/mustard/Mulish visual language, not restyled.
- Copy that must appear verbatim:
  - Tile labels: "Total Students", "Verified", "Logins Today", "Placement Rate", "Job Clicks (30d)", "Profile Clicks (30d)", "Interviewing", "Branches"
  - Sample values: 1,482 / 1,401 / 312 / 71% / 8,940 / 3,215 / 96 / 6
  - Funnel stage labels: "Surfaced", "Alerted", "Clicked", "Referral Sent", "Interviewing" with sample counts 1,482 / 1,340 / 812 / 340 / 96 and their conversion percentages
  - Footer: "Pool: 1,482 students."
  - "JobsConfirmed"
  - "Every number your leadership report needs. One screen."
  - "Sample data shown for illustration."

## Creative Direction
- Tone preset: app-store
- Creative direction: clean, feature-card professional — the platform taken seriously as an enterprise reporting tool. No gimmicks, no aggressive motion; confident clarity through restraint.
- Angle: this is a buyer-facing depth demonstration, not a joke or a narrative — the pitch is "look how much real, leadership-ready data surfaces from one screen."
- Hook: eight stat tiles snap into a 4×2 grid in a fast, confident stagger — density landing at once.
- Outro / punchline: navy logo lockup, "Every number your leadership report needs. One screen," small "Sample data shown for illustration" disclaimer.
- Avoid:
  - Generic SaaS language
  - Presenting the sample numbers as verified customer results — they are illustrative and must read that way (the small disclaimer line is required, not optional)
  - Aggressive/chaotic motion — this tone earns trust through restraint, not energy
  - Any reference to LinkedIn scraping mechanics, account rotation, or ban-risk topics — this video is purely about the analytics/reporting surface

## Visual Identity
- Background: `#EBECF2` (light card surfaces), `#282E3F` (navy full-bleed/header surfaces)
- Text: `#1a1f2e` on light, white/`rgba(255,255,255,0.85)` on navy, muted `#5b6479`
- Accent: `#DEDA6A` — reserved specifically for the Placement Rate figure and chart highlight color, matching the real component's own convention
- Display font: Mulish (700-800 for stat numerals, logo)
- Body font: Mulish
- Visual references: `CollegeSummaryCards.jsx`'s icon-tile grid, `PlacementFunnelChart.jsx`'s gradient blue→gold→green horizontal bars

## Storyboard
Use the storyboard in `brag-plan.md` as the creative contract — full per-scene audio-coupled/sequential-reveal detail lives there; read it before authoring.

Scene summary:
1. **The grid** — 4s — 8 stat tiles snap into a 4×2 grid, fast stagger, Placement Rate (71%, accent) gets a brief extra emphasis.
2. **The funnel** — 5s — 5-stage horizontal gradient funnel extends stage by stage with count·conversion% labels, footer "Pool: 1,482 students."
3. **The comparison** — 4s — branch-comparison line chart draws in, 3-4 lines rising over 30 days.
4. **And there's more** — 3s — top-5-keywords pie chart settles slice by slice.
5. **Outro** — 4s — navy logo lockup + tagline + illustrative-data disclaimer.

## Audio
- Audio role: sparse professional accents over a clean, confident bed
- Audio arc: steady from frame 1, no build/swell, one soft strong-cue lock on the funnel reveal, clean fade under the outro's final half-second
- Music: `happy-beats-business-moves-vol-1-by-ende-dot-app.mp3` at ~0.32 volume — copy into `composition/assets/music/`
- Music treatment: steady throughout, no slow build-in; fade out over the final ~0.5-1s
- Music cue guidance: detect at composition time via `analyze_music_cues.py` or `npx hyperframes beats`; target one soft strong-cue lock near the funnel's final bar settling — skip it if it would rush the funnel's reading time (five short labeled bars need their own beat each)
- Audio-reactive treatment: none — this tone stays static and clean
- Audio-coupled moments:
  - Scene 1 — a soft drop sound accenting the first tile, a firmer one on the Placement Rate tile
  - Scene 2 — one soft confirming tick per funnel bar as it finishes extending (5 total, evenly paced)
  - Scene 3 — one soft whoosh synced to the line-chart draw-in start
  - Scene 4 — one soft click as the pie chart fully settles
  - Scene 5 — one firm bell/impact hit under the logo settle; music fades fully by the last frame
- SFX selection guidance: `interface/drop_*` or `interface/click_*` for tile/card arrivals (0.65-0.75 volume, consistent across all of them), a single confirming tick sound reused for all 5 funnel bars (don't vary it — consistency reads as "clean," variety would read as busy), `interface/bong_001` or `impact/impactBell_heavy_000` for the outro hit.
- SFX analysis guidance: consult `sfx-analysis.md`/`sfx-analysis.json`; prefer low/medium high-frequency-risk files throughout — this tone has zero tolerance for anything that reads as harsh or busy.
- Exact SFX choice: Hyperframes chooses filenames/timestamps/density/volume based on the implemented animation.
- Audio files: copy the chosen music and any selected SFX into `composition/assets/`.

## Hyperframes Instructions
Load `hyperframes-core`, `hyperframes-animation`, `hyperframes-creative`, `hyperframes-cli`, and `hyperframes-audio` (for the volume/fade treatment). `hyperframes-keyframes` is optional — not required by this brief. `/brag` is its own workflow: do not enter the `hyperframes` entry-point intent interview or its generic promo/launch-video workflow.

Requirements:
- Show at least one real UI element faithfully (the 8-tile grid and the funnel both qualify — use both, they're the two strongest visuals per the source research).
- Keep all text readable — the funnel scene in particular has 5 short labeled numeric lines that each need their own settled reading beat; do not compress them to fit a shorter scene.
- Keep the video within 15-25 seconds.
- Include the planned music/SFX layer (not disabled here) — kept deliberately sparse/consistent per the app-store tone.
- Remember: `#DEDA6A` accent is reserved for the Placement Rate figure and chart-highlight color specifically, matching the real component's own convention — don't apply it decoratively elsewhere.
- Include the "Sample data shown for illustration" disclaimer in the outro — required, not optional, given these are illustrative sample numbers rather than a verified customer result.
- Run `npx hyperframes check` before render — it is brag's single gate.
