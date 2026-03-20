"""
validators.py -- Input validation for order parameters.

Conditional order types (STOP_MARKET, TAKE_PROFIT_MARKET, STOP, TAKE_PROFIT,
TRAILING_STOP_MARKET) were migrated to the Binance Algo Order API on 2025-12-09.
validate_all() signals this by setting is_algo=True in the returned dict, and
uses triggerPrice (not stopPrice) as required by /fapi/v1/algoOrder.
"""

from typing import Optional, Tuple


VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET", "STOP", "TAKE_PROFIT_MARKET", "TAKE_PROFIT"}

# These types must go to /fapi/v1/algoOrder (Binance Algo API, effective 2025-12-09)
ALGO_ORDER_TYPES = {"STOP_MARKET", "TAKE_PROFIT_MARKET", "STOP", "TAKE_PROFIT", "TRAILING_STOP_MARKET"}


class ValidationError(ValueError):
    """Raised when user-supplied input fails validation."""


def validate_symbol(symbol: str) -> str:
    s = symbol.strip().upper()
    if not s:
        raise ValidationError("Symbol cannot be empty.")
    if not s.isalnum():
        raise ValidationError(f"Symbol '{s}' contains invalid characters.")
    return s


def validate_side(side: str) -> str:
    s = side.strip().upper()
    if s not in VALID_SIDES:
        raise ValidationError(
            f"Invalid side '{s}'. Must be one of: {', '.join(sorted(VALID_SIDES))}."
        )
    return s


def validate_order_type(order_type: str) -> str:
    t = order_type.strip().upper()
    if t not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Invalid order type '{t}'. Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return t


def validate_quantity(quantity: str) -> float:
    try:
        qty = float(quantity)
    except (ValueError, TypeError):
        raise ValidationError(f"Quantity '{quantity}' is not a valid number.")
    if qty <= 0:
        raise ValidationError(f"Quantity must be positive, got {qty}.")
    return qty


def validate_price(price: Optional[str], order_type: str) -> Optional[float]:
    """
    Validate limit price.
    - Required for LIMIT / STOP / TAKE_PROFIT orders.
    - Ignored for MARKET / STOP_MARKET / TAKE_PROFIT_MARKET.
    """
    if order_type in ("MARKET", "STOP_MARKET", "TAKE_PROFIT_MARKET"):
        return None

    if price is None or str(price).strip() == "":
        raise ValidationError(f"--price is required for {order_type} orders.")

    try:
        p = float(price)
    except (ValueError, TypeError):
        raise ValidationError(f"Price '{price}' is not a valid number.")

    if p <= 0:
        raise ValidationError(f"Price must be positive, got {p}.")

    return p


def validate_trigger_price(stop_price: Optional[str], order_type: str) -> Optional[float]:
    """
    Validate triggerPrice -- required for all conditional (algo) order types.
    Named 'stop_price' on the CLI for user familiarity, but sent as
    'triggerPrice' to the Algo Order API.
    """
    if order_type not in ALGO_ORDER_TYPES:
        return None

    if stop_price is None or str(stop_price).strip() == "":
        raise ValidationError(f"--stop-price (trigger price) is required for {order_type} orders.")

    try:
        sp = float(stop_price)
    except (ValueError, TypeError):
        raise ValidationError(f"Stop/trigger price '{stop_price}' is not a valid number.")

    if sp <= 0:
        raise ValidationError(f"Stop/trigger price must be positive, got {sp}.")

    return sp


def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str] = None,
    stop_price: Optional[str] = None,
) -> dict:
    """
    Run all validations and return a clean parameter dict ready to send.

    The returned dict includes an 'is_algo' key (bool) so the orders layer
    knows which API endpoint to use:
        is_algo=False -> POST /fapi/v1/order        (MARKET / LIMIT)
        is_algo=True  -> POST /fapi/v1/algoOrder    (conditional types)

    Raises ValidationError on the first problem found.
    """
    clean: dict = {}
    clean["symbol"]   = validate_symbol(symbol)
    clean["side"]     = validate_side(side)
    clean["type"]     = validate_order_type(order_type)
    clean["quantity"] = validate_quantity(quantity)

    is_algo = clean["type"] in ALGO_ORDER_TYPES
    clean["is_algo"] = is_algo

    if is_algo:
        # Algo API requires algoType=CONDITIONAL
        clean["algoType"] = "CONDITIONAL"

    price_val = validate_price(price, clean["type"])
    if price_val is not None:
        clean["price"] = price_val
        if not is_algo:
            clean["timeInForce"] = "GTC"

    trigger_val = validate_trigger_price(stop_price, clean["type"])
    if trigger_val is not None:
        clean["triggerPrice"] = trigger_val  # Algo API uses triggerPrice

    return clean
