# JobsConfirmed — Architecture Diagrams

System architecture, data flow, and deployment topology for the JobsConfirmed platform. Diagrams in Mermaid syntax — viewable in GitHub, GitLab, VS Code, or any Mermaid renderer.

---

## 1. System architecture

The platform is split into three tiers: a user-facing web stack, a message-broker-driven scraping/outreach pipeline, and shared infrastructure for data + object storage.

```mermaid
flowchart TB
    subgraph Users["End Users"]
        student["Student<br/>(college email)"]
        admin["College Admin<br/>(TPO / Placement Officer)"]
        super["Super Admin<br/>(platform ops)"]
    end

    subgraph WebTier["Web Tier"]
        react["React Frontend<br/>(Recharts, CKEditor)"]
        express["Express Backend<br/>(Node.js)"]
    end

    subgraph Messaging["Message Broker"]
        rabbit[("RabbitMQ<br/>job + outreach queues")]
    end

    subgraph Workers["Python Worker Pool"]
        linkedinScraper["LinkedIn<br/>Job Scanner"]
        indeedScraper["Indeed<br/>Job Scanner"]
        insthyreScraper["InstaHyre<br/>Job Scanner"]
        peopleScanner["People Scanner<br/>(referral discovery)"]
        referralMsg["Referral Messenger<br/>(connect/follow/DM)"]
        alertGen["Alert Generator"]
    end

    subgraph DataLayer["Data + Object Storage"]
        mongo[("MongoDB<br/>jobs / users / alerts /<br/>profiles / logs")]
        redis[("Redis<br/>sessions + rate limits")]
        minio[("MinIO<br/>resume PDFs<br/>S3-compatible")]
    end

    subgraph External["External Services"]
        linkedin["LinkedIn.com<br/>(undetected-chromedriver)"]
        indeed["Indeed.com<br/>(CF bypass)"]
        insthyre["InstaHyre<br/>(VPN-rotated)"]
        smtp["SMTP / Gmail<br/>(transactional email)"]
        vapid["VAPID Push<br/>(web notifications)"]
    end

    student --> react
    admin --> react
    super --> react
    react --> express
    express --> mongo
    express --> redis
    express --> minio
    express --> rabbit

    rabbit --> linkedinScraper
    rabbit --> indeedScraper
    rabbit --> insthyreScraper
    rabbit --> peopleScanner
    rabbit --> referralMsg
    rabbit --> alertGen

    linkedinScraper --> linkedin
    indeedScraper --> indeed
    insthyreScraper --> insthyre
    peopleScanner --> linkedin
    referralMsg --> linkedin

    linkedinScraper --> mongo
    indeedScraper --> mongo
    insthyreScraper --> mongo
    peopleScanner --> mongo
    referralMsg --> mongo
    referralMsg --> minio

    alertGen --> smtp
    alertGen --> vapid
    alertGen --> mongo
```

**Key points.**
- React frontend talks only to the Express backend. No direct browser → MongoDB calls.
- Workers are stateless. They pull from RabbitMQ queues, write results to MongoDB, and exit (or loop on cron).
- LinkedIn admin accounts and cookies live in MongoDB (`admin_profiles` collection) and are rotated by workers based on cooldown logic.
- Resumes uploaded by students go to MinIO. Outreach workers fetch them via presigned URLs at message-send time.

---

## 2. Data flow — a single student's path through the platform

End-to-end flow from student signup to a referral message landing in a LinkedIn inbox.

```mermaid
sequenceDiagram
    autonumber
    participant S as Student
    participant FE as React Frontend
    participant BE as Express Backend
    participant DB as MongoDB
    participant MQ as RabbitMQ
    participant Scan as Job Scanner
    participant Match as Alert Generator
    participant Push as Email + Push
    participant People as People Scanner
    participant Msg as Referral Messenger
    participant LI as LinkedIn

    S->>FE: Sign up, upload resume
    FE->>BE: POST /register
    BE->>DB: insert user, resume URL
    S->>FE: Subscribe to keywords (e.g. "Frontend Bangalore")
    FE->>BE: PUT /keywords
    BE->>DB: store subscription

    Note over Scan,DB: Scheduled crawl (cron)
    Scan->>LI: Scrape job listings
    LI-->>Scan: Fresh job postings
    Scan->>DB: Upsert jobs (deduped)
    Scan->>MQ: Publish job-ingested events

    MQ->>Match: New jobs available
    Match->>DB: Find matching subscriptions
    Match->>DB: Create JobAlert records
    Match->>Push: Email + web push
    Push-->>S: "5 new jobs match your alerts"

    Note over People,Msg: Outreach pipeline (separate cron)
    People->>LI: Walk company pages
    LI-->>People: Employee list
    People->>LI: Visit employee profiles
    LI-->>People: Recent activity
    People->>DB: Flag resume_found=true
    People->>MQ: Publish referrer-found events

    MQ->>Msg: Profile ready for outreach
    Msg->>DB: Read student's resume URL
    Msg->>LI: Send connection request
    LI-->>Msg: Accepted
    Msg->>LI: Send DM + resume attached
    Msg->>DB: Log outreach attempt (consumer_logs)
    Msg->>DB: Update profile state
    Msg-->>S: Visible on dashboard
```

**Notes.**
- Steps 1-7 (signup, keyword subscription) happen once per student.
- Steps 8-15 (scrape → match → alert) run continuously, multiple times per day.
- Steps 16-25 (referral pipeline) run on a separate cadence (typically daily), throttled by per-account caps.
- The Connect → Follow → Message cascade is stateful — each profile is revisited as the relationship graduates. State lives in `profiles.referral_state`.

---

## 3. Deployment topology

A typical production deployment. The web tier is a single Docker-compose stack; the worker pool scales horizontally on dedicated VMs.

```mermaid
flowchart LR
    subgraph Internet["Public Internet"]
        users["Students + Admins"]
    end

    subgraph Edge["Edge Tier"]
        cdn["Cloudflare /<br/>SSL termination"]
        lb["Load Balancer<br/>(nginx)"]
    end

    subgraph WebHost["Web Host (VM 1)"]
        direction TB
        feContainer["React Frontend<br/>(nginx static)"]
        beContainer["Express Backend<br/>(Node.js)"]
        composeNote["docker-compose stack"]
    end

    subgraph DataHost["Data Host (VM 2)"]
        direction TB
        mongoSvc[("MongoDB<br/>replica set")]
        redisSvc[("Redis")]
        minioSvc[("MinIO<br/>resume bucket")]
        rabbitSvc[("RabbitMQ<br/>cluster")]
    end

    subgraph WorkerPool["Worker Pool (VMs 3-N)"]
        direction TB
        worker1["Worker VM A<br/>LinkedIn scrapers<br/>People scanner"]
        worker2["Worker VM B<br/>Referral messenger"]
        worker3["Worker VM C<br/>Indeed + InstaHyre"]
        vpnHost["VPN Host<br/>(OpenVPN pool)"]
    end

    subgraph Monitoring["Monitoring"]
        logs["Logs +<br/>Sentry"]
        dbMonitor["DB Monitor<br/>(hourly alerts)"]
    end

    users --> cdn
    cdn --> lb
    lb --> feContainer
    feContainer --> beContainer
    beContainer --> mongoSvc
    beContainer --> redisSvc
    beContainer --> minioSvc
    beContainer --> rabbitSvc

    rabbitSvc --> worker1
    rabbitSvc --> worker2
    rabbitSvc --> worker3
    worker1 --> mongoSvc
    worker2 --> mongoSvc
    worker2 --> minioSvc
    worker3 --> vpnHost
    worker3 --> mongoSvc

    worker1 -.cookies + admin_profiles.-> mongoSvc
    worker2 -.cookies + admin_profiles.-> mongoSvc

    beContainer --> logs
    worker1 --> logs
    worker2 --> logs
    worker3 --> logs
    mongoSvc --> dbMonitor
    dbMonitor --> logs
```

**Deployment options.**

| Option | Host | Compliance fit |
|---|---|---|
| **Cloud (default)** | AWS / GCP / Azure VMs | DPDP-compliant via Data Processing Agreement |
| **Managed on-prem** | College's own VMs, we admin via VPN | Public / regulated institutions |
| **Self-host on-prem (Gold)** | College's IT team runs everything | Maximum control; quarterly OS patching by college IT |

**Sizing reference.**

| Cohort | VMs | LinkedIn admin accounts | Approx infra cost |
|---|---|---|---|
| 100-300 (pilot) | 1 web + 1 worker | 2 | $80-120/mo |
| 1,000 (Bronze) | 1 web + 1 data + 2 workers | 3-4 | $200-280/mo |
| 1,500 (Silver) | 1 web + 1 data + 2-3 workers | 4-6 | $280-380/mo |
| 2,000 (Gold) | 1 web + 1 data + 3-4 workers + VPN | 6-10 | $420-560/mo |

---

## 4. Service dependency map

What depends on what — useful for understanding failure modes.

```mermaid
flowchart TD
    classDef critical fill:#1a1f2e,color:#DEDA6A,stroke:#DEDA6A,stroke-width:2px;
    classDef worker fill:#242b3d,color:#e8ebf0,stroke:#3a4156;
    classDef external fill:#fff,color:#1a1f2e,stroke:#6c7280,stroke-dasharray: 5 5;

    fe["React Frontend"]:::worker
    be["Express Backend"]:::critical
    mongo[("MongoDB")]:::critical
    redis[("Redis")]:::critical
    rabbit[("RabbitMQ")]:::critical
    minio[("MinIO")]:::worker
    scraper["Scrapers"]:::worker
    messenger["Referral Messenger"]:::worker
    alertGen["Alert Generator"]:::worker
    linkedin["LinkedIn"]:::external
    smtp["Email Provider"]:::external

    fe --> be
    be --> mongo
    be --> redis
    be --> rabbit
    be --> minio
    scraper --> mongo
    scraper --> rabbit
    scraper --> linkedin
    messenger --> mongo
    messenger --> rabbit
    messenger --> minio
    messenger --> linkedin
    alertGen --> mongo
    alertGen --> rabbit
    alertGen --> smtp
```

**Failure-mode notes.**

- **MongoDB down** = platform stops. Critical. Replica set recommended.
- **RabbitMQ down** = workers stall; web tier degrades gracefully (frontend still serves cached data).
- **Redis down** = sessions invalidated; users re-login. Not fatal.
- **MinIO down** = new resume uploads fail; outreach with stored resumes still works (presigned URLs cached).
- **LinkedIn unreachable / account banned** = outreach pipeline pauses for that account; others rotate in.
- **Email provider down** = alerts queue in RabbitMQ; replay when SMTP recovers.

---

## 5. Outreach state machine

How a single LinkedIn profile graduates through the referral cascade.

```mermaid
stateDiagram-v2
    [*] --> Discovered
    Discovered --> ResumeFound: keyword match in activity
    Discovered --> Rejected: no referral signal

    ResumeFound --> ConnectSent: connect option available
    ResumeFound --> Followed: only follow option exposed

    ConnectSent --> ConnectAccepted: profile accepts
    ConnectSent --> ConnectExpired: 14 days no response

    Followed --> Followed: cooldown 8h
    Followed --> ConnectSent: retry with connect

    ConnectAccepted --> MessageSent: DM + resume attached
    ConnectExpired --> Rejected

    MessageSent --> Replied: recipient replies
    MessageSent --> NoReply: 21 days silent

    Replied --> [*]: human handoff
    NoReply --> [*]: archived
    Rejected --> [*]
```

State transitions are idempotent — the worker can re-run safely and pick up where the last run left off. Each transition writes to `profiles.referral_state` and logs an entry in `consumer_logs`.

---

## 6. Tech stack summary

| Layer | Tech | Why |
|---|---|---|
| Frontend | React, Recharts, CKEditor | Standard MERN; rich-text editor for college home page |
| Backend | Node.js + Express | Single language with frontend; mature ecosystem |
| Database | MongoDB | Schemaless fit for evolving job + profile shapes |
| Cache / sessions | Redis | Sub-millisecond reads for session + rate-limit checks |
| Message broker | RabbitMQ | Decouples producers/consumers; replay on worker restart |
| Object storage | MinIO (S3-compatible) | On-prem-friendly resume storage with presigned URLs |
| Scrapers | Python + undetected-chromedriver | Stealth headless Chrome; multi-OS binary detection |
| Push notifications | VAPID web push | No mobile app required; works in all modern browsers |
| Email | Gmail App Password → SES/Postmark at scale | Cheap for pilots; swap-able at production volume |
| VPN | OpenVPN config pool | Source-IP diversity for InstaHyre crawls |
| Orchestration | Docker Compose | One-command bring-up for full stack |
| Observability | Sentry + custom DB monitor | Hourly alerts when referral pool grows ≥100 |

---

*Last revised 2026. Mermaid diagrams render in GitHub natively.*
