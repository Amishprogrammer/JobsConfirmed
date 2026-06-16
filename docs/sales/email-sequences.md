# Cold Email Sequence — Placement Officer Outbound

A 5-touch sequence for first contact with TPOs and placement officers at Indian engineering colleges. Cadence: T+0, T+3, T+7, T+12, T+18 (calendar days). Total window: ~18 days. Stop sending if they reply, book a meeting, or unsubscribe.

**Tone:** consultative, direct, respectful. India-formal-but-not-stiff. Reference NAAC/NIRF and placement-percentage targets where relevant. No emoji. No exclamation marks. No "I hope this email finds you well" filler.

**Personalisation tokens:**
- `{{first_name}}` — recipient's first name
- `{{college_name}}` — institutional name
- `{{branch_strength}}` — student count (from public placement reports)
- `{{recent_recruiter}}` — a company recently visible on their public placement page

---

## Touch 1 (T+0) — The opening hook

**Subject:** Off-campus referrals for {{college_name}} CSE
**Alt subject:** Saving 100+ hours/month for {{college_name}}'s placement cell

Hello {{first_name}},

I run a platform called JobsConfirmed. We help engineering-college placement cells automate the painful part of off-campus placement: finding the LinkedIn employee at a target company who has said "DM me for a referral", then sending your student's resume to that person.

We do this across LinkedIn, Indeed, and InstaHyre for every enrolled student in your cohort. Not just the top 10%.

For a {{branch_strength}}-strength cohort, this is typically 100+ hours a month your placement team gets back, plus a measurable lift in off-campus offers.

Would a 20-minute call next week make sense? I can walk through what the dashboard looks like for the {{college_name}} use case and share what comparable colleges have seen in pilots.

Warm regards,
[Sender name]
JobsConfirmed
+91 [REPLACE] · jobsconfirmed.com

---

## Touch 2 (T+3) — The value proof

**Subject:** Re: Off-campus referrals for {{college_name}} CSE
**Alt subject:** A quick example from a similar college

Hello {{first_name}},

Following up on my note from Monday.

A specific example of what we do: when a Software Engineer role opens up at {{recent_recruiter}}, we identify which {{recent_recruiter}} employees on LinkedIn have signalled (in their recent posts or activity) that they're open to referring candidates. We then send a connection request, follow them if connect isn't available, and once we have access, message them with your student's resume.

All of this is throttled per LinkedIn safety limits, runs on dedicated placement-cell accounts (not personal accounts), and is fully logged for audit.

For a 1,500-student cohort the typical Silver tier (₹1.5L/month) replaces the equivalent of 3-5 person-days/week of manual outreach. That's the math worth a 20-minute call.

When would be a good time this week or next?

Best,
[Sender name]

---

## Touch 3 (T+7) — The case study / data point

**Subject:** What automation looks like for a placement cell
**Alt subject:** Real numbers from the JobsConfirmed pilot

Hello {{first_name}},

Quick data point in case it's useful.

A college we work with [REPLACE WITH ACTUAL when available] runs JobsConfirmed across their CSE and ECE batches (~1,200 students). In one semester:
- ~2,400 referral outreach attempts dispatched
- ~280 LinkedIn connections accepted
- ~140 referral conversations initiated
- ~22 students placed via attributable referral outreach

Their placement cell of three people now spends their time on corporate relationships and interview prep instead of forwarding postings to WhatsApp groups.

The pilot is 4 weeks, one branch, no annual commitment. I'd like to put the same model in front of you and walk through what success would look like at {{college_name}}.

20 minutes this week?

Best,
[Sender name]

---

## Touch 4 (T+12) — The reframe / shorter

**Subject:** Worth a quick reply?
**Alt subject:** A different angle

Hello {{first_name}},

If JobsConfirmed isn't a fit, that's okay — would you mind letting me know one of:

(a) "Not now, follow up in [timeframe]"
(b) "Wrong person — talk to [colleague]"
(c) "Not interested — please remove me"

Any of these is helpful for me. If you're considering it but waiting on something specific (budget cycle, IT review, leadership buy-in), I'd be happy to send material tailored to that.

Best,
[Sender name]

---

## Touch 5 (T+18) — The graceful close

**Subject:** Closing the loop
**Alt subject:** One last note

Hello {{first_name}},

I'll stop following up after this.

I noticed {{college_name}} {{recent_event_or_milestone}} — congratulations. If automating off-campus referral outreach becomes a priority later this academic year, my line is open.

Attached: a one-pager you can keep on file. ROI calculator on our site lets you plug in your own numbers if you ever want to revisit the case.

All the best to {{college_name}}'s next placement season.

Best,
[Sender name]
JobsConfirmed
+91 [REPLACE] · jobsconfirmed.com

---

## A note on segmentation

Three distinct buyer personas exist in this market. Tailor the opening hook by what they care about:

| Buyer | What they optimise for | Adjust the opening |
|---|---|---|
| **TPO / Placement Officer** | Placement percentage, NIRF data, dean reporting | Lead with "100+ hours saved" and NIRF-ready exports |
| **Dean / Director** | Brand, rankings, strategic differentiation | Lead with "Every student gets referral outreach — admissions material" |
| **CSE / Branch HoD** | Branch placement %, alumni network growth | Lead with "Branch-level analytics + scoped team access" |

---

## A/B subject lines to test

- "Off-campus referrals for {{college_name}} CSE" (specific)
- "Saving 100+ hours/month for {{college_name}}'s placement cell" (benefit)
- "How {{college_name}} could automate referral outreach" (curiosity)
- "Worth 20 minutes? Placement automation for {{college_name}}" (direct)
- "Quick question on {{college_name}}'s referral workflow" (relational)

Open-rate benchmark: 35-45% on first touch is healthy for B2B India education segment [ESTIMATE]. Below 25% means the subject line needs work. Reply rate: 4-8% across full sequence is typical.

---

## Reply handling

**Positive (book meeting):** Send calendar link + 1-page agenda + the pitch-deck PDF. Confirm meeting 24 hours before.

**Neutral ("send more info"):** Send the one-pager + a 90-second Loom of the dashboard. Re-engage in 7 days with "Did the materials land okay?"

**Negative ("not now"):** Acknowledge, ask when the right time is, schedule a calendar reminder for that date. Add to nurture sequence (monthly insight emails).

**Wrong contact:** Thank them, ask for the right name + email, mention them in the opening of the new sequence.

**Unsubscribe / "remove me":** Acknowledge in one line. Remove immediately. Suppress at the domain level if requested.

---

*Internal-only document. Last revised 2026.*
