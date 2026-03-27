"""
Order placement logic — sits between the CLI and the raw API client.
Each function builds the correct parameter dict for its order type
and delegates to BinanceClient.place_order().
"""

from __future__ import annotations

from typing import Optional

from bot.client import BinanceClient
from bot.logging_config import setup_logger

logger = setup_logger("trading_bot.orders")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _format_order_response(response: dict) -> str:
    """Return a human-readable summary of an order response."""
    lines = [
        "",
        "=" * 56,
        "  ORDER RESPONSE",
        "=" * 56,
        f"  Order ID     : {response.get('orderId', 'N/A')}",
        f"  Client OID   : {response.get('clientOrderId', 'N/A')}",
        f"  Symbol       : {response.get('symbol', 'N/A')}",
        f"  Side         : {response.get('side', 'N/A')}",
        f"  Type         : {response.get('type', 'N/A')}",
        f"  Status       : {response.get('status', 'N/A')}",
        f"  Orig Qty     : {response.get('origQty', 'N/A')}",
        f"  Executed Qty : {response.get('executedQty', 'N/A')}",
        f"  Avg Price    : {response.get('avgPrice', 'N/A')}",
        f"  Price        : {response.get('price', 'N/A')}",
        f"  Stop Price   : {response.get('stopPrice', 'N/A')}",
        f"  Time In Force: {response.get('timeInForce', 'N/A')}",
        f"  Created At   : {response.get('updateTime', 'N/A')} (ms)",
        "=" * 56,
    ]
    return "\n".join(lines)


def _print_request_summary(label: str, params: dict) -> None:
    lines = [
        "",
        "-" * 56,
        f"  ORDER REQUEST — {label}",
        "-" * 56,
    ]
    for k, v in params.items():
        lines.append(f"  {k:<18}: {v}")
    lines.append("-" * 56)
    print("\n".join(lines))


# ---------------------------------------------------------------------------
# Market Order
# ---------------------------------------------------------------------------

def place_market_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: float,
) -> dict:
    """
    Place a MARKET order on Binance Futures.

    Parameters
    ----------
    client   : BinanceClient instance
    symbol   : e.g. "BTCUSDT"
    side     : "BUY" or "SELL"
    quantity : number of contracts / coins
    """
    params = {
        "symbol": symbol,
        "side": side,
        "type": "MARKET",
        "quantity": quantity,
    }

    _print_request_summary("MARKET", params)
    logger.info("Submitting MARKET order: %s", params)

    response = client.place_order(**params)

    print(_format_order_response(response))
    print(f"\n  ✅  MARKET order placed successfully — orderId={response.get('orderId')}\n")
    logger.info("MARKET order confirmed: %s", response)
    return response


# ---------------------------------------------------------------------------
# Limit Order
# ---------------------------------------------------------------------------

def place_limit_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: float,
    price: float,
    time_in_force: str = "GTC",
) -> dict:
    """
    Place a LIMIT order on Binance Futures.

    Parameters
    ----------
    client        : BinanceClient instance
    symbol        : e.g. "BTCUSDT"
    side          : "BUY" or "SELL"
    quantity      : number of contracts / coins
    price         : limit price
    time_in_force : GTC (default) | IOC | FOK
    """
    params = {
        "symbol": symbol,
        "side": side,
        "type": "LIMIT",
        "quantity": quantity,
        "price": price,
        "timeInForce": time_in_force,
    }

    _print_request_summary("LIMIT", params)
    logger.info("Submitting LIMIT order: %s", params)

    response = client.place_order(**params)

    print(_format_order_response(response))
    print(f"\n  ✅  LIMIT order placed successfully — orderId={response.get('orderId')}\n")
    logger.info("LIMIT order confirmed: %s", response)
    return response


# ---------------------------------------------------------------------------
# Stop-Limit Order (BONUS)
# ---------------------------------------------------------------------------

def place_stop_limit_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: float,
    price: float,
    stop_price: float,
    time_in_force: str = "GTC",
) -> dict:
    """
    Place a STOP (stop-limit) order on Binance Futures.

    The order becomes a LIMIT order at `price` once the market
    reaches `stop_price`.

    Parameters
    ----------
    client        : BinanceClient instance
    symbol        : e.g. "BTCUSDT"
    side          : "BUY" or "SELL"
    quantity      : number of contracts / coins
    price         : limit price (executed at this price or better)
    stop_price    : trigger price
    time_in_force : GTC (default) | IOC | FOK
    """
    params = {
        "symbol": symbol,
        "side": side,
        "type": "STOP",
        "quantity": quantity,
        "price": price,
        "stopPrice": stop_price,
        "timeInForce": time_in_force,
    }

    _print_request_summary("STOP-LIMIT (BONUS)", params)
    logger.info("Submitting STOP-LIMIT order: %s", params)

    response = client.place_order(**params)

    print(_format_order_response(response))
    print(f"\n  ✅  STOP-LIMIT order placed successfully — orderId={response.get('orderId')}\n")
    logger.info("STOP-LIMIT order confirmed: %s", response)
    return response


# ---------------------------------------------------------------------------
# Dispatcher
# ---------------------------------------------------------------------------

def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
    stop_price: Optional[float] = None,
    time_in_force: str = "GTC",
) -> dict:
    """
    Unified dispatcher — routes to the appropriate order function
    based on `order_type`.
    """
    order_type = order_type.upper()

    if order_type == "MARKET":
        return place_market_order(client, symbol, side, quantity)

    elif order_type == "LIMIT":
        if price is None:
            raise ValueError("Price is required for LIMIT orders.")
        return place_limit_order(client, symbol, side, quantity, price, time_in_force)

    elif order_type == "STOP":
        if price is None or stop_price is None:
            raise ValueError("Both price and stop_price are required for STOP orders.")
        return place_stop_limit_order(
            client, symbol, side, quantity, price, stop_price, time_in_force
        )

    else:
        raise ValueError(f"Unsupported order type: '{order_type}'. Use MARKET, LIMIT, or STOP.")
