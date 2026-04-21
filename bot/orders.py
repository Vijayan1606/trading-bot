"""
Order placement logic for Binance Futures Testnet.

This layer sits between the raw BinanceClient and the CLI,
translating validated user intent into API calls and
producing structured result objects.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from .client import BinanceClient, BinanceAPIError
from .logging_config import get_logger
from .validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
    ValidationError,
)

logger = get_logger("orders")


@dataclass
class OrderRequest:
    """Validated, normalised order intent before it hits the API."""

    symbol: str
    side: str
    order_type: str
    quantity: str
    price: Optional[str] = None
    stop_price: Optional[str] = None
    time_in_force: str = "GTC"  # Good-Till-Cancel (default for LIMIT)

    def summary(self) -> str:
        parts = [
            f"Symbol   : {self.symbol}",
            f"Side     : {self.side}",
            f"Type     : {self.order_type}",
            f"Quantity : {self.quantity}",
        ]
        if self.price:
            parts.append(f"Price    : {self.price}")
        if self.stop_price:
            parts.append(f"StopPrice: {self.stop_price}")
        return "\n".join(parts)


@dataclass
class OrderResult:
    """Structured wrapper around the Binance order response."""

    success: bool
    order_id: Optional[int] = None
    client_order_id: Optional[str] = None
    symbol: Optional[str] = None
    status: Optional[str] = None
    executed_qty: Optional[str] = None
    avg_price: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict)
    error_code: Optional[int] = None
    error_message: Optional[str] = None

    @classmethod
    def from_response(cls, data: Dict[str, Any]) -> "OrderResult":
        return cls(
            success=True,
            order_id=data.get("orderId"),
            client_order_id=data.get("clientOrderId"),
            symbol=data.get("symbol"),
            status=data.get("status"),
            executed_qty=data.get("executedQty"),
            avg_price=data.get("avgPrice"),
            raw=data,
        )

    @classmethod
    def from_error(cls, code: int, message: str) -> "OrderResult":
        return cls(
            success=False,
            error_code=code,
            error_message=message,
        )

    def display(self) -> str:
        if not self.success:
            return (
                f"✗  Order FAILED\n"
                f"   Code    : {self.error_code}\n"
                f"   Reason  : {self.error_message}"
            )
        lines = [
            "✓  Order PLACED SUCCESSFULLY",
            f"   Order ID       : {self.order_id}",
            f"   Client Order ID: {self.client_order_id}",
            f"   Symbol         : {self.symbol}",
            f"   Status         : {self.status}",
            f"   Executed Qty   : {self.executed_qty}",
        ]
        if self.avg_price and float(self.avg_price or 0) > 0:
            lines.append(f"   Avg Price      : {self.avg_price}")
        return "\n".join(lines)


class OrderManager:
    """
    High-level order operations.

    Validates input, builds the correct Binance API payload,
    delegates to BinanceClient, and returns OrderResult objects.
    """

    def __init__(self, client: BinanceClient) -> None:
        self._client = client

    def _build_request(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str | float,
        price: Optional[str | float] = None,
        stop_price: Optional[str | float] = None,
    ) -> OrderRequest:
        """Validate all inputs and return an OrderRequest."""
        symbol = validate_symbol(symbol)
        side = validate_side(side)
        order_type = validate_order_type(order_type)
        quantity = validate_quantity(quantity)
        price = validate_price(price, order_type)
        stop_price = validate_stop_price(stop_price, order_type)
        return OrderRequest(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str | float,
        price: Optional[str | float] = None,
        stop_price: Optional[str | float] = None,
    ) -> tuple[OrderRequest, OrderResult]:
        """
        Validate inputs, log the request summary, call the API, and return results.

        Returns
        -------
        (OrderRequest, OrderResult) – always; check result.success for outcome.
        """
        # ── Validation ───────────────────────────────────────────────────────
        try:
            order_req = self._build_request(
                symbol, side, order_type, quantity, price, stop_price
            )
        except ValidationError as exc:
            logger.warning("Validation failed: %s", exc)
            # Return a dummy request for display purposes
            dummy = OrderRequest(
                symbol=symbol, side=side, order_type=order_type, quantity=str(quantity)
            )
            return dummy, OrderResult.from_error(-9999, str(exc))

        logger.info(
            "Placing %s %s order | symbol=%s qty=%s price=%s stop=%s",
            order_req.side,
            order_req.order_type,
            order_req.symbol,
            order_req.quantity,
            order_req.price,
            order_req.stop_price,
        )

        # ── Build Binance API payload ─────────────────────────────────────────
        params: Dict[str, Any] = {
            "symbol": order_req.symbol,
            "side": order_req.side,
            "type": order_req.order_type,
            "quantity": order_req.quantity,
        }

        if order_req.order_type == "LIMIT":
            params["price"] = order_req.price
            params["timeInForce"] = order_req.time_in_force

        elif order_req.order_type == "STOP_LOSS_LIMIT":
            params["price"] = order_req.price
            params["stopPrice"] = order_req.stop_price
            params["timeInForce"] = order_req.time_in_force

        # ── Call API ──────────────────────────────────────────────────────────
        try:
            response = self._client.place_order(**params)
            logger.info(
                "Order accepted | orderId=%s status=%s executedQty=%s",
                response.get("orderId"),
                response.get("status"),
                response.get("executedQty"),
            )
            return order_req, OrderResult.from_response(response)

        except BinanceAPIError as exc:
            logger.error("API error placing order: code=%d msg=%s", exc.code, exc.message)
            return order_req, OrderResult.from_error(exc.code, exc.message)

        except Exception as exc:
            logger.exception("Unexpected error placing order: %s", exc)
            return order_req, OrderResult.from_error(-1, str(exc))
