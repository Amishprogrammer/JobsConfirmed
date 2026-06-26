---
description: MongoDB snapshot — collection counts + today's engagement/ingest
argument-hint: "[collection name — optional, for a focused count]"
allowed-tools: Bash(mongosh jobsconfirmed --quiet --eval:*)
---

Query db `jobsconfirmed` via `mongosh`. If `$ARGUMENTS` names a collection, just count it (and show
a sample doc). Otherwise give the standard snapshot:

- **Ingest**: `jobs`, `jobalerts`, `companies`, `profiles` total counts; plus today's new `jobs`
  (filter `createdAt`/`postedAt` ≥ start of today).
- **Engagement (today)**: `jobclicks` and `profileclicks` where `clickedAt` ≥ start of today —
  these are append-only event logs, so window by `clickedAt`, never `_id`, and the count = total
  events (not distinct users).
- **Reach**: `students`, `users` counts; `digest_sends` today.

Build dates with `new Date(new Date().setHours(0,0,0,0))`. Read-only — no writes/drops.
