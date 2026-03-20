"""
cli.py -- Command-line interface for the Binance Futures Testnet trading bot.

Usage examples:
    # Market buy
    python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

    # Limit sell
    python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 70000

    # Stop-Market sell (bonus order type)
    python cli.py place --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 60000

    # Interactive wizard mode (bonus UX)
    python cli.py wizard
"""

import argparse
import os
import sys
from typing import Optional

from dotenv import load_dotenv

from bot.client import BinanceClient
from bot.logging_config import setup_logging
from bot.orders import place_order

# Load .env automatically (silently ignored if the file doesn't exist)
load_dotenv()


# --------------------------------------------------------------------------
# Colour helpers (degrade gracefully if terminal doesn't support ANSI)
# --------------------------------------------------------------------------

def _col(code: str, text: str) -> str:
    if sys.stdout.isatty():
        return f"\033[{code}m{text}\033[0m"
    return text

GREEN  = lambda t: _col("32;1", t)
RED    = lambda t: _col("31;1", t)
CYAN   = lambda t: _col("36;1", t)
YELLOW = lambda t: _col("33;1", t)
BOLD   = lambda t: _col("1",    t)


# --------------------------------------------------------------------------
# Formatting helpers
# --------------------------------------------------------------------------

def _sep(char: str = "-", width: int = 55) -> None:
    print(CYAN(char * width))


def _print_order_summary(args_ns: argparse.Namespace) -> None:
    _sep()
    print(BOLD("  Order Request Summary"))
    _sep()
    rows = [
        ("Symbol",     args_ns.symbol.upper()),
        ("Side",       args_ns.side.upper()),
        ("Order Type", args_ns.type.upper()),
        ("Quantity",   args_ns.quantity),
    ]
    if args_ns.price:
        rows.append(("Price", args_ns.price))
    if getattr(args_ns, "stop_price", None):
        rows.append(("Stop Price", args_ns.stop_price))
    for label, value in rows:
        print(f"  {BOLD(label + ':'):<25} {value}")
    _sep()


def _print_order_result(result) -> None:
    if result.success:
        print(GREEN("\n  Order placed successfully!\n"))
        _sep()
        print(BOLD("  Order Response Details"))
        _sep()
        rows = [
            ("Order ID",     result.order_id),
            ("Symbol",       result.symbol),
            ("Side",         result.side),
            ("Type",         result.order_type),
            ("Status",       result.status),
            ("Orig Qty",     result.orig_qty),
            ("Executed Qty", result.executed_qty),
            ("Avg Price",    result.avg_price or "N/A"),
        ]
        for label, value in rows:
            print(f"  {BOLD(label + ':'):<25} {value}")
        _sep()
    else:
        print(RED(f"\n  Order failed: {result.error_message}\n"))


# --------------------------------------------------------------------------
# Credentials helper
# --------------------------------------------------------------------------

def _get_client(api_key: Optional[str], api_secret: Optional[str]) -> BinanceClient:
    """Resolve credentials: CLI flags > .env / environment variables."""
    key    = api_key    or os.getenv("BINANCE_API_KEY")
    secret = api_secret or os.getenv("BINANCE_API_SECRET")

    if not key or not secret:
        print(
            RED(
                "\n  Error: Binance API credentials not found.\n"
                "  Options:\n"
                "    1. Create a .env file with BINANCE_API_KEY and BINANCE_API_SECRET\n"
                "    2. Export them as environment variables\n"
                "    3. Pass --api-key and --api-secret flags\n"
            )
        )
        sys.exit(1)

    return BinanceClient(api_key=key, api_secret=secret)


# --------------------------------------------------------------------------
# Sub-command: place
# --------------------------------------------------------------------------

def cmd_place(args: argparse.Namespace) -> None:
    client = _get_client(args.api_key, args.api_secret)
    _print_order_summary(args)

    result = place_order(
        client=client,
        symbol=args.symbol,
        side=args.side,
        order_type=args.type,
        quantity=args.quantity,
        price=args.price,
        stop_price=getattr(args, "stop_price", None),
    )

    _print_order_result(result)
    sys.exit(0 if result.success else 1)


# --------------------------------------------------------------------------
# Sub-command: wizard (bonus enhanced UX)
# --------------------------------------------------------------------------

def cmd_wizard(args: argparse.Namespace) -> None:
    print(CYAN("\n  =========================================="))
    print(CYAN("     Binance Futures Bot  (Wizard Mode)   "))
    print(CYAN("  ==========================================\n"))

    def _ask(prompt: str, choices=None, default: str = "") -> str:
        if choices:
            formatted = " / ".join(BOLD(c) for c in choices)
            full_prompt = f"  {prompt} [{formatted}]: "
        else:
            full_prompt = f"  {prompt}{' (default: ' + default + ')' if default else ''}: "
        while True:
            value = input(full_prompt).strip()
            if not value and default:
                return default
            if choices and value.upper() not in [c.upper() for c in choices]:
                print(YELLOW(f"    Please choose from: {', '.join(choices)}"))
                continue
            if value:
                return value.upper() if choices else value
            print(YELLOW("    This field is required."))

    symbol     = _ask("Symbol (e.g. BTCUSDT)", default="BTCUSDT")
    side       = _ask("Side", choices=["BUY", "SELL"])
    order_type = _ask("Order Type", choices=["MARKET", "LIMIT", "STOP_MARKET", "STOP"])
    quantity   = _ask("Quantity")

    price      = None
    stop_price = None

    if order_type in ("LIMIT", "STOP"):
        price = _ask("Price")
    if order_type in ("STOP", "STOP_MARKET"):
        stop_price = _ask("Stop Price")

    print()
    _sep()
    print(BOLD("  Confirm Order"))
    _sep()
    print(f"  {'Symbol:':<15} {symbol}")
    print(f"  {'Side:':<15} {side}")
    print(f"  {'Type:':<15} {order_type}")
    print(f"  {'Quantity:':<15} {quantity}")
    if price:
        print(f"  {'Price:':<15} {price}")
    if stop_price:
        print(f"  {'Stop Price:':<15} {stop_price}")
    _sep()

    confirm = input("  Submit this order? [y/N]: ").strip().lower()
    if confirm != "y":
        print(YELLOW("  Order cancelled.\n"))
        return

    client = _get_client(args.api_key, args.api_secret)
    result = place_order(
        client=client,
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
        stop_price=stop_price,
    )
    _print_order_result(result)


# --------------------------------------------------------------------------
# Argument parser
# --------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet Trading Bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python cli.py place --symbol BTCUSDT --side BUY  --type MARKET --quantity 0.001
  python cli.py place --symbol BTCUSDT --side SELL --type LIMIT  --quantity 0.001 --price 70000
  python cli.py place --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 60000
  python cli.py wizard
        """,
    )

    parser.add_argument("--api-key",    metavar="KEY",    help="Binance API key (overrides .env)")
    parser.add_argument("--api-secret", metavar="SECRET", help="Binance API secret (overrides .env)")
    parser.add_argument("--log-level",  metavar="LEVEL",  default="DEBUG",
                        help="File log level: DEBUG | INFO | WARNING (default: DEBUG)")

    sub = parser.add_subparsers(dest="command", required=True)

    # place sub-command
    place = sub.add_parser("place", help="Place a single order non-interactively")
    place.add_argument("--symbol",     required=True, help="Trading pair, e.g. BTCUSDT")
    place.add_argument("--side",       required=True,
                       choices=["BUY", "SELL", "buy", "sell"], type=str.upper)
    place.add_argument("--type",       required=True,
                       choices=["MARKET", "LIMIT", "STOP_MARKET", "STOP",
                                "market", "limit", "stop_market", "stop"],
                       type=str.upper, dest="type")
    place.add_argument("--quantity",   required=True)
    place.add_argument("--price",      help="Required for LIMIT / STOP orders")
    place.add_argument("--stop-price", dest="stop_price",
                       help="Required for STOP / STOP_MARKET orders")
    place.set_defaults(func=cmd_place)

    # wizard sub-command
    wiz = sub.add_parser("wizard", help="Interactive order wizard")
    wiz.set_defaults(func=cmd_wizard)

    return parser


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------

def main() -> None:
    parser = build_parser()
    args   = parser.parse_args()
    setup_logging(log_level=args.log_level)
    args.func(args)


if __name__ == "__main__":
    main()
