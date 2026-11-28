---
name: vid-drift
description: >
  Download videos from X (Twitter) and YouTube, drifting past IP blocks with
  a residential-proxy fallback. Use when a video download is refused (YouTube
  "confirm you're not a bot" / X or YouTube reachability / regional block) or
  when you need a clean household exit IP for yt-dlp.
description_zh: >
  从 X（Twitter）和 YouTube 下载视频，必要时用住宅代理漂过 IP 封锁。当视频
  下载被拒（YouTube「确认你不是机器人」/ 区域限制 / 代理封 IP）或需要干净
  家用出口 IP 给 yt-dlp 用时，就调用本技能。
license: MIT
---

# VidDrift（技能 / Skill）

VidDrift 把一个跑通过的方法封装成命令：**X/Twitter 走 syndication 路线、YouTube
直连失败自动走住宅代理兜底、下完用 ffprobe 验证**。

VidDrift packages a proven recipe as a CLI: **X/Twitter via the syndication
route, YouTube direct-then-residential-proxy fallback, ffprobe verify**.

## 环境 / Requirements
- Python 3.9+、`yt-dlp`、`ffmpeg`/`ffprobe`（PATH 上）

## 用法 / Usage

```bash
# 下载到 ./downloads
python3 vid_drift.py '<URL>'

# YouTube 被机器人校验拦截时，用住宅代理兜底（代理只从环境/参数读，不入库）
export VIDDRIFT_PROXY='https://TOKEN.host:PORT'
python3 vid_drift.py 'https://youtu.be/ID'
# 或
python3 vid_drift.py --proxy 'https://TOKEN.host:PORT' 'https://youtu.be/ID'

# 下完再每秒抽一帧做快速核对
python3 vid_drift.py --frames 1 '<URL>' 
```

## 代理详细说明 / Residential proxy (details)
要拿/配/验住宅代理（以 URnetwork 为例 + 安全红线 + 常见坑），读 **`docs/proxy-usage.md`**。
For how to obtain / configure / verify a residential proxy (URnetwork example),
security rules and gotchas, read **`docs/proxy-usage.md`**.

## Agent 注意事项 / Notes for agents
- 平台由 URL 自动识别：`x.com/twitter.com/t.co` → syndication；`youtu.be/youtube` → 直连+代理兜底。
- 代理从 `VIDDRIFT_PROXY` 或 `--proxy` 读取；**项目内绝不应出现明文密钥**——从别处拷贝代理时，写进环境变量，不要写进代码/提交。
- 直连成功后绝不空跑代理；代理失败也要如实上报（部分检查仍是 IP 级拦截，代理也不一定能过）。
- 产物默认在 `downloads/`，可用 `-o` 覆盖；`ver` 输出（ffprobe）确认可播放后再交付。
- 别把用户的 Cookie/JWT/代理 URL 打印到日志或聊天里（项目已用 `.gitignore` 排除 `*.txt`、`secrets/`）。

## 接口 / Interface
```
python3 vid_drift.py [-o DIR] [-p PROXY] [-f FORMAT] [--no-verify] [--frames N] URL
```
- `-o, --out`      输出目录（默认 downloads）
- `-p, --proxy`    住宅 HTTPS 代理（YouTube 兜底）
- `-f, --format`   yt-dlp 格式选择器（默认 1080p mp4v+m4a）
- `--no-verify`    跳过 ffprobe
- `--frames N`     每秒抽 N 帧到 `downloads/frames/`