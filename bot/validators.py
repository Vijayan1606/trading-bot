"""
Input validation for trading bot CLI parameters.
All validation functions raise ValueError with descriptive messages on failure.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Optional

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_LOSS_LIMIT"}


class ValidationError(ValueError):
    """Raised when user-supplied input fails validation."""


def validate_symbol(symbol: str) -> str:
    """Normalise and basic-validate a trading symbol (e.g. 'btcusdt' → 'BTCUSDT')."""
    symbol = symbol.strip().upper()
    if not symbol.isalpha() or len(symbol) < 5:
        raise ValidationError(
            f"Invalid symbol '{symbol}'. Expected an alphabetic pair like BTCUSDT."
        )
    return symbol


def validate_side(side: str) -> str:
    """Validate order side: BUY or SELL."""
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValidationError(
            f"Invalid side '{side}'. Must be one of: {', '.join(sorted(VALID_SIDES))}."
        )
    return side


def validate_order_type(order_type: str) -> str:
    """Validate order type: MARKET, LIMIT, or STOP_MARKET."""
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Invalid order type '{order_type}'. "
            f"Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return order_type


def validate_quantity(quantity: str | float) -> str:
    """Validate and return quantity as a string (Binance expects string values)."""
    try:
        qty = Decimal(str(quantity))
    except InvalidOperation:
        raise ValidationError(f"Invalid quantity '{quantity}'. Must be a positive number.")
    if qty <= 0:
        raise ValidationError(f"Quantity must be greater than zero, got {qty}.")
    return str(qty)


def validate_price(price: Optional[str | float], order_type: str) -> Optional[str]:
    """
    Validate price depending on order type.
    - LIMIT / STOP_MARKET: price is required and must be > 0.
    - MARKET: price must be absent (or None).
    """
    order_type = order_type.strip().upper()

    if order_type == "MARKET":
        if price is not None:
            raise ValidationError(
                "Price must not be provided for MARKET orders."
            )
        return None

    # LIMIT / STOP_LOSS_LIMIT require a price
    if price is None:
        raise ValidationError(
            f"Price is required for {order_type} orders."
        )
    try:
        p = Decimal(str(price))
    except InvalidOperation:
        raise ValidationError(f"Invalid price '{price}'. Must be a positive number.")
    if p <= 0:
        raise ValidationError(f"Price must be greater than zero, got {p}.")
    return str(p)


def validate_stop_price(stop_price: Optional[str | float], order_type: str) -> Optional[str]:
    """Validate stop price (required for STOP_LOSS_LIMIT orders)."""
    order_type = order_type.strip().upper()

    if order_type != "STOP_LOSS_LIMIT":
        return None

    if stop_price is None:
        raise ValidationError("Stop price is required for STOP_LOSS_LIMIT orders.")
    try:
        sp = Decimal(str(stop_price))
    except InvalidOperation:
        raise ValidationError(f"Invalid stop price '{stop_price}'. Must be a positive number.")
    if sp <= 0:
        raise ValidationError(f"Stop price must be greater than zero, got {sp}.")
    return str(sp)
