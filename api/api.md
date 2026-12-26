# LogEarn Open API

LogEarn 作为专注筹码分析的交易平台，提供了动态筹码分析，实时资金流向指标，早期精选金狗信号等丰富专业功能， 大大的提升了行业用户交易的胜率。本 Open API 旨在帮助开发者和交易者更好地利用这些专业数据。将自己的 AI Agent 打造成最聪明的交易 Agent。

> 📡 **实时数据（WebSocket）**：如需订阅实时行情、实时全量信号、实时关注地址信号、实时K线数据或实时交易明细数据，请参阅 [ws_api.md](./ws_api.md)。

## 前置条件

- `LOGEARN_API_KEY`（必填）— LogEarn API Key（格式 `lk_xxxxxxxx`，**不是秘密**，可随时复制）。登录 https://logearn.com 「API」页创建；创建时浏览器会临时生成一对 P-256 密钥，需要账户已开启二次验证。
- `LOGEARN_API_SECRET`（账户读 / 交易才需要）— 创建时浏览器生成的 **ECDSA P-256 私钥（PKCS8 PEM）**，**只显示一次**，服务端不保存。丢失无法找回：到网页删除该 key 重新创建。
- `LOGEARN_API_PUBLIC_KEY`（必填）— 该 API Key 自己登记的公钥（公开值，不是秘密），网页「复制配置」一并给出；`X-Request-Id` 用它做 HMAC。
- `LOGEARN_CLIENT_ID`、`LOGEARN_ACCOUNT_ID`（仅交易需要）— 网页「复制配置」会一并给出。
- `LOGEARN_API_BASE`（可选）— 默认 `https://api.logearn.com/logearn`。

**Open API 的边界**：不能提现、不能加白名单、不能改安全设置、不能导出私钥；交易只作用于站内钱包。一个 key 对应一对密钥，不能换；要换就删除重建。权限可随时在网页修改（登录即可）。删除 key 需要二次验证，会立即失效并撤销对应的 TEE 证书。证书有效期 365 天，到期后不能交易（公开读 / 账户读不受影响）。用户若开启了「高级安全模式」，超过阈值的交易 API 无法完成（需要二次验证），请到网页操作。建议使用专用小额钱包；Secret 泄露请立刻到网页删除该 key。不要把 Secret 贴进聊天、截图或提交进代码仓库。

## 鉴权方式（三档）

**每个请求都必须带规范请求头**（缺失或不合法的请求会被拒绝）：

| 头 | 说明 |
|----|------|
| `X-Api-Key` | API Key（keyId） |
| `User-Agent` | 自定义，形如 `logearn-cli/2.0.0`、`LogearnBot/1.0`；**不能用 `python-requests`、`curl`、`okhttp`、`Go-http-client` 等库默认 UA**，自己写代码也要自定义 |
| `X-Client-Instance` | 本机固定的任意可见 ASCII 字符串（≤80，建议 16 位 hex，首次生成后持久化），参与 `X-Request-Id` 签名 |
| `X-Request-Id` | `v1.<毫秒时间戳13位>.<12位hex>.<16位签名hex>`，**每个请求换新的**。签名 = `HMAC-SHA256(签名公钥, "v1\|ts\|rand\|instance")` 的前 8 字节（hex）。签名密钥是该 API Key 登记的公钥，即配置里的 `LOGEARN_API_PUBLIC_KEY`（公开值，仅用于统一请求规范）。|
| `X-Signature` | **仅账户读与交易** |

按接口档位决定是否签名：

| 档 | 接口 | 额外要求 |
|----|------|----------|
| **公开读 data** | `get_all_signal` / `get_hot_list` / `get_token_info` / `get_token_signal` / `filter_signal` / `get_kline_list` / `get_follow_tx` / `get_native_price` / `get_callouts` | 无（只要 API Key + 规范请求头） |
| **账户读 account** | `get_coin_balance` / `get_wallet_positions` / `get_trade_logs` / `get_limit_orders` | `X-Signature` |
| **交易 trade** | `solana_swap` / `bsc_swap` / `limit_order` / `publish_callout` / `send_callout_effect`（后两者无需交易授权） | `X-Signature` + 交易授权：市价单 `params.teeAuth`（交易意图），限价买单 `params.teeOrderAuth`（LIMIT_BUY 授权） |

### X-Signature 签名规则

ECDSA P-256 + SHA-256，输出 **r‖s（各 32 字节，IEEE P-1363 / WebCrypto 原生格式）** 的 base64url，用 `LOGEARN_API_SECRET` 私钥签下面这段 UTF-8 文本：

```
logearn/openapi/req/v1\n
METHOD\n                      大写，如 POST
PATH\n                        去掉 context-path /logearn 后的路径，如 /open/api/v1/call/get_wallet_positions
CANONICAL_QUERY\n             query 的 key / value 各按 RFC3986 严格编码（仅 A-Za-z0-9-_.~ 保留），按 (编码后key, 编码后value) 升序，key=value 以 & 连接；无 query 为空串
hex(sha256(BODY))\n           请求体原始字节的 sha256 小写 hex；无 body 用 sha256("")
X-Request-Id\n
keyId                          即 X-Api-Key
```

- 账户读 / 交易另有 **±30 秒** 时间窗（以 `X-Request-Id` 里的毫秒时间戳为准）；`X-Request-Id` 本身 ±5 分钟且**同一个只能用一次**。
- ⚠️ 必须是 **r‖s**，不要用 DER：openssl 默认输出 DER，需要转换；Node 用 `crypto.sign(null/'sha256', msg, {key, dsaEncoding:'ieee-p1363'})`；浏览器 WebCrypto 原生即 r‖s。
- 签名的 body 必须与实际发送的字节完全一致（先序列化成字节串再签、再原样发送）。

**Python 示例（需要 `pip install cryptography`）**：

```python
import base64, hashlib, hmac, json, os, secrets, time, urllib.request
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, utils

BASE = os.environ.get("LOGEARN_API_BASE", "https://api.logearn.com/logearn")
KEY = os.environ["LOGEARN_API_KEY"]
SECRET = os.environ["LOGEARN_API_SECRET"].replace("\\n", "\n")
INSTANCE = "0011223344556677"        # 固定持久化
UA = "my-app/1.0"                    # 自定义 UA

CLIENT_KEY = os.environ["LOGEARN_API_PUBLIC_KEY"].lower().removeprefix("0x")   # 该 key 登记的公钥，网页「复制配置」给出
def client_key():
    return CLIENT_KEY

def request_id(pub):
    ts, rand = int(time.time() * 1000), secrets.token_hex(6)
    mac = hmac.new(pub.encode(), f"v1|{ts}|{rand}|{INSTANCE}".encode(), hashlib.sha256).digest()[:8].hex()
    return f"v1.{ts}.{rand}.{mac}"

def call(skill, body, signed=False):
    raw = json.dumps(body).encode()
    rid = request_id(client_key())
    headers = {"X-Api-Key": KEY, "User-Agent": UA, "X-Client-Instance": INSTANCE,
               "X-Request-Id": rid, "Content-Type": "application/json"}
    if signed:
        path = f"/open/api/v1/call/{skill}"
        msg = f"logearn/openapi/req/v1\nPOST\n{path}\n\n{hashlib.sha256(raw).hexdigest()}\n{rid}\n{KEY}"
        priv = serialization.load_pem_private_key(SECRET.encode(), password=None)
        r, s = utils.decode_dss_signature(priv.sign(msg.encode(), ec.ECDSA(hashes.SHA256())))
        headers["X-Signature"] = base64.urlsafe_b64encode(r.to_bytes(32, "big") + s.to_bytes(32, "big")).decode().rstrip("=")
    req = urllib.request.Request(f"{BASE}/open/api/v1/call/{skill}", data=raw, headers=headers, method="POST")
    return json.load(urllib.request.urlopen(req, timeout=8))

print(call("get_token_info", {"chain": [3], "params": {"base": "<token>"}}))      # 公开读
print(call("get_wallet_positions", {}, signed=True))                              # 账户读
```

**curl / shell 辅助函数**（bash + curl + openssl + xxd + python3；账户读的签名需要把 openssl 输出的 DER 转成 r‖s）：

保存为 `logearn.sh`，`source logearn.sh` 后，下文各 Skill 的示例就可以直接运行：

```bash
# LogEarn Open API 调用助手（bash + curl + openssl）。依赖环境变量：
#   LOGEARN_API_KEY、LOGEARN_API_PUBLIC_KEY（网页「复制配置」得到）；账户读 / 交易另需 LOGEARN_API_SECRET（PEM，PKCS8）
: "${LOGEARN_API_BASE:=https://api.logearn.com/logearn}"
: "${LOGEARN_INSTANCE:=$(printf '%s' "${HOSTNAME:-host}$USER" | openssl dgst -sha256 | awk '{print substr($NF,1,16)}')}"
LOGEARN_UA="my-app/1.0"                      # 自定义 name/version，不能用 curl 默认 UA

_logearn_request_id() {
  local ts rand mac
  ts=$(( $(date +%s) * 1000 )); rand=$(openssl rand -hex 6)
  mac=$(printf 'v1|%s|%s|%s' "$ts" "$rand" "$LOGEARN_INSTANCE" \
        | openssl dgst -sha256 -mac HMAC -macopt "key:${LOGEARN_API_PUBLIC_KEY#0x}" -binary | xxd -p -c 32 | cut -c1-16)
  printf 'v1.%s.%s.%s' "$ts" "$rand" "$mac"
}

# 用法：logearn_curl <skill> '<json body>' [signed]    signed = 账户读 / 交易
logearn_curl() {
  local skill="$1" body="${2:-{\}}" signed="${3:-}" rid path sig
  rid=$(_logearn_request_id); path="/open/api/v1/call/$skill"
  local args=(-sS -X POST "$LOGEARN_API_BASE$path" -H "Content-Type: application/json" -H "User-Agent: $LOGEARN_UA"
              -H "X-Api-Key: $LOGEARN_API_KEY" -H "X-Client-Instance: $LOGEARN_INSTANCE" -H "X-Request-Id: $rid" --data-binary "$body")
  if [ -n "$signed" ]; then
    local msg; msg=$(printf 'logearn/openapi/req/v1\nPOST\n%s\n\n%s\n%s\n%s' "$path" \
        "$(printf '%s' "$body" | openssl dgst -sha256 | awk '{print $NF}')" "$rid" "$LOGEARN_API_KEY")
    local keyfile; keyfile=$(mktemp); printf '%b' "$LOGEARN_API_SECRET" > "$keyfile"
    # openssl 输出 DER，需要转成 r‖s（各 32 字节）再 base64url
    sig=$(printf '%s' "$msg" | openssl dgst -sha256 -sign "$keyfile" | python3 -c '
import sys,base64
d=sys.stdin.buffer.read(); i=2+(d[1]&0x7f if d[1]&0x80 else 0)
rl=d[i+1]; r=d[i+2:i+2+rl]; s=d[i+2+rl+2:i+2+rl+2+d[i+2+rl+1]]
print(base64.urlsafe_b64encode(r.lstrip(b"\0").rjust(32,b"\0")+s.lstrip(b"\0").rjust(32,b"\0")).decode().rstrip("="))')
    rm -f "$keyfile"; args+=(-H "X-Signature: $sig")
  fi
  curl "${args[@]}"
}
```

> 下文的示例都调用 `logearn_curl <skill> '<json>' [signed]`：公开读不带 `signed`，账户读带 `signed`。**交易（`solana_swap` / `bsc_swap` / `limit_order`）还需要本地签名的交易意图 / 订单授权（`params.teeAuth` / `params.teeOrderAuth`），用 shell 手写不现实，请使用 CLI 或 `skills/src/api.py`（SDK）**；下文交易示例只用来说明请求体字段。

## 计费说明

- 大部分 API 不消耗 Credits，只有频率限制；部分高耗资源的 API 会有 Credits 调用限制，具体消耗情况参考下面表格
- **限速**：每个 API Key 独立限速，默认上限 **600 credits/min**, 若需要调高，联系客服 [@chickenbro_logearn](https://t.me/chickenbro_logearn)
- **充值**：0.5 SOL = 100,000 credits，最低充值 100,000 credits
- 所有 API Keys 共享所有的 Credits

## 链 ID

| 链 | ID |
|-------|----|
| Solana | `3` |
| BSC | `56` |

## API 参考文档

>
> 完整接口列表：
> - `POST /open/api/v1/call/{skillCode}` — 调用技能（含公开读 `get_native_price`）
> - `GET  /open/api/v1/quota` — 查询配额余额
> - `POST/PUT/GET/DELETE /open/api/v1/keys` — API Key 管理（仅网页登录态 + 二次验证，非 API Key 调用）
> - `GET  /web_cache/get_native_price` — **仅供网页使用**（受浏览器 UA 校验），脚本 / CLI 请改用 `call/get_native_price`

---

### Skill: `get_native_price` — Native 币行情价格（公开读档，`POST /open/api/v1/call/get_native_price`）

获取 SOL/BNB 最新 USD 价格。公开读档：只要 API Key + 规范请求头，不需要签名。返回结构为通用响应的 `data`。取价失败时请返回「价格不可用」，**不要使用写死的价格兜底**（CLI 已删除旧的 `SOL=86 / BNB=630` 回落）。

CLI 会自动在调用信号、热门榜单、Token 详情接口前将该价格缓存（10 分钟有效）用于市値 USD 计算，不需手动调用。

**请求参数**（JSON body）:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `chain` | `int` | 否 | 链 ID：3=SOL，56=BNB，1=ETH；不传则一次返回 sol+bnb |

**请求示例**:

```bash
# 只取 SOL 价格
logearn_curl get_native_price '{"chain":3}'

# 一次取 SOL + BNB
logearn_curl get_native_price '{}'
```

**返回（传 chain 时）**:

```json
{ "chain": 3, "symbol": "SOL", "price": "162.45" }
```

**返回（不传 chain 时）**:

```json
{ "sol": "162.45", "bnb": "598.22" }
```

> `price` 为字符串格式（避免浮点精度问题），单位 USD。

---

#### 技能列表（skillCode 枚举）

| skillCode | 名称 | 消耗            | 必填参数 |
|-----------|------|---------------|---------|
| `get_all_signal` | 查询24小时内所有【早期精选、 回撤反弹、休眠后苏醒、蓝筹共振】信号以及相关代币 | **15 credits** | — |
| `get_token_signal` | 查询某一个代币所有历史信号，包括【早期精选、 回撤反弹、休眠后苏醒、蓝筹共振】 | 10 credits    | `index_token_address`,`chain` |
| `filter_signal` | 多链 AI 信号搜索，支持按信号类型/时间区间/触发次数筛选 | **10 credits** | — |
| `get_follow_tx` | 查询关注的地址最新链上交易 | **10 credits** | — |
| `get_hot_list` | 查询五分钟/1小时热门代币榜单 | 5 credits     | — |
| `get_callouts` | 全平台喊单流（GMGN / Axiom / Pump / FOMO / X + LogEarn 自有喊单） | 5 credits     | — |
| `publish_callout` | 以本账户身份发布喊单 | **免费**（1次/s） | `chain`,`tokenCa`,`text`,`wallet`,`positionId` |
| `send_callout_effect` | 发送 K 线喊单特效（进入喊单流） | **免费**（1次/s）+ 特效 Credit | `chain`,`tokenCa`,`effectCode` |
| `get_kline_list` | 获取代币的历史K线数据| 5 credits     | `base`,`chain` |
| `get_token_info` | 查询代币详情，包括八大实时持仓指标  | 5 credits     | `params.base`, `chain` |
| `get_pool_list` | 指定代币的流动性池子列表 | 5 credits     | `tokenAddress` 或 `poolAddress` |
| `get_native_price` | Native 币（SOL / BNB）行情价 | 5 credits     | — |
| `get_coin_balance` | 查询所有交易账号余额 | **免费**（1次/s）| 无必填（`address` 可选，不传 = 账户下所有钱包） |
| `get_wallet_positions` | 所有交易账户仓位查询 | **免费**（1次/s）  | 无必填（`address` 可选，不传 = 账户下所有钱包） |
| `solana_swap` | Solana 交易 | **免费**（1次/s）  | `caller`、`eventType`、`action` |
| `bsc_swap` | BSC 交易 | **免费**（1次/s）  | `caller`、`eventType`、`action` |
| `limit_order` | 挂限价单 | **免费**（1次/s）  | `caller`、`tokenAddress`、`action` |
| `get_limit_orders` | 查询所有限价单 | **免费**（1次/s）  | 无必填（`address` 可选，不传 = 账户下所有钱包） |
| `get_trade_logs` | 查询所有交易明细 | **免费**（1次/s）  | 无必填（`address` 可选，不传 = 账户下所有钱包） |

---

### POST /open/api/v1/call/{skillCode}

技能调用核心接口。每次调用消耗对应的 **credit**（单价见上表，以线上 `api_skill.price_per_call` 为准），受 API Key 的 `credits_per_minute` 限速约束；**免费**技能不扣 credit，按每个 API Key 每个技能每 5 秒最多 5 次限流。

**鉴权**: 请求头 `X-Api-Key` + 规范请求头；账户读 / 交易另需 `X-Signature`（见上文「鉴权方式」）

**Path 参数**:

| 参数 | 说明 |
|------|------|
| `skillCode` | 技能标识，取值见上面技能列表 |

**通用响应结构**:

```json
{
  "code": 200,
  "msg": "success",
  "data": { }
}
```

**调用失败响应**:

```json
{
  "code": 500,
  "msg": "Credits per minute exceeded: 600 credits/min",
  "data": null
}
```


#### Skill: `get_all_signal` — 查询24小时内所有【早期精选、 回撤反弹、休眠后苏醒、蓝筹共振】信号以及相关代币

该技能返回 24 小时范围内所有【早期精选、 回撤反弹、休眠后苏醒、蓝筹共振】信号以及相关的代币，根据返回的结果，可以对信号或者代币进行各种筛选排序，如信号相关参数的筛选，如信号出现的顺序进行编排后筛选等。以便在早期就能筛选出潜力大的金狗。涵盖 Solana 和 BSC。

**请求参数**:

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `chain` | `string[]` | 否 | `["3","56"]` | 链 ID 列表（3=Solana，56=BSC） |

**请求示例**:

```bash
# 默认参数（Solana + BSC 全链信号）
logearn_curl get_all_signal '{}'
```

**响应结构**:

`data` 以链 ID 为 key 分组，每条为一个 [包含信号数据的 Token 对象](#token-信号对象-signal-token)。


```json
[ 
  { "...包含信号数据的 Token 对象, 见文末数据对象说明" },
  { "...包含信号数据的 Token 对象, 见文末数据对象说明" },
  { "...包含信号数据的 Token 对象, 见文末数据对象说明" },
  { "...包含信号数据的 Token 对象, 见文末数据对象说明" },  
]
```

---

#### Skill: `get_hot_list` — 查询【五分钟】/【1小时】热门代币榜单 

LogEarn 根据多因子聚合，对潜力热门金狗，或者正处于热门交易的金狗进行了热度指数的量化。该技能实时返回不同时间粒度的热门榜单

**请求参数**:

| 字段 | 类型 | 必填 | 默认值 | 说明                                         |
|------|------|------|--------|--------------------------------------------|
| `chain` | `string[]` | 否 | `["3","56"]` | 链 ID 列表                                    |
| `tokenGroupId` | `string` | 否 | `12` | 热门分组ID, 最近5分钟：12，最近1小时：13 |

**请求示例**:

```bash
# 指定分组
logearn_curl get_hot_list '{"chain":["3","56"],"tokenGroupId":12}'
```

**响应结构**:

```json
[ 
  { "...包含信号数据的 Token 对象, 见文末数据对象说明" },
  { "...包含信号数据的 Token 对象, 见文末数据对象说明" },
  { "...包含信号数据的 Token 对象, 见文末数据对象说明" },
  { "...包含信号数据的 Token 对象, 见文末数据对象说明" },  
]
```

---

#### Skill: `get_callouts` — 全平台喊单流

与 LogEarn 网页「喊单」信息流同一数据源：外部平台（GMGN / Axiom / Pump / FOMO / X）的喊单原样展示；LogEarn 自有喊单（`platform = "logearn"`）额外带 `own` 字段 = 喊单人资料 + 关联仓位的实时盈亏 + 互动数。每次最多返回 200 条，按 `sort_field` 排序，用 `cursor` 翻页。

**请求参数**（全部可选，空值不过滤）:

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `chain` | `string` | `sol,solana,bsc,bnb,eth,ethereum,base` | 链名逗号串（喊单表存的是链名，不是数字 ID） |
| `platform` | `string` | — | 平台逗号串：`logearn,gmgn,axiom,pump,fomo,twitter` |
| `token` | `string` | — | 只看某个代币（CA 精确匹配） |
| `tokens` | `string` | — | 代币 CA 白名单，逗号分隔 |
| `holding` | `string` | — | `true` 仍持仓 / `false` 已清仓 |
| `kind` | `string` | — | 喊单类型：`callout` 普通 / `declaration` 付费宣言 / `effect` 喊单特效 |
| `min_mcap` / `max_mcap` | `number` | — | 喊单市值区间（USD） |
| `min_balance_usd` / `max_balance_usd` | `number` | — | 喊单人持仓价值区间（USD） |
| `min_pnl_usd` / `max_pnl_usd` | `number` | — | 盈亏区间（USD） |
| `min_pnl_pct` / `max_pnl_pct` | `number` | — | 收益率区间（%） |
| `min_followers` / `max_followers` | `number` | — | 喊单人粉丝数区间 |
| `min_age_minutes` / `max_age_minutes` | `number` | — | 喊单距今分钟数区间 |
| `min_text_len` / `max_text_len` | `number` | — | 正文长度区间 |
| `sort_field` | `string` | `id` | `id`（最新）/ `call_mcap` / `balance_usd` / `caller_followers` / `pnl_usd` / `pnl` |
| `sort_direction` | `string` | `desc` | `asc` / `desc` |
| `cursor` | `string` | — | 翻页：传上一页最后一条的 `id`，返回 `id < cursor` 的数据 |

**请求示例**:

```bash
# 最新 200 条全平台喊单
logearn_curl get_callouts '{}'

# 只看 Solana 上 LogEarn 自有、仍持仓的喊单
logearn_curl get_callouts '{"chain":"sol,solana","platform":"logearn","holding":"true"}'

# 某个代币的全部喊单
logearn_curl get_callouts '{"token":"Hs78KxVJhxVrk6E5YasrLgj5HqQckEscRdUERnzmpump"}'
```

**响应结构**（按 `chain` 参数分桶，合并各桶即可）:

```json
{
  "sol,solana,bsc,bnb,eth,ethereum,base": [
    {
      "id": 123456,
      "platform": "gmgn",
      "chain": "sol",
      "token_ca": "Hs78...pump",
      "token_symbol": "XXX",
      "caller_handle": "someone",
      "caller_followers": 1200,
      "text_raw": "喊单正文",
      "call_mcap": 85000,
      "pnl": 120.5,
      "pnl_usd": 340.2,
      "balance_usd": 560,
      "called_at": 1734567890,
      "own": null
    },
    {
      "id": 123457,
      "platform": "logearn",
      "own": {
        "id": "88",
        "callerId": "12",
        "identity": { "username": "quietfalcon42", "displayName": "Quiet Falcon", "avatar": null, "wallet": "3w2T..." },
        "text": "喊单正文",
        "positionId": "37584974",
        "state": "open",
        "position": { "holdUsd": 520.1, "pnlUsd": 130.4, "returnRate": 0.33, "maxReturn": 1.8, "mcapUsd": 92000 },
        "stat": { "pv": 1024, "likes": 12, "comments": 3 }
      }
    }
  ]
}
```

- 外部平台喊单：字段为采集到的原样数据，`own = null`。
- LogEarn 自有喊单：以 `own` 为准（持仓 / 盈亏 / 最高收益都是该喊单关联仓位的实时值；`returnRate`、`maxReturn` 为小数，`maxReturn = (最高价 − 均价) / 均价`）。被喊单人隐藏的喊单不会返回。
- 实时推送见 WebSocket topic `logearn_callouts`（`ws_api.md`）。

#### Skill: `publish_callout` — 发布喊单（交易档，需 `X-Signature`，免费）

以本账户身份发布一条喊单，与官网发布框同一套后端校验（持仓门槛 / 每分钟频控 / 钱包须属于本账户 / 仓位与链、钱包、代币一致且未平仓）。不支持同步到 Pump / X（那由浏览器扩展完成）。免费技能，按每个 API Key 每个技能每 5 秒最多 5 次限流。

**请求参数**:

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `chain` | `string` | **必填** | — | 链名：`sol` / `bsc` / `base` / `eth` |
| `tokenCa` | `string` | **必填** | — | 代币合约地址 |
| `text` | `string` | **必填** | — | 喊单正文 |
| `wallet` | `string` | **必填** | — | 本账户钱包地址 |
| `positionId` | `integer` | 门槛开启时必填 | — | `get_wallet_positions` 返回的仓位 id |
| `images` | `string[]` | 否 | `[]` | 图片 URL 数组 |
| `hide` | `object` | 否 | — | 隐藏仓位信息：`{"amount":bool,"quantity":bool,"wallet":bool,"return":bool}` |
| `tokenSymbol` / `tokenName` / `tokenLogo` | `string` | 否 | — | 代币展示信息 |

**请求示例**:

```bash
logearn_curl publish_callout '{"chain":"sol","tokenCa":"Hs78KxVJhxVrk6E5YasrLgj5HqQckEscRdUERnzmpump","text":"筹码峰突破，看 2x","wallet":"Ax2dHBwWJ2DBoe2z5gjjeuGQuyqvnyzDCZXyc3FMSPBY","positionId":123456}' signed
```

**响应结构**: 成功返回自有喊单视图（同 `get_callouts` 行里的 `own`）。业务拒绝返回：

```json
{ "code": 4001, "msg": "callout_rejected", "data": { "reasons": ["hold_insufficient"] } }
```

| 原因码 | 说明 |
|--------|------|
| `no_wallet` | 钱包不属于本账户 |
| `position_required` / `position_invalid` | 缺仓位 / 仓位与链、钱包、代币不一致或已平仓 |
| `hold_insufficient` / `hold_unverifiable` | 持仓价值低于门槛 / 无法核实持仓 |
| `already_called` | 该代币已喊过单 |
| `text_empty` / `text_too_long` | 正文为空 / 超长 |
| `too_many_images` / `image_invalid` | 图片过多 / 图片链接不合法 |
| `token_not_ready` | 代币信息未就绪 |
| `rate_limited` | 超过每分钟发布频控 |

---

#### Skill: `send_callout_effect` — 发送喊单特效（交易档，需 `X-Signature`，免费 + 特效 Credit）

K 线打赏特效（像直播间送礼物），不需要持仓。**扣费与官网完全一致**：技能调用本身免费、不按 API 单价扣（每个 API Key 每个技能每 5 秒最多 5 次），只按「特效单价 × `count`」扣 **Credit**（与 API 调用同一个 Credit 余额，即网页上的 AI 积分）。特效会作为 `kind = "effect"` 的喊单进入喊单流：同一账户同一代币 5 分钟内的多次特效合并为一条（只累加 `effectCount`，不再推送新消息）。

**请求参数**:

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `chain` | `string` | **必填** | — | 链名：`sol` / `bsc` / `base` / `eth` |
| `tokenCa` | `string` | **必填** | — | 代币合约地址 |
| `effectCode` | `string` | **必填** | — | 特效代码，见下表 |
| `count` | `integer` | 否 | `1` | 连击数 1~20 |
| `params` | `object` | 部分特效必填 | — | `tweet`：`{"text":"≤40 字"}`；`countdown`：`{"dir":"up"\|"down"}` |
| `tokenSymbol` / `tokenName` / `tokenLogo` | `string` | 否 | — | 代币展示信息 |

**特效与价格**（Credit / 次，以线上 `callout_effect` 表为准）:

| `effectCode` | 价格 | `effectCode` | 价格 |
|------|------|------|------|
| `rocket` | 10 | `shock` | 10 |
| `pump` | 10 | `ngu` | 10 |
| `hammer` | 10 | `tweet` | 10 |
| `countdown` | 50 | `stampede` | 100 |

**请求示例**:

```bash
logearn_curl send_callout_effect '{"chain":"sol","tokenCa":"Hs78KxVJhxVrk6E5YasrLgj5HqQckEscRdUERnzmpump","effectCode":"rocket","count":3}' signed
```

**响应结构**: 成功返回 `{"price": 单价, "credits": 扣费后的 Credit 余额}`；业务拒绝同 `publish_callout` 结构（`code 4001`），原因码：`effect_invalid`（特效不存在或已下线）/ `params_invalid`（tweet / countdown 参数不合法）/ `insufficient_credits`（Credit 不足）。

---

#### Skill: `get_token_info` — 查询代币详情，包括八大实时持仓指标 

除了查询代币的一些基本信息以外，查询结果还包含，八大实时持仓指标。 通过这些持仓分布，能非常方便的排查当前代币是不是高风险。这些实时持仓指标他们分别是：

| 字段 | 说明 |
|------|------|
| `smart_volume` | 聪明钱地址持仓占比 |
| `whale_volume` | 巨鲸地址持仓占比 |
| `new_volume` | 新地址持仓占比 |
| `old_volume` | 老地址持仓占比 |
| `frequent_volume` | 高频交易地址持仓占比 |
| `amm_volume` | AMM 做市商地址持仓占比 |
| `exchange_volume` | 交易所地址持仓占比 |
| `scam_volume` | 诈骗地址持仓占比 |
| `shit_volume` | 垃圾地址持仓占比 |

**请求参数**:

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `chain` | `integer[]` |  **必填** |- | Solana: 3, BSC: 56 |
| `params.base` | `string` | **必填** | — | Token 合约地址 |

**请求示例**:

```bash
# 查询 Solana Token 详情
logearn_curl get_token_info '{"chain":[3],"params":{"base":"DSSXu6XbYDgWnjMVzagcVF9QpVWXY2H9iexAc4mpump"}}'
```

**响应结构**:

```json
  { "...包含信号数据的 Token 对象, 见文末数据对象说明" },  
```

---

#### Skill: `get_token_signal` — 查询某一个代币所有历史信号，包括【早期精选、 回撤反弹、休眠后苏醒、蓝筹共振】

本技能查询代币所有历史信号。方便我们做历史回测。比如当我们收到苏醒信号时，我们可以查看一下该代币的历史苏醒信号，结合起来判断，本次苏醒信号是否有交易价值。

**请求参数**:

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `index_token_address` | `string` | **必填** | — | Token 合约地址 |
| `chain` | `string` | **必填**  | -- | 链 ID：`"3"`=Solana，`"56"`=BSC |


**请求示例**:

```bash
# 查询某 Token 的所有历史 AI 信号，指定链（SOLANA）
logearn_curl get_token_signal '{"index_token_address":"FDBjQdN4Uf8rsJfn9eNRbmNjaQktCdqJ63Ptijfdpump","chain":"3"}'
```

**响应结构**:

```json
  { "...包含信号数据的 Token 对象, 见文末数据对象说明" },  
```

---

#### Skill: `filter_signal` — AI信号搜索

多链 AI 信号搜索，支持按信号类型（鲸鱼/K线/15秒/5分钟）过滤，可分页查询历史信号。

**请求参数**:

| 字段                         | 类型         | 必填 | 默认值 | 说明                                      |
|----------------------------|------------|------|--------|-----------------------------------------|
| `chain`                    | `string[]` | 否 | `["3"]` | 链 ID 列表（3=Solana，56=BSC）                |
| `params`                   | `object`   | 否 | `{}` | 查询参数                                    |
| `params.signal_type`       | `string`   | 否 | `"whale"` | 信号类型：`s15` / `s300` / `kline` / `whale` |
| `params.signal_begin_time` | `long`     | 否 | — | 信号开始时间（Unix 秒），最早180天前。⚠️ 实测未传时服务端返回 `data=null`，建议总是显式传入 |
| `params.signal_end_time`   | `long`     | 否 | — | 信号结束时间（Unix 秒），闭区间                      |
| `params.min_signal_count`  | `int`      | 否 | — | 大于等于min_signal_count                    |
| `params.max_signal_count`  | `int`      | 否 | — | 小于等于max_signal_count                    |
| `params.page_num`          | `integer`  | 否 | `0` | 页码（从 0 开始）                              |
| `params.page_size`         | `integer`  | 否 | `500` | 每页条数（最大 500）                            |

**signal_type 可选值**:

| 值 | 说明 |
|----|------|
| `s15` | 精选信号 |
| `s300` | 苏醒信号 |
| `kline` | 回撤反弹信号 |
| `whale` | 蓝筹顶级赢家共振 |

**请求示例**:

```bash
# 默认参数（查询鲸鱼信号）
logearn_curl filter_signal '{}'

# 查询K线信号，指定时间范围和分页
logearn_curl filter_signal '{
    "chain": ["3"],
    "params": {
      "signal_type": "kline",
      "signal_begin_time": 1718380800,
      "page_num": 0,
      "page_size": 100
    }
  }'

# 多链查询15秒级信号
logearn_curl filter_signal '{
    "chain": ["3", "56"],
    "params": {
      "signal_type": "s15",
      "page_size": 200
    }
  }'
```

**响应结构**:

```json
  { "...包含信号数据的 Token 对象, 见文末数据对象说明" },  
```

---

#### Skill: `get_follow_tx` — 查询关注地址交易明细

查询**关注的地址**的最新链上交易明细。

> 账户由 API Key 自动识别，**不需要也不支持传用户 ID**。要实时推送请用 WebSocket `/notification_stream/${uid}`，其中 `uid` 必须是 `acc_` 开头的账户 UID，不能用数字 ID，见 [ws_api.md](./ws_api.md)。

**请求参数**:

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `chain` | `string[]` | 否 | `["3"]` | 链 ID 列表（`"3"`=Solana，`"56"`=BSC），支持多链合并 |
| `params.is_public` | `string` | 否 | — | `"1"` = 查官方精选聪明钱榜单的交易；不传 = 查自己关注的地址 |


**请求示例**:

```bash
# 1) 查询当前账号自己关注的聪明錢最新 Solana 交易
logearn_curl get_follow_tx '{}'

# 2) 查询官方公共关注榜单（多链合并）
logearn_curl get_follow_tx '{
    "chain": ["3","56"],
    "params": { "is_public": "1" }
  }'
```

**响应结构**:

```json
  { "...包含信号数据的 Token 对象, 见文末数据对象说明" },  
```


#### Skill: `get_pool_list` — 查询代币的流动性池子列表

按代币地址查它所有的流动性池子，或按池子地址查单个池子（二选一，`tokenAddress` 优先）。

**请求参数**:

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `tokenAddress` | `string` | 二选一 | — | 代币合约地址，返回该代币的全部池子 |
| `poolAddress` | `string` | 二选一 | — | 池子地址，返回该池子 |

**请求示例**:

```bash
logearn_curl get_pool_list '{"tokenAddress":"FDBjQdN4Uf8rsJfn9eNRbmNjaQktCdqJ63Ptijfdpump"}'
```

**响应结构**:

```json
{ "pools": [ { "...池子维度信息（池子地址、协议、两种币、流动性等）" } ] }
```

---

#### Skill: `get_kline_list` — 获取代币的历史K线数据

获取代币 K线（蜡烛图）数据，支持多周期。`base` 为必填。如果要翻页，使用 `endTime` 作为游标向前翻页即可

**请求参数**:

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `chain` | `string` |  **必填** | — | 链 ID（字符串） |
| `base` | `string` | **必填** | — | Token 合约地址 |
| `intervalTime` | `integer` | 否 | `900` | K线周期（秒）：60/300/900/3600/86400 |
| `endTime` | `long` | 否 | 当前时间戳 | 结束时间（Unix 秒） |
| `pageSize` | `integer` | 否 | `96` | 返回条数（建议不超过 200） |

**intervalTime 常用取值**:

| 值 | 周期 |
|----|------|
| `60` | 1分钟 |
| `300` | 5分钟 |
| `900` | 15分钟 |
| `3600` | 1小时 |
| `86400` | 1天 |

**请求示例**:

```bash
# 最近96根15分钟K线（默认）
logearn_curl get_kline_list '{"base":"7c5gm5fqvQuyteJ9G4pFaubqRVHuegsFXtfHJXBBpump", "chain": "3"}'

# 自定义周期和时间范围
logearn_curl get_kline_list '{"chain":"3","base":"7c5gm5fqvQuyteJ9G4pFaubqRVHuegsFXtfHJXBBpump","intervalTime":900,"endTime":1775883812,"pageSize":96}'
```

**响应结构**:

```json
{
  "code": 200,
  "data": {
    "body": [
      {
        "time": 1775883000,
        "open": "0.001234",
        "openU": "0.001234",
        "high": "0.001300",
        "highU": "0.001300",
        "low": "0.001200",
        "lowU": "0.001200",
        "close": "0.001280",
        "closeU": "0.001280",
        "volume": "98765",
        "volumeU": "98765"
      }
    ]
  }
}
```
带 **U** 结尾字段，表示以当时的U计价的价格，否则表示的时候以对应链的 Native Token 计价的价格。



---

#### Skill: `get_coin_balance` — 查询所有交易账号余额

查询当前登录账户在 Solana 或 BSC 链上对应的原生币余额（SOL / BNB）。直接读取链上 RPC，实时返回。默认返回全链账户地址余额，如果指定了 address 和 chain，则只返回指定地址的余额。

**请求参数**:

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `address` | `string` | 否 | — | 钱包地址（Solana Base58 或 EVM 0x...） |
| `chain` | `integer` | 否 | — | 链 ID：3=Solana，56=BSC |

**请求示例**:

```bash
# Solana 账号 SOL 余额
logearn_curl get_coin_balance '{"address":"Ax2dHBwWJ2DBoe2z5gjjeuGQuyqvnyzDCZXyc3FMSPBY"}' signed

# BSC 账号 BNB 余额
logearn_curl get_coin_balance '{"address":"0xed2eebf5929f9230a48dfbae0ca085e7a1425e6f","chain":56}' signed
```

**响应结构**:

```json
{
  "code": 200,
  "data": {
    "address": "Ax2dHBwWJ2DBoe2z5gjjeuGQuyqvnyzDCZXyc3FMSPBY",
    "chain": 3,
    "symbol": "SOL",
    "balance": "1.234567890",
    "balanceRaw": "1234567890"
  }
}
```

> `balance` 为人类可读格式（SOL/BNB 单位）；`balanceRaw` 为原始单位（lamports / wei）。


---

#### Skill: `get_wallet_positions` — 所有交易账户仓位查询

查询当前持仓的代币列表，支持多地址、分页、排序。默认返回所有钱包的仓位情况，如果指定了 address，则只返回指定地址的仓位情况。
**请求参数**:

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `address` | `string` | 否 | — | 钱包地址，多地址用英文逗号分隔（支持 Solana / EVM 混合） |
| `chain` | `integer` | 否 | — | 链 ID：3=Solana，56=BSC |
| `page_size` | `integer` | 否 | `20` | 每页条数 |
| `page_num` | `integer` | 否 | `0` | 页码（从 0 开始） |
| `sort_direction` | `string` | 否 | `desc` | 排序方向：`asc` / `desc`（按开仓时间） |
| `hold_amount` | `integer` | 否 | — | `1` = 只看仍有持仓的，`0` = 只看已清仓的；不传 = 全部 |
| `index_token_address` | `string` | 否 | — | 只看某个代币的仓位 |
| `strategy_id` | `integer` | 否 | — | 只看某个跟单策略产生的仓位 |
| `copied_address` | `string` | 否 | — | 只看跟单某个地址产生的仓位 |

**请求示例**:

```bash
# 查询单地址持仓（默认参数）
logearn_curl get_wallet_positions '{"address":"Ax2dHBwWJ2DBoe2z5gjjeuGQuyqvnyzDCZXyc3FMSPBY"}' signed

# 多链多地址 + 分页
logearn_curl get_wallet_positions '{
    "address": "Ax2dHBwWJ2DBoe2z5gjjeuGQuyqvnyzDCZXyc3FMSPBY,0xed2eebf5929f9230a48dfbae0ca085e7a1425e6f",
    "page_size": 20,
    "page_num": 0,
    "sort_direction": "desc",
    "hold_amount": 1
  }' signed
```

**响应结构**:

```json
[
  {
    "avg_price": 6.386222241764064,
    "chain": 3,
    "copied_address": "0x0",
    "copyer_address": "Ax2dHBwWJ2DBoe2z5gjjeuGQuyqvnyzDCZXyc3FMSPBY",
    "created_time": "2026-04-12 02:55:08",
    "decimals": 9,
    "hold_amount": 0.001842201,
    "hold_cost_coin": 0.011764705,
    "id": 19119140,
    "is_trigger_entrust_stop_profit1": 0,
    "is_trigger_entrust_stop_profit2": 0,
    "is_trigger_entrust_stop_profit3": 0,
    "key": "Ax2dHBwWJ2DBoe2z5gjjeuGQuyqvnyzDCZXyc3FMSPBY-0x0-PreLWGkkeqG1s4HEfFZSy9moCrJ7btsHuUtfcCeoRua-3-1775933706",
    "last_order_time": "1775933706",
    "last_price": 6.771265886540085,
    "last_swap_type": "buy",
    "max_price": 6.846866140340169,
    "open_position_time": 1775933706,
    "position_user_updated": 1,
    "quote_address": null,
    "realized_cost": 0.0,
    "realized_pnl": 0.0,
    "realized_return": 0.0,
    // 条件止盈相关
    "entrust_condition_stop_profit1": 50.0,
    "entrust_condition_stop_profit2": 0.0,
    "entrust_condition_stop_profit3": 0.0,
    "entrust_stop_profit1": 5.0,
    "entrust_stop_profit1_percent": 100.0,
    "entrust_stop_profit2": 0.0,
    "entrust_stop_profit2_percent": 0.0,
    "entrust_stop_profit3": 0.0,
    "entrust_stop_profit3_percent": 0.0,
    // 移动止盈止损
    "withdraw_condition_stop_loss1": 0.0,
    "withdraw_condition_stop_loss2": 0.0,
    "withdraw_condition_stop_loss3": 0.0,
    "withdraw_stop_loss1": 0.0,
    "withdraw_stop_loss1_percent": 0.0,
    "withdraw_stop_loss2": 0.0,
    "withdraw_stop_loss2_percent": 0.0,
    "withdraw_stop_loss3": 0.0,
    "withdraw_stop_loss3_percent": 0.0,
    "withdraw_stop_loss_number": 0,
    // 分批止损    
    "stop_loss1": 0.0,
    "stop_loss1_percent": 0.0,
    "stop_loss2": 0.0,
    "stop_loss2_percent": 0.0,
    "stop_loss3": 0.0,
    "stop_loss3_percent": 0.0,
    "stop_loss_number": 0,
    // 分批止盈  
    "stop_profit1": 100.0,
    "stop_profit1_percent": 50.0,
    "stop_profit2": 0.0,
    "stop_profit2_percent": 0.0,
    "stop_profit3": 0.0,
    "stop_profit3_percent": 0.0,
    "stop_profit4": 0.0,
    "stop_profit4_percent": 0.0,
    "stop_profit5": 0.0,
    "stop_profit5_percent": 0.0,
    "stop_profit_number": 0,
    "symbol": "KALSHI",
    "token_address": "PreLWGkkeqG1s4HEfFZSy9moCrJ7btsHuUtfcCeoRua",
    "total_cost_coin": 0.011764705,
    "total_pnl": 0.0007093277874500314,
    "total_receive_coin": 0.0,
    "total_record": 3,
    "total_return": 0.060292866455217656,
    "total_supply": "1311999515466",
    "total_volume": "1842201",
    "unrelized_pnl": 0.0007093277874500311,
    "unrelized_return_rate": "0.06029286645521762994",
    "updated_time": "2026-04-19 22:36:41",
  }  
]
```

---

#### Skill: `get_limit_orders` — 查询所有限价单

查询指定钱包地址的限价单列表，支持按状态筛选。默认返回所有钱包的限价单，如果指定了 address 和 chain，则只返回指定地址的限价单。

**请求参数**:

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `address` | `string` | 否 | — | 钱包地址，多地址用英文逗号分隔 |
| `chain` | `integer` | 否 | — | 链 ID：3=Solana，56=BSC |
| `status` | `integer` | 否 | — | 订单状态：-1=已取消，0=未执行，1=已执行，2=已过期；不传 = 全部 |
| `base` | `string` | 否 | — | 只看某个代币（代币地址）的限价单 |
| `page_size` | `integer` | 否 | `100` | 每页条数 |
| `page_num` | `integer` | 否 | `0` | 页码（从 0 开始） |

**请求示例**:

```bash
# 查询待执行的限价单（默认 status=1）
logearn_curl get_limit_orders '{"address":"Ax2dHBwWJ2DBoe2z5gjjeuGQuyqvnyzDCZXyc3FMSPBY,0xed2eebf5929f9230a48dfbae0ca085e7a1425e6f"}' signed

# 查询已取消的订单
logearn_curl get_limit_orders '{"address":"Ax2dHBwWJ2DBoe2z5gjjeuGQuyqvnyzDCZXyc3FMSPBY","status":-1,"page_size":50}' signed
```

**响应结构**:

```json
{
  "code": 200,
  "data": {
    "rows": [
      {
        "id": 12345,
        "caller": "Ax2dHBwWJ2DBoe2z5gjjeuGQuyqvnyzDCZXyc3FMSPBY",
        "tokenAddress": "FDBjQdN4Uf8rsJfn9eNRbmNjaQktCdqJ63Ptijfdpump",
        "eventType": 1,
        "limitNumber": 0.00013789,
        "status": 1,
        "expiredAt": 1807445030,
        "chain": 3
      }
    ],
    "total": 3
  }
}
```

---

#### Skill: `get_trade_logs` — 查询所有交易明细

查询指定钱包的链上交易流水（买卖记录），支持 Solana 和 BSC 。默认返回所有钱包的交易明细，如果指定了 address 和 chain，则只返回指定地址的交易明细。

**请求参数**:

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `address` | `string` | 否  | — | 钱包地址，多地址用英文逗号分隔（Solana / EVM 可混合） |
| `chain` | `string` | 否 | - | 链 ID：`"3"`=Solana，`"56"`=BSC（`protocol` 由服务端自动推导） |
| `index_token_address` | `string` | 否 | — | 只看某个代币的交易 |
| `begin_time` / `end_time` | `integer` | 否 | — | 时间范围（Unix 秒） |
| `trade_type` | `string` | 否 | — | 交易类型过滤，逗号分隔多值，原样透传 |
| `status` | `string` | 否 | — | 交易状态过滤，逗号分隔多值，原样透传 |
| `page_size` | `integer` | 否 | `100` | 每页条数 |
| `page_num` | `integer` | 否 | `0` | 页码（从 0 开始） |

**请求示例**:

```bash
# 查询 Solana 钱包交易明细（默认参数）
logearn_curl get_trade_logs '{"address":"Ax2dHBwWJ2DBoe2z5gjjeuGQuyqvnyzDCZXyc3FMSPBY"}' signed

# 多地址查询（Solana + BSC 钱包交易合并）
logearn_curl get_trade_logs '{
    "address": "Ax2dHBwWJ2DBoe2z5gjjeuGQuyqvnyzDCZXyc3FMSPBY",
    "chain": "3",
    "page_size": 100,
    "page_num": 0
  }' signed

# 查询 BSC 钱包交易明细（protocol 由 chain 自动推导，无需传入）
logearn_curl get_trade_logs '{
    "address": "0xed2eebf5929f9230a48dfbae0ca085e7a1425e6f",
    "chain": "56"
  }' signed
```

**响应结构**:

```json
{
  "code": 200,
  "data": {
    "rows": [
      {
        "tx_hash": "5x3kL...",
        "caller": "Ax2dHBwWJ2DBoe2z5gjjeuGQuyqvnyzDCZXyc3FMSPBY",
        "token_address": "xxx...pump",
        "symbol": "TOKEN",
        "event_type": "buy",
        "amount_in": "11904761",
        "amount_out": "98765432",
        "price_usd": "0.00123",
        "created_time": 1775909030,
        "chain": 3
      }
    ],
    "total": 256
  }
}
```

---

#### Skill: `solana_swap` / `bsc_swap` — 链上交易

两个 Skill 逻辑完全相同，**唯一区别是路由协议**：
- `solana_swap`：`protocol=swap`，`chainId=3`，`caller` 为 Solana Base58 地址
- `bsc_swap`：`protocol=pancake`，`chainId=56`，`caller` 为 EVM `0x...` 地址

以上路由字段由服务端自动补充，无需手动传入。

**交易授权（必填）**：交易必须携带 `params.teeAuth = {clientId, intent, intentSignature}`——用 `LOGEARN_API_SECRET` **本地签名**的交易意图（TradeIntent v2），由 TEE 独立校验，后端被攻破也伪造不了：

- `clientId` 必须等于该 API Key 登记的设备（`LOGEARN_CLIENT_ID`，`br-` + 24 位小写 hex）。
- `intent`：`{v:2, kind:"TRADE", account_id, client_id, chain_id, wallet, token_in, token_out, amount_in, amount_usd, min_amount_out, ts, expires_at(=ts+600), nonce, chain_family?("solana")}`；EVM 地址小写，Solana base58 原样；`min_amount_out`（`token_out` 最少获得量，最小单位整数，必须 >0）由**调用方按报价与滑点自行算好**，TEE 会完整解码交易并校验，不信任这里。
- `intentSignature` = 对 `"logearn/tee/trade-intent/v1|" + canonical_json(intent)` 做 ECDSA P-256 / SHA-256，输出 r‖s 的**标准 base64**。`canonical_json`：键按 ASCII 升序、无空白、仅安全整数（大数用十进制字符串）。
- 意图 10 分钟有效。若账户开启了「高级安全模式」且金额超阈值，API 无法提供二次验证，会被拒绝，请到网页操作。
- CLI 的 `log-swap-solana` / `log-swap-bsc` 已自动完成：**只给 CA 和金额即可**。
- **`min_amount_out` 的计算**：先调公开读 `get_token_info` 取代币的 `main_pool`（`mcp` 为 USD 市值，`last_price` 为原生币计价）、`total_supply`（未归一化的原始值）、`decimals`，再调 `get_native_price` 取原生币价格，按下面公式算：
  - 归一化总量 = `total_supply / 10^代币精度`；单价（USD）= `main_pool.mcp / 归一化总量`；没有 `mcp` 时用 `last_price × 10^(代币精度 − 原生币精度) × 原生币价`
  - 买入：预期获得量 = `amountIn / 10^原生币精度 × 原生币价 / 单价 × 10^代币精度`
  - 卖出：预期获得量 = `amountIn / 10^代币精度 × 单价 / 原生币价 × 10^原生币精度`
  - `min_amount_out = 预期获得量 × (1 − 滑点) × 0.5`，向下取整，必须 ≥ 1。滑点默认 **50%**（`--slippage 0.3` 即 30%）。
  - 取不到价格，或结果取整后为 0 时，CLI 直接报错，不会下单。也可以用 `--min-out` 直接指定。
- `amount_usd` 由同一份价格算出（买入 = 原生币金额 × 原生币价；卖出 = 代币数量 × 单价），也可用 `--usd` 覆盖。

**顶层请求参数**:

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `caller` | `string` | **必填** | 执行交易的钱包地址（Solana Base58 或 EVM 0x...） |
| `eventType` | `string` | **必填** | 交易方向：`"buy"` / `"sell"` |
| `action` | `object` | **必填** | 交易参数对象，见下方 action 字段说明 |

**`action` 基础字段**:

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `tokenIn` | `string` | **必填** | 输入 Token 地址（买入时为**计价币**地址，卖出时为 Token 地址） |
| `tokenOut` | `string` | **必填** | 输出 Token 地址（买入时为 Token 地址，卖出时为**计价币**地址） |
| `amountIn` | `string` | **必填** | 输入数量（未处理精度的原始整数，如 lamports / wei） |
| `timestamp` | `integer` | **必填** | 当前时间戳（毫秒） |
| `key` | `string` | **必填** | 操作方向，与 `eventType` 一致：`"buy"` / `"sell"` |
| `antiMev` | `integer` | 否 | 是否防夹子：`1`=开启，`0`=关闭，默认 `1` |
| `customRpc` | `string` | 否 | 自定义 RPC 地址，留空使用默认 |
| `autoMaxFee` | `float` | 否 | 最大网络费用（SOL/BNB），如 `0.2`，留空不限制 |

**`action` 分批止盈**（可选，不填则不挂止盈）:

| 字段 | 类型 | 说明 |
|------|------|------|
| `stopProfit1` ~ `stopProfit5` | `float` | 第 1~5 档止盈触发涨幅（%），如 `100` 表示涨 100% 时止盈 |
| `stopProfit1Percent` ~ `stopProfit5Percent` | `float` | 对应档位卖出仓位比例（%），如 `50` 表示卖出 50% |

**`action` 分批止损**（可选）:

| 字段 | 类型 | 说明 |
|------|------|------|
| `stopLoss1` ~ `stopLoss3` | `float` | 第 1~3 档止损触发跌幅（%），如 `30` 表示跌 30% 时止损 |
| `stopLoss1Percent` ~ `stopLoss3Percent` | `float` | 对应档位卖出仓位比例（%） |

**`action` 移动止损**（可选）:

| 字段 | 类型 | 说明 |
|------|------|------|
| `withdrawStopLoss1` ~ `withdrawStopLoss3` | `float` | 第 1~3 档移动止损触发跌幅（%，从最高点回撤） |
| `withdrawStopLoss1Percent` ~ `withdrawStopLoss3Percent` | `float` | 对应档位卖出仓位比例（%） |

**`action` 条件止盈**（可选）:

| 字段 | 类型 | 说明 |
|------|------|------|
| `entrustConditionStopProfit1` ~ `entrustConditionStopProfit3` | `float` | 第 1~3 档条件止盈触发涨幅（%） |
| `entrustStopProfit1` ~ `entrustStopProfit3` | `float` | 触发后的止盈目标涨幅（%） |
| `entrustStopProfit1Percent` ~ `entrustStopProfit3Percent` | `float` | 触发后卖出仓位比例（%） |

**支持的计价币**（与官网交易面板一致；买入用它支付、卖出收到它；`amountIn` 按该币精度的原始整数）：

| 链 | 计价币 | 地址 | 精度 |
|----|--------|------|------|
| Solana (3) | SOL（原生） | `So11111111111111111111111111111111111111112` | 9 |
| Solana (3) | USDC | `EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v` | 6 |
| Solana (3) | USD1 | `USD1ttGY1N17NEEHLmELoaybftRBUSErhqYiQzvEmuB` | 6 |
| Solana (3) | USDT | `Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB` | 6 |
| BSC (56) | BNB（原生，WBNB 地址） | `0xbb4cdb9cbd36b01bd1cbaebf2de08d9173bc095c` | 18 |
| BSC (56) | USD1 | `0x8d0d000ee44948fc98c9b98a4fa4921476f08b0d` | 18 |
| BSC (56) | USDC | `0x8ac76a51cc950d9822d68b83fe1ad97b32cd580d` | 18 |
| BSC (56) | USDT | `0x55d398326f99059ff775485246999027b3197955` | 18 |
| BSC (56) | U | `0xce24439f2d9c6a2289f741120fe202248b666666` | 18 |

用稳定币计价时，`min_amount_out` / `amount_usd` 公式里的「原生币价 / 原生币精度」换成「1 / 该稳定币精度」；CLI / SDK（`estimate_min_out`）已自动识别。

**请求示例**（仅说明字段；实际下单需要 `params.teeAuth`，请用 CLI 或 SDK）:

```bash
# Solana 买入
logearn_curl solana_swap '{
    "caller": "Ax2dHBwWJ2DBoe2z5gjjeuGQuyqvnyzDCZXyc3FMSPBY",
    "eventType": "buy",
    "action": {
      "tokenIn": "So11111111111111111111111111111111111111112",
      "tokenOut": "2AmspLddd5rNmjCaG48UjAMPPKqs5FccnNbmvci8pump",
      "amountIn": "11904761",
      "timestamp": 1775895134134,
      "key": "buy",
      "antiMev": 1,
      "autoMaxFee": 0.2,
      "stopProfit1": 100,
      "stopProfit1Percent": 50,
      "stopLoss1": 30,
      "stopLoss1Percent": 100
    }
  }' signed

# BSC 卖出
logearn_curl bsc_swap '{
    "caller": "0xed2eebf5929f9230a48dfbae0ca085e7a1425e6f",
    "eventType": "sell",
    "action": {
      "tokenIn": "0x606c308be2dd3ff3da531134da51ccf831e24444",
      "tokenOut": "0xbb4cdb9cbd36b01bd1cbaebf2de08d9173bc095c",
      "amountIn": "81309622878565000000000",
      "timestamp": 1775896791257,
      "key": "sell",
      "antiMev": 1
    }
  }' signed
```

**响应结构**:

```json
{
  "code": 200,
  "data": {
    "code": 200,
    "status": "success",
    "data": {
      "txId": "5x3kL...交易哈希",
      "status": "pending"
    }
  }
}
```

---

#### Skill: `limit_order` — 挂限价单



在 Solana 或 BSC 链上创建限价单，当价格满足 `limitNumber` 条件时自动触发交易。与网页创建限价单走同一条服务端路径。

**交易授权（买单必填）**：限价**买单**（`eventType=1`，默认）必须携带 `params.teeOrderAuth = {clientId, auth, authSignature}`——用 `LOGEARN_API_SECRET` 本地签名的 LIMIT_BUY 授权，触发时由 TEE 重新验签；**卖单不需要授权**。

- `clientId`：必须等于该 API Key 登记的设备（`LOGEARN_CLIENT_ID`）。
- `auth`：`{v:1, kind:"LIMIT_BUY", account_id, client_id, chain_id, chain_family?("solana"), wallet, token_in, token_out, amount_in, order_id("lo-"+24位hex), ts, expires_at(=ts+7天)}`；EVM 地址小写，Solana base58 原样。钱包、两个币、金额必须与订单 `caller` / `action.tokenIn` / `action.tokenOut` / `action.amountIn` 完全一致。
- `authSignature` = 对 `"logearn/tee/limit-buy/v1|" + canonical_json(auth)` 做 ECDSA P-256 / SHA-256，输出 r‖s 的**标准 base64**（`canonical_json` 规则同交易意图）。
- 订单有效期与授权一致（最长 7 天，服务端以授权为准），到期后订单失效，需要重新创建。
- CLI 的 `log-limit-order` 会自动完成签名。

**请求参数**:

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `caller` | `string` | **必填** | — | 执行交易的钱包地址 |
| `tokenAddress` | `string` | **必填** | — | 目标 Token 合约地址 |
| `action` | `object` | **必填** | — | 交易参数对象，透传并存储到限价单 |
| `chainId` | `integer` | 否 | `3` | 链 ID：3=Solana，56=BSC（同时决定 `protocol`） |
| `eventType` | `integer` | 否 | `1` | 交易方向：1=买入，2=卖出 |
| `expiredAt` | `long` | 否 | 7天后 | 过期时间（Unix 秒） |

`action` 除包含与 `solana_swap` / `bsc_swap` 相同的基础字段（`tokenIn`、`tokenOut`、`amountIn`、`antiMev` 等）外，还需额外传入以下限价单专有字段。`protocol`（由 `chainId` 推导：3→`swap`，56→`pancake`）和 `status=1` 由服务端自动设置。

**`action` 限价单专有字段**（必填）:

| 字段 | 类型 | 说明 |
|------|------|------|
| `limitNumber` | `float` | 触发价：**币本位价格**，即每个代币值多少原生币（SOL / BNB），已处理精度，与网页一致 |
| `limitType` | `integer` | 固定 `1`（价格触发）。**不支持**市值触发（`2`）：按市值挂单时，先把目标市值换算成价格（见下） |
| `direction` | `integer` | 买单 `1`（价格跌到 `limitNumber` 时触发），卖单 `2`（价格涨到 `limitNumber` 时触发） |

> **校验规则**：买单的触发价必须**低于**现价，卖单必须**高于**现价，否则会被拒绝或无法按预期触发。
>
> **按市值挂单**：`limitNumber = 目标市值（USD） ÷ 代币总量（归一化） ÷ 原生币 USD 价`。用 CLI 的 `--mcap <美元市值>`，或 SDK 的 `limit_order(..., mcap=...)`，会自动换算、自动设置 `limitType=1` 和 `direction`，并校验买卖方向。

**`action` 止盈止损字段**（可选，与 swap 接口完全相同）:

> 支持所有 `solana_swap` / `bsc_swap` 中的止盈止损参数：分批止盈（`stopProfit1~5`）、分批止损（`stopLoss1~3`）、移动止损（`withdrawStopLoss1~3`）、条件止盈（`entrustConditionStopProfit1~3`）。具体字段见[链上交易 action 止盈止损参数说明](#skill-solana_swap--bsc_swap--链上交易)。

**请求示例**（仅说明字段；买单需要 `params.teeOrderAuth`，请用 CLI 或 SDK）:

```bash
logearn_curl limit_order '{
    "caller": "Ax2dHBwWJ2DBoe2z5gjjeuGQuyqvnyzDCZXyc3FMSPBY",
    "tokenAddress": "FDBjQdN4Uf8rsJfn9eNRbmNjaQktCdqJ63Ptijfdpump",
    "chainId": 3,
    "eventType": 1,
    "expiredAt": 1807445030,
    "action": {
      "tokenIn": "So11111111111111111111111111111111111111112",
      "tokenOut": "FDBjQdN4Uf8rsJfn9eNRbmNjaQktCdqJ63Ptijfdpump",
      "amountIn": "11904761",
      "timestamp": 1775909030424,
      "key": "buy",
      "antiMev": 1,
      "customRpc": "",
      "autoMaxFee": 0.2,
      "limitNumber": 0.00013788786148931755,
      "limitType": 1,
      "direction": 1,
      "stopProfit1": 100,
      "stopProfit1Percent": 50
    }
  }' signed
```

> 上面的请求体为简洁起见省略了 `params.teeOrderAuth`（买单必填，见上文「交易授权」）；用 CLI 的 `log-limit-order` 时会自动生成。

**响应结构**:

```json
{
  "code": 200,
  "data": {
    "id": 12345,
    "status": "created"
  }
}
```




---

## 错误码说明

| 错误码 / msg | 含义 |
|------|---------|
| `200` | 成功 |
| `400` / 非 200 | 业务错误，请查看 `msg` 字段 |
| `SCRIPT_CLIENT` | UA 为空 / 命中库默认 UA 黑名单 / 不是 `name/version` 形式 |
| `REQUEST_ID_INVALID` | `X-Request-Id` 缺失 / 格式错 / 签名错 / 超出 ±5 分钟 / 重放 |
| `Invalid or disabled API Key` | API Key 无效或已禁用 |
| `permission denied, require: <档>` | key 没有该档权限（data / account / trade / ai） |
| `client IP not allowed` | 不在该 key 的 IP 白名单 |
| `SIGNATURE_REQUIRED` | 账户读 / 交易缺少 `X-Signature` |
| `TS_SKEW` | 签名时间超出 ±30 秒窗口（检查本机时钟） |
| `SIG_INVALID` | 签名校验失败（检查 r‖s、canonical 消息、body 字节、keyId） |
| `TEE_USER_AUTH_REQUIRED` | 交易缺少 `params.teeAuth` |
| `TEE_CLIENT_MISMATCH` | `teeAuth` / `teeOrderAuth` 的 `clientId` 不是该 key 登记的设备 |
| `LIMIT_ORDER_AUTH_REQUIRED` | 限价买单缺少 `params.teeOrderAuth`（LIMIT_BUY 授权） |
| `LIMIT_ORDER_AUTH_MISMATCH` | 授权里的钱包 / 代币 / 金额 / 有效期与订单不一致 |
| `STEP_UP_REQUIRED` / 需要二次验证 | 超过用户「高级安全模式」阈值，请到网页操作 |
| `Quota insufficient` | Credit 不足，请充值 |
| `Credits per minute exceeded` | 触发限速，请降低请求频率 |
| `Unknown skillCode` | 路径中的 `{skillCode}` 无效 |
| `get_pool_list requires tokenAddress or poolAddress` | 缺少必填参数 |

> 请求头 / UA 校验只会拒绝或记录非法请求，**不会因此冻结账户或封禁 key**。

## 快速接入流程

1. 登录 https://logearn.com，先在安全页开启二次验证（Passkey 或谷歌验证码）。
2. 进入「API」页创建 API Key：选择权限（公开读 / 账户读 / 交易），通过二次验证后**一次性**拿到 API Key 与 API Secret，点「复制配置」。
3. 运行 `python skills/logearn-cli.py config --apply` 并粘贴配置块（写入 `~/.config/logearn/.env`，权限 600），或自行设置环境变量。
4. 充值 Credit（最少 100,000）：`POST /open/api/v1/recharge`（网页登录态）。
5. 自己写代码：按上文「鉴权方式」带规范请求头（公开读），账户读 / 交易再签名。
6. 通过 `GET /open/api/v1/quota` 和 `GET /open/api/v1/stats` 监控用量。

---

## 数据对象说明

> 以下对象结构被多个 Skill 共用（`get_all_signal` / `get_hot_list` / `get_token_signal`）。

---

### 包含信号数据的 Token 对象（Signal Token）

#### 基础信息

| 字段 | 类型 | 说明 |
|------|------|------|
| `token_address` | `string` | Token 合约地址 |
| `token_name` | `string` | Token 全称 |
| `symbol` | `string` | Token 符号 |
| `chain` | `integer` | 链 ID（3=Solana，56=BSC） |
| `decimals` | `integer` | Token 精度 |
| `total_supply` | `float` | 总供应量（已规范化） |
| `platform` | `string` | 发行平台标识（如 `6EF8rrecthR5...`=Pump.fun，`binance_four.meme`=Four.meme） |
| `platform_name` | `string` | 平台显示名称（如 `Pump`、`Binance Four`） |
| `platform_icon` | `string` | 平台图标相对路径 |
| `main_pool_address` | `string` | 主要流动性池地址 |
| `swap_begin_time` | `float` | 首笔交易时间（Unix 秒） |
| `launch_time` | `integer` | 内盘毕业时间（Unix 秒，空表示未毕业） |
| `launch_time_duration` | `integer` | 内盘毕业距离开盘时间差(秒) |

#### 价格 / 市值

| 字段 | 类型 | 说明 |
|------|------|------|
| `price_now` | `float` | 当前价格（原生币计价） |
| `mcap` | `float` | 当前市值（USD） |
| `current_mcap` | `float` | 同 `mcap`，实时市值 |
| `fdv` | `float` | 完全稀释估值（USD） |
| `pool_liquidity` | `float` | 主池流动性（USD） |
| `price_change_5m` | `float` | 5 分钟涨跌幅（%） |
| `price_change_1h` | `float` | 1 小时涨跌幅（%） |
| `price_change_6h` | `float` | 6 小时涨跌幅（%） |
| `price_change_1d` | `float` | 24 小时涨跌幅（%） |
| `progress` | `float` | 内盘毕业进度（%，如 Pump.fun bonding curve） |

#### 交易量 / 活跃度

| 字段 | 类型 | 说明 |
|------|------|------|
| `buy_tx_count_d1` | `integer` | 24h 买入笔数 |
| `sell_tx_count_d1` | `integer` | 24h 卖出笔数 |
| `buyer_count_d1` | `integer` | 24h 买入地址数 |
| `seller_count_d1` | `integer` | 24h 卖出地址数 |
| `buy_wcoin_amount_d1` | `float` | 24h 买入原生币总量 |
| `sell_wcoin_amount_d1` | `float` | 24h 卖出原生币总量 |
| `buy_wcoin_amount_h1` | `float` | 1h 买入原生币总量 |
| `buy_wcoin_amount_m5` | `float` | 5m 买入原生币总量 |
| `smart_money_address_buy_count_d1` | `integer` | 24h 聪明钱买入地址数 |
| `smart_money_address_sell_count_d1` | `integer` | 24h 聪明钱卖出地址数 |


#### 热门指数

| 字段 | 类型 | 说明 |
|------|------|------|
| `hot` | `string` | 热度标签（空字符串表示无热度） |
| `hot_index` | `integer` | 热度分值（0 = 不热） |
| `m5_featured_index` | `float` | 5 分钟精选评分（负值表示不在精选） |
| `h1_featured_index` | `float` | 1 小时精选评分（负值表示不在精选） |

#### 标签 / 安全

| 字段 | 类型 | 说明 |
|------|------|------|
| `is_fake` | `boolean` | 是否仿盘（`is_fake_pump \|\| is_fake_four \|\| is_fake_bonk`） |
| `is_fake_pump` | `boolean` | 是否仿 Pump.fun 盘 |
| `is_fake_four` | `boolean` | 是否仿 Four.meme 盘 |
| `is_fake_bonk` | `boolean` | 是否仿 Bonk 盘 |
| `is_trench_token` | `boolean` | 是否为 内盘 类型（平台发行早期小市值） |
| `is_meteora` | `boolean` | 是否在 Meteora 平台 |
| `is_scam_token` | `boolean\|null` | 是否为诈骗 Token（null = 未检测） |
| `is_honey` | `boolean\|null` | 是否为貔貅盘（null = 未检测） |
| `is_diamond_token` | `boolean\|null` | 是否为钻石筹码 Token |
| `is_error_market_token` | `boolean\|null` | 是否存在异常市场行为 |
| `creator_address` | `string` | 创建者地址 |
| `creator_tag` | `array` | 创建者标签列表 |
| `total_record` | `integer` | 创建者历史发币数 |

---

### all_signals_list 信号列表, 信号类型说明

以信号类型为 key，每个 key 对应一个信号条目数组。

| Key | 说明 |
|-----|------|
| `whale_list` | 蓝筹共振信号 | 所有蓝筹代币的头部赢家，这些地址在短时间内多人买入某个 Token 时，产生了买入行为共振信号。就会发出蓝筹共振信号 |
| `continue_breakout_volume_list` | 早期精选信号 | 早期精选信号，代币创建后，首次出席资金流入时，会发出早期精选信号，精选时，如果最新的三根K线是连续上涨的，则为加强信号 |
| `breakout_volume_10x_list` | 休眠苏醒信号 | 休眠苏醒信号，当代币休眠一段时间后，突然开始放量活跃，会发出苏醒信号。苏醒时，往往会短时间内发出多次苏醒信号 |
| `v_breakout_volume_list` | 回撤反弹信号 | 回撤反弹信号，当代币价格回调幅度大于20%后，如果开始反弹，反弹20%，40%，60%， 新高，四个时间点，各通知一次 |
| `followed_list` | 关注信号 | 所有关注的钱包的交易明细 |


#### 所有信号通用字段

| 字段 | 类型 | 说明 |
|------|------|------|
| `type` | `string` | 信号类型：`whale` / `v_breakout_volume` / `continue_breakout_volume` / `breakout_volume_10x` / `followed` |
| `signalTime` | `float` | 信号触发时间（Unix 秒） |
| `signal_time` | `integer` | 信号对应的 K 线时间（Unix 秒） |
| `token_address` | `string` | Token 合约地址（`whale` 信号也有 `tokenAddress` 字段，内容相同） |
| `symbol` | `string` | Token 符号 |
| `chain` | `integer` | 链 ID（3=Solana，56=BSC） |
| `decimals` | `integer` | Token 精度 |
| `total_supply` | `float` | 总供应量（已规范化） |
| `swap_begin_time` | `float` | 首笔交易时间（Unix 秒） |
| `notice_mcap` | `float` | 信号发出时市值（USD） |
| `max_up_mcap` | `float` | 信号发出后追踪到的最高市值（USD） |
| `low_price_mcap` | `float\|null` | 底部市值（USD），无则为 `null` |
| `top_price_mcap` | `float\|null` | 高点市值（USD），无则为 `null` |

---

#### `v_breakout_volume` — 回撤反弹 专有字段

> 价格从高点回调 ≥20% 后开始反弹，在反弹 20% / 40% / 60% / 新高四个节点各触发一次信号。

| 字段 | 类型 | 说明 |
|------|------|------|
| `top_price` | `float` | 回撤起始高点价格 |
| `top_price_mcap` | `float` | 回撤起始高点市值（USD） |
| `top_price_time` | `integer` | 回撤起始高点时间（Unix 秒） |
| `low_price` | `float` | 回撤底部价格 |
| `low_price_mcap` | `float` | 回撤底部市值（USD） |
| `low_price_time` | `integer` | 回撤底部时间（Unix 秒） |
| `n_pattern_confirmed` | `boolean` | 本次回撤是否有效（回撤幅度 ≥20% 才为 `true`） |
| `n_pattern_retracement` | `float` | 从高点到底部的回撤幅度（小数，如 `0.4723` = 47.23%） |
| `current_breakout_ratio` | `float` | 当前从底部反弹了多少（小数，如 `0.9945` = 99.45%） |
| `price_rise_ratio` | `float` | 当前价格相对底部的涨幅（小数） |
| `fibon_break1` / `fibon_break1_time` | `float` / `integer` | 反弹 20% 时市值（USD）/ 时间（`0` = 未到达） |
| `fibon_break2` / `fibon_break2_time` | `float` / `integer` | 反弹 40% 时市值（USD）/ 时间 |
| `fibon_break3` / `fibon_break3_time` | `float` / `integer` | 反弹 60% 时市值（USD）/ 时间 |
| `fibon_break4` / `fibon_break4_time` | `float` / `integer` | 反弹创新高时市值（USD）/ 时间 |
| `max_price` / `max_price_time` | `float` / `integer` | 信号发出后追踪到的最高价 / 时间 |
| `current_price` / `current_price_time` | `float` / `integer` | 当前价格 / 时间 |

---

#### `breakout_volume_10x` — 休眠苏醒 专有字段

> 代币沉寂一段时间后成交量突然放大（当前量 / 历史均量 倍数显著），发出苏醒信号，短时间内可能连续触发多次。

| 字段 | 类型 | 说明 |
|------|------|------|
| `avg_history_volume` | `float` | 休眠时平均成交量（SOL / BNB） |
| `current_volume` | `float` | 当前 苏醒 K 线成交量 |
| `volume_ratio` | `float` | 当前量苏醒成交量 / 休眠时历史均量倍数（如 `15.8` = 当前量是均量的 15.8 倍） |
| `cv` | `float` | 休眠时价格的波动率（波动程度，值越大历史越不稳定） |
| `standardized_slope` | `float` | 休眠时价格标准化斜率（值越大，说明上升越快） |
| `current_open_price` / `current_close_price` | `float` / `float` | 当前 K 线开盘价 / 收盘价 |
| `current_kline_time` | `integer` | 当前 K 线时间（Unix 秒） |
| `current_bullish` | `boolean` | 当前 K 线是否收阳 |
| `history_kline_count` | `integer` | 参与统计的历史休眠 K 线数量 |
| `history_start_time` / `history_end_time` | `integer` / `integer` | 历史休眠K线数据起止时间（Unix 秒） |
| `max_up_mcap_time` | `float` | 历史最高市值对应时间（Unix 秒） |

---

#### `whale` — 蓝筹共振 专有字段

> 多个蓝筹代币的头部赢家地址在极短时间内同时买入同一 Token，产生行为共振，发出信号。

| 字段 | 类型 | 说明 |
|------|------|------|
| `whaleWalletCount` | `integer` | 触发共振的蓝筹巨鲸钱包数量 |
| `whaleTxCount` | `integer` | 巨鲸交易笔数 |
| `signal_price_v1` | `float` | 信号发出时精确价格 |
| `blockTime` | `string` | 区块时间（格式化字符串，如 `"2026-04-19 07:33:31"`） |
| `pastMinute` | `integer` | 信号触发距当前分钟数 |
| `swap_begin_time_duration` | `string` | 开盘时间文字描述（如 `"21 seconds ago"`） |
| `chainName` | `string` | 链名称（如 `"SOLANA"`） |
| `tokenName` | `string` | Token 名称 |
| `priceNative` | `string` | 原生代币价格（简化表示，如 `"0.0{6}770"`） |
| `priceM5` / `priceH1` / `priceH24` | `string` | 5m/1h/24h 价格变化，无数据时为 `"--"` |
| `volume` | `string` | 成交量（格式化字符串，如 `"9.23M"`） |
| `volumeRatio` | `float` | 成交量占比 |
| `fdv` | `string` | 完全稀释市值（格式化字符串，如 `"66.46K"`） |
| `marketCap` | `string` | 市值（格式化字符串） |
| `liquidity` | `string` | 流动性，无数据时为 `"--"` |

---

#### `continue_breakout_volume` — 早期精选 专有字段

> 代币上线后首次出现大量资金流入时触发，若最新 3 根 K 线全部收阳则升级为**加强信号**（`all_bullish=true`）。

| 字段 | 类型 | 说明 |
|------|------|------|
| `signal_price` | `float` | 信号发出时价格 |
| `notice_mcap` | `float` | 信号发出时市值（USD） |
| `all_bullish` | `boolean` | 最新 3 根 K 线是否全部收阳（加强信号标志） |
| `kline1_bullish` / `kline2_bullish` / `kline3_bullish` | `boolean` | 第 1/2/3 根 K 线是否收阳（kline1 最旧，kline3 最新） |
| `kline1_time` / `kline2_time` / `kline3_time` | `integer` | 对应 K 线时间（Unix 秒） |
| `kline1_buy_tx_count` / `kline1_sell_tx_count` | `integer` | 第 1 根 K 线买入/卖出笔数 |
| `kline2_buy_tx_count` / `kline2_sell_tx_count` | `integer` | 第 2 根 K 线买入/卖出笔数 |
| `kline3_buy_tx_count` / `kline3_sell_tx_count` | `integer` | 第 3 根 K 线买入/卖出笔数 |
| `volume1` / `volume2` / `volume3` | `float` | 三根 K 线成交量（SOL / BNB） |
| `max_amplitude` | `float` | 开盘到信号发出时所有K线中最大的振幅（%） |
| `max_amplitude_time` | `integer` | 最大振幅对应 K 线时间（Unix 秒） |

---


#### 当前 Token 在四种信号种最优信号摘要

| 字段 | 类型 | 说明 |
|------|------|------|
| `signal_best_type` | `string` | 最优信号类型（`whale` / `v_breakout_volume` / `continue_breakout_volume` / `breakout_volume_10x` / `followed`） |
| `signal_max_ratio` | `float` | 最优信号最大涨幅（%） |
| `signal_max_mcap` | `float` | 最优信号最高市值（USD） |
| `signal_max_time` | `float` | 最高点时间（Unix 秒） |
| `signal_open_mcap` | `float` | 信号发出时市值（USD） |
| `signal_open_time` | `float` | 信号发出时间（Unix 秒） |
| `signal_count_d1` | `integer` | 24h 信号触发次数 |
| `last_traded` | `float` | 最新信号时间（Unix 秒） |
| `max_up_ratio` | `float` | 历史最大涨幅（%，从最低点到最高点） |
| `max_up_mcap` | `float` | 历史最高市值（USD） |
| `max_up_mcap_time` | `float` | 历史最高市值时间（Unix 秒） |
| `max_up_duration` | `float` | 开盘到最高市值时长（秒） |
| `ai_max_up_ratio` | `float\|null` | AI 狙击信号发出后最大涨幅（%） |
| `ai_max_up_ratio_mcap` | `float` | AI 狙击信号发出后最高市值（USD） |
| `ai_max_price_time` | `integer` | AI 狙击信号发出后最高价时间（Unix 秒） |

### 以信号类型为 key，记录该 Token 在该类型下的最优信号表现。

| 字段 | 类型 | 说明 |
|------|------|------|
| `type` | `string` | 信号类型 |
| `open_mcap` | `float` | 信号开仓市值（USD） |
| `open_time` | `float` | 信号开仓时间（Unix 秒） |
| `max_mcap` | `float` | 信号后最高市值（USD） |
| `max_ratio` | `float` | 最大涨幅（%，从 `open_mcap` 到 `max_mcap`） |
| `max_time` | `float` | 最高点时间（Unix 秒） |

---

### off_meta Token 元数据

平台发行时的社交 / 媒体信息，不同平台字段可能为空对象 `{}`。

| 字段 | 类型 | 说明 |
|------|------|------|
| `description` | `string` | 项目描述 |
| `image` | `string` | Token 图标 URL |
| `launchTime` | `integer` | 上线时间（毫秒时间戳） |
| `twitter` | `string` | Twitter / X 链接 |
| `website` | `string` | 官网链接 |

---

### tag_users_holding_percent 8大实时持仓指标

各类型地址当前持仓占比（%），总和不一定为 100。

| 字段 | 类型 | 说明 |
|------|------|------|
| `smart_volume` | `float` | 聪明钱地址持仓占比 |
| `whale_volume` | `float` | 巨鲸地址持仓占比 |
| `new_volume` | `float` | 新地址持仓占比 |
| `old_volume` | `float` | 老地址持仓占比 |
| `frequent_volume` | `float` | 高频交易地址持仓占比 |
| `amm_volume` | `float` | AMM / 做市商地址持仓占比 |
| `exchange_volume` | `float` | 交易所地址持仓占比 |
| `scam_volume` | `float` | 诈骗地址持仓占比 |
| `shit_volume` | `float` | 垃圾地址持仓占比 |