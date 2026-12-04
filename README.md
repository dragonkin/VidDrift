# VidDrift ｜ 漂过封锁把视频抽回家

> **English below — 下方是完整英文版。** · Pull videos home from **X (Twitter)** and
> **YouTube**, drifting past IP blocks.

VidDrift 是一个极简 CLI，把 `yt-dlp` 用「跑通过的诀窍」包起来，专治数据中心 / 云主机
IP 被 YouTube、X 之类的机器人校验拦下的情况。

VidDrift is a tiny CLI that wraps `yt-dlp` with the proven recipes for pulling
short-form video from flagged data-centre IPs.

- **X / Twitter** → 走公开 **syndication** 路线（`twitter:api=syndication`）：更轻、
  免登录、免 cookie。
  → pulled through the public **syndication** route: lighter, no login, no cookies.
- **YouTube** → 先**直连**；若被拒（*“Sign in to confirm you're not a bot.”*），自动改用
  **住宅 HTTPS 代理**重试（代理运行时从环境读取，绝不写进代码）。
  → tried **directly** first; if YouTube refuses, retries through a **residential
  HTTPS proxy** (read from the environment at runtime, never hard-coded).
- 每次下载后用 **`ffprobe` 校验**，可选**每秒抽一帧**做快速核对。
  → every download is **`ffprobe`-verified**, optionally with **1 frame/second** extraction.

---

## 依赖 / Requirements

- Python 3.9+
- [`yt-dlp`](https://github.com/yt-dlp/yt-dlp)
- [`ffmpeg` / `ffprobe`](https://ffmpeg.org/)（合并音视频也靠它）

```bash
# Debian/Ubuntu + yt-dlp
sudo apt-get install -y ffmpeg
python3 -m pip install -U yt-dlp
```

## 快速开始 / Quickstart

```bash
# 一键（会自动装 yt-dlp）
./download.sh '<视频URL>'

# 或直接
./vid_drift.py '<视频URL>'
```

产物在 `./downloads/`。 Output lands in `./downloads/`.

## 用法 / Usage

```bash
./vid_drift.py '<URL>'                                  # 下载
./vid_drift.py --frames 1 '<URL>'                       # + 每秒一帧到 downloads/frames/
./vid_drift.py -o /mnt/out '<URL>'                      # 指定输出目录
./vid_drift.py --help                                   # 全部选项
```

### 住宅代理兜底（YouTube 被机器人校验时）/ Residential-proxy fallback

代理从环境变量 `VIDDRIFT_PROXY` 或 `--proxy` 读取——**仓库/代码里永远没有密钥**：

```bash
# 方式一：环境变量
export VIDDRIFT_PROXY='https://TOKEN.host:7173'
./vid_drift.py 'https://youtu.be/ID'

# 方式二：参数
./vid_drift.py --proxy 'https://TOKEN.host:7173' 'https://youtu.be/ID'
```

> 📖 **代理的详细说明（怎么拿住宅代理、怎么配、用前怎么验证、安全红线、常见坑）见：
> [docs/proxy-usage.md](docs/proxy-usage.md)** — 涵盖以 URnetwork 为例的完整流程。
>
> Full residential-proxy guide (obtain → configure → verify → security → gotchas)
> lives in **`docs/proxy-usage.md`**.

### 选项 / Options

| Flag | Meaning / 含义 |
| --- | --- |
| `-o, --out DIR` | 输出目录（默认 `downloads`） |
| `-p, --proxy URL` | 住宅 HTTPS 代理（YouTube 兜底用） |
| `-f, --format SEL` | yt-dlp 格式选择器（默认 1080p mp4v+m4a） |
| `--no-verify` | 跳过 ffprobe 校验 |
| `--frames N` | 每秒抽 N 帧到 `downloads/frames/` |

## 给 AI Agent 用 / For AI agents

一个 agent（Claude Code、dsh-go、其它任何 Agent）克隆本仓库后：

```bash
git clone https://github.com/dragonkin/VidDrift
# 读 SKILL.md 或 AGENTS.md 即可知道怎么用，无需多余配置
./download.sh '<URL>'
```

仓库内包含了 agent 能自动发现的清单：

- **`SKILL.md`** — 带 `name`/`description` 前言的技能文件，各类 Agent 可直接加载
 （也含中文描述）。
- **`AGENTS.md`** — 给任何协作智能体的仓库级使用规则（含安全红线：不提交密钥、
  诚实交付、先直连再代理）。
- **`download.sh`** — 一键脚本：缺 `yt-dlp` 自动装，然后调主程序。

The repo ships agent-discoverable manifests (`SKILL.md`, `AGENTS.md`) and a
one-shot `download.sh`, so any AI can clone and use it with zero config.

## 自助搜索 / Self-search (YouTube)
不用贴链接，直接按关键词搜 YouTube（需住宅代理，因本机 IP 被标记）：

```bash
# 列出可下载的结果（编号/标题/时长/链接）
./vid_drift.py search "猫猫" -n 5 -p "$VIDDRIFT_PROXY"

# 直接下载第 3 条
./vid_drift.py search "猫猫" -n 5 -p "$VIDDRIFT_PROXY" --dl 3
```
- `-n N`：结果数（默认 10）；`-p/VIDDRIFT_PROXY`：住宅代理（搜索同样被 IP 封锁，必带）。
- **X/Twitter 自搜不支持**：X 无公开搜索 API，且此环境下搜索引擎（DDG 被墙、Bing 忽略 `site:` 运算符）拿不到 X 链接；X 仍按“贴链接 → 下载”使用。

## 工作机制 / How it works

```
X / Twitter ──► yt-dlp --extractor-args twitter:api=syndication
YouTube    ──► yt-dlp direct ──► (blocked?) ──► --proxy $VIDDRIFT_PROXY
                                                     └─► ffprobe verify
```

`vid_drift.py` 只调用 `yt-dlp` 和 `ffmpeg/ffprobe`，本身不搞网络魔法——它选“已知可行”
的路线并校验结果。这套配方来自真实使用：被标记的数据中心 IP 直连 YouTube 会触发
机器人校验，换住宅出口后就能过；X 的 syndication 公开接口更轻、公开视频免登录。

## 目录 / Files

| Path | Description / 说明 |
| --- | --- |
| `vid_drift.py` | 主程序（CLI） |
| `download.sh` | 一键下载脚本（自动装 yt-dlp） |
| `SKILL.md` | Agent 技能清单（可加载） |
| `AGENTS.md` | Agent 仓库使用规则 |
| `requirements.txt` | Python 依赖 |
| `LICENSE` | MIT |

## 许可 / License

[MIT](LICENSE) — 你自己用、改、发都行。Use it freely, fork it, share it.