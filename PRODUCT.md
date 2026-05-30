# JobsConfirmed — Product Overview

A placement-acceleration platform for colleges and individual job seekers. Aggregates jobs from multiple sources, surfaces referral opportunities on LinkedIn, automates outreach with attached resumes, and gives administrators analytics on student outcomes.

> **One-line pitch:** *"Find the job, find the person inside, ask for the referral — automatically."*

---

## 1. What the platform does

### 1.1 Job aggregation
- Continuously scrapes **LinkedIn**, **Indeed**, and **InstaHyre** for fresh job postings filtered by keyword, experience level, and freshness window.
- Stores normalized job records (title, company, location, link, posting time, "Easy Apply" flag).
- De-duplicates across sources.

### 1.2 Keyword subscriptions & alerts
- Students / admins subscribe to keywords (e.g. *"frontend developer"*, *"data analyst — Bangalore"*).
- Each new matching job creates a **JobAlert** for the right user.
- Alerts surface in the dashboard and are pushed via **email** + **web push notifications**.

### 1.3 Referral engine (the differentiator)
- Walks LinkedIn **company pages** to enumerate employees.
- Visits each employee's profile, scans their recent activity for **referral-intent keywords** (e.g. "DM me for referral", "I can refer", contact details, resume requests).
- Flags candidates as `resume_found: true` in the database.
- Operators trigger the **referral messenger**, which cascades per profile:
  1. **Send connection request** (no note) if not already connected.
  2. **Follow** if no connect option is exposed.
  3. **Send direct message + attach resume PDF** once the contact is reachable.
- Cooldown logic ensures a profile is revisited on subsequent runs as the relationship graduates (connect → follow → message).

### 1.4 Resume management
- Students upload resumes (PDF/DOC) to the platform.
- Stored in **MinIO** (S3-compatible) with presigned URLs.
- Attached automatically during LinkedIn outreach.

### 1.5 Bookmarks, history, view tracking
- Students can bookmark jobs.
- `viewed-jobs` tracks who saw what — feeds the analytics dashboard.

### 1.6 Analytics dashboard
- Per-student and per-college rollups: jobs surfaced, alerts sent, profile clicks, applications, resume downloads, referral attempts, success rate by channel.
- Charts via Recharts. Date-range filtering.

### 1.7 College administration
- College admin role: manage students (bulk upload via student-range buckets), assign keywords, configure team permissions, edit the public-facing **college home page** (CKEditor inline editor).
- Role + permission system: super admin, college admin, team member, student. Each role gets a different feature surface.

### 1.8 Multi-channel notifications
- Transactional email (Gmail App Password today; swap to SES/Postmark at scale).
- Web push via VAPID.
- Hourly DB monitor alerts ops when the referral candidate pool grows by ≥100.

### 1.9 Operational hardening (under the hood)
- Headless Chrome via **undetected-chromedriver** with human-jittered sleeps.
- Multi-account rotation on 8h cooldown so individual LinkedIn accounts stay under platform limits.
- Cookie-based session persistence; manual fallback for captcha / OTP / 2FA via the **interactive cookie creator**.
- VPN rotation for InstaHyre via OpenVPN config pool.
- Debug-mode artifacts (HTML, screenshot, perf logs) for post-mortem of any failed action.

---

## 2. Feature matrix

| Capability | Description |
|---|---|
| Job aggregation | LinkedIn + Indeed + InstaHyre, deduped |
| Keyword alerts | Per-student / per-college subscription with email + web push |
| Referral discovery | Scrapes LinkedIn for employees signalling referral availability |
| Automated outreach | Connect / Follow / Message + resume attach |
| Resume storage | MinIO object store with presigned URLs |
| Bookmarks | Save jobs for later |
| View tracking | Per-user view history |
| Analytics | Dashboards for individual + college admin |
| College admin portal | Student CRUD, team mgmt, content editor |
| RBAC | Roles + granular permissions |
| Push notifications | VAPID web push subscription |
| Bulk student onboarding | Range-based / dataset-driven imports |
| Multi-source crawling | LinkedIn, Indeed, InstaHyre |
| Account safety | Cooldown rotation, human-jitter timing, debug snapshots |
| Audit logs | `consumer_logs` Mongo collection, TTL'd |
| Self-service password / OTP | Captcha + email OTP flow |

---

## 3. Advantages

### For colleges & placement cells
1. **Lifts placement rates without expanding headcount.** Outreach that would require a 5-person placement team can be triggered with one operator running scheduled cron jobs.
2. **Surface unseen opportunities.** Most college placement processes wait for campus-recruitment days. JobsConfirmed continuously discovers off-campus listings and references inside companies.
3. **Personalised at scale.** Each student gets keyword-matched alerts; the platform doesn't blast every job to every student.
4. **Quantifies placement effort.** Analytics show how many referrals were requested per student, conversion %, which keywords are saturated — concrete data for placement reports to leadership.
5. **Stronger brand for placement office.** Students attribute the offer pipeline to the institution.
6. **Differentiated pitch in admissions.** "Our placement cell runs automated referral outreach for every student" is a strong selling point.

### For individual job seekers
1. **No more manual LinkedIn grinding.** Stop hand-copying "I'm looking for a referral" DMs.
2. **Resume always attached.** Outreach is consistent and complete every time.
3. **Cross-platform pipeline.** Indeed + LinkedIn + InstaHyre in one feed.
4. **Track what you've done.** Per-profile state — connect sent, followed, message sent — so you don't double-message.
5. **Push notifications mean you don't miss alerts.**
6. **Bookmarks + history** keep your search organised.

### Technical advantages
1. **Modular pipeline.** RabbitMQ-decoupled producers and consumers — scale workers independently.
2. **Multi-platform binary detection.** `platform_paths.py` removes hardcoded OS paths everywhere.
3. **Debug mode** captures HTML / screenshot / network log at each step — failures are diagnosable, not opaque.
4. **Cookie + admin account rotation** is centralised in `admin_profiles` collection with cooldowns enforced in code.
5. **Idempotent DB writes** via `safe_insert` / `upsert` — replays don't double-insert.
6. **Docker-compose stack** for the web tier; one command brings up Mongo + Redis + MinIO + RabbitMQ + backend + frontend.

---

## 4. Disadvantages & honest constraints

### Platform-policy risk
- LinkedIn and Indeed Terms of Service prohibit unauthorized scraping and automated messaging. Accounts used for outreach are at non-trivial risk of restriction or ban.
- Use of `undetected-chromedriver` mitigates detection but is not a guarantee.
- Mitigation: low daily caps per account, account warm-up (`account_aging`), rotating IP / VPN, manual captcha resolution. Even with all of this, account losses should be planned for.

### Account-economy constraints
- Each LinkedIn admin account is rate-limited (~100–150 profile views/day, ~20–25 invites/day). More throughput = more accounts = more cost + warm-up time.
- Account warm-up is **calendar-bound** (3–5 days of human-looking activity per new account). You cannot parallelise away the wait.
- Captcha / phone-OTP challenges require **manual intervention** — design ops shifts to cover this.

### Data quality
- Referral signal detection is keyword-driven (`"refer"`, `"DM me"`, etc.). False positives + false negatives exist. Periodic review of the keyword list in `people_scanner.KEYWORDS` is needed.
- Profile names derived from URL slugs miss accents / multi-word names. Outreach personalisation is rough.

### Operational complexity
- 6+ moving pieces (Mongo, Rabbit, Redis, MinIO, backend, frontend, multiple Python workers, VPN host). Smaller colleges may find it heavy.
- Requires technical operator: someone who can read logs, restart consumers, handle Mongo / RabbitMQ.
- Email delivery via Gmail App Password is fragile at volume; needs a real transactional provider before scale.

### Ethical / privacy
- Sends unsolicited messages to LinkedIn users. Even if recipients said "DM for referral" in a post, mass automation can feel spammy.
- Stores scraped public-profile data in Mongo. Comply with local data protection laws (DPDP Act in India, GDPR for EU residents).
- College admins see students' data and outreach history. Build internal policy around who can view what.

### Cost
- Multiple LinkedIn admin accounts × cooldowns × manual intervention × VM costs add up. The 15k-profiles/month deployment is ~$420–560/mo cloud + operator time. Smaller deployments are cheaper.

---

## 5. Implementation at college level

### 5.1 What the college provides
- A list of students with email, branch, year, target keywords / locations.
- A placement-cell operator who can run the cron + monitor the dashboard daily.
- 2–10 LinkedIn admin accounts (depending on student count) used for outreach. These should NOT be personal accounts of staff — create dedicated placement-cell accounts.
- A landing domain (e.g. `placements.collegename.edu`) and SSL cert.

### 5.2 Phased rollout
1. **Pilot (1 batch / 100–300 students):** single VM, 2 LinkedIn admin accounts, ~50 outreach actions/day, 4 weeks of measurement.
2. **Department-wide (~1,000 students):** Bronze tier; 3 LinkedIn accounts; track first-offer-to-outreach ratio.
3. **Institution-wide (~2,000–10,000 students):** Silver/Gold tier; 6–10 admin accounts; multiple selenium worker VMs.

### 5.3 What "live" looks like for a college admin
- Logs into `placements.collegename.edu`.
- Sees: students enrolled, jobs surfaced today, referral attempts in progress, success-rate by branch.
- Edits the public **College Home** (rich text via CKEditor) with announcements.
- Adds team members with scoped permissions (e.g. "Mr. X can manage CSE only").
- Bulk-uploads next batch's student list (via the student-range tool).
- Subscribes the cohort to relevant keywords.
- Reviews and approves outreach messages going out (review queue can be configured if message review is desired).

### 5.4 What "live" looks like for a student
- Logs in with college-provided email.
- Sees: matched jobs today, alert count, bookmarks, application history.
- Uploads / updates resume once. All future outreach uses the latest version.
- Subscribes to additional keywords beyond the cohort defaults.
- Receives a web push the moment a matching job appears.
- Can opt-out of outreach if desired (configurable per student).

### 5.5 KPIs the placement office should track
| KPI | Measured from | Why it matters |
|---|---|---|
| Jobs surfaced / student / week | `jobs` + `jobalerts` | Coverage |
| Outreach attempts / student / month | `consumer_logs` + `profiles.referral_*` | Effort visible to leadership |
| Reply-rate per channel | Manual + ATS export | Channel ROI |
| Interviews scheduled (manual entry) | `contact_requests` or external | Funnel conversion |
| Offers received (manual entry) | external | Ultimate outcome |
| Account health (LinkedIn restrictions) | `admin_profiles.status` | Operational risk |
| Active student usage | `viewed-jobs` per student | Engagement |

---

## 6. How colleges profit from JobsConfirmed

### 6.1 Direct revenue / cost benefits
1. **Increased placement %** → higher fee leverage in the next admissions cycle. Even a 5-percentage-point lift in placements moves a college up several ranking tables.
2. **Reduced placement-team headcount** for the same outreach volume. One operator + the platform replaces ~3-5 person-days of outreach per week.
3. **Industry partnership data.** Knowing which companies your students are landing referrals at gives the placement cell a target list for formal MoUs.

### 6.2 Brand / strategic benefits
1. **Marketing material.** "Automated referral outreach for every student" is a tangible differentiator vs peer institutions.
2. **Alumni signal.** Alumni who get hired through referral see the value of the placement cell and are more likely to participate in alumni-recruitment programs.
3. **NAAC / NIRF reporting.** Placement-effort data is increasingly used in accreditation. JobsConfirmed produces audit-ready logs.
4. **Founders & innovation positioning.** Hosting an automation platform internally signals technical capability — useful for engineering-heavy colleges.

### 6.3 Indirect benefits
1. **Student satisfaction.** Reduces the anxiety + grind of solo job hunting.
2. **Faculty time recovered.** Placement faculty often spend hours forwarding postings to WhatsApp groups — that goes away.
3. **Better candidate-job fit.** Matching by keywords + experience yields fewer wasted applications.

### 6.4 Pricing reference (current tiers)
| Tier | Cost (₹/mo) | Students | Keywords |
|---|---|---|---|
| Bronze | 1.25 L | 1,000 | 25 |
| Silver | 1.75 L | 1,500 | 25 |
| Gold | 2.00 L | 2,000 | 25 |

(Tiers and pricing are subject to change; see live pricing page.)

---

## 7. How individual job seekers can use it

### 7.1 Self-serve flow
1. Sign up at `app.example.com` (no college affiliation needed for the personal tier).
2. Upload resume.
3. Add keywords (job title, location, seniority).
4. Connect your LinkedIn account (we store cookies via the interactive cookie creator; OTP / 2FA handled by you).
5. Choose a daily outreach cap (e.g. 10 invites + 5 messages).
6. Walk away. Check the dashboard once a day.

### 7.2 What you get
- A continuously refreshed feed of matched jobs.
- Push notifications on phone / desktop.
- A growing list of LinkedIn referrers (Connect-sent → Followed → Messaged-with-resume).
- A reply inbox view (manual; LinkedIn replies still go to your LinkedIn inbox, but the platform tells you whom you've already contacted so you don't double-message).
- A clean record for your own follow-up — who said yes, who's pending, who didn't reply.

### 7.3 Who it's especially useful for
- Recent grads with limited industry network.
- Career switchers needing to break into a new domain.
- Senior candidates running a confidential job search (no public "open to work" needed).
- Anyone who hates writing the same "Hi, I'm interested in opportunities at your company…" message 50 times.

### 7.4 What it isn't
- It's **not** a replacement for tailoring your resume / cover letter per opportunity. The resume attached is the same PDF you uploaded.
- It's **not** an interview-coaching platform.
- It's **not** a way to apply to jobs through "Easy Apply" automatically (that capability is intentionally out-of-scope — Easy Apply at scale is a faster route to LinkedIn account loss than anything else).

### 7.5 Limits per individual user (recommended)
| Setting | Default | Reason |
|---|---|---|
| Profile views per day | 50 | LinkedIn safe band |
| Connect invites per day | 15 | Free-tier weekly cap |
| Direct messages per day | 10 | Avoid spam classification |
| Manual override | yes | If you have Premium / Sales Navigator |

---

## 8. Comparison snapshot

| Capability | JobsConfirmed | Naukri / Monster | LinkedIn Premium | Manual outreach |
|---|---|---|---|---|
| Job aggregation across sites | ✅ | ❌ (single source) | ❌ | ❌ |
| Auto referral discovery | ✅ | ❌ | partial (sales nav) | ❌ |
| Auto-message + resume attach | ✅ | ❌ | ❌ | ❌ |
| College-wide admin | ✅ | ❌ | ❌ | ❌ |
| Cost at 1,000 students | ₹1.25L/mo | n/a | $30/user × 1k = $30k/mo | salary × headcount |
| Self-serve individual tier | ✅ (planned) | ✅ | ✅ | n/a |
| Compliance / TOS risk | medium | low | low | low |

---

## 9. Roadmap (suggested)

| Track | Item |
|---|---|
| Outreach quality | LLM-personalised opening line per recipient instead of fixed template |
| Reply tracking | LinkedIn inbox scrape → tag profiles as replied / interviewing / offer |
| Analytics | Drill-down per student: which referrals led to interviews |
| College ops | Approval workflow before outreach goes live |
| Compliance | DPDP / GDPR data export + delete endpoints |
| Multi-language | Hindi + regional UI |
| Mobile | Native push + React Native (or PWA install prompts) |
| Self-serve plan | Stripe-driven individual tier at ~₹999/mo |

---

## 10. Suggested operator playbook (one page)

1. **Daily (5 min):** check `jc-people-scanner` log + RabbitMQ queue depths.
2. **Daily (2 min):** check `admin_profiles` for `status: BLOCKED`. Replace any that are.
3. **Twice weekly (10 min):** review outreach success-rate dashboard. Pause keywords with <2% reply rate.
4. **Weekly (30 min):** run `account_aging` for any new admin accounts.
5. **Weekly (5 min):** rotate VPN configs on InstaHyre host.
6. **Monthly:** purge `debug/` and `snapshots/` directories. Re-tune `--limit` based on observed account health.
7. **Monthly:** export analytics report for college leadership.
8. **Quarterly:** review keyword list in `people_scanner.KEYWORDS` for new referral signal phrases.

---

## 11. Closing summary

JobsConfirmed turns the painful, manual job-search loop — *find job, find an insider, ask politely with resume attached* — into a scheduled background process. For colleges, that means measurable placement uplift with a single operator. For individuals, it means time back and a record of every outreach attempt instead of a thousand half-finished LinkedIn drafts.

The tradeoffs are real: platform-policy risk, account-economy ceilings, the need for a technically literate operator, and the ethical obligation to be respectful with automated outreach. Run it at the right pace, with human review for tone, and it's a force multiplier. Run it greedily and it'll cost you accounts faster than it lands offers.

Use the throttles. Watch the dashboards. Treat each recipient like a person.
