# VidDrift

> Drift past IP blocks and pull videos home from **X (Twitter)** and **YouTube**.

VidDrift is a tiny CLI that wraps `yt-dlp` with the hard-won recipes for
downloading short-form video from flagged data-centre IPs:

- **X / Twitter** → pulled through the public **syndication** route
  (`twitter:api=syndication`): lighter, no login, no cookies.
- **YouTube** → tried **directly** first; if YouTube refuses with
  *“Sign in to confirm you’re not a bot.”*, VidDrift retries the same URL
  through a **residential HTTPS proxy** (read live from the environment,
  never hard-coded).
- Every download is **verified with `ffprobe`** and can optionally extract
  **1 frame per second** for a quick sanity look.

```
VidDrift · 漂过封锁，把 X / YouTube 的视频抽回家
```

---

## Requirements

- Python 3.9+
- [`yt-dlp`](https://github.com/yt-dlp/yt-dlp)
- [`ffmpeg` / `ffprobe`](https://ffmpeg.org/) (also used by yt-dlp to merge)

```bash
# Debian/Ubuntu + yt-dlp
sudo apt-get install -y ffmpeg
python3 -m pip install -U yt-dlp
```

## Usage

```bash
./vid_drift.py "<video-url>"
```

The video lands in `./downloads/`.

### Options

| Flag | Meaning |
| --- | --- |
| `-o, --out DIR` | output directory (default `downloads`) |
| `-p, --proxy URL` | residential HTTPS proxy for the YouTube fallback |
| `-f, --format SEL` | yt-dlp format selector (default: 1080p mp4 video + m4a audio) |
| `--no-verify` | skip the `ffprobe` check |
| `--frames 1` | extract one frame per second into `downloads/frames/` |

### Use a residential proxy that isn’t in the code

The proxy is read at runtime from `VIDDRIFT_PROXY` — you can also pass
`--proxy`. Credentials never ship in the repo:

```bash
export VIDDRIFT_PROXY='https://TOKEN.hostname.example:7173'

./vid_drift.py 'https://youtu.be/ID'          # direct first, proxy fallback
./vid_drift.py 'https://x.com/user/status/ID' # syndication, usually direct
```

## Examples

```bash
# X / Twitter
./vid_drift.py 'https://x.com/someone/status/1234567890123456789'

# YouTube through a residential proxy when the IP is flagged
VIDDRIFT_PROXY='https://TOKEN.exit.example:7173' \
  ./vid_drift.py 'https://youtu.be/rDyWiJeiS9Q'

# Also pull a contact sheet (1 frame/sec) for a quick look
./vid_drift.py --frames 1 'https://x.com/someone/status/ID'
```

## How it works

```
X / Twitter ──► yt-dlp --extractor-args twitter:api=syndication
YouTube    ──► yt-dlp direct ──► (blocked?) ──► --proxy $VIDDRIFT_PROXY
                                                     └─► ffprobe verify
```

`vid_drift.py` shells out to `yt-dlp`, then to `ffmpeg`/`ffprobe`. It adds no
network magic of its own — it just picks the route that is known to work and
verifies the result. Good places that this recipe came from real use:

- On a flagged data-centre IP, YouTube returns bot-check until egresses from a
  residential IP: the proxy fallback is exactly what fixed that.
- X’s syndication API is lighter and cookie-free for public videos.

## Roadmap (nice-to-haves)

- Batch / playlist mode.
- Optional AI frame description hook (pluggable, no baked-in API keys).
- WireGuard/SOCKS5 egress variants for UDP-heavy work.

## LICENSE

[MIT](LICENSE)