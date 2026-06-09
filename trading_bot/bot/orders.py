"""
orders.py — Order placement and formatting logic.

Sits between the CLI layer and the raw BinanceFuturesClient.
Handles parameter mapping, response parsing, and pretty printing.
"""

from __future__ import annotations

from typing import Optional

from .client import BinanceFuturesClient, BinanceAPIError
from .logging_config import setup_logger

logger = setup_logger("trading_bot.orders")


# ── Response helpers ───────────────────────────────────────────────────────────

def parse_order_response(data: dict) -> dict:
    """Extract the most useful fields from a Binance order response."""
    return {
        "orderId":      data.get("orderId"),
        "clientOrderId": data.get("clientOrderId"),
        "symbol":       data.get("symbol"),
        "side":         data.get("side"),
        "type":         data.get("type"),
        "origQty":      data.get("origQty"),
        "executedQty":  data.get("executedQty"),
        "avgPrice":     data.get("avgPrice"),
        "price":        data.get("price"),
        "stopPrice":    data.get("stopPrice"),
        "status":       data.get("status"),
        "timeInForce":  data.get("timeInForce"),
        "updateTime":   data.get("updateTime"),
    }


def print_order_summary(label: str, params: dict) -> None:
    width = 52
    print(f"\n{'─' * width}")
    print(f"  {label}")
    print(f"{'─' * width}")
    for k, v in params.items():
        if v is not None:
            print(f"  {k:<18} {v}")
    print(f"{'─' * width}\n")


def print_order_result(result: dict, success: bool) -> None:
    width = 52
    status_line = "✅  ORDER PLACED SUCCESSFULLY" if success else "❌  ORDER FAILED"
    print(f"\n{'─' * width}")
    print(f"  {status_line}")
    print(f"{'─' * width}")
    for k, v in result.items():
        if v not in (None, "", "0", "0.00000000"):
            print(f"  {k:<18} {v}")
    print(f"{'─' * width}\n")


# ── Order builder ──────────────────────────────────────────────────────────────

class OrderManager:
    def __init__(self, client: BinanceFuturesClient):
        self._client = client

    def place_market_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
    ) -> dict:
        params = {
            "symbol":   symbol,
            "side":     side,
            "type":     "MARKET",
            "quantity": quantity,
        }
        logger.info(
            "Placing MARKET order — symbol=%s side=%s qty=%s",
            symbol, side, quantity,
        )
        print_order_summary("📋  ORDER REQUEST — MARKET", params)

        try:
            raw = self._client.place_order(**params)
            result = parse_order_response(raw)
            logger.info("MARKET order placed — orderId=%s status=%s", result["orderId"], result["status"])
            print_order_result(result, success=True)
            return result
        except BinanceAPIError as exc:
            logger.error("MARKET order failed — %s", exc)
            print_order_result({"error": str(exc)}, success=False)
            raise
        except Exception as exc:
            logger.error("Unexpected error placing MARKET order — %s", exc)
            raise

    def place_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        time_in_force: str = "GTC",
    ) -> dict:
        params = {
            "symbol":      symbol,
            "side":        side,
            "type":        "LIMIT",
            "quantity":    quantity,
            "price":       price,
            "timeInForce": time_in_force,
        }
        logger.info(
            "Placing LIMIT order — symbol=%s side=%s qty=%s price=%s tif=%s",
            symbol, side, quantity, price, time_in_force,
        )
        print_order_summary("📋  ORDER REQUEST — LIMIT", params)

        try:
            raw = self._client.place_order(**params)
            result = parse_order_response(raw)
            logger.info("LIMIT order placed — orderId=%s status=%s", result["orderId"], result["status"])
            print_order_result(result, success=True)
            return result
        except BinanceAPIError as exc:
            logger.error("LIMIT order failed — %s", exc)
            print_order_result({"error": str(exc)}, success=False)
            raise
        except Exception as exc:
            logger.error("Unexpected error placing LIMIT order — %s", exc)
            raise

    def place_stop_market_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        stop_price: float,
    ) -> dict:
        params = {
            "symbol":    symbol,
            "side":      side,
            "type":      "STOP_MARKET",
            "quantity":  quantity,
            "stopPrice": stop_price,
        }
        logger.info(
            "Placing STOP_MARKET order — symbol=%s side=%s qty=%s stopPrice=%s",
            symbol, side, quantity, stop_price,
        )
        print_order_summary("📋  ORDER REQUEST — STOP MARKET", params)

        try:
            raw = self._client.place_order(**params)
            result = parse_order_response(raw)
            logger.info("STOP_MARKET order placed — orderId=%s status=%s", result["orderId"], result["status"])
            print_order_result(result, success=True)
            return result
        except BinanceAPIError as exc:
            logger.error("STOP_MARKET order failed — %s", exc)
            print_order_result({"error": str(exc)}, success=False)
            raise

    def place_stop_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        stop_price: float,
        time_in_force: str = "GTC",
    ) -> dict:
        params = {
            "symbol":      symbol,
            "side":        side,
            "type":        "STOP",
            "quantity":    quantity,
            "price":       price,
            "stopPrice":   stop_price,
            "timeInForce": time_in_force,
        }
        logger.info(
            "Placing STOP_LIMIT order — symbol=%s side=%s qty=%s price=%s stopPrice=%s",
            symbol, side, quantity, price, stop_price,
        )
        print_order_summary("📋  ORDER REQUEST — STOP LIMIT", params)

        try:
            raw = self._client.place_order(**params)
            result = parse_order_response(raw)
            logger.info("STOP_LIMIT order placed — orderId=%s status=%s", result["orderId"], result["status"])
            print_order_result(result, success=True)
            return result
        except BinanceAPIError as exc:
            logger.error("STOP_LIMIT order failed — %s", exc)
            print_order_result({"error": str(exc)}, success=False)
            raise

    def get_open_orders(self, symbol: Optional[str] = None) -> list:
        logger.info("Fetching open orders — symbol=%s", symbol or "ALL")
        orders = self._client.get_open_orders(symbol)
        if not orders:
            print("\n  No open orders found.\n")
        else:
            print(f"\n  {'─'*52}")
            print(f"  Open Orders ({len(orders)} found)")
            print(f"  {'─'*52}")
            for o in orders:
                print(
                    f"  [{o.get('orderId')}] {o.get('symbol')} "
                    f"{o.get('side')} {o.get('type')} "
                    f"qty={o.get('origQty')} price={o.get('price')} "
                    f"status={o.get('status')}"
                )
            print(f"  {'─'*52}\n")
        return orders
