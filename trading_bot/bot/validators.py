"""
validators.py — Input validation for CLI arguments and order parameters.
"""

from __future__ import annotations

from typing import Optional

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET", "STOP_LIMIT"}

# Binance Futures minimum quantity / price tick rules vary per symbol.
# We do lightweight sanity checks here; the exchange enforces exact filters.
MIN_QUANTITY = 0.0001
MIN_PRICE = 0.01


class ValidationError(ValueError):
    """Raised when user-supplied input fails validation."""


def validate_symbol(symbol: str) -> str:
    s = symbol.strip().upper()
    if not s or not s.isalnum():
        raise ValidationError(
            f"Invalid symbol '{symbol}'. Must be alphanumeric, e.g. BTCUSDT."
        )
    return s


def validate_side(side: str) -> str:
    s = side.strip().upper()
    if s not in VALID_SIDES:
        raise ValidationError(
            f"Invalid side '{side}'. Must be one of: {', '.join(sorted(VALID_SIDES))}."
        )
    return s


def validate_order_type(order_type: str) -> str:
    t = order_type.strip().upper()
    if t not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Invalid order type '{order_type}'. "
            f"Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return t


def validate_quantity(quantity: str | float) -> float:
    try:
        qty = float(quantity)
    except (ValueError, TypeError):
        raise ValidationError(f"Invalid quantity '{quantity}'. Must be a positive number.")
    if qty <= 0:
        raise ValidationError(f"Quantity must be greater than 0, got {qty}.")
    if qty < MIN_QUANTITY:
        raise ValidationError(f"Quantity {qty} is below minimum allowed ({MIN_QUANTITY}).")
    return qty


def validate_price(price: str | float | None, order_type: str) -> Optional[float]:
    order_type = order_type.upper()
    requires_price = {"LIMIT", "STOP_LIMIT"}

    if order_type in requires_price:
        if price is None:
            raise ValidationError(f"Price is required for {order_type} orders.")
        try:
            p = float(price)
        except (ValueError, TypeError):
            raise ValidationError(f"Invalid price '{price}'. Must be a positive number.")
        if p <= 0:
            raise ValidationError(f"Price must be greater than 0, got {p}.")
        if p < MIN_PRICE:
            raise ValidationError(f"Price {p} is below minimum allowed ({MIN_PRICE}).")
        return p

    if price is not None:
        # Warn but don't block — price is simply ignored for MARKET/STOP_MARKET
        pass

    return None


def validate_stop_price(stop_price: str | float | None, order_type: str) -> Optional[float]:
    order_type = order_type.upper()
    requires_stop = {"STOP_MARKET", "STOP_LIMIT"}

    if order_type in requires_stop:
        if stop_price is None:
            raise ValidationError(f"Stop price is required for {order_type} orders.")
        try:
            sp = float(stop_price)
        except (ValueError, TypeError):
            raise ValidationError(f"Invalid stop price '{stop_price}'. Must be a positive number.")
        if sp <= 0:
            raise ValidationError(f"Stop price must be greater than 0, got {sp}.")
        return sp

    return None


def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: str | float | None = None,
    stop_price: str | float | None = None,
) -> dict:
    """Run all validations and return a clean params dict."""
    clean_symbol = validate_symbol(symbol)
    clean_side = validate_side(side)
    clean_type = validate_order_type(order_type)
    clean_qty = validate_quantity(quantity)
    clean_price = validate_price(price, clean_type)
    clean_stop = validate_stop_price(stop_price, clean_type)

    return {
        "symbol": clean_symbol,
        "side": clean_side,
        "order_type": clean_type,
        "quantity": clean_qty,
        "price": clean_price,
        "stop_price": clean_stop,
    }
