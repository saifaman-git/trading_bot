#!/usr/bin/env python3
"""
cli.py — Command-line entry point for the Binance Futures Testnet Trading Bot.

Usage examples:
  # Market buy
  python cli.py order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

  # Limit sell
  python cli.py order --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 100000

  # Stop-limit buy
  python cli.py order --symbol BTCUSDT --side BUY --type STOP_LIMIT --quantity 0.01 --price 95000 --stop-price 96000

  # View open orders
  python cli.py orders --symbol BTCUSDT

  # Interactive menu
  python cli.py interactive

  # Ping the exchange
  python cli.py ping
"""

from __future__ import annotations

import argparse
import os
import sys

from bot.client import BinanceFuturesClient, BinanceAPIError
from bot.logging_config import setup_logger
from bot.orders import OrderManager
from bot.validators import validate_all, ValidationError

logger = setup_logger("trading_bot.cli")

BANNER = r"""
╔══════════════════════════════════════════════════╗
║    Binance Futures Testnet — Trading Bot         ║
║    USDT-M Perpetuals                             ║
╚══════════════════════════════════════════════════╝
"""


# ── Credential helpers ─────────────────────────────────────────────────────────

def get_credentials() -> tuple[str, str]:
    """Read API credentials from environment variables."""
    key = os.getenv("BINANCE_API_KEY", "").strip()
    secret = os.getenv("BINANCE_API_SECRET", "").strip()
    if not key or not secret:
        print(
            "\n❌  Missing API credentials.\n"
            "    Set environment variables before running:\n\n"
            "      Windows (PowerShell):\n"
            "        $env:BINANCE_API_KEY='your_key'\n"
            "        $env:BINANCE_API_SECRET='your_secret'\n\n"
            "      Mac / Linux:\n"
            "        export BINANCE_API_KEY='your_key'\n"
            "        export BINANCE_API_SECRET='your_secret'\n"
        )
        sys.exit(1)
    return key, secret


def build_client() -> BinanceFuturesClient:
    key, secret = get_credentials()
    return BinanceFuturesClient(api_key=key, api_secret=secret)


# ── Sub-command handlers ───────────────────────────────────────────────────────

def cmd_ping(args: argparse.Namespace) -> None:
    client = build_client()
    logger.info("Pinging Binance Futures Testnet …")
    try:
        client.ping()
        server_time = client.get_server_time()
        print(f"\n  ✅  Connected to Binance Futures Testnet")
        print(f"  🕐  Server time: {server_time}\n")
        logger.info("Ping successful — serverTime=%s", server_time)
    except Exception as exc:
        print(f"\n  ❌  Connection failed: {exc}\n")
        logger.error("Ping failed: %s", exc)
        sys.exit(1)


def cmd_order(args: argparse.Namespace) -> None:
    print(BANNER)

    # Validate inputs
    try:
        clean = validate_all(
            symbol=args.symbol,
            side=args.side,
            order_type=args.type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValidationError as exc:
        print(f"\n  ❌  Validation error: {exc}\n")
        logger.warning("Validation failed: %s", exc)
        sys.exit(1)

    client = build_client()
    manager = OrderManager(client)

    order_type = clean["order_type"]

    try:
        if order_type == "MARKET":
            manager.place_market_order(
                symbol=clean["symbol"],
                side=clean["side"],
                quantity=clean["quantity"],
            )
        elif order_type == "LIMIT":
            manager.place_limit_order(
                symbol=clean["symbol"],
                side=clean["side"],
                quantity=clean["quantity"],
                price=clean["price"],
                time_in_force=args.time_in_force or "GTC",
            )
        elif order_type == "STOP_MARKET":
            manager.place_stop_market_order(
                symbol=clean["symbol"],
                side=clean["side"],
                quantity=clean["quantity"],
                stop_price=clean["stop_price"],
            )
        elif order_type == "STOP_LIMIT":
            manager.place_stop_limit_order(
                symbol=clean["symbol"],
                side=clean["side"],
                quantity=clean["quantity"],
                price=clean["price"],
                stop_price=clean["stop_price"],
                time_in_force=args.time_in_force or "GTC",
            )
    except (BinanceAPIError, Exception) as exc:
        logger.error("Order command failed: %s", exc)
        sys.exit(1)


def cmd_orders(args: argparse.Namespace) -> None:
    print(BANNER)
    client = build_client()
    manager = OrderManager(client)
    try:
        manager.get_open_orders(symbol=args.symbol.upper() if args.symbol else None)
    except Exception as exc:
        print(f"\n  ❌  Failed to fetch orders: {exc}\n")
        logger.error("get_open_orders failed: %s", exc)
        sys.exit(1)


def cmd_account(args: argparse.Namespace) -> None:
    print(BANNER)
    client = build_client()
    try:
        account = client.get_account()
        assets = [a for a in account.get("assets", []) if float(a.get("walletBalance", 0)) > 0]
        print(f"\n  {'─'*52}")
        print(f"  Account Balances (non-zero only)")
        print(f"  {'─'*52}")
        for a in assets:
            print(
                f"  {a['asset']:<8} "
                f"wallet={float(a['walletBalance']):.4f}  "
                f"unrealizedPnl={float(a['unrealizedProfit']):.4f}"
            )
        if not assets:
            print("  No funded assets found.")
        print(f"  {'─'*52}\n")
        logger.info("Account info fetched — %d non-zero assets", len(assets))
    except Exception as exc:
        print(f"\n  ❌  Failed to fetch account: {exc}\n")
        logger.error("account command failed: %s", exc)
        sys.exit(1)


# ── Interactive menu (bonus UX) ────────────────────────────────────────────────

def _prompt(label: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    val = input(f"  {label}{suffix}: ").strip()
    return val or default


def cmd_interactive(args: argparse.Namespace) -> None:
    print(BANNER)
    print("  Interactive mode — type your order details below.")
    print("  Press Ctrl+C at any time to exit.\n")

    client = build_client()
    manager = OrderManager(client)

    while True:
        print("  ┌─────────────────────────────┐")
        print("  │  1. Place Order             │")
        print("  │  2. View Open Orders        │")
        print("  │  3. Account Balances        │")
        print("  │  4. Ping                    │")
        print("  │  5. Exit                    │")
        print("  └─────────────────────────────┘")

        choice = _prompt("Choose an option", "1")

        if choice == "1":
            try:
                symbol    = _prompt("Symbol (e.g. BTCUSDT)", "BTCUSDT")
                side      = _prompt("Side (BUY/SELL)", "BUY")
                otype     = _prompt("Order type (MARKET/LIMIT/STOP_MARKET/STOP_LIMIT)", "MARKET")
                quantity  = _prompt("Quantity", "0.01")
                price     = None
                stop_p    = None

                if otype.upper() in ("LIMIT", "STOP_LIMIT"):
                    price = _prompt("Price")
                if otype.upper() in ("STOP_MARKET", "STOP_LIMIT"):
                    stop_p = _prompt("Stop price")

                clean = validate_all(symbol, side, otype, quantity, price, stop_p)

                ot = clean["order_type"]
                if ot == "MARKET":
                    manager.place_market_order(clean["symbol"], clean["side"], clean["quantity"])
                elif ot == "LIMIT":
                    manager.place_limit_order(clean["symbol"], clean["side"], clean["quantity"], clean["price"])
                elif ot == "STOP_MARKET":
                    manager.place_stop_market_order(clean["symbol"], clean["side"], clean["quantity"], clean["stop_price"])
                elif ot == "STOP_LIMIT":
                    manager.place_stop_limit_order(clean["symbol"], clean["side"], clean["quantity"], clean["price"], clean["stop_price"])

            except ValidationError as exc:
                print(f"\n  ⚠️   {exc}\n")
            except BinanceAPIError as exc:
                print(f"\n  ❌  API Error: {exc}\n")
            except Exception as exc:
                print(f"\n  ❌  Unexpected error: {exc}\n")

        elif choice == "2":
            sym = _prompt("Symbol (leave blank for all)")
            try:
                manager.get_open_orders(sym.upper() if sym else None)
            except Exception as exc:
                print(f"\n  ❌  {exc}\n")

        elif choice == "3":
            # reuse account logic inline
            try:
                account = client.get_account()
                assets = [a for a in account.get("assets", []) if float(a.get("walletBalance", 0)) > 0]
                print(f"\n  {'─'*52}")
                for a in assets:
                    print(f"  {a['asset']:<8} wallet={float(a['walletBalance']):.4f}  unrealizedPnl={float(a['unrealizedProfit']):.4f}")
                if not assets:
                    print("  No funded assets.")
                print(f"  {'─'*52}\n")
            except Exception as exc:
                print(f"\n  ❌  {exc}\n")

        elif choice == "4":
            try:
                client.ping()
                print("  ✅  Exchange is reachable.\n")
            except Exception as exc:
                print(f"  ❌  {exc}\n")

        elif choice == "5":
            print("\n  Goodbye! 👋\n")
            break
        else:
            print("  ⚠️   Invalid choice, please try again.\n")


# ── Argument parser ────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet Trading Bot (USDT-M)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # ── ping ──
    sub.add_parser("ping", help="Test connectivity to the exchange.")

    # ── account ──
    sub.add_parser("account", help="Show account balances.")

    # ── orders ──
    p_orders = sub.add_parser("orders", help="List open orders.")
    p_orders.add_argument("--symbol", help="Filter by symbol (e.g. BTCUSDT)")

    # ── order ──
    p_order = sub.add_parser("order", help="Place a new order.")
    p_order.add_argument("--symbol",     required=True, help="Trading pair, e.g. BTCUSDT")
    p_order.add_argument("--side",       required=True, choices=["BUY", "SELL"], help="BUY or SELL")
    p_order.add_argument(
        "--type", required=True,
        choices=["MARKET", "LIMIT", "STOP_MARKET", "STOP_LIMIT"],
        help="Order type",
    )
    p_order.add_argument("--quantity",   required=True, type=float, help="Order quantity")
    p_order.add_argument("--price",      type=float, default=None, help="Limit price (required for LIMIT / STOP_LIMIT)")
    p_order.add_argument("--stop-price", type=float, default=None, dest="stop_price",
                         help="Stop trigger price (required for STOP_MARKET / STOP_LIMIT)")
    p_order.add_argument("--time-in-force", default="GTC", dest="time_in_force",
                         choices=["GTC", "IOC", "FOK"], help="Time-in-force (default: GTC)")

    # ── interactive ──
    sub.add_parser("interactive", help="Launch interactive menu.")

    return parser


# ── Main ───────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    dispatch = {
        "ping":        cmd_ping,
        "account":     cmd_account,
        "orders":      cmd_orders,
        "order":       cmd_order,
        "interactive": cmd_interactive,
    }
    dispatch[args.command](args)


if __name__ == "__main__":
    main()
