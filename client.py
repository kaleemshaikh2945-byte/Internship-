"""
Thin wrapper around the Binance Futures Testnet REST API.

Responsibilities of this module (the "API layer"):
    - Own the authenticated client / credentials
    - Translate our internal order dict into a Binance Futures API call
    - Log every outgoing request and incoming response/error
    - Normalize errors into a single BinanceClientError type

Nothing in here knows about argparse or the CLI - it is fully reusable
(e.g. it could be imported by a Flask app or a Jupyter notebook).
"""

import logging
from typing import Optional

try:
    from binance.client import Client
    from binance.exceptions import BinanceAPIException, BinanceOrderException
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "python-binance is required. Install it with: pip install python-binance"
    ) from exc

logger = logging.getLogger("trading_bot")

FUTURES_TESTNET_BASE_URL = "https://testnet.binancefuture.com"


class BinanceClientError(Exception):
    """Raised for any error talking to the Binance Futures Testnet API."""


class DryRunResponse(dict):
    """Marker dict subclass so callers can tell a dry-run response apart."""


class BinanceFuturesTestnetClient:
    """
    Wraps `binance.client.Client`, pointed at the USDT-M Futures Testnet.

    Parameters
    ----------
    api_key, api_secret:
        Credentials generated from https://testnet.binancefuture.com
    dry_run:
        If True, no network call is made; a realistic mock response is
        returned instead and logged. Useful for demos / CI without
        real credentials.
    """

    def __init__(self, api_key: Optional[str], api_secret: Optional[str], dry_run: bool = False):
        self.dry_run = dry_run
        self._order_seq = 1000000

        if dry_run:
            logger.warning("Running in DRY-RUN mode: no real API calls will be made.")
            self.client = None
            return

        if not api_key or not api_secret:
            raise BinanceClientError(
                "API key/secret are required unless --dry-run is used. "
                "Set BINANCE_API_KEY / BINANCE_API_SECRET env vars or pass --api-key/--api-secret."
            )

        self.client = Client(api_key, api_secret, testnet=True)
        # Belt-and-braces: explicitly point the futures endpoint at testnet,
        # in case the installed python-binance version needs it set manually.
        self.client.FUTURES_URL = FUTURES_TESTNET_BASE_URL + "/fapi"

    def place_order(self, order: dict) -> dict:
        """
        Submit an order to Binance Futures Testnet.

        `order` is the normalized dict produced by bot.orders.build_order_params().
        Returns the raw response dict from Binance (or a mock dict in dry-run mode).
        Raises BinanceClientError on any failure.
        """
        logger.info(
            "Placing order -> symbol=%s side=%s type=%s qty=%s price=%s stopPrice=%s",
            order.get("symbol"),
            order.get("side"),
            order.get("type"),
            order.get("quantity"),
            order.get("price"),
            order.get("stopPrice"),
        )
        logger.debug("Full order request payload: %s", order)

        if self.dry_run:
            return self._mock_response(order)

        try:
            response = self.client.futures_create_order(**order)
            logger.info(
                "Order accepted -> orderId=%s status=%s",
                response.get("orderId"),
                response.get("status"),
            )
            logger.debug("Full order response payload: %s", response)
            return response
        except (BinanceAPIException, BinanceOrderException) as exc:
            logger.error("Binance API rejected the order: %s", exc)
            raise BinanceClientError(f"Binance API error: {exc}") from exc
        except Exception as exc:  # network errors, timeouts, etc.
            logger.error("Network/unexpected error placing order: %s", exc)
            raise BinanceClientError(f"Network or unexpected error: {exc}") from exc

    def get_symbol_price(self, symbol: str) -> Optional[float]:
        """Convenience helper: fetch current mark price for a symbol (used for dry-run mocks)."""
        if self.dry_run:
            return 50000.0
        try:
            ticker = self.client.futures_mark_price(symbol=symbol)
            return float(ticker["markPrice"])
        except Exception as exc:
            logger.warning("Could not fetch mark price for %s: %s", symbol, exc)
            return None

    def _mock_response(self, order: dict) -> dict:
        """Build a realistic-looking response for --dry-run demos/tests."""
        self._order_seq += 1
        price = order.get("price") or self.get_symbol_price(order["symbol"]) or 0.0
        response = DryRunResponse(
            orderId=self._order_seq,
            symbol=order["symbol"],
            status="FILLED" if order["type"] == "MARKET" else "NEW",
            clientOrderId=f"dryrun_{self._order_seq}",
            price=str(price if order["type"] != "MARKET" else 0),
            avgPrice=str(price) if order["type"] == "MARKET" else "0",
            origQty=str(order["quantity"]),
            executedQty=str(order["quantity"]) if order["type"] == "MARKET" else "0",
            side=order["side"],
            type=order["type"],
            timeInForce=order.get("timeInForce", "GTC"),
        )
        logger.info(
            "[DRY-RUN] Simulated order response -> orderId=%s status=%s",
            response["orderId"],
            response["status"],
        )
        logger.debug("[DRY-RUN] Full simulated response payload: %s", dict(response))
        return response
