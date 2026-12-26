# LogEarn Skills

LogEarn 作为专注筹码分析的交易平台，提供了动态筹码分析，实时资金流向指标，早期精选金狗信号等丰富且专业功能， 大大的提升了行业用户交易的胜率。本 Skill 通过 CLI 工具对接 LogEarn Open API, 实现 AI 信号查询、资金流向、筹码分析、热门榜单、K 线数据、钱包管理、链上交易等功能，旨在帮助开发者和交易者更好地利用这些专业数据。将自己的 AI Agent 打造成最聪明的交易 Agent。

## 快速开始

### 1. 创建 API Key 并配置

1. 登录 https://logearn.com（账户需已开启二次验证），进入「API」页创建 API Key，选择权限（公开读 / 账户读 / 交易）。
2. 通过二次验证后**一次性**拿到 API Key 和 API Secret（Secret 只显示一次，丢失无法找回），点「复制配置」。
3. 写入配置并自检：

```bash
python skills/logearn-cli.py config --apply     # 粘贴配置块后 Ctrl-D；写入 ~/.config/logearn/.env（权限 600）并自检
python skills/logearn-cli.py config --check     # 退出码 0=已配置并有效
```

也可用环境变量：`LOGEARN_API_KEY`（必填，公开读够用）、`LOGEARN_API_PUBLIC_KEY`（必填，该 key 登记的公钥，请求 id 签名用）、`LOGEARN_API_SECRET`（账户读 / 交易）、`LOGEARN_CLIENT_ID` + `LOGEARN_ACCOUNT_ID`（仅交易）、`LOGEARN_API_BASE`（可选，默认 `https://api.logearn.com/logearn`）。账户读 / 交易需要 `pip install cryptography`。

> 公开读只要 API Key；账户读（余额 / 仓位 / 成交 / 限价单）和交易要用 Secret 签名。Open API 不能提现、不能改安全设置；不要把 Secret 贴进聊天或提交进仓库。详见 [api/api.md](./api/api.md)。

### 2. 运行

```bash
python skills/logearn-cli.py <命令> [参数]
```

---

## 命令速查

单价以线上 `api_skill.price_per_call` 为准（2026-12-24 起）；免费命令按每个 API Key 每个技能每 5 秒最多 5 次限流。

| 命令 | 说明 | 消耗 | 必填参数 |
|------|------|------|---------|
| `log-get-native-price` | SOL/BNB 实时价格 | 5 credits | — |
| `log-get-24h-signals` | 24h 内所有 AI 信号 | 15 credits | — |
| `log-filter-signal` | AI 信号搜索，按类型/时间区间/触发次数 | 10 credits | — |
| `log-get-hot` | 热门代币榜单 | 5 credits | `--group 5m\|1h` |
| `log-get-token-info` | 代币详情 + 八大持仓指标 | 5 credits | `--token` `--chain` |
| `log-get-token-signal` | 代币历史 AI 信号 | 10 credits | `--token` `--chain` |
| `log-get-follow-tx` | 关注的聪明钱最新链上交易 | 10 credits | — |
| `log-get-pools` | 代币流动性池子列表 | 5 credits | `--token` 或 `--pool` |
| `log-get-kline` | 历史 K 线 | 5 credits | `--token` `--chain` |
| `log-get-callouts` | 全平台喊单流（GMGN / Axiom / Pump / FOMO / X + LogEarn 自有，含喊单特效） | 5 credits | —（可选 `--chain` `--platform` `--token` `--holding` `--cursor`） |
| `log-get-balance` | 钱包余额（账户读，需签名） | 免费 | `--address` `--chain`（均可选） |
| `log-get-positions` | 持仓列表（账户读） | 免费 | `--address`（可选） |
| `log-get-trade-logs` | 交易明细（账户读） | 免费 | `--address`（可选） |
| `log-get-limit-orders` | 限价单列表（账户读） | 免费 | `--address`（可选） |
| `log-swap-solana` | Solana 买卖（需 Secret + 交易意图） | 免费 | `--caller` `--event` `--action`（可选 `--slippage` `--min-out`） |
| `log-swap-bsc` | BSC 买卖（需 Secret + 交易意图） | 免费 | `--caller` `--event` `--action`（可选 `--slippage` `--min-out`） |
| `log-limit-order` | 挂限价单（买单自动签授权，需 Secret） | 免费 | `--caller` `--token` `--action` + `--mcap` 或 `--price` |
| `log-publish-callout` | 发布喊单（需 Secret；与官网同一校验：持仓门槛 / 频控 / 钱包归属） | 免费 | `--chain` `--token` `--text` `--wallet`（门槛开启时还需 `--position`） |
| `log-send-effect` | 发送 K 线喊单特效，进入喊单流（需 Secret；另按特效价格扣 Credit（与 API 同一余额），不需要持仓） | 免费 + 特效 Credit | `--chain` `--token` `--effect` |
| `log-quota` | 查询 Credit 余额 | 免费 | — |

> 买卖 / 限价单的计价币与官网一致：Solana 支持 SOL / USDC / USD1 / USDT，BSC 支持 BNB / USD1 / USDC / USDT / U（地址与精度见 [api/api.md](./api/api.md) 的「支持的计价币」）。

---

## 使用示例

```bash
# 查询 5 分钟热门榜单（Solana）
python skills/logearn-cli.py log-get-hot --group 5m --chain 3

# 查询 24 小时所有 AI 信号
python skills/logearn-cli.py log-get-24h-signals

# 筛选 Solana 上的鲸鱼信号（AI 信号搜索）
python skills/logearn-cli.py log-filter-signal --chain 3 --type whale

# 查询代币八大持仓指标
python skills/logearn-cli.py log-get-token-info \
  --token FDBjQdN4Uf8rsJfn9eNRbmNjaQktCdqJ63Ptijfdpump \
  --chain 3

# 查询代币历史 AI 信号
python skills/logearn-cli.py log-get-token-signal \
  --token FDBjQdN4Uf8rsJfn9eNRbmNjaQktCdqJ63Ptijfdpump \
  --chain 3

# 查询过去 24 小时 K 线（15 分钟周期）
python skills/logearn-cli.py log-get-kline \
  --token FDBjQdN4Uf8rsJfn9eNRbmNjaQktCdqJ63Ptijfdpump \
  --chain 3 --interval 900 --size 96

# 查询 Solana 钱包余额
python skills/logearn-cli.py log-get-balance \
  --address Ax2dHBwWJ2DBoe2z5gjjeuGQuyqvnyzDCZXyc3FMSPBY \
  --chain 3

# 查询持仓情况
python skills/logearn-cli.py log-get-positions \
  --address Ax2dHBwWJ2DBoe2z5gjjeuGQuyqvnyzDCZXyc3FMSPBY

# 用 0.1 SOL 买入代币（0.1 SOL = 100000000 lamports）
python skills/logearn-cli.py log-swap-solana \
  --caller Ax2dHBwWJ2DBoe2z5gjjeuGQuyqvnyzDCZXyc3FMSPBY \
  --event buy \
  --action '{"tokenIn":"So11111111111111111111111111111111111111112","tokenOut":"<token>","amountIn":"100000000","antiMev":1}'

# 用 10 USDC 买入代币（USDC 精度 6：10 USDC = 10000000）
python skills/logearn-cli.py log-swap-solana \
  --caller Ax2dHBwWJ2DBoe2z5gjjeuGQuyqvnyzDCZXyc3FMSPBY \
  --event buy \
  --action '{"tokenIn":"EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v","tokenOut":"<token>","amountIn":"10000000","antiMev":1}'

# 查看某代币的全平台喊单
python skills/logearn-cli.py log-get-callouts --token FDBjQdN4Uf8rsJfn9eNRbmNjaQktCdqJ63Ptijfdpump

# 发布喊单（position 取 log-get-positions 返回的仓位 id）
python skills/logearn-cli.py log-publish-callout --chain sol \
  --token FDBjQdN4Uf8rsJfn9eNRbmNjaQktCdqJ63Ptijfdpump \
  --wallet Ax2dHBwWJ2DBoe2z5gjjeuGQuyqvnyzDCZXyc3FMSPBY --position 123456 --text '筹码峰突破，看 2x'

# 给代币发 3 个火箭特效（同人同币 5 分钟内合并为一条喊单）
python skills/logearn-cli.py log-send-effect --chain sol \
  --token FDBjQdN4Uf8rsJfn9eNRbmNjaQktCdqJ63Ptijfdpump --effect rocket --count 3

# 查询 Credit 余额
python skills/logearn-cli.py log-quota
```

---

## AI 信号类型

| 信号字段名 | 中文名 | 说明 |
|-----------|--------|------|
| `continue_breakout_volume` | 早期精选 | 早期小市值、有潜力的金狗 |
| `v_breakout_volume` | 回撤反弹 | 价格回撤后出现反弹迹象 |
| `breakout_volume_10x` | 休眠苏醒 | 沉寂后重新活跃，有 10x 潜力 |
| `whale` | 蓝筹共振 | 巨鲸资金介入，多维度共振 |
| `followed` | 关注信号 | 所有关注的钱包的链上交易明细 |

---

## 链 ID

| 链 | ID |
|----|----|
| Solana | `3` |
| BSC | `56` |

---

## 实时数据（WebSocket）

LogEarn 提供 6 种 WebSocket 实时数据流，无需轮询即可订阅最新行情、AI 信号、关注地址交易、K 线、链上买卖明细与全平台喊单：

| 数据流 | Topic 格式 | 说明 |
|--------|-----------|------|
| 实时代币行情 | `/token_stream_v2:<chainID>` | 全量代币实时价格与指标更新 |
| 全量 AI 信号 | `/notification_stream` | 所有类型 AI 信号实时推送 |
| 关注地址交易 | `/notification_stream/<uid>` | 我关注的聪明钱实时链上交易（只能订阅自己的；`uid` 是 `acc_` 开头的账户 UID，不是数字 ID） |
| 实时 K 线 | `/kline_v2:<chainID>:<token>:<resolution>` | 指定代币实时 K 线 |
| 代币交易明细 | `/token:tx:<chainID>:<token>` | 指定代币实时买卖记录 |
| 全平台喊单 | `logearn_callouts` | 外部平台 + LogEarn 自有新喊单（含喊单特效 `kind=effect`）+ DexScreener 付费事件 |

**计费**：按推送流量计，每累计推送 100 KB 扣 10 积分（不足 100 KB 的尾数不扣）；连接时余额需 ≥ 1，推送中积分耗尽会断开。

完整接口文档：[api/ws_api.md](./api/ws_api.md)　　完整 Python Demo：[test_ws.py](./test_ws.py)

---

## 文档

- 详细接口说明：[api/api.md](./api/api.md)
- WebSocket 实时数据：[api/ws_api.md](./api/ws_api.md)
- AI Agent 接入指南：[skills/skill.md](./skills/skill.md)
