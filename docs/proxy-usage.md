# Residential Proxy · 住宅代理 — 详细说明

> 视频下载遇到 IP 封锁（YouTube「确认你不是机器人」、区域限制、403）时，住宅代理
> 是给 `yt-dlp` 换一个「像家用宽带」的出口。本文讲清楚：**怎么搞、怎么配、怎么验、
> 有什么红线**。
>
> English summary under each section.

---

## 1. 为什么要用 / Why a residential proxy

- 数据中心 / 云主机 / proot 这类出口 IP，YouTube、X、Reddit 等常直接判定为 bot。
- YouTube 会返回 *“Sign in to confirm you're not a bot.”*，连 `yt-dlp` 都拉不到格式。
- 住宅代理（真实家庭宽带出口）让请求看起来像普通用户，从而绕过这类校验。

> A flagged data-centre IP gets bot-blocked; a residential exit looks like a
> real household connection and drifts past it.

---

## 2. 怎么配给 VidDrift / How to configure it

VidDrift 运行时才读代理，**代码里永远不写死**。两种方式二选一：

```bash
# 方式一：环境变量（推荐）
export VIDDRIFT_PROXY='https://TOKEN.host.example:7173'

# 方式二：参数
./vid_drift.py --proxy 'https://TOKEN.host.example:7173' 'https://youtu.be/ID'
```

VidDrift 的逻辑：**先直连，被拒才走代理**；直连成功绝不空跑代理。

> Set it via `VIDDRIFT_PROXY` or `--proxy`; VidDrift uses the proxy only as a
> fallback after a direct attempt is refused.

---

## 3. 怎么拿到一个住宅代理 / Getting a proxy (URnetwork example)

下面以 **URnetwork (ur.io / BringYour)** 为例——它是公开的住宅代理服务，按官方公开
接口用。**整个流程不需要把任何密钥写进仓库**，auth code 是一次性、5 分钟有效的。

### 3.1 准备账号
- 到 https://ur.io 用真人身份注册/登录一个账号。
- 在控制台（`ur.io/app/account/settings`）生成一个 **auth code**（一次性）。

### 3.2 auth code → JWT（网络签发）
```bash
curl -s -X POST 'https://api.bringyour.com/auth/code-login' \
  -H 'Content-Type: application/json' \
  -d '{"auth_code": "<AUTH CODE>"}' \
  | python3 -c 'import sys,json;print(json.load(sys.stdin)["by_jwt"])'
```
把得到的 `by_jwt` 存进环境变量备用（别提交它）：
```bash
export URNETWORK_JWT='<JWT>'
```

### 3.3 找一个地区 / find a location
```bash
curl -s -X POST 'https://api.bringyour.com/network/find-provider-locations' \
  -H "Authorization: Bearer $URNETWORK_JWT" -H 'Content-Type: application/json' \
  -d '{"query": "Poland"}' \
  | python3 -m json.tool
```
找到国家级的 `location_id`（选 `location_type=="country"` 那行）。

### 3.4 建代理 / create a client & get the HTTPS proxy
```bash
curl -s -X POST 'https://api.bringyour.com/network/auth-client' \
  -H "Authorization: Bearer $URNETWORK_JWT" -H 'Content-Type: application/json' \
  -d '{"proxy_config":{"initial_device_state":{"location":{"connect_location_id":{"location_id":"<LOCATION_ID>"}}}}}' \
  | python3 -m json.tool
```
响应的 `proxy_config_result.https_proxy_url` 就是代理地址，例如
`https://<random-token>.fireside.bringyour.com:7167`。

### 3.5 交给 VidDrift
```bash
export VIDDRIFT_PROXY='https://<random-token>.fireside.bringyour.com:7167'
./vid_drift.py 'https://youtu.be/ID'
```

> URnetwork public flow: auth code → JWT → find a country → `/network/auth-client`
> → `https_proxy_url` → set `VIDDRIFT_PROXY`. Never commit the auth code/JWT/proxy
> URL; keep them in env vars. (Free tier: ≤5 active proxies.)

---

## 4. 用之前先验证出口 / Always verify the exit first

代理是会用掉的，也可能节点掉了。**用前必查一下出口长什么样**：

```bash
curl --proxy "$VIDDRIFT_PROXY" 'https://ipinfo.io/json'
# 应看到期望的国家/城市/org（比如 country=PL, Gliwice）
```

或者直接跑 VidDrift，它会先直连、必要时走代理并 `ffprobe` 校验。

> Proxies drift and drop; `curl --proxy $VIDDRIFT_PROXY https://ipinfo.io/json`
> confirms the exit country before you rely on it.

---

## 5. 安全红线 / Security rules

- **代理 URL 就是凭据**（内嵌鉴权令牌）：不要写进代码、commit、外发或贴进聊天。
- 只通过**环境变量 / 命令行参数**在运行时传。
- 本仓库 `.gitignore` 已排除 `*.txt`、`secrets/` 以兜底。
- 别把你的代理地址交给第三方服务或公开分享。
- 命中 IP 级拦截时，**住宅代理也不一定过**——如实判断，别造假成功。

> The proxy URL embeds auth — treat it as a secret. Runtime-only, never commit,
> never share. A residential proxy still may not beat an IP-level login ban.

---

## 6. 常见坑 / Gotchas

1. **https 代理报黄字 `To use an HTTPS proxy ... install requests or curl_cffi`**
   → 给运行 yt-dlp 的 Python 装一下：
   ```bash
   python3 -m pip install requests curl_cffi
   ```
2. **免费版 5 个活跃代理封顶** → 建新代理被拒时，先去控制台删一个不用再建。
3. **节点会掉 / 出口国家不对** → 用第 4 节先验，不行就重建同地区的代理。
4. **auth code 只用一次、5 分钟过期** → 过期/提示 invalid 就重生成一个，再来。
5. **SOCKS5 通常要 Pro** → 默认就用 HTTPS 代理；文档里的测试库大多支持 HTTPS。

> #1 HTTPS proxy needs `requests`/`curl_cffi`; #2 free tier caps at 5 active
> proxies; #3 nodes drop — verify first; #4 auth codes expire in 5 min; #5 prefer
> HTTPS proxy (SOCKS often Pro-only).

---

## 7. 参考资料 / References（公开）

- URnetwork Agent 说明：https://ur.io/agents.md （含公开 API、skill）
- Providence skill：https://github.com/urnetwork/skill
- VIDDRIFT_PROXY 本仓库的接入方式：见 `README.md` 与 `SKILL.md`