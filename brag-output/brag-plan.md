# Brag Plan: JobsConfirmed — Easy Apply, Reviewed

## What is this app?
JobsConfirmed is a placement-acceleration platform for college placement cells: it scrapes LinkedIn/Indeed/InstaHyre, finds employees who signal they'll give referrals, and automates Connect → Follow → Message + résumé outreach — and, as of the code sitting uncommitted in this repo right now, a local LLM drafts Easy Apply answers for every matched job, a human reviews/edits them in a queue, and bulk-approves in one click.

## The angle
`PRODUCT.md` — this project's own product doc — says, in section 7.4, under "What it isn't": *"It's not a way to apply to jobs through 'Easy Apply' automatically (that capability is intentionally out-of-scope — Easy Apply at scale is a faster route to LinkedIn account loss than anything else)."*

The working tree right now contains `easy_apply_walker.py`, `llm_drafter.py`, `submit_runner.py`, an `ApplicationDraft` model, and a full review-queue UI. The scope-creep is real, it's uncommitted, and it's the funniest true thing about this codebase today. Play the contradiction completely straight — like an internal product update that simply doesn't acknowledge the doc it's contradicting.

## Hook (first 2-3 seconds)
`PRODUCT.md`, on screen, section 7.4 highlighted: *"NOT a way to apply to jobs automatically."* A hard cut stamps a new line under it, terminal-green on navy: `easy_apply_walker.py — 866 lines.` No commentary. Let the contradiction do the joke.

## Key moments (the middle)
- A job card drafts itself: the question "Why do you want to work here?" fills in with a real, specific answer (typed on screen), tagged `high confidence` in green — pulled from the job description + the applicant's résumé, not a template.
- A second question — a demographic/EEO self-ID question — gets tagged `left for you to fill in`, gray badge, deliberately skipped. The model was told to refuse to guess these on principle, not by accident.
- The reviewer checks three draft cards, the bottom bar slides up in navy: "3 selected," hits the accent-yellow **Approve 3** button — the cards clear from the queue in sequence.

## Outro / punchline
Logo lockup on navy: **JobsConfirmed.** Tagline underneath in the accent yellow: *"Find the job. Find the person inside. Ask for the referral — automatically."* Final beat, small type: *PRODUCT.md update: pending.*

## User flow worth showing
Entry → key action → result, using the actual `ApplicationReviewQueue.jsx` UI and `ApplicationDraft` schema:
1. **Entry** — a drafted application arrives in the queue: job title, company, confidence-tagged answers already filled in by the local LLM.
2. **Key action** — the reviewer scans answers (one high-confidence, one deliberately skipped), selects several cards via checkbox.
3. **Result** — bulk "Approve 3" — selected cards clear from the queue, headed to submit.

## Tone
- Preset: yc-parody
- Creative direction: an internal launch update for a feature the team's own docs swore off, delivered with zero self-awareness — like crossing out your own PRD is a routine Tuesday.
- Interpretation: sentence-case, matter-of-fact captions; hard cuts (~0.2s) between scenes; metrics and status badges presented as plain fact, no winking; the humor comes entirely from the PRODUCT.md contradiction and the deadpan delivery, not from jokes in the copy.

## Format: landscape — 1920x1080
## Duration: ~20.5s

## Visual identity (from the project)
- Background: `#EBECF2` (--jc-neutral) for card/light surfaces, `#282E3F` (--jc-navy) for dark surfaces
- Accent: `#DEDA6A` (--jc-accent), hover/active `#c5c14e` (--jc-accent-dark)
- Text: `#1a1f2e` (--jc-text) on light, white/`rgba(255,255,255,0.85)` on navy; muted `#5b6479` (--jc-text-muted)
- Display font: Mulish (bold/800 weight for headings)
- Body font: Mulish
- Strongest visual element: the `ApplicationReviewQueue` UI itself — navy header bar, `#EBECF2` job cards, colored confidence badges (success/warning/secondary), and the sticky navy bulk-action bar with the accent-yellow Approve button. Secondary reference: the landing hero's "Aggregate. Match. Refer. Place." typewriter line.

## Share copy (draft)
Our own docs say Easy Apply automation is "intentionally out of scope." We shipped it anyway — local LLM drafts every answer, refuses to guess your EEO questions, human just clicks approve. PRODUCT.md update pending.

## Audio direction
- Role: sparse professional accents over a low, dry bed — restraint is the joke, not the sound design
- Music: a low, minimal, slightly deadpan synth/percussion bed — steady, unexcited, no swell
- Music treatment: starts at low volume under the hook, stays flat through the middle (no build), a single quiet dip under the outro line, clean fade on the last frame
- Music cue guidance: to be detected at composition time (no bundled preset assumed); target one soft accent at the hard-cut into `easy_apply_walker.py — 866 lines`, and one at the "Approve 3" click — nothing louder than a click
- Audio-reactive treatment: none — this tone earns nothing from visual reactivity, keep it static and dry
- SFX posture: sparse; one dry terminal/stamp sound on the PRODUCT.md hard cut, one soft key-tick bed under the typed answer, one clean UI-click on Approve, one low dry hit on the logo lockup
- Audio-coupled moments: the typed drafted answer (light key ticks), the checkbox selections (soft ticks), the Approve click (single clean click), cards clearing the queue (soft short whoosh, restrained)
- Restraint rule: no music swell, no whoosh-heavy transitions, no laugh-track energy — the delivery must stay as serious as an actual product changelog

## Storyboard

### Scene 1 — The doc says no — 3s
`PRODUCT.md` rendered as a real doc page (navy header rule, Mulish body), section 7.4 visible, the line *"NOT a way to apply to jobs through Easy Apply automatically"* highlighted in accent yellow. Hard cut: a terminal-style line stamps in below it — `easy_apply_walker.py — 866 lines`.
Sequential/interaction: yes — the doc line highlights first, then the stamp-in of the contradicting file line arrives as a discrete second beat.
Audio intent: dry, flat, deadpan — no tension build, just a fact landing.
Audio-coupled idea: a single dry stamp/click sound exactly on the file-line stamp-in.
Music: low deadpan bed, flat.
Transition mood: hard cut → Scene 2.

### Scene 2 — The queue — 3s
Cut to the real `ApplicationReviewQueue` UI: navy header bar reading "Application Review Queue," a job card fades in below on `#EBECF2` — job title, company, "3 questions drafted."
Sequential/interaction: none — single clean reveal of the UI shell and first card.
Audio intent: settle after the hard cut — calm, procedural.
Audio-coupled idea: soft card-arrival tick.
Music: bed continues, unchanged.
Transition mood: clean cut → Scene 3.

### Scene 3 — The drafted answer — 4s
The card expands. Question text: "Why do you want to work here?" The answer types itself out character-by-character, ending with a green **high confidence** badge snapping in.
Sequential/interaction: yes — text types out, then badge arrives as a distinct beat after the typing settles.
Audio intent: mechanical, precise — the product doing real work, stated as fact.
Audio-coupled idea: light key-tick bed under the typing, single soft chime on the badge snap-in.
Music: flat bed, no build.
Transition mood: hard cut → Scene 4.

### Scene 4 — The one it won't answer — 3.5s
A second question on the same card: a demographic/self-ID question. Instead of an answer, a gray **left for you to fill in** badge appears. Small caption beneath, plain sentence case: "Skips EEO questions on principle."
Sequential/interaction: yes — question text first, badge arrives second, caption arrives last as three small discrete beats.
Audio intent: matter-of-fact, slightly quieter than Scene 3 — this is the principled beat, not the flashy one.
Audio-coupled idea: one soft, slightly duller tick on the gray badge (distinct timbre from the green badge chime).
Music: bed continues, unchanged.
Transition mood: clean cut → Scene 5.

### Scene 5 — Approve 3 — 4s
Pull back to the full queue: three cards get checked one by one (checkbox ticks), the sticky navy bar slides up from the bottom — "3 selected" — cursor clicks the accent-yellow **Approve 3** button. The three cards clear from the list in quick sequence.
Sequential/interaction: yes — three checkbox ticks in sequence, then the bar slide-up, then the click, then the three cards clearing in sequence. Commit to all four sub-beats landing distinctly.
Audio intent: brisk, satisfying, procedural — the payoff beat of the middle section.
Audio-coupled idea: three quick soft ticks (checkboxes), one clean UI click (Approve), three short soft whooshes as cards clear.
Music: bed continues, no swell — restraint holds even on the payoff.
Transition mood: hard cut → Scene 6.

### Scene 6 — Outro — 3s
Navy full-bleed. Logo lockup: **JobsConfirmed**, accent-yellow underline. Tagline beneath in Mulish: "Find the job. Find the person inside. Ask for the referral — automatically." Final small line, muted gray: "PRODUCT.md update: pending."
Sequential/interaction: yes — logo settles first, tagline arrives second, the small pending-update line arrives last as the closing beat.
Audio intent: dry, quiet landing — no triumphant swell, just a flat close that keeps the joke deadpan to the last frame.
Audio-coupled idea: one low dry hit under the logo settle; music fades cleanly under the final line.
Music: bed fades out fully by the last frame.
Transition mood: — (final scene).

**Music mood for this video:** deadpan — low, flat, unexcited synth/percussion bed; no build, no swell, single clean fade at the very end.
**Audio summary:** A quiet, procedural bed with sparse, dry, motion-matched ticks and one clean click — the audio stays as flat and serious as the visuals, so the contradiction between the doc and the code is the only thing doing any work.
