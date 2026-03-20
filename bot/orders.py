"""
orders.py -- High-level order placement logic.

Routes orders to the correct Binance endpoint:
  MARKET / LIMIT      -> POST /fapi/v1/order        (standard)
  STOP_MARKET / STOP
  TAKE_PROFIT_MARKET
  TAKE_PROFIT         -> POST /fapi/v1/algoOrder     (Algo API, required since 2025-12-09)
"""

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from bot.client import BinanceClient, BinanceClientError, NetworkError
from bot.validators import ValidationError, validate_all

logger = logging.getLogger(__name__)


@dataclass
class OrderResult:
    """Structured result returned after an order attempt."""

    success: bool
    order_id: Optional[int] = None
    symbol: Optional[str] = None
    side: Optional[str] = None
    order_type: Optional[str] = None
    orig_qty: Optional[str] = None
    executed_qty: Optional[str] = None
    avg_price: Optional[str] = None
    status: Optional[str] = None
    is_algo: bool = False
    raw_response: Dict[str, Any] = field(default_factory=dict)
    error_message: Optional[str] = None


def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str] = None,
    stop_price: Optional[str] = None,
) -> OrderResult:
    """
    Validate inputs, place an order via the correct API endpoint, return an OrderResult.

    Standard orders  (MARKET, LIMIT)         -> /fapi/v1/order
    Conditional orders (STOP_MARKET, etc.)   -> /fapi/v1/algoOrder
    """

    # 1. Validate
    logger.info(
        "Validating order: symbol=%s side=%s type=%s qty=%s price=%s stop_price=%s",
        symbol, side, order_type, quantity, price, stop_price,
    )

    try:
        params = validate_all(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )
    except ValidationError as exc:
        logger.error("Validation failed: %s", exc)
        return OrderResult(success=False, error_message=str(exc))

    # 2. Strip internal routing flag before sending to API
    is_algo = params.pop("is_algo")

    logger.info(
        "Order request [%s]: %s",
        "ALGO endpoint" if is_algo else "standard endpoint",
        params,
    )

    # 3. Send to the correct endpoint
    try:
        if is_algo:
            response = client.place_algo_order(**params)
        else:
            response = client.place_order(**params)
    except (ValidationError, BinanceClientError) as exc:
        logger.error("API error: %s", exc)
        return OrderResult(success=False, error_message=str(exc))
    except NetworkError as exc:
        logger.error("Network error: %s", exc)
        return OrderResult(success=False, error_message=str(exc))

    logger.info("Order response: %s", response)

    # 4. Parse response -- algo and standard orders have slightly different field names
    if is_algo:
        order_id  = response.get("algoId")
        status    = response.get("algoStatus")
        orig_qty  = response.get("quantity")
        avg_price = response.get("price") or "N/A"
        exec_qty  = "0"  # algo orders don't execute immediately
    else:
        order_id  = response.get("orderId")
        status    = response.get("status")
        orig_qty  = response.get("origQty")
        avg_price = response.get("avgPrice") or response.get("price")
        exec_qty  = response.get("executedQty")

    result = OrderResult(
        success=True,
        order_id=order_id,
        symbol=response.get("symbol"),
        side=response.get("side"),
        order_type=response.get("type") or response.get("orderType"),
        orig_qty=orig_qty,
        executed_qty=exec_qty,
        avg_price=avg_price,
        status=status,
        is_algo=is_algo,
        raw_response=response,
    )

    logger.info(
        "Order placed successfully [%s] -- orderId=%s status=%s",
        "algo" if is_algo else "standard",
        result.order_id,
        result.status,
    )
    return result
