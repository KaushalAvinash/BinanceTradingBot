# Binance Futures Testnet Trading Bot

A clean, structured Python CLI application for placing orders on the **Binance Futures Testnet (USDT-M)**.

---

## Features

- Place **MARKET** and **LIMIT** orders (BUY / SELL)  
- **Bonus:** STOP_MARKET order type  
- **Bonus:** Interactive wizard mode (`python cli.py wizard`)  
- Structured codebase — separate client, orders, validators, and CLI layers  
- Rotating file logging (DEBUG) + coloured console output (INFO)  
- Comprehensive input validation with helpful error messages  
- Full exception handling for API and network errors  

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST API wrapper (signing, requests)
│   ├── orders.py          # Order placement logic + OrderResult dataclass
│   ├── validators.py      # Input validation (symbol, side, qty, price, …)
│   └── logging_config.py  # Rotating file + console logging setup
├── cli.py                 # CLI entry point (argparse, place + wizard cmds)
├── logs/
│   └── trading_bot.log    
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Prerequisites

- Python 3.8+
- A [Binance Futures Testnet](https://testnet.binancefuture.com/) account with API credentials

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Set your API credentials

**Option A — environment variables (recommended):**

```bash
export BINANCE_API_KEY="your_testnet_api_key"
export BINANCE_API_SECRET="your_testnet_api_secret"
```

**Option B — CLI flags** (see examples below)

---

## How to Run

### Place a MARKET order

```bash
python cli.py place \
  --symbol BTCUSDT \
  --side BUY \
  --type MARKET \
  --quantity 0.001
```

### Place a LIMIT order

```bash
python cli.py place \
  --symbol BTCUSDT \
  --side SELL \
  --type LIMIT \
  --quantity 0.001 \
  --price 70000
```

### Place a STOP_MARKET order (bonus)

```bash
python cli.py place \
  --symbol ETHUSDT \
  --side SELL \
  --type STOP_MARKET \
  --quantity 0.01 \
  --stop-price 3000
```

### Interactive wizard mode (bonus)

```bash
python cli.py wizard
```

The wizard walks you through each field interactively and shows a confirmation summary before submitting.

### Pass credentials inline

```bash
python cli.py --api-key YOUR_KEY --api-secret YOUR_SECRET \
  place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Adjust log verbosity

```bash
python cli.py --log-level INFO place ...   # file logs INFO and above only
```

---

## Output Example

```
───────────────────────────────────────────────────────
  Order Request Summary
───────────────────────────────────────────────────────
  Symbol:                BTCUSDT
  Side:                  BUY
  Order Type:            MARKET
  Quantity:              0.001
───────────────────────────────────────────────────────

  ✔  Order placed successfully!

───────────────────────────────────────────────────────
  Order Response Details
───────────────────────────────────────────────────────
  Order ID:              3865128
  Symbol:                BTCUSDT
  Side:                  BUY
  Type:                  MARKET
  Status:                FILLED
  Orig Qty:              0.001
  Executed Qty:          0.001
  Avg Price:             57423.10
───────────────────────────────────────────────────────
```

---

## Assumptions

- The bot targets **Binance Futures Testnet (USDT-M)** only (`https://testnet.binancefuture.com`).
- `timeInForce` is set to `GTC` automatically for LIMIT orders.
- Quantity precision must comply with the symbol's lot size rules on the testnet exchange.
- Credentials are never hard-coded; they must be supplied via env vars or CLI flags.

---

## Log Files

Logs are written to `logs/trading_bot.log`. The file handler captures DEBUG-level detail (API request params, raw responses). The console shows INFO and above only.

