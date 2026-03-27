#!/usr/bin/env python3
"""
cli.py — Command-line entry point for the Binance Futures Testnet Trading Bot.

Usage examples
--------------
# Market BUY
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Limit SELL
python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 70000

# Stop-Limit BUY (bonus)
python cli.py place --symbol BTCUSDT --side BUY --type STOP --quantity 0.001 \\
    --price 68000 --stop-price 67500

# Utility subcommands
python cli.py ping
python cli.py account
python cli.py open-orders --symbol BTCUSDT
"""

from __future__ import annotations

import argparse
import os
import sys

from bot.client import BinanceClient, BinanceAPIError
from bot.logging_config import setup_logger
from bot.orders import place_order
from bot.validators import ValidationError, validate_all

logger = setup_logger("trading_bot.cli")

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

BANNER = r"""
╔══════════════════════════════════════════════════════╗
║   Binance Futures Testnet Trading Bot                ║
║   USDT-M Perpetual Futures                           ║
╚══════════════════════════════════════════════════════╝
"""


def get_client() -> BinanceClient:
    """
    Build a BinanceClient from environment variables.

    Set these before running:
        export BINANCE_API_KEY="your_key"
        export BINANCE_API_SECRET="your_secret"
    """
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()

    if not api_key or not api_secret:
        print(
            "\n  ❌  ERROR: Missing API credentials.\n"
            "  Please set environment variables:\n"
            "      export BINANCE_API_KEY='your_key'\n"
            "      export BINANCE_API_SECRET='your_secret'\n"
        )
        logger.error("BINANCE_API_KEY or BINANCE_API_SECRET not set.")
        sys.exit(1)

    return BinanceClient(api_key=api_key, api_secret=api_secret)


# ---------------------------------------------------------------------------
# Sub-command handlers
# ---------------------------------------------------------------------------

def cmd_ping(args: argparse.Namespace) -> None:
    """Test connectivity to Binance Futures Testnet."""
    client = get_client()
    print(BANNER)
    reachable = client.ping()
    if reachable:
        print("  ✅  Testnet is reachable.\n")
    else:
        print("  ❌  Testnet unreachable. Check your connection.\n")
        sys.exit(1)


def cmd_account(args: argparse.Namespace) -> None:
    """Display futures account balance summary."""
    client = get_client()
    print(BANNER)
    try:
        account = client.get_account()
        assets = [a for a in account.get("assets", []) if float(a.get("walletBalance", 0)) > 0]
        print("  ACCOUNT BALANCES (non-zero):")
        print("  " + "-" * 50)
        for asset in assets:
            print(
                f"  {asset['asset']:<8}  wallet={asset['walletBalance']:<16}"
                f"  unrealisedPnl={asset.get('unrealizedProfit', 'N/A')}"
            )
        if not assets:
            print("  No funded asset found. Fund your testnet account first.")
        print()
    except BinanceAPIError as exc:
        print(f"\n  ❌  API Error: {exc}\n")
        sys.exit(1)


def cmd_open_orders(args: argparse.Namespace) -> None:
    """List open orders for a symbol (or all symbols)."""
    client = get_client()
    print(BANNER)
    try:
        orders = client.get_open_orders(symbol=args.symbol or None)
        if not orders:
            print("  No open orders found.\n")
            return
        print(f"  OPEN ORDERS ({len(orders)} found):")
        print("  " + "-" * 60)
        for o in orders:
            print(
                f"  [{o['orderId']}]  {o['symbol']}  {o['side']}  {o['type']}"
                f"  qty={o['origQty']}  price={o['price']}  status={o['status']}"
            )
        print()
    except BinanceAPIError as exc:
        print(f"\n  ❌  API Error: {exc}\n")
        sys.exit(1)


def cmd_place(args: argparse.Namespace) -> None:
    """Validate inputs and place an order."""
    print(BANNER)

    # ---- Validation ----
    try:
        validated = validate_all(
            symbol=args.symbol,
            side=args.side,
            order_type=args.type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValidationError as exc:
        print(f"\n  ❌  Validation Error: {exc}\n")
        logger.warning("Validation failed: %s", exc)
        sys.exit(1)

    logger.info("Validated inputs: %s", validated)

    client = get_client()

    # ---- Test connectivity ----
    if not client.ping():
        print("\n  ❌  Cannot reach testnet. Check your internet connection.\n")
        sys.exit(1)

    # ---- Place order ----
    try:
        place_order(
            client=client,
            symbol=validated["symbol"],
            side=validated["side"],
            order_type=validated["order_type"],
            quantity=validated["quantity"],
            price=validated.get("price"),
            stop_price=validated.get("stop_price"),
            time_in_force=args.tif,
        )
    except BinanceAPIError as exc:
        print(f"\n  ❌  API Error {exc.code}: {exc.msg}\n")
        logger.error("Order failed — API error: %s", exc)
        sys.exit(1)
    except ValueError as exc:
        print(f"\n  ❌  Order Error: {exc}\n")
        logger.error("Order failed — value error: %s", exc)
        sys.exit(1)
    except Exception as exc:
        print(f"\n  ❌  Unexpected error: {exc}\n")
        logger.exception("Unexpected error during order placement.")
        sys.exit(1)


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet Trading Bot — USDT-M Perpetual",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Market BUY
  python cli.py place -s BTCUSDT --side BUY --type MARKET -q 0.001

  # Limit SELL
  python cli.py place -s BTCUSDT --side SELL --type LIMIT -q 0.001 --price 70000

  # Stop-Limit BUY (bonus)
  python cli.py place -s BTCUSDT --side BUY --type STOP -q 0.001 \\
      --price 68000 --stop-price 67500

  # Ping testnet
  python cli.py ping

  # Account info
  python cli.py account

  # Open orders
  python cli.py open-orders --symbol BTCUSDT
        """,
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # ---- place ----
    place_parser = subparsers.add_parser(
        "place",
        help="Place a new futures order",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    place_parser.add_argument(
        "-s", "--symbol",
        required=True,
        metavar="SYMBOL",
        help="Trading pair symbol (e.g. BTCUSDT)",
    )
    place_parser.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL"],
        type=str.upper,
        help="Order side: BUY or SELL",
    )
    place_parser.add_argument(
        "--type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP"],
        type=str.upper,
        metavar="TYPE",
        help="Order type: MARKET | LIMIT | STOP (stop-limit, bonus)",
    )
    place_parser.add_argument(
        "-q", "--quantity",
        required=True,
        type=float,
        metavar="QTY",
        help="Order quantity (number of contracts)",
    )
    place_parser.add_argument(
        "--price",
        type=float,
        default=None,
        metavar="PRICE",
        help="Limit price (required for LIMIT and STOP orders)",
    )
    place_parser.add_argument(
        "--stop-price",
        type=float,
        default=None,
        dest="stop_price",
        metavar="STOP_PRICE",
        help="Stop trigger price (required for STOP orders)",
    )
    place_parser.add_argument(
        "--tif",
        default="GTC",
        choices=["GTC", "IOC", "FOK"],
        metavar="TIF",
        help="Time-in-force for limit orders: GTC (default) | IOC | FOK",
    )
    place_parser.set_defaults(func=cmd_place)

    # ---- ping ----
    ping_parser = subparsers.add_parser("ping", help="Test connectivity to testnet")
    ping_parser.set_defaults(func=cmd_ping)

    # ---- account ----
    acct_parser = subparsers.add_parser("account", help="Show futures account balances")
    acct_parser.set_defaults(func=cmd_account)

    # ---- open-orders ----
    oo_parser = subparsers.add_parser("open-orders", help="List open orders")
    oo_parser.add_argument(
        "--symbol",
        default=None,
        metavar="SYMBOL",
        help="Filter by symbol (optional)",
    )
    oo_parser.set_defaults(func=cmd_open_orders)

    return parser


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    logger.debug("CLI args: %s", vars(args))
    args.func(args)


if __name__ == "__main__":
    main()
