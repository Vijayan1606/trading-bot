# Binance Spot Testnet – Trading Bot

A clean Python CLI application for placing orders on the
[Binance Spot Testnet](https://testnet.binance.vision) — no real money, no KYC, just GitHub login.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py            # Binance REST client (HMAC auth, signing, HTTP)
│   ├── logging_config.py    # Rotating file + console log setup
│   ├── orders.py            # OrderManager, OrderRequest, OrderResult
│   └── validators.py        # Input validation
├── logs/
│   └── trading_bot.log      # Auto-created on first run
├── cli.py                   # CLI entry point (argparse)
├── .env.example             # Credentials template
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Get Testnet API Credentials (2 minutes, GitHub login)

1. Go to **https://testnet.binance.vision**
2. Click **"Log In with GitHub"** and authorize
3. Click **"Generate HMAC_SHA256 Key"**, give it a name
4. **Copy both API Key and Secret Key immediately** — secret shown only once
5. Secret must be exactly **64 characters** — copy carefully!

> Your account is automatically funded with fake BTC, ETH, USDT etc.

### 2. Install Dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate        # macOS / Linux
.venv\Scripts\activate           # Windows

pip install -r requirements.txt
```

### 3. Configure Credentials

```bash
cp .env.example .env
```

Edit `.env` — no quotes, no spaces around `=`:
```
BINANCE_API_KEY=your_64_char_key_here
BINANCE_API_SECRET=your_64_char_secret_here
```

---

## How to Run

### Market BUY ✅ (tested — Order ID: 7480129, Status: FILLED)
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Limit SELL ✅ (tested — Order ID: 7480199, Status: NEW)
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 95000
```

### Stop-Limit BUY ✅ (tested — Order ID: 7480445, Status: placed)
```bash
python cli.py --symbol BTCUSDT --side BUY --type STOP_LOSS_LIMIT \
              --quantity 0.001 --price 95000 --stop-price 94500
```

### Verbose debug mode
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --verbose
```

---

## Sample Output

### Market BUY
```
──────────────────────────────────────────────────
 ORDER REQUEST SUMMARY
──────────────────────────────────────────────────
Symbol   : BTCUSDT
Side     : BUY
Type     : MARKET
Quantity : 0.001
──────────────────────────────────────────────────

──────────────────────────────────────────────────
 ORDER RESPONSE
──────────────────────────────────────────────────
✓  Order PLACED SUCCESSFULLY
   Order ID       : 7480129
   Client Order ID: y9lOLoIokRIWNqUpis8gm3
   Symbol         : BTCUSDT
   Status         : FILLED
   Executed Qty   : 0.00100000
──────────────────────────────────────────────────
```

### Limit SELL
```
──────────────────────────────────────────────────
 ORDER REQUEST SUMMARY
──────────────────────────────────────────────────
Symbol   : BTCUSDT
Side     : SELL
Type     : LIMIT
Quantity : 0.001
Price    : 95000
──────────────────────────────────────────────────

──────────────────────────────────────────────────
 ORDER RESPONSE
──────────────────────────────────────────────────
✓  Order PLACED SUCCESSFULLY
   Order ID       : 7480199
   Client Order ID: Q7iyepSasArEFfDM3iuv61
   Symbol         : BTCUSDT
   Status         : NEW
   Executed Qty   : 0.00000000
──────────────────────────────────────────────────
```

### Stop-Limit BUY (Bonus)
```
──────────────────────────────────────────────────
 ORDER REQUEST SUMMARY
──────────────────────────────────────────────────
Symbol   : BTCUSDT
Side     : BUY
Type     : STOP_LOSS_LIMIT
Quantity : 0.001
Price    : 95000
StopPrice: 94500
──────────────────────────────────────────────────

──────────────────────────────────────────────────
 ORDER RESPONSE
──────────────────────────────────────────────────
✓  Order PLACED SUCCESSFULLY
   Order ID       : 7480445
   Client Order ID: d0Dv2MXurF4UFlym32nkvD
   Symbol         : BTCUSDT
   Status         : NEW
──────────────────────────────────────────────────
```

---

## CLI Arguments Reference

| Argument | Required | Description |
|---|---|---|
| `--symbol` / `-s` | ✓ | Trading pair, e.g. `BTCUSDT` |
| `--side` | ✓ | `BUY` or `SELL` |
| `--type` / `-t` | ✓ | `MARKET`, `LIMIT`, or `STOP_LOSS_LIMIT` |
| `--quantity` / `-q` | ✓ | Base asset quantity, e.g. `0.001` |
| `--price` / `-p` | LIMIT / STOP_LOSS_LIMIT | Limit price |
| `--stop-price` | STOP_LOSS_LIMIT only | Stop trigger price |
| `--api-key` | No | Overrides `BINANCE_API_KEY` env var |
| `--api-secret` | No | Overrides `BINANCE_API_SECRET` env var |
| `--verbose` / `-v` | No | Print DEBUG-level logs to console |

---

## Testnet Info

| Purpose | URL |
|---|---|
| Dashboard / API keys | https://testnet.binance.vision |
| REST API base | https://testnet.binance.vision/api |

> Uses **Binance Spot Testnet** (GitHub OAuth login).
> The Futures Testnet (testnet.binancefuture.com) has known login issues.

---

## Logging

All activity written to `logs/trading_bot.log`:

| Level | What's logged |
|---|---|
| DEBUG | Full HTTP request/response bodies |
| INFO | Order intents, outcomes, connectivity |
| WARNING | Validation errors (bad input) |
| ERROR | API or network failures |

Rotates at 5 MB, keeping 3 backups.

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Missing credentials | Clear error + exit code 1 |
| Network timeout | Log + stderr + exit code 2 |
| Invalid input | ValidationError logged + failure shown |
| Binance API error | Error code + message logged + displayed |
| Success | Exit code 0 |
| Order failed | Exit code 3 |

---

## Assumptions

1. **Spot Testnet only** — base URL is `https://testnet.binance.vision`
2. **HMAC-SHA256 keys** — must be exactly 64 characters (generate on testnet dashboard)
3. **Quantity precision** — user supplies valid precision per symbol's LOT_SIZE filter
4. **LIMIT / STOP_LOSS_LIMIT** use `GTC` (Good-Till-Cancel) time-in-force by default
5. **Signing** — uses percent-encoded query string per Binance's 2026-01-15 requirement

---

## Bonus Features Implemented

- ✅ `STOP_LOSS_LIMIT` order type (in addition to MARKET and LIMIT)
- ✅ Credentials via `.env` file (python-dotenv)
- ✅ Rotating log file with structured formatting
- ✅ Exit codes for CI/scripting
- ✅ Connectivity check before placing orders
