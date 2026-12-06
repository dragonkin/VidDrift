#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VidDrift
--------
Pull videos home from X (Twitter) and YouTube, and drift past IP blocks
with an optional residential proxy.

The recipe this tool packages is the one used to fetch videos from flagged
data-centre IPs: X/Twitter is pulled through the public *syndication* route
(lighter, no login), and YouTube is tried directly first, then retried
through a residential HTTPS proxy if YouTube demands a bot-check sign-in.

Dependencies:  yt-dlp  and  ffmpeg/ffprobe  (both on PATH).

Proxy (YouTube fallback) comes from ``VIDDRIFT_PROXY`` or ``--proxy``:
    export VIDDRIFT_PROXY='https://TOKEN.exit.host:PORT'
    ./vid_drift.py 'https://youtu.be/...'

This tool never hard-codes credentials — the proxy is read at runtime only.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import shutil
import subprocess
import sys


def log(msg: str) -> None:
    print("[VidDrift]", msg, file=sys.stderr)


def need(name: str) -> str:
    path = shutil.which(name)
    if not path:
        log(f"missing required binary on PATH: {name}")
        sys.exit(2)
    return path


def detect_platform(url: str) -> str:
    u = (url or "").lower()
    if "x.com/" in u or "twitter.com/" in u or ".t.co/" in u:
        return "x"
    if "youtu.be" in u or "youtube.com" in u or "youtube-nocookie" in u:
        return "youtube"
    return "unknown"


def base_ytdlp(proxy: str | None, resilient: bool = False) -> list[str]:
    cmd = [need("yt-dlp"), "--no-playlist"]
    if proxy:
        cmd += ["--proxy", proxy]
    if resilient:
        cmd += ["--retries", "8", "--fragment-retries", "8", "--continue"]
    return cmd


def ytdlp(cmd: list[str], url: str) -> int:
    log("running: " + " ".join(cmd + [url]))
    return subprocess.call(cmd + [url])


def dst_path(out_dir: str, template: str) -> str:
    return os.path.join(out_dir, template)


def download_x(url: str, out: str, proxy: str | None, fmt: str) -> int:
    cmd = base_ytdlp(proxy, resilient=False) + [
        "--extractor-args", "twitter:api=syndication",
        "-f", fmt, "-o", dst_path(out, "%(title)s-%(id)s.%(ext)s"),
    ]
    return ytdlp(cmd, url)


def download_youtube(url: str, out: str, proxy: str | None, fmt: str) -> int:
    cmd = base_ytdlp(None, resilient=False) + [
        "-f", fmt, "-o", dst_path(out, "%(title)s-%(id)s.%(ext)s"),
    ]
    rc = ytdlp(cmd, url)
    if rc == 0 or not proxy:
        return rc
    # Direct attempt was refused (IP flagged / bot-check). Drift through the
    # residential proxy with resilient retries. The proxy may still not pass
    # YouTube's IP-level login ban; if it fails too we say so plainly.
    log("direct request blocked; retrying through residential proxy")
    cmd = base_ytdlp(proxy, resilient=True) + [
        "-f", fmt, "-o", dst_path(out, "%(title)s-%(id)s.%(ext)s"),
    ]
    return ytdlp(cmd, url)


def newest_video(out: str) -> str:
    pats = ("*.mp4", "*.webm", "*.mkv", "*.mov")
    hits = [f for p in pats for f in glob.glob(os.path.join(out, p))]
    if not hits:
        log(f"no media file found in {out}")
        sys.exit(1)
    return max(hits, key=os.path.getmtime)


def verify(path: str) -> None:
    ffprobe = need("ffprobe")
    log("verifying with ffprobe: " + path)
    info = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries",
         "format=duration,size",
         "-show_entries",
         "stream=codec_name,codec_type,width,height,avg_frame_rate",
         "-of", "json", path],
        capture_output=True, text=True,
    )
    if info.returncode != 0:
        log("ffprobe FAILED — the file may be corrupt:")
        print(info.stderr.strip() or info.stdout.strip()[:500], file=sys.stderr)
        sys.exit(1)
    data = json.loads(info.stdout)
    width = ""
    for s in data.get("streams", []):
        if s.get("codec_type") == "video":
            width = f" {(s.get('width') or '?')}x{(s.get('height') or '?')} "
    print(f"OK  {path}  ~{float(data['format']['duration']):.1f}s "
          f"{float(data['format']['size']) / 1e6:.1f} MB{width}")


def extract_frames(path: str, out: str, fps: str) -> None:
    ffmpeg = need("ffmpeg")
    frame_dir = os.path.join(out, "frames")
    os.makedirs(frame_dir, exist_ok=True)
    log(f"extracting {fps} frame/sec into {frame_dir}")
    subprocess.run(
        [ffmpeg, "-v", "error", "-i", path,
         "-vf", f"fps={fps},scale=400:-2", "-qscale:v", "3",
         os.path.join(frame_dir, "f%02d.jpg")],
        check=True,
    )
    n = len(glob.glob(os.path.join(frame_dir, "f*.jpg")))
    log(f"extracted {n} frame(s)")


def cmd_search(argv: list[str]) -> int:
    """Self-service search: pick by keyword, list results, optionally download one.

    usage: vid_drift.py search "<query>" [-n COUNT] [-p PROXY] [--dl INDEX]
    Searches YouTube (via yt-dlp ytsearch:). X/Twitter has no public search
    API, so X self-search is not supported.
    """
    query = ""
    count = 10
    proxy = os.environ.get("VIDDRIFT_PROXY", "")
    dl: int | None = None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("-n", "--count"):
            count = int(argv[i + 1]); i += 2; continue
        if a in ("-p", "--proxy"):
            proxy = argv[i + 1]; i += 2; continue
        if a == "--dl":
            dl = int(argv[i + 1]); i += 2; continue
        query = (query + " " + argv[i]).strip(); i += 1
    if not query:
        log('usage: vid_drift.py search "<query>" [-n N] [-p proxy] [--dl INDEX]')
        return 2

    cmd = base_ytdlp(proxy or None, resilient=False) + [
        "--flat-playlist", "--no-warnings", "--print",
        "%(playlist_index)s\t%(title)s\t%(id)s\t%(duration_string)s",
        "ytsearch%d:%s" % (count, query),
    ]
    log("running: " + " ".join(cmd))
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        log("search failed — YouTube may be bot-blocking this IP; add a "
            "residential proxy with -p/VIDDRIFT_PROXY:")
        print((r.stderr or r.stdout).strip()[:700], file=sys.stderr)
        return r.returncode

    rows = [ln.split("\t") for ln in r.stdout.splitlines()]
    rows = [x for x in rows if len(x) >= 3 and x[0].isdigit()]
    if not rows:
        log("no results")
        return 1
    print("YouTube 搜索结果:")
    for n, title, vid, *rest in rows:
        print(f"{n}. {title}  | {(rest[0] if rest else '?')} | https://youtu.be/{vid}")

    if dl is not None:
        pick = next((x for x in rows if x[0] == str(dl)), None)
        if not pick:
            log(f"invalid --dl index {dl}")
            return 2
        log(f"downloading #{pick[0]}: {pick[1]}")
        return download_youtube(
            "https://youtu.be/" + pick[2], "downloads", proxy or None,
            "bv*[ext=mp4]+ba[ext=m4a]/bv*+ba/best[ext=mp4]/best")
    return 0


def dedup(path: str) -> str:
    """Re-encode so the perceptual fingerprint/file hash differs while it looks
    identical (used before reposting to platforms that detect duplicates).

    Changes: brightness/saturation/contrast nudge, pixel-level noise, 29.97fps,
    fresh H.264/AAC encode, clears title metadata, faststart.
    """
    ffmpeg = need("ffmpeg")
    base, ext = os.path.splitext(path)
    out = base + "_dedup" + ext
    vf = ("eq=brightness=0.02:saturation=1.06:contrast=1.01,"
          "noise=alls=2:allf=t,format=yuv420p,fps=30000/1001")
    log(f"dedup re-encode: {path} -> {out}")
    subprocess.run(
        [ffmpeg, "-y", "-v", "error", "-i", path, "-vf", vf,
         "-c:v", "libx264", "-profile:v", "high", "-crf", "21",
         "-preset", "medium", "-pix_fmt", "yuv420p", "-metadata", "title=",
         "-c:a", "aac", "-b:a", "128k", "-ar", "44100",
         "-movflags", "+faststart", out],
        check=True,
    )
    return out


def main() -> int:
    if len(sys.argv) >= 2 and sys.argv[1] == "search":
        return cmd_search(sys.argv[2:])
    ap = argparse.ArgumentParser(
        prog="vid_drift",
        description="Pull X/YouTube videos past IP blocks (proxy from "
                    "VIDDRIFT_PROXY or --proxy).",
    )
    ap.add_argument("url", help="X (twitter) or YouTube video URL")
    ap.add_argument("-o", "--out", default="downloads",
                    help="output directory (default: downloads)")
    ap.add_argument("-p", "--proxy", default=os.environ.get("VIDDRIFT_PROXY", ""),
                    help="residential HTTPS proxy for the YouTube fallback")
    ap.add_argument("-f", "--format",
                    default="bv*[ext=mp4]+ba[ext=m4a]/bv*+ba/best[ext=mp4]/best",
                    help="yt-dlp format selector (default: 1080p mp4v+mp4a)")
    ap.add_argument("--no-verify", action="store_true",
                    help="skip the ffprobe check after download")
    ap.add_argument("--frames", default="0",
                    help="extract 1 frame per second (e.g. --frames 1)")
    ap.add_argument("--dedup", action="store_true",
                    help="also save a fingerprint-removed `*_dedup` copy for reposting")
    args = ap.parse_args()

    if not args.url:
        ap.print_usage()
        return 2

    plat = detect_platform(args.url)
    if plat == "unknown":
        log(f"cannot tell if this is X or YouTube: {args.url}")
        return 2

    os.makedirs(args.out, exist_ok=True)

    if plat == "x":
        fmt = args.format if args.format.startswith("best") else "best[ext=mp4]/best"
        rc = download_x(args.url, args.out, args.proxy or None, fmt)
    else:
        rc = download_youtube(args.url, args.out, args.proxy or None, args.format)
    if rc != 0:
        log("download failed")
        return rc

    video = newest_video(args.out)
    if not args.no_verify:
        verify(video)
    if args.dedup:
        dedup(video)
    if args.frames and args.frames != "0":
        extract_frames(video, args.out, args.frames)
    return 0


if __name__ == "__main__":
    sys.exit(main())