"""
Simplified Trading Bot for Binance Futures Testnet (USDT-M).

Package layout:
    client.py          Low-level Binance REST/SDK wrapper (auth, request signing, HTTP)
    validators.py       Input validation for CLI arguments
    orders.py            Order construction / placement logic (Market, Limit, Stop-Limit)
    logging_config.py   Centralized logging setup (console + rotating file)
    cli.py               Command line entry point (argparse)
"""

__version__ = "1.0.0"
