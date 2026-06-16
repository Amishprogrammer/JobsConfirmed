# Objection Handling — JobsConfirmed for Placement Cells

A playbook for sales conversations with TPOs, placement officers, and CSE/branch HoDs. Each objection has the core concern, the underlying reason it's raised, and the response that reframes the conversation around outcomes.

---

## 1. "We already use Naukri / Monster / Apna / LinkedIn Talent."

**What they actually mean.** "We have a budget line item for placements already; you'll be additive cost not a replacement."

**Response.**

Job boards solve a different problem. Naukri and Monster help students *apply* to listings — they don't surface *who inside the company* will refer them. LinkedIn Talent helps recruiters find candidates; it doesn't help your students reach those recruiters.

JobsConfirmed sits **on top of** what you have. We pull from those same boards (and LinkedIn, Indeed, InstaHyre) into one aggregated feed, then do the layer your existing tools don't do: find the human at the company who said "DM me for a referral" and send them your student's resume.

The way to think about it: Naukri is shelf space. JobsConfirmed is the salesperson who walks the resume to the hiring manager.

**Bridge question.** *"How many of last year's placements came through a LinkedIn referral vs a cold Naukri application? That ratio is the gap we close."*

---

## 2. "Students don't engage with our outreach. Why would referral DMs be different?"

**What they actually mean.** "I've seen WhatsApp groups die. I don't believe automated outreach moves the needle."

**Response.**

You're right that broadcast-to-WhatsApp dies in 24 hours. The thing that doesn't die is a *person on LinkedIn replying to a personalised message that names the job your student applied for*. That's the referral. The student didn't have to do the outreach — your team did, with automation behind it.

The model doesn't ask students to engage. It does the legwork *for* them. The student's only job is: keep your resume current and respond when a recruiter messages you. We typically see 5-12% reply rates on well-targeted referral outreach [ESTIMATE pending pilot data] — which is dramatically higher than cold-applying through job boards.

**Bridge question.** *"What's your current reply rate on cold applications? We'll match that against what referral outreach produces in the pilot."*

---

## 3. "This will get our LinkedIn accounts banned."

**What they actually mean.** "I read about scraping risks. I don't want to be the one explaining a banned account to my dean."

**Response.**

Legitimate concern. Here's how we handle it:

- **We don't use staff personal accounts.** Outreach happens on dedicated placement-cell accounts created and warmed up over 3-5 days before they touch the platform.
- **Daily caps are enforced in code.** ~100-150 profile views/day per account, ~20-25 invites/day. Well inside LinkedIn's free-tier limits.
- **Multi-account rotation with 8h cooldowns.** No account exceeds platform thresholds.
- **Human-jittered timing.** Actions don't look like a bot.
- **Undetected-chromedriver** rather than the LinkedIn API, with rotating IPs.
- **Captcha + OTP have a manual fallback.** Your operator clears them when they appear.

Account losses are non-zero. We plan for them — 4-6 accounts in rotation means losing one doesn't stop outreach. The cost is built into the LinkedIn-accounts line of the proposal (~₹10k/mo).

**Bridge question.** *"Would it help to talk to a customer where we've run for 12+ months without an account loss?"* [reference pending]

---

## 4. "We have an in-house placement team. Why do we need automation?"

**What they actually mean.** "I run that team. You're suggesting they're inefficient."

**Response.**

Your team is doing the right work — they're the relationship layer with recruiters, the negotiation layer with companies, the interview-prep layer with students. *That's where they should be spending time.*

What we automate is the boring 60% of their week: scrolling Naukri, copying postings into WhatsApp, writing the same "looking for a referral" message 200 times. That's the work that doesn't need a human. Once that's removed, your team has bandwidth to focus on the high-touch parts of placement — corporate relationships, mock interviews, mentorship.

We're not replacing your team. We're giving them their week back.

**Bridge question.** *"If I asked your senior-most placement officer what they wish they had more time for, what would they say?"*

---

## 5. "Budget approval is slow. We can't get ₹1.5L/month signed off."

**What they actually mean.** "Either: I don't have buying authority, or: I've heard 'no' before on similar pitches."

**Response.**

A few angles, depending on who you're talking to:

**If they don't have authority:** "Who owns the placement-effectiveness budget? Often this lands with the Dean of Student Affairs or the Director rather than the placement office directly. We're happy to help you build the case." Then give them the one-pager + ROI calc output to attach.

**If it's a money concern:** Position against alternatives — hiring one additional placement staff at ₹50-80k/mo + benefits = ~₹8-10L/yr fully loaded, gets you one extra pair of hands. JobsConfirmed at Silver = ₹18L/yr, gives the equivalent of 3-5 extra pairs of hands plus the analytics layer.

**If it's the academic-year cycle:** Offer a pilot at reduced pricing for one branch (~200-300 students) for one semester. Decision can wait for the next academic-year budget cycle.

**Bridge question.** *"What's the typical budget cycle here — do new line items get approved at the start of an academic year or quarterly?"*

---

## 6. "Data privacy. We can't share student data with a third party."

**What they actually mean.** "DPDP Act / institutional policy compliance is a hard rule, not a preference."

**Response.**

Two options:

**Option A — Cloud.** We host. Student data lives in our infrastructure. We sign a Data Processing Agreement, comply with the DPDP Act, and offer data export / delete endpoints. Our analytics never share data with anyone outside the institution.

**Option B — On-prem (Gold tier).** We deploy the entire stack on your infrastructure. Docker-compose brings up MongoDB + Redis + RabbitMQ + MinIO + the web tier. *Student data never leaves your network.* Updates pulled by your IT team. This is what regulated / public institutions typically choose.

Either way: every outreach attempt is logged with timestamp, account, and outcome (`consumer_logs` collection). RBAC keeps team members scoped to their branch only. Student opt-out from outreach is on by default — configurable per student.

**Bridge question.** *"Does your IT policy require on-prem, or is a DPDP-compliant cloud DPA acceptable?"*

---

## 7. "Students will misuse this. They'll spam LinkedIn and embarrass us."

**What they actually mean.** "Reputational risk lands on me, and I've seen students do unforgivable things with shared logins."

**Response.**

Three layers of control:

1. **Students don't run outreach themselves.** Outreach is operator-triggered from the placement-cell side. Students upload resume + subscribe to keywords. They don't get the keys to the LinkedIn accounts.

2. **Approval workflow available.** You can configure the platform so that no outreach goes out until a placement officer reviews the message + recipient list. Useful in the first month; turn off once you trust the patterns.

3. **Caps + opt-out are enforced platform-wide.** No student account can exceed the configured daily message cap. Any LinkedIn recipient who replies "stop" is blacklisted automatically.

The pitch to your dean is: *"Less risk than the current state where students DM recruiters from personal accounts uncoordinated."* Centralised outreach = reviewable, throttled, logged.

**Bridge question.** *"Would you want approval-before-send enabled for the first cohort? Most colleges turn it off after 6-8 weeks once they see the message quality."*

---

## 8. "On-prem is hard to maintain. We don't have a DevOps team."

**What they actually mean.** "We don't want to be on the hook for keeping this running 24/7."

**Response.**

Fair. Two responses:

1. **Most colleges don't need on-prem.** Our cloud option (Bronze / Silver) is fully managed — you log in, you use the dashboard, we handle uptime. Data Processing Agreement covers compliance. This is the default for ~70% of customers.

2. **If on-prem is mandatory** (because of institutional policy), we offer a *managed on-prem* option in Gold. We install on your VMs, your IT team gets read-only access, we handle updates and monitoring via a secure tunnel. Your team's involvement is: provision 1-2 VMs initially, do the quarterly OS patch. That's it.

For day-to-day operations, the platform has one "operator" who spends ~30 min/day checking dashboards and clearing the occasional LinkedIn captcha. That's not a DevOps role — typically a junior placement-cell staff member.

**Bridge question.** *"What's your IT team's comfort level with managed-on-prem vs full self-host? We can tailor the deployment."*

---

## Conversation closers (use these to advance the deal)

- *"What would need to be true in a 4-week pilot for you to roll this out institution-wide next academic year?"*
- *"Who else in your placement leadership chain should be in the next call?"*
- *"If we set up the pilot for free for one branch, what's the smallest cohort that gives you a fair test?"*
- *"What's the placement-percentage number you're targeted on for next year? Let's reverse-engineer back to whether automation gets you there."*

---

*Internal-only document. Not for distribution to prospects. Last revised 2026.*
