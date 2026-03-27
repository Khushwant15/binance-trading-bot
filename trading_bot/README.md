# Binance Futures Testnet Trading Bot

A clean, production-style Python CLI application for placing orders on Binance Futures Testnet (USDT-M Perpetual). Built with zero external dependencies beyond `requests`.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST API client (signing, HTTP, error handling)
│   ├── orders.py          # Order placement logic (MARKET, LIMIT, STOP-LIMIT)
│   ├── validators.py      # CLI input validation
│   └── logging_config.py  # Rotating file + console logger
├── cli.py                 # CLI entry point (argparse)
├── sample_logs/
│   └── trading_bot.log    # Sample log output (market + limit + stop-limit)
├── logs/                  # Live log output (auto-created on first run)
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Python version

Python **3.9+** is required.

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

Only one dependency: `requests`.

### 3. Get Binance Futures Testnet credentials

1. Visit [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with your GitHub account (or register)
3. Click **API Key** in the top-right corner
4. Generate a new key pair and copy both values

### 4. Set environment variables

**Linux / macOS:**
```bash
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_api_secret_here"
```

**Windows (PowerShell):**
```powershell
$env:BINANCE_API_KEY="your_api_key_here"
$env:BINANCE_API_SECRET="your_api_secret_here"
```

> **Tip:** Add these to your `.bashrc` / `.zshrc` to persist across sessions.

---

## How to Run

All commands are run from the project root (`trading_bot/` directory).

### Test connectivity

```bash
python cli.py ping
```

### View account balances

```bash
python cli.py account
```

### Place a MARKET order

```bash
# Buy 0.001 BTC at market price
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Sell 0.01 ETH at market price
python cli.py place --symbol ETHUSDT --side SELL --type MARKET --quantity 0.01
```

### Place a LIMIT order

```bash
# Sell 0.001 BTC with a limit price of 70,000 USDT (GTC)
python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 70000

# Buy 0.01 ETH with a limit price of 3,200 USDT (IOC)
python cli.py place --symbol ETHUSDT --side BUY --type LIMIT --quantity 0.01 --price 3200 --tif IOC
```

### Place a STOP-LIMIT order *(bonus)*

```bash
# Buy 0.001 BTC: trigger at 67,500, execute at 68,000 (stop-limit)
python cli.py place --symbol BTCUSDT --side BUY --type STOP \
    --quantity 0.001 --price 68000 --stop-price 67500
```

### List open orders

```bash
# All open orders
python cli.py open-orders

# Filtered by symbol
python cli.py open-orders --symbol BTCUSDT
```

### Get help

```bash
python cli.py --help
python cli.py place --help
```

---

## CLI Reference

```
usage: trading_bot [-h] {place,ping,account,open-orders} ...

Subcommands:
  place           Place a new futures order
  ping            Test connectivity to testnet
  account         Show futures account balances
  open-orders     List open orders

place arguments:
  -s/--symbol     Trading pair (e.g. BTCUSDT)          [required]
  --side          BUY or SELL                           [required]
  --type          MARKET | LIMIT | STOP                 [required]
  -q/--quantity   Order quantity (contracts)            [required]
  --price         Limit/stop-limit price                [LIMIT/STOP]
  --stop-price    Stop trigger price                    [STOP only]
  --tif           Time-in-force: GTC (default), IOC, FOK
```

---

## Logging

Every run appends structured logs to `logs/trading_bot.log` (auto-created).

| Destination  | Level  | Contents                                   |
|--------------|--------|--------------------------------------------|
| File         | DEBUG  | Full request params, raw API response body |
| Console      | INFO   | Order summary, status, errors              |

Log rotation: 5 MB max per file, 3 backup files kept.

Sample log entries are provided in `sample_logs/trading_bot.log`.

---

## Error Handling

| Error type              | Behaviour                                               |
|-------------------------|---------------------------------------------------------|
| Missing env vars        | Clear message + exit(1) before any API call             |
| Invalid CLI input       | `ValidationError` caught, friendly message + exit(1)   |
| Binance API error       | `BinanceAPIError` caught, code + message displayed      |
| Network / timeout       | `requests` exception caught and logged                  |
| Unexpected exception    | Caught at CLI layer, logged with full traceback         |

---

## Assumptions

- **Testnet only.** The base URL is hardcoded to `https://testnet.binancefuture.com`. For mainnet, change `TESTNET_BASE_URL` in `bot/client.py`.
- **USDT-M Perpetual Futures only.** Coin-M (`dapi`) is not supported.
- **One-way mode assumed.** If your account is in hedge mode, add `positionSide` to order params.
- **No `python-binance` library.** All API calls are raw `requests` with manual HMAC-SHA256 signing, keeping external dependencies to a minimum.
- **Quantity precision.** Binance enforces per-symbol precision rules. If you receive error `-1111`, adjust your quantity to match the symbol's `stepSize`. For BTCUSDT on testnet, `0.001` is a safe value.

---

## Bonus Feature: Stop-Limit Orders

A third order type (`STOP`) is implemented in `bot/orders.py` as `place_stop_limit_order()`. It maps to Binance's `STOP` futures order type, which places a limit order when a stop (trigger) price is hit.

```bash
python cli.py place --symbol BTCUSDT --side BUY --type STOP \
    --quantity 0.001 --price 68000 --stop-price 67500
```

---

## Requirements

```
requests>=2.31.0
```
