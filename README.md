# Simplified Trading Bot — Binance Futures Testnet (USDT-M)

A small, cleanly structured Python CLI application that places **Market**,
**Limit**, and (bonus) **Stop-Limit** orders on the Binance USDT-M Futures
Testnet, with input validation, structured logging, and error handling.

## Project Structure

```
trading_bot/
  bot/
    __init__.py
    client.py           # Binance API wrapper (auth, request/response, error handling)
    orders.py            # Order construction, placement, console output
    validators.py        # CLI input validation
    logging_config.py    # Logging setup (console + rotating file)
    cli.py                # argparse CLI entry point
  logs/
    trading_bot.log               # Full combined log (auto-generated / rotates at 5MB)
    sample_market_order.log       # Extracted sample: one MARKET order
    sample_limit_order.log        # Extracted sample: one LIMIT order
    sample_stop_limit_order_bonus.log  # Extracted sample: bonus STOP_LIMIT order
    sample_validation_error.log   # Extracted sample: rejected invalid input
  README.md
  requirements.txt
```

This mirrors the suggested layout in the assignment, split into a clear
**API/client layer** (`client.py`) and a **command/CLI layer** (`cli.py`,
`orders.py`), so the core logic is reusable outside the CLI (e.g. from a
script or notebook).

## Setup

### 1. Create a Binance Futures Testnet account and API key
1. Go to https://testnet.binancefuture.com and log in with GitHub.
2. Once inside, generate an **API Key** and **API Secret** from the API
   Management panel.
3. (Optional) Use the testnet faucet to top up your test USDT balance.

### 2. Install Python and dependencies
Requires **Python 3.9+**.

```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Provide credentials
Either export environment variables:

```bash
export BINANCE_API_KEY="your_testnet_api_key"
export BINANCE_API_SECRET="your_testnet_api_secret"
```

or pass them directly on the command line with `--api-key` / `--api-secret`.

> The client is hard-wired to use the Futures **Testnet** endpoint
> (`https://testnet.binancefuture.com`) via `python-binance`'s built-in
> `testnet=True` flag — it will never touch the live/production API.

## How to Run

Run as a module from the project root (`trading_bot/`):

```bash
# Market order (BUY)
python -m bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

# Limit order (SELL)
python -m bot.cli --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.02 --price 60000

# Bonus: Stop-Limit order (SELL)
python -m bot.cli --symbol ETHUSDT --side SELL --type STOP_LIMIT --quantity 0.5 \
    --price 3200 --stop-price 3250
```

### CLI Arguments

| Flag | Required | Description |
|---|---|---|
| `--symbol` | yes | Trading pair, e.g. `BTCUSDT` |
| `--side` | yes | `BUY` or `SELL` |
| `--type` | yes | `MARKET`, `LIMIT`, or `STOP_LIMIT` (bonus) |
| `--quantity` | yes | Order quantity (must be > 0) |
| `--price` | for LIMIT/STOP_LIMIT | Limit price |
| `--stop-price` | for STOP_LIMIT | Stop trigger price |
| `--api-key` / `--api-secret` | no* | Overrides env vars |
| `--dry-run` | no | Simulate without calling the real API (no credentials needed) |
| `--log-level` | no | Console verbosity: `DEBUG`/`INFO`/`WARNING`/`ERROR` (default `INFO`) |

\* Required unless `--dry-run` is used.

### Try it instantly with `--dry-run` (no API keys needed)

```bash
python -m bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 --dry-run
```

This exercises the full validation → logging → order-building pipeline and
prints a realistic mock response, without needing real testnet credentials
or network access. It's how the sample logs in `logs/` were generated in
this sandboxed environment (see **Assumptions** below).

## Sample Output

```
--- Order Request Summary ---
  Symbol       : BTCUSDT
  Side         : BUY
  Type         : MARKET
  Quantity     : 0.01
------------------------------

--- Order Response ---
  Order ID       : 1000001
  Status         : FILLED
  Executed Qty   : 0.01
  Avg/Order Price: 50000.0
-----------------------

Order placed SUCCESSFULLY.
```

## Logging

- Every order attempt logs a **request** line, a **response/error** line,
  and full payloads at `DEBUG` level.
- Console shows concise `INFO`-level messages; the log file
  (`logs/trading_bot.log`) captures everything down to `DEBUG`, including
  module/function/line number, for auditing and debugging.
- The file handler rotates at 5 MB (keeps 3 backups) so logs don't grow
  unbounded during long-running use.
- See `logs/sample_market_order.log` and `logs/sample_limit_order.log` for
  the two required sample logs, plus the bonus Stop-Limit and a rejected
  invalid-input example.

## Error Handling & Validation

- **Input validation** (`validators.py`): symbol format, side, order type,
  quantity > 0, price required for LIMIT/STOP_LIMIT, stop-price required
  for STOP_LIMIT. Invalid input is rejected before any network call, with
  a clear message and a logged `ERROR` line.
- **API errors**: `BinanceAPIException` / `BinanceOrderException` from
  python-binance are caught, logged, and re-raised as a single
  `BinanceClientError` so the CLI only needs to handle one exception type.
- **Network errors**: any other exception during the request (timeouts,
  connection errors) is also caught, logged, and surfaced as
  `BinanceClientError`.
- The CLI's `main()` has a top-level `try/except` safety net so unexpected
  errors never produce a raw traceback for the end user — they're logged
  with `logger.exception(...)` and printed as a friendly message.

## Bonus Implemented

**Third order type — Stop-Limit** (`--type STOP_LIMIT`): requires both
`--price` (the limit price once triggered) and `--stop-price` (the trigger
price). Internally mapped to Binance Futures' `STOP` order type with
`price` + `stopPrice` + `timeInForce=GTC`.

## Assumptions

1. **USDT-M Futures only** — the bot targets `/fapi` (USDT-margined
   futures), not COIN-M futures or Spot.
2. **`--dry-run` mode** was added so the bot (and its required log files)
   could be fully exercised and verified in this environment, which does
   not have outbound network access to `testnet.binancefuture.com`. With
   real API credentials and network access, removing `--dry-run` uses the
   exact same code path against the live Futures Testnet — only the
   `client.place_order()` call target changes (mocked vs. real HTTP call
   inside `python-binance`).
3. **LIMIT orders default to `GTC`** (Good-Til-Canceled) time-in-force,
   since the assignment didn't specify one.
4. Quantity/price precision (`LOT_SIZE` / `PRICE_FILTER` exchange rules)
   is left to Binance's own API validation rather than re-implemented
   client-side, to keep the exercise focused per the "simplified" scope.
5. Symbol format is validated generically (`^[A-Z0-9]{5,20}$`) rather than
   against a live exchange-info symbol list, to avoid an extra network
   call on every invocation.

## Running Tests / Sanity Checks

No formal test suite was required by the brief; the `--dry-run` flag
doubles as a fast, dependency-free smoke test:

```bash
python -m bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 --dry-run
python -m bot.cli --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.02 --price 60000 --dry-run
python -m bot.cli --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.01 --dry-run   # missing --price -> validation error
```
