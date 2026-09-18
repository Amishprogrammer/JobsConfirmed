# Hyperframes Composition Brief: JobsConfirmed — How It Works

## Objective
Create a quiet, confident explainer ad built from two real diagrams already in the project's own sales/architecture material: the 4-stage pipeline chevron and the outreach state machine.

## Output
- Composition directory: `brag-output-2026-09-17-v4-how-it-works/composition/`
- Rendered video: `brag-output-2026-09-17-v4-how-it-works/brag.mp4`
- Format: landscape — 1920x1080
- Duration: ~20s (hard bounds: 15-25s)

## Source Material
- Project root: `/Users/amishsingh/jobsconfirmed`
- Primary files referenced: `docs/sales/pitch-deck.html` (the 4-stage `.pipeline` chevron component), `docs/architecture-diagram.md` (the outreach state-machine Mermaid diagram), `jc_frontend/src/components/HomePage.jsx` (real tagline), `jc_frontend/src/index.css` (palette)
- Product name: **JobsConfirmed**
- Tagline / strongest claim: "Aggregate. Match. Refer. Place." + "Naukri is shelf space. JobsConfirmed is the salesperson who walks the resume to the hiring manager."
- Key UI or visual moment to recreate: the real 4-stage pipeline chevron (navy cards, accent left-border, "›" connectors) and the outreach state machine (nodes + connecting lines, Discovered→ResumeFound→Connected/Followed→MessageSent→Replied) — both recreated faithfully as literal diagrams, not abstracted into generic motion graphics.
- Copy that must appear verbatim:
  - "Naukri is shelf space."
  - "JobsConfirmed is the salesperson who walks the resume to the hiring manager."
  - "Aggregate" / "Match" / "Discover Referrers" / "Auto-Outreach"
  - "Discovered" / "Résumé Found" / "Connected" / "Followed" / "Message Sent" / "Replied"
  - "JobsConfirmed"
  - "Aggregate. Match. Refer. Place."

## Creative Direction
- Tone preset: polished
- Creative direction: serious, elegant, restraint as the creative choice — a diligence-stage explainer, not a hype reel.
- Angle: two real diagrams already in the project's own material, shown as themselves — the mechanism is the content, calm delivery is the persuasion device.
- Hook: full-bleed navy silence, then the "Naukri is shelf space" line lands in two held clauses.
- Outro / punchline: navy logo lockup + the real "Aggregate. Match. Refer. Place." tagline, held in silence.
- Avoid:
  - Generic SaaS language
  - Fast cuts, dense stagger, or aggressive motion — this tone earns trust through slowness and space, the opposite of the chaotic-tone videos elsewhere in this campaign
  - Any reference to LinkedIn scraping/automation mechanics beyond the two named diagrams — no account-rotation, captcha, or ban-risk content

## Visual Identity
- Background: `#282E3F` (navy) full-bleed for the entire video — no light-card scenes in this one
- Text: white / `rgba(255,255,255,0.85)`, muted `rgba(255,255,255,0.55)` for secondary labels
- Accent: `#DEDA6A` for the chevron's left-border, the state-machine's connecting lines/active nodes, and the hook's second clause
- Display font: Mulish (300-500 weight for the hook line, 700-800 only on the outro logo)
- Body font: Mulish
- Visual references: the pitch deck's `.pipeline` chevron component; `docs/architecture-diagram.md`'s outreach state-machine diagram

## Storyboard
Use the storyboard in `brag-plan.md` as the creative contract — full per-scene audio-coupled/sequential-reveal detail lives there; read it before authoring.

Scene summary:
1. **The line** — 5s — "Naukri is shelf space." holds, then "JobsConfirmed is the salesperson who walks the resume to the hiring manager." arrives in accent color after a deliberate pause.
2. **The pipeline** — 5s — 4-stage chevron flows left to right, each stage settling in sequence: Aggregate › Match › Discover Referrers › Auto-Outreach.
3. **The state machine** — 6s — outreach state machine animates node-by-node with connecting lines drawing between nodes: Discovered → Résumé Found → Connected/Followed → Message Sent → Replied.
4. **Outro** — 4s — navy logo lockup + real tagline, held in silence.

## Audio
- Audio role: minimal but present — 2-3 very subtle SFX total, nothing aggressive
- Audio arc: quiet under the hook, steady and unhurried through the middle, no swell anywhere, clean fade over the final ~1s
- Music: `happy-beats-business-moves-vol-12-by-ende-dot-app.mp3` at ~0.26 volume — copy into `composition/assets/music/`
- Music treatment: quiet from frame 1, steady throughout, no build; clean fade out over the outro
- Music cue guidance: detect at composition time; at most 1 soft strong-cue lock (candidate: the state machine's final "Replied" node) — skip entirely if it would rush any diagram's reveal
- Audio-reactive treatment: none
- Audio-coupled moments:
  - Scene 1 — one soft accent (not a hit) as the second clause arrives
  - Scene 2 — one very soft tick per pipeline-stage arrival (4 total, whisper-quiet)
  - Scene 3 — one soft tick per state-machine node arrival (5-6 total, quieter than Scene 2's ticks)
  - Scene 4 — one gentle closing accent under the logo settle; music fades fully by the last frame
- SFX selection guidance: `interface/bong_001` or `interface/drop_001` (very low volume, 0.25-0.35) for the hook's second clause and the outro accent; the softest, driest tick sounds available in the library for the pipeline/state-machine node arrivals — this is the quietest video in the whole campaign, when in doubt choose the quieter file.
- SFX analysis guidance: consult `sfx-analysis.md`/`sfx-analysis.json`; prefer the lowest high-frequency-risk files in the entire library for this composition.
- Exact SFX choice: Hyperframes chooses filenames/timestamps/density/volume based on the implemented animation.
- Audio files: copy the chosen music and any selected SFX into `composition/assets/`.

## Hyperframes Instructions
Load `hyperframes-core`, `hyperframes-animation`, `hyperframes-creative`, `hyperframes-cli`, and `hyperframes-audio`. `hyperframes-keyframes` may help for a slow, subtle camera drift across the state-machine diagram in Scene 3 if it improves the reveal — optional, not required. `/brag` is its own workflow: do not enter the `hyperframes` entry-point intent interview or its generic promo/launch-video workflow.

Requirements:
- Recreate both real diagrams faithfully (the pipeline chevron and the outreach state machine) — they are the entire visual content of this video, not decoration around something else.
- Keep all text readable — Scene 3 in particular has 5-6 short state labels that each need their own settled beat; do not compress the scene to make more room for connecting-line animation.
- Keep the video within 15-25 seconds.
- Include the planned music/SFX layer, kept deliberately minimal per the polished tone — err toward removing a cue rather than adding one.
- Never let this composition's pacing/energy drift toward the chaotic-tone videos elsewhere in the campaign — slow crossfades (0.6-0.8s) throughout, no hard cuts.
- Run `npx hyperframes check` before render — it is brag's single gate.
