# Quran and Adhkar Telegram Bot

A small Python service that posts sourced Quran verses, morning and evening adhkar, duas, and clearly labeled reflections to a Telegram channel.

## Secure setup

The bot reads credentials only from environment variables:

- `TELEGRAM_BOT_TOKEN` — add as a Replit Secret.
- `TELEGRAM_CHANNEL_ID` — add as a Replit Secret. Use the channel's numeric ID (often begins with `-100`) or its public `@channelname`.

Never paste the token into source code or commit it. Add the bot to the channel as an administrator with permission to post messages.

## Schedule

The default timezone is `Africa/Algiers`. Five posts are scheduled daily:

| Category | Default time |
| --- | --- |
| Morning adhkar | 07:00 |
| Quran verse | 09:00 |
| Dua | 13:00 |
| Evening adhkar | 18:00 |
| Islamic reminder | 20:00 |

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

## Reserved VM deployment

The production service is configured in `artifacts/quran-bot-runner/.replit-artifact/artifact.toml` to run:

```sh
python -m services.telegram_quran_bot.bot
```

The project deployment target is `vm` (Reserved VM). The production service sets `TIMEZONE=Africa/Algiers` and the five requested posting times explicitly. Replit Secrets must be available in the production environment; their presence was checked without reading their values. The VM runs the background worker rather than serving the development operations page as a public website.

Publishing is not automatic: use Replit's Publish flow after reviewing its VM settings. Starting the production deployment will begin normal scheduled posts, but it will not send an immediate test message.

The service uses only Python's standard library. Run its checks with:

```sh
python -m unittest discover -s services/telegram_quran_bot/tests -v
```

## Content and sources

The editable starter library is `content.json`. Every post includes a direct source link. Quran meanings are concise English renderings; the linked Quran.com verse is the reference text. Adhkar and duas cite their hadith or Quran references. Reminders are labeled as reflections and are not presented as hadith quotations. Review the content and sources before enabling public posts, and keep the references when editing entries.

The scheduler only runs while its Replit workflow or deployment is running. For continuous posting while the workspace is closed, use a Reserved VM deployment; autoscale web hosting can scale to zero and is not suitable for a continuously running bot.
