# Quran and Adhkar Telegram Bot

A small Python service that posts sourced Quran verses, morning and evening adhkar, duas, and clearly labeled reflections to a Telegram channel.

## Secure setup

The bot reads credentials only from environment variables:

- `TELEGRAM_BOT_TOKEN` — add as a Replit Secret.
- `TELEGRAM_CHANNEL_ID` — add as a Replit Secret. Use the channel's numeric ID (often begins with `-100`) or its public `@channelname`.

Never paste the token into source code or commit it. Add the bot to the channel as an administrator with permission to post messages.

## Schedule

The default timezone is `Africa/Algiers`. Five posts are scheduled daily:

| Category         | Default time |
| ---------------- | ------------ |
| Morning adhkar   | 07:00        |
| Quran verse      | 09:00        |
| Dua              | 13:00        |
| Evening adhkar   | 18:00        |
| Islamic reminder | 20:00        |

All times use the configured timezone. Set `TIMEZONE` to another IANA timezone, and override any schedule with `POST_TIME_MORNING_ADHKAR`, `POST_TIME_QURAN_VERSE`, `POST_TIME_DUA`, `POST_TIME_EVENING_ADHKAR`, or `POST_TIME_REMINDER` in `HH:MM` format. An empty value disables that category. The bot does not send a message when it starts; it waits for the next scheduled time. Missed posts are not replayed after downtime.

## Preview and run

Preview today's messages locally without credentials or sending anything:

```sh
python -m services.telegram_quran_bot.bot --preview
python -m services.telegram_quran_bot.bot --preview morning_adhkar
```

Check the bot token, channel access, and posting permission using read-only Telegram API methods. This command does not publish a message:

```sh
python -m services.telegram_quran_bot.bot --check-connection
```

To start the scheduled service in Replit, open **Workflows**, select **Quran and Adhkar Telegram Bot**, and press **Start**. To start it from the shell instead, run:

```sh
python -m services.telegram_quran_bot.bot
```

The scheduler waits for the next configured time and does not send a startup or test message. Stop the workflow to pause scheduled posts.

## GitHub Actions scheduled posting

The workflow at `.github/workflows/quran-telegram-schedule.yml` runs one category per scheduled job and exits after that post. GitHub cron uses UTC, so the five Algeria times are configured as 06:00, 08:00, 12:00, 17:00, and 19:00 UTC. GitHub may delay scheduled jobs during busy periods.

To connect and configure it:

1. Connect this project to a GitHub repository from Replit's **Git** pane, or push the project to a repository you own. Keep the repository private if you do not want the source to be public.
2. In GitHub, open **Settings → Secrets and variables → Actions** and add `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHANNEL_ID` as repository secrets. Do not add their values to files or workflow logs.
3. In **Settings → Actions → General → Workflow permissions**, allow read and write access for the repository's `GITHUB_TOKEN`. The scheduled workflow needs this permission to update its ledger branch; it does not need a personal access token.
4. Push the workflow to the repository's default branch. A manual **Run workflow** only prints a preview and does not have Telegram secrets.

To avoid duplicate posts across temporary GitHub runners, the workflow records each category/date claim on a separate `quran-bot-post-ledger` branch before contacting Telegram. This creates a small commit on that branch for each new scheduled post, not on the source branch. The claim is deliberately saved first: if a runner stops after the claim is saved but before Telegram accepts the message, that post is skipped for the day instead of risking a duplicate. GitHub Actions schedule times are approximate, not an exact-minute delivery guarantee.

No test or manual preview sends a real message. Unit tests replace the Telegram sender with a mock.

## Optional Replit Reserved VM configuration

The production service is configured in `artifacts/quran-bot-runner/.replit-artifact/artifact.toml` to run:

```sh
python -m services.telegram_quran_bot.bot
```

The separate Replit configuration targets `vm` (Reserved VM). It sets `TIMEZONE=Africa/Algiers` and the five requested posting times explicitly. This configuration is not used by GitHub Actions and has not been published.

Publishing is not automatic: use Replit's Publish flow after reviewing its VM settings. Starting the production deployment will begin normal scheduled posts, but it will not send an immediate test message.

The service uses only Python's standard library. Run its checks with:

```sh
python -m unittest discover -s services/telegram_quran_bot/tests -v
```

## Content and sources

The editable starter library is `content.json`. Every post includes a direct source link. Quran meanings are concise English renderings; the linked Quran.com verse is the reference text. Adhkar and duas cite their hadith or Quran references. Reminders are labeled as reflections and are not presented as hadith quotations. Review the content and sources before enabling public posts, and keep the references when editing entries.

The Replit scheduler only runs while its workflow or deployment is running. The GitHub Actions workflow is event-based: each scheduled runner starts for one post and then stops.
