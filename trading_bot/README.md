# Binance Futures Testnet Trading Bot

A clean, structured Python CLI application for placing orders on **Binance Futures Testnet (USDT-M)**.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (signing, retries, HTTP)
│   ├── orders.py          # Order placement logic + response formatting
│   ├── validators.py      # Input validation
│   └── logging_config.py  # Rotating file + console logger
├── cli.py                 # CLI entry point (argparse + interactive menu)
├── logs/
│   └── trading_bot.log    # Sample log output
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Prerequisites

- Python 3.9 or higher
- pip

### 2. Get Testnet API Credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with your GitHub account
3. Click **API Key** in the top menu
4. Copy your **API Key** and **Secret Key**

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Set Environment Variables

**Windows (PowerShell):**
```powershell
$env:BINANCE_API_KEY="your_api_key_here"
$env:BINANCE_API_SECRET="your_api_secret_here"
```

**Mac / Linux:**
```bash
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_api_secret_here"
```

---

## How to Run

### Test Connectivity
```bash
python cli.py ping
```

### Place a Market BUY Order
```bash
python cli.py order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Place a Market SELL Order
```bash
python cli.py order --symbol BTCUSDT --side SELL --type MARKET --quantity 0.01
```

### Place a Limit BUY Order
```bash
python cli.py order --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.01 --price 60000
```

### Place a Limit SELL Order
```bash
python cli.py order --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 4000
```

### Place a Stop-Market Order (Bonus)
```bash
python cli.py order --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.01 --stop-price 65000
```

### Place a Stop-Limit Order (Bonus)
```bash
python cli.py order --symbol BTCUSDT --side BUY --type STOP_LIMIT --quantity 0.01 --price 67000 --stop-price 66500
```

### View Open Orders
```bash
# All open orders
python cli.py orders

# Filtered by symbol
python cli.py orders --symbol BTCUSDT
```

### View Account Balances
```bash
python cli.py account
```

### Interactive Menu (Bonus UX)
```bash
python cli.py interactive
```
Launches a guided menu — no flags needed, prompts you for each field.

---

## Output Example

```
╔══════════════════════════════════════════════════╗
║    Binance Futures Testnet — Trading Bot         ║
║    USDT-M Perpetuals                             ║
╚══════════════════════════════════════════════════╝

────────────────────────────────────────────────────
  📋  ORDER REQUEST — MARKET
────────────────────────────────────────────────────
  symbol             BTCUSDT
  side               BUY
  type               MARKET
  quantity           0.01
────────────────────────────────────────────────────

────────────────────────────────────────────────────
  ✅  ORDER PLACED SUCCESSFULLY
────────────────────────────────────────────────────
  orderId            4751823
  symbol             BTCUSDT
  side               BUY
  type               MARKET
  origQty            0.01
  executedQty        0.01
  avgPrice           67842.3
  status             FILLED
────────────────────────────────────────────────────
```

---

## Logging

Logs are written to `logs/trading_bot.log` with rotation at 5 MB (3 backups kept).

Each log entry captures:
- API request parameters (signature redacted)
- Full API response body
- Validation errors
- Network failures

Console shows INFO level and above. File captures DEBUG level and above.

---

## Assumptions

- Trades are placed in **one-way position mode** (default on Binance Futures Testnet).
- Quantity precision follows exchange minimums; exact lot-size filters are enforced server-side.
- `timeInForce` defaults to `GTC` (Good Till Cancelled) for LIMIT orders.
- Credentials are supplied via environment variables (not hardcoded).
- All API communication uses HTTPS to `https://testnet.binancefuture.com`.

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Missing API keys | Clear message + exit |
| Invalid CLI input | Validation error printed, logged as WARNING |
| Binance API error (e.g. -2019) | Error code + message printed and logged |
| Network timeout | Retried 3× with backoff, then error logged |
| Unexpected exception | Caught, logged as ERROR, exit code 1 |

---

## Requirements

```
requests>=2.31.0
urllib3>=2.0.0
```

No third-party Binance SDK used — all API calls are raw REST with HMAC-SHA256 signing.
