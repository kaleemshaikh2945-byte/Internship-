"""
Order construction and placement logic.

This module sits between the validated CLI input and the low-level
BinanceFuturesTestnetClient. It is responsible for:
    - Turning a normalized parameter dict into a Binance Futures API payload
    - Placing the order through the client
    - Printing a clean, human-readable summary/result to the console
"""

import logging

from bot.client import BinanceClientError, BinanceFuturesTestnetClient

logger = logging.getLogger("trading_bot")


def build_order_params(order: dict) -> dict:
    """
    Convert our normalized internal dict (see validators.validate_order_args)
    into the exact kwargs expected by python-binance's futures_create_order().
    """
    params = {
        "symbol": order["symbol"],
        "side": order["side"],
        "type": order["order_type"] if order["order_type"] != "STOP_LIMIT" else "STOP",
        "quantity": order["quantity"],
    }

    if order["order_type"] == "LIMIT":
        params["price"] = order["price"]
        params["timeInForce"] = "GTC"  # Good-Til-Canceled

    elif order["order_type"] == "STOP_LIMIT":
        params["price"] = order["price"]
        params["stopPrice"] = order["stop_price"]
        params["timeInForce"] = "GTC"

    # MARKET orders need only symbol/side/type/quantity.
    return params


def print_order_summary(order: dict) -> None:
    print("\n--- Order Request Summary ---")
    print(f"  Symbol       : {order['symbol']}")
    print(f"  Side         : {order['side']}")
    print(f"  Type         : {order['order_type']}")
    print(f"  Quantity     : {order['quantity']}")
    if order.get("price") is not None:
        print(f"  Price        : {order['price']}")
    if order.get("stop_price") is not None:
        print(f"  Stop Price   : {order['stop_price']}")
    print("------------------------------\n")


def print_order_result(response: dict) -> None:
    print("--- Order Response ---")
    print(f"  Order ID       : {response.get('orderId')}")
    print(f"  Status         : {response.get('status')}")
    print(f"  Executed Qty   : {response.get('executedQty', 'N/A')}")
    avg_price = response.get("avgPrice") or response.get("price") or "N/A"
    print(f"  Avg/Order Price: {avg_price}")
    print("-----------------------\n")


def place_order(client: BinanceFuturesTestnetClient, order: dict) -> dict:
    """
    High-level entry point used by the CLI: builds the API payload, submits
    it, prints a summary + result, and returns the raw response.

    Raises BinanceClientError on failure (already logged by the client).
    """
    print_order_summary(order)
    params = build_order_params(order)

    try:
        response = client.place_order(params)
    except BinanceClientError:
        print("Order FAILED. See log file for details.\n")
        raise

    print_order_result(response)
    print("Order placed SUCCESSFULLY.\n")
    return response
