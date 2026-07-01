"""
Command line entry point for the trading bot.

Usage examples:

    # Market order
    python -m bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

    # Limit order
    python -m bot.cli --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000

    # Bonus: Stop-Limit order
    python -m bot.cli --symbol BTCUSDT --side SELL --type STOP_LIMIT --quantity 0.01 \\
        --price 59000 --stop-price 59500

    # Try it with no real credentials:
    python -m bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 --dry-run
"""

import argparse
import os
import sys

from bot.client import BinanceClientError, BinanceFuturesTestnetClient
from bot.logging_config import setup_logging
from bot.orders import place_order
from bot.validators import ValidationError, validate_order_args


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading-bot",
        description="Place Market/Limit/Stop-Limit orders on Binance Futures Testnet (USDT-M).",
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, choices=["BUY", "SELL", "buy", "sell"], help="Order side")
    parser.add_argument(
        "--type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_LIMIT", "market", "limit", "stop_limit"],
        help="Order type",
    )
    parser.add_argument("--quantity", required=True, type=float, help="Order quantity")
    parser.add_argument("--price", type=float, default=None, help="Limit price (required for LIMIT/STOP_LIMIT)")
    parser.add_argument(
        "--stop-price", dest="stop_price", type=float, default=None,
        help="Stop trigger price (required for STOP_LIMIT, bonus order type)",
    )
    parser.add_argument("--api-key", dest="api_key", default=os.getenv("BINANCE_API_KEY"),
                         help="Binance Futures Testnet API key (or set BINANCE_API_KEY env var)")
    parser.add_argument("--api-secret", dest="api_secret", default=os.getenv("BINANCE_API_SECRET"),
                         help="Binance Futures Testnet API secret (or set BINANCE_API_SECRET env var)")
    parser.add_argument("--dry-run", action="store_true",
                         help="Simulate the order without calling the real API (no credentials needed)")
    parser.add_argument("--log-level", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                         help="Console log verbosity (file log is always DEBUG)")
    return parser


def main(argv=None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    logger = setup_logging(args.log_level)

    try:
        order = validate_order_args(args)
    except ValidationError as exc:
        logger.error("Input validation failed: %s", exc)
        print(f"Invalid input: {exc}")
        return 1

    try:
        client = BinanceFuturesTestnetClient(
            api_key=args.api_key, api_secret=args.api_secret, dry_run=args.dry_run
        )
        place_order(client, order)
        return 0
    except BinanceClientError as exc:
        logger.error("Order placement failed: %s", exc)
        print(f"Error: {exc}")
        return 2
    except Exception as exc:  # last-resort safety net
        logger.exception("Unexpected error: %s", exc)
        print(f"Unexpected error: {exc}")
        return 3


if __name__ == "__main__":
    sys.exit(main())
