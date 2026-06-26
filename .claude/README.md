# `.claude/` — project config for Claude Code

Project-scoped commands, rules, and a helper agent for JobsConfirmed. Committed to the repo so the
whole team shares them. Personal overrides go in `settings.local.json` (gitignored-by-convention).

## Slash commands (`commands/`)

| Command | Does |
|---|---|
| `/cron-stats [date]` | Today's scheduled crons (IST) + parsed stats from their logs |
| `/health` | Ports, daemons, queue depths, Mongo ping, recent cron errors |
| `/logs <name> [pattern]` | Tail/grep a cron or webapp log by short name |
| `/scraper <name> [args]` | Run a scraper the correct way (.venv + PYTHONPATH + module) — gated |
| `/queue` | Our RabbitMQ depths (`profiles_queue`, `companies_queue`) |
| `/db-stats [collection]` | Mongo counts + today's ingest/engagement |
| `/webapp [status\|restart]` | Backend :5000 + frontend :5173 supervisor status |
| `/digest [dry-run\|send]` | Preview or send the daily student job digest |

## Agent (`agents/`)

- **scraper-debugger** — read-only root-cause triage of a failed/stalled scraper run.

## Rules

- Project rules live in the repo-root `CLAUDE.md` (loaded every session).
- `settings.json` allowlists safe read-only commands, gates scraper runs behind `ask`, and denies
  reading secrets (`jc_backend/.env`, `jc_scripts/cookies/*`).
