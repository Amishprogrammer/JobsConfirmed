# Hyperframes Composition Brief: JobsConfirmed — The ROI Math

## Objective
Create a deadpan, data-forward ad that animates the real worked example from JobsConfirmed's own ROI calculator (`docs/sales/roi-calculator.html`).

## Output
- Composition directory: `brag-output-2026-09-17-v3-roi-math/composition/`
- Rendered video: `brag-output-2026-09-17-v3-roi-math/brag.mp4`
- Format: landscape — 1920x1080
- Duration: ~19s (hard bounds: 15-25s)

## Source Material
- Project root: `/Users/amishsingh/jobsconfirmed`
- Primary files referenced: `docs/sales/roi-calculator.html` (the real default worked example), `jc_frontend/src/index.css` (palette)
- Product name: **JobsConfirmed**
- Tagline / strongest claim: "3.2× ROI. Silver tier. Worked example."
- Key UI or visual moment to recreate: a two-part card — a light input-form card (four fields) transitioning to navy full-bleed output slams (four figures) — mirroring the real calculator's own input→output shape.
- Copy that must appear verbatim:
  - "Students: 1,500" / "Current placement: 55%" / "Outreach hours/week: 30" / "Staff cost/hour: ₹500"
  - "Silver" (tier tag)
  - "Calculating."
  - "96 hrs/month saved." / "₹48,000/month recovered." / "+8% placement uplift." / "3.2× ROI."
  - "For a 1,500-student college on the Silver tier, that's a 3.2× return."
  - "JobsConfirmed"
  - "3.2× ROI. Silver tier. Worked example."

## Creative Direction
- Tone preset: yc-parody
- Creative direction: a calculator's own output, delivered completely straight — no winking, no editorializing. Sentence-case, matter-of-fact, flat energy even at the payoff (four output slams land at the same energy, not a rising crescendo) — the deadpan delivery IS the persuasion device, because it lets the real numbers do all the work.
- Angle: these are the calculator's own real default example numbers (1,500 students / 55% placement / 30 hrs-week / ₹500/hr → 96hrs/₹48,000/+8%/3.2×) — nothing fabricated, nothing dramatized beyond the flat, confident delivery.
- Hook: four input fields fill in fast succession, then "Calculating." stamps in full-bleed navy.
- Outro / punchline: navy logo lockup, "3.2× ROI. Silver tier. Worked example."
- Avoid:
  - Generic SaaS language
  - Any triumphant music swell or escalating SFX under the four output slams — flatness is the point
  - Presenting "worked example" as a customer testimonial — it is explicitly the calculator's own illustrative example, and the outro line must say so

## Visual Identity
- Background: `#EBECF2` (light input-card surface), `#282E3F` (navy full-bleed output/outro surfaces)
- Text: `#1a1f2e` on light, white on navy, muted `#5b6479`
- Accent: `#DEDA6A` for the Silver tier tag and the four output numerals
- Display font: Mulish (700-800 for output numerals, logo)
- Body font: Mulish; `font-variant-numeric: tabular-nums` on the output figures is fine and stays within the Mulish family — no second typeface needed
- Visual references: the calculator's own input→output shape (light card → navy slam), not a generic "stats" motif

## Storyboard
Use the storyboard in `brag-plan.md` as the creative contract — full per-scene audio-coupled/sequential-reveal detail lives there; read it before authoring.

Scene summary:
1. **The inputs** — 3.5s — four fields snap-fill in quick succession on a light card with navy "ROI Calculator" header.
2. **Calculating** — 2s — tier tag flips to "Silver," then "Calculating." stamps in full-bleed navy.
3. **The outputs** — 6s — four outputs slam in one per beat, evenly paced, no acceleration: 96 hrs/month saved. / ₹48,000/month recovered. / +8% placement uplift. / 3.2× ROI.
4. **The verdict** — 3.5s — one plain sentence lands beneath the last output, held to its full reading floor, near-silent.
5. **Outro** — 4s — navy logo lockup + "3.2× ROI. Silver tier. Worked example."

## Audio
- Audio role: sparse but present restrained cues — flat energy throughout, including at the payoff
- Audio arc: flat and low under the inputs, a very slight lift into the output slams (not a swell), near-silence under the verdict sentence, clean fade under the outro
- Music: `happy-beats-business-moves-vol-11-by-ende-dot-app.mp3` at ~0.20 volume — copy into `composition/assets/music/`
- Music treatment: low throughout, no build; nearly silent under Scene 4 (the verdict); clean fade over the outro's final ~0.5-1s
- Music cue guidance: detect at composition time; target one strong-cue lock on the first output slam ("96 hrs/month saved.") — 1-2 cue locks total is enough for this restrained tone; do not chase cues into Scene 4, where near-silence is the intended effect
- Audio-reactive treatment: none
- Audio-coupled moments:
  - Scene 1 — light key-tick bed under each of the four field fills
  - Scene 2 — one soft switch sound on the tier flip to Silver, one dry stamp sound on "Calculating."
  - Scene 3 — one dry, uniform tick per output slam (same sound reused all four times — deliberately not escalating)
  - Scene 4 — no sound, or at most a barely-audible tick; silence carries this beat
  - Scene 5 — one soft closing hit under the logo settle; music fades fully by the last frame
- SFX selection guidance: `keyboard/keypress-*.wav` (randomized, brief) for the input fills; `interface/switch_*` for the tier flip; a dry `impact/impactSoft_medium_*` reused identically for all four output slams (sameness is the point — do not vary intensity across the four); `interface/bong_001` or similar for the outro. Keep everything dry — no reverb-heavy or shimmering files anywhere in this composition.
- SFX analysis guidance: consult `sfx-analysis.md`/`sfx-analysis.json`; prefer low/medium high-frequency-risk, dry-sounding files throughout.
- Exact SFX choice: Hyperframes chooses filenames/timestamps/density/volume based on the implemented animation.
- Audio files: copy the chosen music and any selected SFX into `composition/assets/`.

## Hyperframes Instructions
Load `hyperframes-core`, `hyperframes-animation`, `hyperframes-creative`, `hyperframes-cli`, and `hyperframes-audio`. `hyperframes-keyframes` is optional — not required by this brief. `/brag` is its own workflow: do not enter the `hyperframes` entry-point intent interview or its generic promo/launch-video workflow.

Requirements:
- Show the real calculator's input→output shape faithfully — this whole video IS that UI moment, animated.
- Keep all text readable — the four output slams each need their own settled hold (~1.2-1.4s) before the next lands; the verdict sentence in Scene 4 is a full sentence and needs the full ~0.3s/word floor.
- Keep the video within 15-25 seconds.
- Include the planned music/SFX layer, kept deliberately flat/restrained per the yc-parody-deadpan direction — do not let any cue or swell undercut the flatness, especially across the four output slams.
- The outro must include "Worked example" (or equivalent framing) — these are the calculator's own illustrative default numbers, not a customer-verified result.
- Run `npx hyperframes check` before render — it is brag's single gate.
