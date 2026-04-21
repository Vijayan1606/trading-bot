#!/usr/bin/env python3
"""
cli.py – Command-line entry point for the Binance Spot Testnet Trading Bot.

Usage examples
--------------
# Market BUY
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Limit SELL
python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3500

# Stop-Limit BUY (bonus order type)
python cli.py --symbol BTCUSDT --side BUY --type STOP_LOSS_LIMIT --quantity 0.001 --price 95000 --stop-price 94500

# Verbose (debug logging to console)
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --verbose
"""

from __future__ import annotations

import argparse
import os
import sys
import textwrap

from dotenv import load_dotenv

from bot.client import BinanceClient, BinanceAPIError
from bot.logging_config import setup_logging, get_logger
from bot.orders import OrderManager

# ── Load environment variables from .env if present ──────────────────────────
load_dotenv()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Spot Testnet – order placement CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent(
            """
            Examples:
              # Market BUY
              python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

              # Limit SELL
              python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3500

              # Stop-Limit BUY (bonus order type)
              python cli.py --symbol BTCUSDT --side BUY --type STOP_LOSS_LIMIT \\
                            --quantity 0.001 --price 95000 --stop-price 94500
            """
        ),
    )

    # ── Order parameters ──────────────────────────────────────────────────────
    order_group = parser.add_argument_group("Order parameters")
    order_group.add_argument(
        "--symbol", "-s",
        required=True,
        metavar="SYMBOL",
        help="Trading pair, e.g. BTCUSDT",
    )
    order_group.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL"],
        metavar="SIDE",
        help="Order side: BUY or SELL",
    )
    order_group.add_argument(
        "--type", "-t",
        dest="order_type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_LOSS_LIMIT"],
        metavar="TYPE",
        help="Order type: MARKET | LIMIT | STOP_LOSS_LIMIT",
    )
    order_group.add_argument(
        "--quantity", "-q",
        required=True,
        metavar="QTY",
        help="Order quantity (base asset units)",
    )
    order_group.add_argument(
        "--price", "-p",
        default=None,
        metavar="PRICE",
        help="Limit price (required for LIMIT orders)",
    )
    order_group.add_argument(
        "--stop-price",
        default=None,
        metavar="STOP_PRICE",
        help="Stop trigger price (required for STOP_LOSS_LIMIT orders)",
    )

    # ── Config / misc ─────────────────────────────────────────────────────────
    config_group = parser.add_argument_group("Configuration")
    config_group.add_argument(
        "--api-key",
        default=None,
        metavar="KEY",
        help="Binance API key (overrides BINANCE_API_KEY env var)",
    )
    config_group.add_argument(
        "--api-secret",
        default=None,
        metavar="SECRET",
        help="Binance API secret (overrides BINANCE_API_SECRET env var)",
    )
    config_group.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Show DEBUG-level log messages on the console",
    )

    return parser


def resolve_credentials(args: argparse.Namespace) -> tuple[str, str]:
    """Resolve API credentials from CLI args → env vars, fail fast if missing."""
    api_key = args.api_key or os.getenv("BINANCE_API_KEY", "")
    api_secret = args.api_secret or os.getenv("BINANCE_API_SECRET", "")

    if not api_key:
        print(
            "ERROR: Binance API key not found.\n"
            "  Set BINANCE_API_KEY in your environment/.env, or pass --api-key.",
            file=sys.stderr,
        )
        sys.exit(1)

    if not api_secret:
        print(
            "ERROR: Binance API secret not found.\n"
            "  Set BINANCE_API_SECRET in your environment/.env, or pass --api-secret.",
            file=sys.stderr,
        )
        sys.exit(1)

    return api_key, api_secret


def print_separator(char: str = "─", width: int = 50) -> None:
    print(char * width)


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # ── Logging setup ─────────────────────────────────────────────────────────
    log_level = "DEBUG" if args.verbose else "INFO"
    setup_logging(log_level=log_level)
    logger = get_logger("cli")

    logger.info("=== Trading Bot started ===")
    logger.debug("CLI args: %s", vars(args))

    # ── Credentials ───────────────────────────────────────────────────────────
    api_key, api_secret = resolve_credentials(args)

    # ── Initialise client & manager ───────────────────────────────────────────
    client = BinanceClient(api_key=api_key, api_secret=api_secret)
    manager = OrderManager(client=client)

    # ── Connectivity check ────────────────────────────────────────────────────
    try:
        server_time = client.get_server_time()
        logger.info("Connected to Binance Spot Testnet (server time: %d)", server_time)
    except Exception as exc:
        print(f"\nERROR: Cannot reach Binance Testnet — {exc}", file=sys.stderr)
        logger.error("Connectivity check failed: %s", exc)
        sys.exit(2)

    # ── Order request summary ─────────────────────────────────────────────────
    print()
    print_separator()
    print(" ORDER REQUEST SUMMARY")
    print_separator()

    # ── Place order ───────────────────────────────────────────────────────────
    order_req, order_result = manager.place_order(
        symbol=args.symbol,
        side=args.side,
        order_type=args.order_type,
        quantity=args.quantity,
        price=args.price,
        stop_price=args.stop_price,
    )

    print(order_req.summary())
    print_separator()

    # ── Order response ────────────────────────────────────────────────────────
    print()
    print_separator()
    print(" ORDER RESPONSE")
    print_separator()
    print(order_result.display())
    print_separator()
    print()

    logger.info("=== Trading Bot finished ===")

    # Exit with non-zero code on failure so CI/scripts can detect errors
    if not order_result.success:
        sys.exit(3)


if __name__ == "__main__":
    main()
