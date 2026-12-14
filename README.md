# YouTube Retention Terminal

![Retention Terminal](images/retention-terminal.png)

Retention only, from the terminal. No opening YouTube Studio, no clicking around.

You sign in one time yourself to give permission. After that it pulls retention and views by itself. It cannot do everything Studio does, only numbers.

![Retention curve](images/retention-curve.png)

## Run the demo first

No sign-in, sample data:

```bash
python3 retention.py demo
```

## One-time setup

1. In Google Cloud Console, signed in as the account that owns the channel, create a **Personal mode** project. Personal mode needs no verification and has no 7-day token expiry. Fallback: External app published to In production before sign-in, because Testing mode refresh tokens expire after 7 days.
2. Enable **YouTube Analytics API** and **YouTube Data API v3**.
3. Create an OAuth client ID, type **Desktop app**.
4. Download the JSON and save it as `~/.config/youtube-retention-terminal/client_secrets.json`.
5. Sign in once, yourself, in your own browser:

```bash
python3 retention.py auth
```

Your password never touches this program. Only a refresh token is stored, at `~/.config/youtube-retention-terminal/token.json`, mode 600, outside this repo.

![Sign in once](images/sign-in-once.png)

## Use it

```bash
python3 retention.py report --days 28
python3 retention.py report --days 90 --min-views 25
python3 retention.py curve VIDEO_ID --days 90
```

## How ranking works

- Ranked: videos with a real audience, 10+ views by default, sorted by retention percent.
- Thin samples under that line go in a separate not-meaningful list. 100% on one viewer and 0% on one viewer are both one person's opinion.
- Retention percent and view count always sit side by side.

Retention percent is the YouTube Analytics API metric `averageViewPercentage`. The curve command uses `audienceWatchRatio` and `relativeRetentionPerformance` by `elapsedVideoTimeRatio`.

## Limits, plain

- Numbers only. Copyright, monetization, end screens, and Studio settings are not in this program.
- Analytics data lags Studio, typically 48 to 72 hours. Recent days may be missing.
- External app in Testing mode expires refresh tokens after 7 days. Personal mode avoids that. If a token ever expires, run `auth` again.
- Python 3 standard library only. Nothing to install.

## Tests

```bash
python3 tests/test_retention.py
```

## License

MIT. See LICENSE.
