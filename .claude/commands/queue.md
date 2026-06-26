---
description: Show our RabbitMQ queue depths (profiles_queue, companies_queue)
allowed-tools: Bash(/opt/homebrew/opt/rabbitmq/sbin/rabbitmqctl list_queues:*)
---

`rabbitmqctl list_queues name messages consumers` and report **only** `profiles_queue` and
`companies_queue` — the broker is shared with unrelated services, ignore every other queue.

Interpret:
- `profiles_queue` 0 with a live `people_scanner` → daemon idle (drained), expected.
- `profiles_queue` > 0 with no consumer → daemon down; flag it.
- `companies_queue` controls the gate: company_scanner won't advance to the next company until
  `profiles_queue` is drained.

Never purge or modify a queue here.
