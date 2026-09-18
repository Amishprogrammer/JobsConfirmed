# Brag Plan: JobsConfirmed — The Command Center

## What is this app?
JobsConfirmed is a placement-acceleration platform for colleges; this video is about the one screen a placement officer actually lives in — `TeamAnalytics.jsx` — which surfaces every number a leadership report needs (students, verification, logins, placement rate, clicks, interviews, branches) plus a real conversion funnel, in one view.

## The angle
This is the buyer-facing "what do I actually get" ad. No jokes, no contradiction bit — just the real dashboard doing what it does: eight stat tiles snapping into a grid, then a real placement funnel with per-stage conversion percentages, then a comparison chart flexing across branches. The pitch is depth and legibility, not cleverness. Illustrative sample data throughout (clearly marked, matching the product's own convention on its landing page of labeling projected figures).

## Hook (first 2-3 seconds)
A blank navy dashboard frame. Eight stat tiles snap into a 4×2 grid in a fast stagger — numbers already filled, no counting-up needed to establish the hook, just density landing at once.

## Key moments (the middle)
- The eight `CollegeSummaryCards` tiles settle, then the camera/emphasis holds on **Placement Rate: 71%** (the one rendered in accent yellow in the real component).
- Cut to the real placement funnel: five stages, horizontal bars scaling by count, each labeled `count · conversion%`, gradient blue→gold→green, footer "Pool: 1,482 students."
- Cut to a branch-comparison line chart flexing — several branches' lines rising over a 30-day window.
- A small pie chart (top-5 clicked keywords) settles as a final "and there's more" beat.

## Outro / punchline
Navy full-bleed logo lockup: **JobsConfirmed.** Beneath it: *"Every number your leadership report needs. One screen."* Small footer line: *"Sample data shown for illustration."*

## User flow worth showing
This is a dashboard-reveal video, not a task-completion flow — the "flow" is the act of the platform surfacing depth: tiles populate → funnel reveals stage-by-stage → chart flexes across branches → pie chart settles. Each is its own micro-reveal rather than a single linear user action.

## Tone
- Preset: app-store
- Creative direction: clean, feature-card professional — the product taken seriously as an enterprise reporting tool. No aggression, no gimmicks, confident clarity.
- Interpretation: title-case captions, medium weight, clean slide/wipe transitions (0.35-0.45s), 5 scenes each holding just long enough to read the numbers before the next arrives. This is the "we are a real, mature platform" ad — restraint sells credibility here more than energy does.

## Format: landscape — 1920x1080
## Duration: ~20s

## Visual identity (from the project)
- Background: `#EBECF2` (--jc-neutral) for card surfaces, `#282E3F` (--jc-navy) for full-bleed/header surfaces
- Accent: `#DEDA6A` (--jc-accent) — used specifically for the Placement Rate figure, matching the real component's convention
- Text: `#1a1f2e` on light, white on navy, muted `#5b6479`
- Display font: Mulish (700-800 for stat numerals and the logo)
- Body font: Mulish
- Strongest visual element: the real `CollegeSummaryCards` 8-tile grid (icon-tile stat cards) and the real `PlacementFunnelChart` (gradient horizontal funnel bars with per-stage conversion %) — both recreated faithfully rather than restyled.

## Share copy (draft)
Every number your placement office's leadership report needs — students, placement rate, referral funnel, branch comparison — on one real-time screen. Not a spreadsheet. A dashboard.

## Audio direction
- Role: sparse professional accents — a clean, confident bed, restrained SFX
- Music: `happy-beats-business-moves-vol-1-by-ende-dot-app.mp3` (full upbeat, best-for app-store per the audio reference) at normal bed volume (~0.32)
- Music treatment: steady from the start, no swell needed — this tone earns confidence through consistency, not build; clean fade under the outro's final half-second
- Music cue guidance: detect at composition time; target one soft strong-cue lock on the funnel reveal (the biggest single visual moment) — 1 cue lock is enough for this restrained tone, skip if it would rush the funnel's reading time
- Audio-reactive treatment: none — app-store tone doesn't need it, keep visuals static and clean
- SFX posture: consistent light layer — `interface/drop_*` or `interface/click_*` per card/chart arrival, all at 0.65-0.75 volume, one slightly firmer `impactBell_heavy_000` on the outro logo
- Audio-coupled moments: the 8-tile stagger-in (one soft drop per tile, or accent just the first/last), the funnel bars extending (a single confirming tick as the last bar settles), the line-chart draw-on (a soft whoosh as lines sweep in), the pie chart settle (a soft click), the outro logo (one clean bell hit)
- Restraint rule: never let SFX density outpace the "clean, feature-card" read — when in doubt, drop a cue rather than add one

## Storyboard

### Scene 1 — The grid — 4s
Navy dashboard frame. Eight `CollegeSummaryCards` tiles (Total Students 1,482 · Verified 1,401 · Logins Today 312 · **Placement Rate 71%** (accent) · Job Clicks 30d 8,940 · Profile Clicks 30d 3,215 · Interviewing 96 · Branches 6) snap into a 4×2 grid in a fast stagger.
Sequential/interaction: yes — 8 tiles arrive in a fast stagger (~0.15-0.2s apart), Placement Rate tile gets a brief extra emphasis (slight scale-hold) since it's the accent-colored hero metric.
Audio intent: brisk, confident — density landing at once, not a slow build.
Audio-coupled idea: a soft drop sound accenting the first tile and a firmer one on the Placement Rate tile.
Music: steady from frame 1.
Transition mood: clean slide → Scene 2.

### Scene 2 — The funnel — 5s
Cut to the real placement funnel: five horizontal bars (e.g. Surfaced 1,482 · Alerted 1,340 · Clicked 812 · Referral Sent 340 · Interviewing 96), each scaled by count, gradient blue→gold→green, `count · conversion%` label per bar, footer "Pool: 1,482 students."
Sequential/interaction: yes — bars extend top-to-bottom in sequence, each settling before the next starts (respect the reading floor — five short label+number lines need their own beat each).
Audio intent: methodical, satisfying — each stage landing like a real number, not a flashy count-up.
Audio-coupled idea: one soft confirming tick per bar as it finishes extending, five total, evenly paced.
Music: steady.
Transition mood: clean wipe → Scene 3.

### Scene 3 — The comparison — 4s
Cut to a branch-comparison line chart: 3-4 branch lines rising over a 30-day window, navy header band, legend chips in the branch colors.
Sequential/interaction: yes — lines draw on left-to-right together (a single synchronized sweep, not staggered).
Audio intent: a light whoosh as the chart draws itself in.
Audio-coupled idea: one soft whoosh synced to the line-draw start.
Music: steady.
Transition mood: clean slide → Scene 4.

### Scene 4 — And there's more — 3s
A small pie chart (top-5 clicked keywords, e.g. "Frontend Developer," "Data Analyst," "SDE," "Backend Developer," "Product Manager") settles in, slice-by-slice, each slice gaining its keyword label.
Sequential/interaction: yes — slices arrive in sequence (fastest reveal in the video — this is the "and there's more" beat, not a centerpiece).
Audio intent: quick, light — signals variety without demanding full attention.
Audio-coupled idea: one soft click as the chart fully settles.
Music: steady.
Transition mood: clean wipe → Scene 5.

### Scene 5 — Outro — 4s
Navy full-bleed logo lockup: **JobsConfirmed**, accent underline. Beneath: *"Every number your leadership report needs. One screen."* Small footer line: *"Sample data shown for illustration."*
Sequential/interaction: yes — logo settles first, tagline second, footer disclaimer last (smallest, quietest arrival).
Audio intent: one confident closing hit, then a clean fade.
Audio-coupled idea: a firm bell/impact hit under the logo settle; music fades fully by the last frame.
Music: fade out.
Transition mood: — (final scene).

**Music mood for this video:** app-store — steady, confident, consistent light SFX layer throughout, one firm closing hit, clean fade.
**Audio summary:** A clean, unhurried bed that never swells or drops — every visual beat gets one light, consistent sound so the video reads as a mature, real product rather than a hype reel.
