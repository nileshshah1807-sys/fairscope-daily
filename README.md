# Stocks FairScope — daily videos

Every night from about 1:17 AM IST (GitHub may start it a few hours late), GitHub makes four Shorts: one Indian stock in Gujarati, Hindi and English (₹), and one US stock in English ($).
Each gets a **review issue** with a download link. Nothing goes to YouTube until you reply `ok`.

| Reply on the issue | What happens |
|---|---|
| `ok` | Uploads to YouTube; it goes public at the next 11:00 AM IST |
| `new` | Remakes that video with a different random stock (that language only) |
| `stock TCS` | Remakes it for that stock |
| `change OLD => NEW` | Replaces text everywhere (screen, voice, YouTube text) |
| `title New title` | Changes the YouTube title |
| `theme sunny` | Changes the colours (sky, vibrant, sunny, money, liberty) |

Make an extra video any time: **Actions → Daily stock videos → Run workflow** (choose market, optionally a symbol).

Settings (languages, voices, colours, publish time) live in `config.json`.
Needs repository secrets `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN` for the YouTube upload.
