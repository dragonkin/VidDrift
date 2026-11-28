#!/usr/bin/env bash
# VidDrift — 一键下载脚本 (one-click downloader)
#
# 用  法 / Usage:
#   ./download.sh '<URL>' [输出目录]
#   VIDDRIFT_PROXY='https://TOKEN:PORT' ./download.sh 'https://youtu.be/ID'
#
# 它只做两件事：确保依赖就位，然后调用 vid_drift.py。
# It just ensures deps exist, then calls vid_drift.py.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# 1) 必要时装 yt-dlp（让它可用）
if ! command -v yt-dlp >/dev/null 2>&1; then
  echo "[VidDrift] yt-dlp not found, installing via pip..."
  python3 -m pip install -U yt-dlp
fi

# 2) ffprobe 是 ffmpeg 的一部分，缺了说一句（不自动装系统包）
if ! command -v ffprobe >/dev/null 2>&1; then
  echo "[VidDrift] WARNING: ffprobe not found (install ffmpeg). ffprobe verify will fail." >&2
fi

# 3) 跑主程序
exec python3 "$HERE/vid_drift.py" "$@"