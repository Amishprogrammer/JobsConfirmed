# Hyperframes Composition Brief: JobsConfirmed — Objection, Handled

## Objective
Turn JobsConfirmed's own real objection-handling sales doc into a fast, warm Q→A video: three real objections, each flipping to reveal its real rebuttal.

## Output
- Composition directory: `brag-output-2026-09-17-v5-objection-handled/composition/`
- Rendered video: `brag-output-2026-09-17-v5-objection-handled/brag.mp4`
- Format: landscape — 1920x1080
- Duration: ~19.5s (hard bounds: 15-25s)

## Source Material
- Project root: `/Users/amishsingh/jobsconfirmed`
- Primary files referenced: `docs/sales/objection-handling.md`, `jc_frontend/src/index.css` (palette)
- Product name: **JobsConfirmed**
- Tagline / strongest claim: "Every objection, answered."
- Key UI or visual moment to recreate: a light objection-card flipping to a navy rebuttal-card — one consistent flip motif reused three times, not three different visual treatments.
- Copy that must appear verbatim:
  - "Three things every placement officer asks us."
  - "We already use Naukri and LinkedIn Premium." / "Naukri is shelf space. We're the salesperson who walks the resume to the hiring manager."
  - "Won't our LinkedIn accounts get banned?" / "Dedicated, warmed accounts. Safe daily caps. Built-in cooldowns."
  - "We already have a placement team — why automate?" / "We automate the boring 60% of their week. We're giving them their week back."
  - "JobsConfirmed"
  - "Every objection, answered."

## Creative Direction
- Tone preset: default
- Creative direction: warm, direct, first-person-plural, conversational — the product answering plainly, like a good salesperson in the room.
- Angle: a myth-vs-reality Q→A rhythm built entirely from the real objection-handling doc — no invented objections or answers.
- Hook: "Three things every placement officer asks us." — plain, direct.
- Outro / punchline: navy logo lockup + "Every objection, answered."
- Avoid:
  - Generic SaaS language
  - Any mechanism detail on the ban-risk rebuttal (Scene 3) — "dedicated warmed accounts, safe daily caps, built-in cooldowns" is the ceiling of detail; never explain account rotation, cooldown timers, warm-up scripting, or any other evasion mechanic
  - Treating the ban-risk objection (Scene 3) with more dramatic weight/tension than the other two — identical pacing, identical SFX volume/energy across all three flips is required, not optional; unequal treatment would itself read as "this one's a bigger deal," which undercuts the reassurance

## Visual Identity
- Background: `#EBECF2` (light objection-card side), `#282E3F` (navy rebuttal-reveal side, hook, outro)
- Text: `#1a1f2e` on light cards, white on navy reveals
- Accent: `#DEDA6A` for rebuttal emphasis text
- Display font: Mulish (700 for rebuttal emphasis, 800 for logo)
- Body font: Mulish
- Visual references: none externally — the card-flip motif itself, built consistently, is the visual identity of this video

## Storyboard
Use the storyboard in `brag-plan.md` as the creative contract — full per-scene audio-coupled/sequential-reveal detail lives there; read it before authoring.

Scene summary:
1. **The setup** — 3.5s — "Three things every placement officer asks us." full-bleed navy.
2. **Objection 1** — 4s — "We already use Naukri..." flips to "Naukri is shelf space..." rebuttal.
3. **Objection 2** — 4s — "Won't our LinkedIn accounts get banned?" flips to the high-level reassurance rebuttal — same pacing/energy as Scenes 2 and 4, no exception.
4. **Objection 3** — 4s — "We already have a placement team..." flips to "We automate the boring 60%..." rebuttal.
5. **Outro** — 4s — navy logo lockup + "Every objection, answered."

## Audio
- Audio role: warm bed with sparse professional accents
- Audio arc: steady throughout, a small consistent lift on each of the three rebuttal flips (identical magnitude each time — not escalating), clean fade under the outro
- Music: `happy-beats-business-moves-vol-9-by-ende-dot-app.mp3` at ~0.32 volume — copy into `composition/assets/music/`
- Music treatment: steady from frame 1, three small identical lifts (one per flip), clean fade over the outro's final ~0.5-1s
- Music cue guidance: detect at composition time; target one strong-cue lock on the first rebuttal flip (Scene 2) to establish the pattern — 1-2 cue locks total is enough
- Audio-reactive treatment: none
- Audio-coupled moments:
  - Scene 1 — none required, or a very soft ambient swell-in
  - Scenes 2-4 — one identical card-flip/whoosh sound at each flip moment — same file, same volume, all three times, no variation between them
  - Scene 5 — one warm closing sound under the logo settle; music fades fully by the last frame
- SFX selection guidance: `casino/card-slide-*` or `interface/switch_*` for the flip sound (pick one and reuse it exactly for all three objection flips — consistency is the requirement, not a suggestion); `interface/bong_001` or similar warm sound for the outro.
- SFX analysis guidance: consult `sfx-analysis.md`/`sfx-analysis.json`; prefer a warm, low/medium high-frequency-risk file for the reused flip sound since it plays three times — anything with high-frequency harshness would become fatiguing on the third repeat.
- Exact SFX choice: Hyperframes chooses filenames/timestamps/density/volume based on the implemented animation, but the SAME flip sound must be reused identically across all three objection scenes.
- Audio files: copy the chosen music and any selected SFX into `composition/assets/`.

## Hyperframes Instructions
Load `hyperframes-core`, `hyperframes-animation`, `hyperframes-creative`, `hyperframes-cli`, and `hyperframes-audio`. `hyperframes-keyframes` is not required for this brief. `/brag` is its own workflow: do not enter the `hyperframes` entry-point intent interview or its generic promo/launch-video workflow.

Requirements:
- Build ONE card-flip animation and reuse it identically for all three objection→rebuttal reveals (Scenes 2, 3, 4) — same timing, same easing, same SFX, same volume. This is a hard requirement, not a style suggestion: unequal treatment of the ban-risk objection (Scene 3) would undercut the reassurance the copy is making.
- Keep all text readable — each rebuttal is a full sentence and needs its own ~2s+ settled hold after the flip.
- Keep the video within 15-25 seconds.
- Include the planned music/SFX layer per the default-tone guidance (moderate, 3-5 cues).
- Do not add any visual or textual detail beyond what's listed under "Copy that must appear verbatim" for the Scene 3 rebuttal — no account-rotation diagrams, cooldown timers, or other mechanism visuals, even as background decoration.
- Run `npx hyperframes check` before render — it is brag's single gate.
