# Quran and Adhkar Telegram Bot

A Python scheduler that publishes source-linked Quran verses, morning and evening adhkar, duas, and Islamic reflections to a Telegram channel.

## Run & Operate

- `pnpm --filter @workspace/api-server run dev` — run the API server (port 5000)
- `python -m services.telegram_quran_bot.bot` — run the Telegram posting scheduler
- `python -m services.telegram_quran_bot.bot --preview` — preview messages without sending
- `python -m unittest discover -s services/telegram_quran_bot/tests -v` — run bot checks
- `pnpm run typecheck` — full typecheck across all packages
- `pnpm run build` — typecheck + build all packages
- `pnpm --filter @workspace/api-spec run codegen` — regenerate API hooks and Zod schemas from the OpenAPI spec
- `pnpm --filter @workspace/db run push` — push DB schema changes (dev only)
- Bot secrets: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHANNEL_ID`
- Bot settings: `TIMEZONE` (default `Africa/Algiers`) and `POST_TIME_*` values; see `services/telegram_quran_bot/README.md`
- Existing API service env: `DATABASE_URL` — Postgres connection string

## Stack

- pnpm workspaces, Node.js 24, TypeScript 5.9
- API: Express 5
- DB: PostgreSQL + Drizzle ORM
- Validation: Zod (`zod/v4`), `drizzle-zod`
- API codegen: Orval (from OpenAPI spec)
- Build: esbuild (CJS bundle)

## Where things live

- `services/telegram_quran_bot/` — Python Telegram bot, schedule configuration, cited message library, and tests
- `artifacts/quran-bot-runner/` — operations preview for the bot
- `.github/workflows/quran-telegram-schedule.yml` — GitHub Actions schedule for five daily one-post runs
- `artifacts/api-server/` — shared Express API service
- `lib/api-spec/` — OpenAPI contract

## Architecture decisions

- The bot uses Telegram's HTTPS Bot API directly and Python's standard library; credentials are read only from environment variables.
- Content is curated in a local JSON file with references, rather than generated at publish time.
- The scheduler waits for local scheduled times and does not replay messages missed during downtime.
- GitHub Actions is the requested scheduled runner; its separate ledger branch prevents duplicate category/date posts. The Replit VM configuration remains optional and is not required for that workflow.

## Product

The Telegram bot posts a small rotating set of sourced Islamic content on a daily schedule. Messages link to the original verse or hadith; reminders are labeled as reflections rather than hadith quotations.

## User preferences

_Populate as you build — explicit user instructions worth remembering across sessions._

## Gotchas

_Populate as you build — sharp edges, "always run X before Y" rules._

## Pointers

- See the `pnpm-workspace` skill for workspace structure, TypeScript setup, and package details
- See `services/telegram_quran_bot/README.md` for Telegram setup, schedules, and operation
