"""
Input validation logic for trading bot CLI arguments.
"""

from __future__ import annotations

import re
from typing import Optional

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET", "STOP"}  # STOP = Stop-Limit (bonus)

# Binance symbol pattern: e.g. BTCUSDT, ETHUSDT
SYMBOL_RE = re.compile(r"^[A-Z]{3,10}USDT$|^[A-Z]{3,10}BUSD$|^[A-Z]{3,10}BTC$")


class ValidationError(ValueError):
    """Raised when user input fails validation."""
    pass


def validate_symbol(symbol: str) -> str:
    """Normalise and validate a trading symbol."""
    symbol = symbol.strip().upper()
    if not symbol:
        raise ValidationError("Symbol cannot be empty.")
    # Allow any uppercase alphanumeric string of reasonable length (Binance is flexible)
    if not re.match(r"^[A-Z0-9]{3,20}$", symbol):
        raise ValidationError(
            f"Invalid symbol '{symbol}'. Expected format like BTCUSDT, ETHUSDT."
        )
    return symbol


def validate_side(side: str) -> str:
    """Validate order side (BUY / SELL)."""
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValidationError(
            f"Invalid side '{side}'. Must be one of: {', '.join(sorted(VALID_SIDES))}."
        )
    return side


def validate_order_type(order_type: str) -> str:
    """Validate order type."""
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Invalid order type '{order_type}'. "
            f"Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return order_type


def validate_quantity(quantity: str | float) -> float:
    """Validate and parse quantity. Must be a positive number."""
    try:
        qty = float(quantity)
    except (ValueError, TypeError):
        raise ValidationError(f"Invalid quantity '{quantity}'. Must be a positive number.")
    if qty <= 0:
        raise ValidationError(f"Quantity must be greater than zero, got {qty}.")
    return qty


def validate_price(price: Optional[str | float], order_type: str) -> Optional[float]:
    """
    Validate price.
    - Required for LIMIT and STOP (stop-limit) orders.
    - Ignored / None for MARKET and STOP_MARKET orders.
    """
    if order_type in ("MARKET", "STOP_MARKET"):
        return None  # price not needed

    if price is None or str(price).strip() == "":
        raise ValidationError(
            f"Price is required for '{order_type}' orders."
        )
    try:
        p = float(price)
    except (ValueError, TypeError):
        raise ValidationError(f"Invalid price '{price}'. Must be a positive number.")
    if p <= 0:
        raise ValidationError(f"Price must be greater than zero, got {p}.")
    return p


def validate_stop_price(
    stop_price: Optional[str | float], order_type: str
) -> Optional[float]:
    """
    Validate stop price — only required for STOP (stop-limit) orders.
    """
    if order_type != "STOP":
        return None

    if stop_price is None or str(stop_price).strip() == "":
        raise ValidationError("Stop price is required for STOP (stop-limit) orders.")
    try:
        sp = float(stop_price)
    except (ValueError, TypeError):
        raise ValidationError(f"Invalid stop price '{stop_price}'. Must be a positive number.")
    if sp <= 0:
        raise ValidationError(f"Stop price must be greater than zero, got {sp}.")
    return sp


def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: Optional[str | float] = None,
    stop_price: Optional[str | float] = None,
) -> dict:
    """
    Run all validations and return a clean dict of validated parameters.
    Raises ValidationError on the first failure.
    """
    v_symbol = validate_symbol(symbol)
    v_side = validate_side(side)
    v_type = validate_order_type(order_type)
    v_qty = validate_quantity(quantity)
    v_price = validate_price(price, v_type)
    v_stop = validate_stop_price(stop_price, v_type)

    return {
        "symbol": v_symbol,
        "side": v_side,
        "order_type": v_type,
        "quantity": v_qty,
        "price": v_price,
        "stop_price": v_stop,
    }
