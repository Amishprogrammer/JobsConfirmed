# Hyperframes Composition Brief: JobsConfirmed — Easy Apply, Reviewed

## Objective
Create a short launch-style brag video for JobsConfirmed's newest (uncommitted) feature: an LLM-drafted Easy Apply review queue that the project's own `PRODUCT.md` explicitly says shouldn't exist.

## Output
- Composition directory: `brag-output/composition/`
- Rendered video: `brag-output/brag.mp4`
- Format: landscape — 1920x1080
- Duration: ~20.5 seconds (hard bounds: 15-25s)

## Source Material
- Project root: `/Users/amishsingh/jobsconfirmed`
- Primary files read: `PRODUCT.md` (section 7.4), `jc_frontend/src/components/ApplicationReviewQueue.jsx`, `jc_backend/models/ApplicationDraft.js`, `jc_scripts/core/linkedin/apply/llm_drafter.py`, `jc_frontend/src/index.css`, `jc_frontend/src/components/HomePage.jsx`
- Product name: **JobsConfirmed**
- Tagline / strongest claim: "Find the job. Find the person inside. Ask for the referral — automatically."
- Key UI or visual moment to recreate: the `ApplicationReviewQueue` UI — navy header bar "Application Review Queue," light job-draft cards with question/answer pairs, colored confidence badges, and a sticky bottom bulk-action bar with an accent "Approve N" button.
- Copy that must appear verbatim:
  - `PRODUCT.md`, section 7.4: "NOT a way to apply to jobs through Easy Apply automatically"
  - `easy_apply_walker.py`
  - "Application Review Queue" (real UI header text)
  - "Why do you want to work here?" (representative drafted question)
  - "high confidence" / "left for you to fill in" (real badge/status language from the UI)
  - "Approve 3"
  - "JobsConfirmed"
  - "Find the job. Find the person inside. Ask for the referral — automatically."

## Creative Direction
- Tone preset: yc-parody
- Creative direction: an internal launch update for a feature the team's own docs swore off, delivered with zero self-awareness — crossing out your own PRD like it's a routine Tuesday.
- Interpretation: sentence-case, matter-of-fact captions; hard cuts (~0.2s) between scenes; metrics and status badges presented as plain fact, no winking; humor comes entirely from the PRODUCT.md contradiction and the deadpan delivery, not from jokes in the copy.
- Angle: `PRODUCT.md` says, verbatim, that automatic Easy Apply is "intentionally out-of-scope." The working tree right now contains a full Easy Apply pipeline anyway: a local LLM drafts every answer, refuses to guess demographic/EEO questions on principle, and a human just reviews and bulk-approves. Play the contradiction completely straight.
- Hook: `PRODUCT.md` section 7.4 on screen, the "NOT a way to apply automatically" line highlighted — hard cut to a stamped-in line: `easy_apply_walker.py — 866 lines.` No commentary.
- Outro / punchline: Navy full-bleed logo lockup — "JobsConfirmed" + tagline — with a small closing line: "PRODUCT.md update: pending."
- Avoid:
  - Generic SaaS language ("streamline your workflow," etc.)
  - Abstract filler visuals / stock motion graphics
  - Unrelated visual redesign — reuse the project's real navy/mustard palette and Mulish type, don't invent a new brand look
  - Winking jokes in the copy — the tone stays deadpan-serious throughout

## Visual Identity
- Background: `#EBECF2` (light card/neutral surface), `#282E3F` (navy dark surface)
- Text: `#1a1f2e` on light surfaces; white / `rgba(255,255,255,0.85)` on navy; muted `#5b6479`
- Accent: `#DEDA6A` (primary accent), `#c5c14e` (accent-dark, hover/active state)
- Display font: Mulish (700-800 weight for headings/logo)
- Body font: Mulish
- Visual references from the project: the `ApplicationReviewQueue.jsx` review-queue UI (navy header, light cards, badges, sticky navy bulk-action bar with accent button); the landing hero's navy-overlay dark background with accent-yellow keyword highlighting.

## Storyboard
Use the storyboard in `brag-output/brag-plan.md` as the creative contract. Full per-scene audio-coupled/sequential-reveal detail lives there — read it before authoring.

Scene summary:
1. **The doc says no** — 3s — `PRODUCT.md` section 7.4 with the "NOT ... automatically" line highlighted in accent yellow, then a hard-cut stamp-in of `easy_apply_walker.py — 866 lines`.
2. **The queue** — 3s — Real review-queue UI shell: navy "Application Review Queue" header, first job card fades in (job title, company, "3 questions drafted").
3. **The drafted answer** — 4s — Card expands; "Why do you want to work here?" types itself out character-by-character; green **high confidence** badge snaps in after.
4. **The one it won't answer** — 3.5s — A second question gets a gray **left for you to fill in** badge instead of a guess; small caption: "Skips EEO questions on principle."
5. **Approve 3** — 4s — Pull back to the full queue; three cards get checked in sequence; sticky navy bar slides up ("3 selected"); cursor clicks accent-yellow **Approve 3**; the three cards clear in quick sequence.
6. **Outro** — 3s — Navy full-bleed logo lockup: "JobsConfirmed," accent-yellow underline, tagline, small "PRODUCT.md update: pending" closing line.

## Audio
- Audio role: sparse professional accents over a low, dry, deadpan bed — restraint is the joke, not the sound design
- Audio arc: flat throughout, no build or swell; one quiet dip under the outro line; clean fade on the final frame
- Music: `happy-beats-business-moves-vol-11-by-ende-dot-app.mp3` (warm/business-y, good yc-parody fit) at low/restrained volume (~0.18-0.22) — copy into `brag-output/composition/assets/music/`
- Music treatment: starts low under the hook, stays flat through the middle (no build), slight dip under the outro line, clean fade out on the last frame
- Music cue guidance: unavailable ahead of composition — detect at composition time via `analyze_music_cues.py` or `npx hyperframes beats` once the track is wired in; target at most 1-2 soft strong-cue locks (the hard-cut into `easy_apply_walker.py — 866 lines` in Scene 1, and/or the Approve click in Scene 5) — skip cue-locking entirely if it would hurt the deadpan restraint
- Audio-reactive treatment: none — this tone earns nothing from visual reactivity; keep it static and dry
- Audio-coupled moments:
  - Scene 1 — hard-cut stamp-in of the file line — one dry stamp/click sound exactly on the stamp-in
  - Scene 2 — card fade-in — soft card-arrival tick
  - Scene 3 — typed answer — light key-tick bed under the typing (randomize across the keyboard SFX set), single soft chime on the green badge snap-in
  - Scene 4 — gray badge arrival — one soft, duller-timbre tick (distinct from Scene 3's chime)
  - Scene 5 — three checkbox ticks in sequence, one clean UI click on Approve, three short soft whooshes as cards clear
  - Scene 6 — one low dry hit under the logo settle; music fades fully under the closing line
- SFX selection guidance: choose exact filenames from the approved SFX library after the visual animation exists, matching each gesture (card arrival → card/drop family; typing → keyboard keypress set, randomized per character; checkbox/click → interface or ui click family; badge snaps → a soft, distinct tick per badge color so the green and gray badges read as different outcomes, not just palette swaps). Keep the whole SFX layer sparse (yc-parody: 2-3 restrained cues per the tone→SFX energy guidance) — this video's beat count is higher than the 2-3 baseline because it's built around discrete UI actions, so favor the quietest, driest options in each family over anything punchy.
- SFX analysis guidance: consult the SFX library's `sfx-analysis.md`/`sfx-analysis.json` (or the bundled equivalent) and prefer low/medium high-frequency-risk files for the repeated typing/tick moments in Scenes 3-5.
- Exact SFX choice: Hyperframes chooses filenames, timestamps, density, and volume based on the implemented animation.
- Audio files: copy the chosen music and any selected SFX into `brag-output/composition/assets/`.

## Hyperframes Instructions
Load the composition-building Hyperframes domain skills — `hyperframes-core`, `hyperframes-animation`, `hyperframes-creative`, `hyperframes-keyframes` (if a punch-in/zoom is used), and `hyperframes-cli`. `/brag` is its own workflow: do not enter the `hyperframes` entry-point intent interview and do not route into its generic promo / launch-video workflow. Prefer native Hyperframes conventions over anything in `/brag`.

Requirements:
- Show at least one real UI, copy, or visual element from the source project (the review-queue UI is the centerpiece — see Scenes 2-5).
- Keep all text readable in the final render — respect the reading-time floors from `brag-plan.md` (short badge/label text ~0.8s settled minimum, the PRODUCT.md sentence and the tagline get the full ~0.3s/word floor).
- Keep the video within 15-25 seconds.
- Include the planned music/SFX layer unless audio was explicitly disabled or documented as intentionally silent (it is not, here).
- Treat `/brag` audio notes as guidance, not a fixed cue sheet. Choose SFX after the visual animation exists.
- Treat music cue metadata as optional timing hints; ignore cues that hurt readability, scene pacing, or the product story.
- Use SFX to support motion and interaction: card sounds for card-like reveals, key/click sounds for text or user actions, restraint given this edit already has several discrete UI beats.
- Honor the planned music treatment (flat bed, no swell, clean fade under the outro) using the best Hyperframes-supported implementation.
- Use local assets for audio and any required runtime/media dependencies.
- Run `npx hyperframes check` before render — it is brag's single gate.
