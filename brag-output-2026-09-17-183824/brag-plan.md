# Brag Plan: JobsConfirmed — Three Engines, Machine Speed

## What is this app?
JobsConfirmed runs three automated pipelines in parallel for a college placement cell: it continuously **fetches** jobs from LinkedIn/Indeed/InstaHyre, drafts and **applies** to Easy Apply postings with a local LLM (human reviews and bulk-approves), and **refers** students by scanning LinkedIn activity for referral-intent signals and firing a Connect → Follow → Message-with-résumé cascade — all running on cron, unattended, faster than any human team could.

## The angle
The user asked for "fast paced jobs fetching, applying and referrals" — so this cut is a machine-speed montage, not a single narrative thread. Three real subsystems, each with its own file and its own mechanism, intercut rapid-fire: `export_jobs_by_keyword.py` pulling fresh listings, the LLM-drafted Easy Apply review queue, and `people_scanner.py` → `referral_messenger.py`'s Connect/Follow/Message cascade. The speed is the pitch, and the speed is real — this is what the cron jobs actually do every day, just compressed into 20 seconds.

## Hook (first 2-3 seconds)
Three words slam in one after another, each with its own color flash and hard cut: **FETCH.** **APPLY.** **REFER.** No subtitle, no setup — the pace of the hook IS the pitch.

## Key moments (the middle)
- **Fetch:** job cards stream into a feed at speed — LinkedIn / Indeed / InstaHyre source tags flick past, a counter ticks up live ("247 jobs found").
- **Apply:** the real review-queue card — "Notice period?" answers itself instantly, green **high confidence** badge snaps in, cursor clicks Approve.
- **Refer:** a LinkedIn activity post flashes with the phrase "DM me for referral" highlighted (real signal-detection keyword from `people_scanner.KEYWORDS`), then three stamps fire in sequence: **CONNECT. FOLLOW. MESSAGE.**
- **Payoff:** three real landing-page metrics slam in one per beat — **10× OUTREACH. 60% LESS WORKLOAD. 3× MORE REFERRALS.**

## Outro / punchline
Navy full-bleed logo lockup: **JobsConfirmed.** Beneath it, the product's own real typewriter tagline, verbatim: *"Aggregate. Match. Refer. Place."*

## User flow worth showing
Three short entry → action → result beats, one per pipeline, intercut rather than told as one continuous story:
1. **Fetch:** a new listing appears on LinkedIn → `export_jobs_by_keyword.py` scrapes it → it lands as a card in the feed, counter increments.
2. **Apply:** a drafted question ("Notice period?") → the LLM's instant answer, confidence-tagged → reviewer clicks Approve.
3. **Refer:** an employee's LinkedIn post signals referral intent → `people_scanner.py` flags it → `referral_messenger.py` cascades Connect → Follow → Message-with-résumé.

## Tone
- Preset: chaotic
- Creative direction: a real, machine-speed product montage — not absurd or joke-based, but cut with chaotic-tone pacing: hard cuts, short scenes (many under 3s), one word or number per beat during the metrics payoff. Confident and fast, not campy; the "unhinged" energy channels into speed and real stats rather than gags.
- Interpretation: 7 scenes, most 2.5-3.5s, hard cuts/flash cuts throughout, ALL-CAPS treatment reserved for the hook words and the metrics payoff (the two places chaotic energy earns its keep); the UI-recreation scenes (Fetch/Apply/Refer) stay closer to their real on-screen typography (Mulish, mixed case) so the actual product still reads as itself.

## Format: landscape — 1920x1080
## Duration: ~20.5s

## Visual identity (from the project)
- Background: `#EBECF2` (--jc-neutral) for light card/UI surfaces, `#282E3F` (--jc-navy) for dark/full-bleed surfaces
- Accent: `#DEDA6A` (--jc-accent), hover/active `#c5c14e` (--jc-accent-dark)
- Text: `#1a1f2e` (--jc-text) on light, white / `rgba(255,255,255,0.85)` on navy; muted `#5b6479` (--jc-text-muted)
- Display font: Mulish (800 weight for the hook words, metric numerals, and logo)
- Body font: Mulish
- Strongest visual element: the real `ApplicationReviewQueue` card UI (navy header, light card, confidence badge) for the Apply beat; a simplified LinkedIn-style profile/post card for the Refer beat; a simple job-card feed with source tags for the Fetch beat. Metrics payoff reuses the landing page's own navy metrics-band styling (`var(--jc-navy)` background, accent numerals) from `HomePage.jsx`'s outcomes section.

## Share copy (draft)
Fetch. Apply. Refer. JobsConfirmed runs all three on cron — scraping LinkedIn/Indeed/InstaHyre, drafting Easy Apply answers with a local LLM, and firing the Connect→Follow→Message referral cascade — faster than any placement team could by hand.

## Audio direction
- Role: dense rhythmic layer — SFX on most beats, stacked at the metrics payoff, matching the chaotic tone's energy
- Music: a compact, punchy loop under the whole cut (`happy-beats-business-moves-vol-10-by-ende-dot-app.mp3` — punchy, best-for-chaotic per the audio reference) at normal chaotic-tone volume (~0.35)
- Music treatment: starts at full energy from frame 1 (no slow build — chaotic tone doesn't earn a build, it starts hot), holds through the middle, one small lift into the metrics payoff, clean fade on the final logo hold
- Music cue guidance: to be detected at composition time via `analyze_music_cues.py` or `npx hyperframes beats` once the track is wired in; target strong-cue locks on the hook's third word slam ("REFER."), the "Approve" click, and the first metric slam ("10× OUTREACH") — 2-3 strong-cue locks total, within the chaotic-tone allowance; sequential items (the 3 cascade stamps, the 3 metric slams) should snap to consecutive beats-grid points, not just land on natural timing, since chaotic tone explicitly wants beat-synced rapid-fire reveals
- Audio-reactive treatment: subtle — bass/RMS can add a slight presence pulse to the navy metrics band background during the payoff beat only; no waveform/equalizer visuals, no strobing
- SFX posture: dense; most beats get a sound, stacked/layered at the metrics payoff per chaotic-tone guidance
- Audio-coupled moments: each hook word slam (impact/flash sound), the job-card stream-in and counter tick (rapid soft ticks), the typed answer + badge snap (key ticks + chime), the cascade stamps (three quick stamps, one per word), each metric slam (one punchy hit per number), the outro logo settle (a final heavier hit)
- Restraint rule: even at chaotic density, never let SFX bury the readable text — the metric numerals and the cascade words still need their floor-level hold before the next sound/cut lands

## Storyboard

### Scene 1 — FETCH. APPLY. REFER. — 2.5s
Three words slam in one after another, full-bleed, each on its own hard flash-cut, alternating navy/accent treatment: **FETCH.** → **APPLY.** → **REFER.**
Sequential/interaction: yes — three discrete word-slams, ~0.7-0.8s apart, each a flash-cut not a fade.
Audio intent: aggressive, immediate — no wind-up, the video is already at full speed on frame 1.
Audio-coupled idea: one punchy impact hit per word (three total), matched to each flash-cut.
Music: full energy from the first frame.
Transition mood: flash cut → Scene 2.

### Scene 2 — Fetch — 3s
A feed of job cards streams in fast (title/company pairs), each tagged with a small source badge cycling LinkedIn / Indeed / InstaHyre; a counter in the corner ticks up: "247 jobs found."
Sequential/interaction: yes — cards arrive in a fast stagger (3-4 cards), counter increments in sync with arrivals.
Audio intent: brisk, mechanical — the system doing real, continuous work.
Audio-coupled idea: a rapid soft tick per card arrival, one slightly harder tick on the counter's final increment.
Music: steady, no dip.
Transition mood: hard cut → Scene 3.

### Scene 3 — Apply — 3s
The real review-queue card UI: question "Notice period?" answers itself instantly ("15 days"), green **high confidence** badge snaps in, cursor clicks **Approve**.
Sequential/interaction: yes — answer appears (fast type or instant snap, not a slow typewriter — this scene is fast-paced, not the deliberate reveal from the earlier PRODUCT.md-contradiction cut), badge snaps in second, click lands third.
Audio intent: crisp, satisfying — a system doing precise work at speed.
Audio-coupled idea: a quick key-tick burst under the instant answer, a chime on the badge, a clean click on Approve.
Music: steady.
Transition mood: hard cut → Scene 4.

### Scene 4 — Refer — 3.5s
A LinkedIn-style post card flashes past with "DM me for referral" highlighted in accent yellow (the real signal phrase from `people_scanner.KEYWORDS`). Cut to three stamps firing in quick succession: **CONNECT.** → **FOLLOW.** → **MESSAGE.**
Sequential/interaction: yes — the keyword highlight lands first, then three word-stamps in rapid sequence (~0.6-0.7s apart).
Audio intent: escalating, cascading — each stamp should feel like the next domino falling.
Audio-coupled idea: one detection/glitch-style accent on the keyword highlight, then three quick stamp/impact hits, one per cascade word, each slightly heavier than the last.
Music: builds slightly into this scene's back half.
Transition mood: flash cut → Scene 5.

### Scene 5 — Payoff — 3s
Three real metrics slam in one per beat, full-bleed navy, accent numerals: **10× OUTREACH.** → **60% LESS WORKLOAD.** → **3× MORE REFERRALS.**
Sequential/interaction: yes — three discrete slams, each held just past its reading floor (~0.9-1s) before the next lands.
Audio intent: the loudest, most confident beat in the video — this is the claim landing.
Audio-coupled idea: one heavy punch/impact hit per metric (three total), the densest SFX stacking in the video.
Music: peak energy.
Transition mood: hard cut → Scene 6.

### Scene 6 — Result — 2.5s
Cut to a simplified analytics dashboard strip — 2-3 small counters ticking upward (jobs surfaced, referrals sent, applications drafted) against the navy outcomes-band styling from the real landing page.
Sequential/interaction: yes — counters tick upward together, quick.
Audio intent: a settling beat after the payoff's peak — still energetic, slightly less dense.
Audio-coupled idea: a soft rapid tick-up sound under the counters.
Music: begins to pull back slightly.
Transition mood: hard cut → Scene 7.

### Scene 7 — Outro — 3s
Navy full-bleed logo lockup: **JobsConfirmed**, accent-yellow underline. Beneath it, the real typewriter tagline: *"Aggregate. Match. Refer. Place."*
Sequential/interaction: yes — logo settles first, tagline types/snaps in second.
Audio intent: one final confident hit, then a clean fade — the video stops as fast as it started.
Audio-coupled idea: one heavier impact hit under the logo settle; music fades out fully by the last frame.
Music: fade out.
Transition mood: — (final scene).

**Music mood for this video:** chaotic — punchy loop at full energy from frame 1, dense SFX layering at the metrics payoff, clean fade on the final logo hold.
**Audio summary:** Loud and immediate from the first frame, dense stacked SFX through the middle and especially at the metrics payoff, one final heavy hit under the logo, then a clean cut to silence — the audio never winds up, matching a video that's already at full speed before the first word finishes slamming in.
