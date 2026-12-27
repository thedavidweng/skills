# Prerequisites

## Option A: Full Access Mode (yutu CLI)

For users with channel ownership or manager permissions.

**Official Repository:** https://github.com/eat-pray-ai/yutu

**Install yutu:**
```bash
# macOS
brew install yutu

# Linux
curl -sSfL https://raw.githubusercontent.com/eat-pray-ai/yutu/main/scripts/install.sh | bash

# Windows
winget install yutu
```

**Configure OAuth credentials:**

1. Create a project in [Google Cloud Console](https://console.cloud.google.com/)
2. Enable **YouTube Data API v3**
3. Create an **OAuth Client ID** (Web Application); set redirect URI to `http://localhost:8080`
4. Download the credentials file as `client_secret.json`
5. Authorize:
   ```bash
   yutu auth --credential client_secret.json
   ```
6. A `token.json` will be generated upon success.

### Several channels on one Google account

A token belongs to the one identity picked on the consent screen, so `--for mine` only ever returns that channel. `--for managedByMe` does not list your Brand Accounts; without YouTube content partner access it fails with `403 Access forbidden`.

Authorize once per channel, pick that channel on the consent screen, and keep each token in its own file:

```bash
yutu auth --credential client_secret.json --cacheToken main.token.json
yutu auth --credential client_secret.json --cacheToken brand.token.json
```

Select the channel once for the whole session, so later commands cannot fall back to the default token, and confirm it before any write:

```bash
export YUTU_CACHE_TOKEN=brand.token.json
yutu channel list --for mine
```

If your shell does not persist between commands, prefix every `yutu` command with the variable instead.

## Option B: Read-Only Mode (youtube-transcript-api)

For users who only have editor permissions or don't want to set up OAuth.

**Official Repository:** https://github.com/jdepoix/youtube-transcript-api

**Install:**
```bash
pip install youtube-transcript-api
```

This mode can only **read** transcripts — all generated content must be manually copied by the user.

## Mode Detection

At the start of each session, check which tools are available:

```bash
# Check yutu
yutu channel list --for mine --output json 2>/dev/null

# Check youtube-transcript-api
python3 -c "from youtube_transcript_api import YouTubeTranscriptApi; print('available')" 2>/dev/null
```

**Decision logic:**
1. yutu works → **Full Access Mode**
2. yutu fails, youtube-transcript-api works → **Read-Only Mode**
3. Both fail → Prompt user to install one of them

## Mid-Session Auth Expiry

If `yutu` commands start failing with auth errors mid-session (token expired, `401`, `403`), **do not fall back to web scraping or other workarounds.** Stop the task, report the error, and ask the user to re-authenticate, writing to the token file of the channel that failed:

```bash
yutu auth --credential client_secret.json --cacheToken brand.token.json
```

Resume only after the user confirms re-authentication succeeded.
