"""
Binance Spot Testnet REST client.

Wraps raw HMAC-signed requests so the rest of the application never
deals with authentication plumbing directly.
"""

from __future__ import annotations

import hashlib
import hmac
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode, quote

import requests

from .logging_config import get_logger

logger = get_logger("client")

TESTNET_BASE_URL = "https://testnet.binance.vision"
DEFAULT_TIMEOUT = 10  # seconds


class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code}: {message}")


class BinanceClient:
    """
    Thin authenticated wrapper around the Binance Spot Testnet REST API.
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = TESTNET_BASE_URL,
        timeout: int = DEFAULT_TIMEOUT,
    ) -> None:
        if not api_key or not api_secret:
            raise ValueError("Both api_key and api_secret must be non-empty strings.")

        self._api_key = api_key
        self._api_secret = api_secret
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout

        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self._api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.info("BinanceClient initialised (base_url=%s)", self._base_url)

    # ── Private helpers ──────────────────────────────────────────────────────

    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Append a timestamp and HMAC-SHA256 signature to params.

        As of 2026-01-15 Binance requires the query string to be
        percent-encoded BEFORE the signature is computed.
        """
        params["timestamp"] = int(time.time() * 1000)
        # Percent-encode values (safe='') so signature matches Binance expectation
        query_string = urlencode(params, quote_via=quote)
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = True,
    ) -> Dict[str, Any]:
        """Execute an HTTP request and return the parsed JSON body."""
        params = params or {}
        if signed:
            params = self._sign(params)

        url = f"{self._base_url}{endpoint}"

        logger.debug(
            "→ %s %s  params=%s",
            method.upper(),
            endpoint,
            {k: v for k, v in params.items() if k not in ("signature", "timestamp")},
        )

        try:
            if method.upper() == "GET":
                response = self._session.get(url, params=params, timeout=self._timeout)
            elif method.upper() == "DELETE":
                response = self._session.delete(url, params=params, timeout=self._timeout)
            else:
                response = self._session.post(url, data=params, timeout=self._timeout)
        except requests.Timeout:
            logger.error("Request timed out: %s %s", method.upper(), endpoint)
            raise
        except requests.ConnectionError as exc:
            logger.error("Connection error: %s %s — %s", method.upper(), endpoint, exc)
            raise

        logger.debug(
            "← %s %s  status=%d  body=%s",
            method.upper(),
            endpoint,
            response.status_code,
            response.text[:500],
        )

        try:
            data = response.json()
        except ValueError:
            response.raise_for_status()
            raise BinanceAPIError(-1, f"Non-JSON response: {response.text[:200]}")

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            raise BinanceAPIError(data["code"], data.get("msg", "Unknown error"))

        if not response.ok:
            raise BinanceAPIError(response.status_code, response.text[:200])

        return data

    # ── Public API methods ───────────────────────────────────────────────────

    def get_server_time(self) -> int:
        """Return Binance server time in milliseconds (connectivity check)."""
        data = self._request("GET", "/api/v3/time", signed=False)
        return data["serverTime"]

    def get_account_info(self) -> Dict[str, Any]:
        """Return account information including balances."""
        return self._request("GET", "/api/v3/account")

    def place_order(self, **kwargs: Any) -> Dict[str, Any]:
        """Place a spot order and return the raw response dict."""
        return self._request("POST", "/api/v3/order", params=dict(**kwargs))

    def get_open_orders(self, symbol: Optional[str] = None) -> list:
        """Return a list of open orders, optionally filtered by symbol."""
        params: Dict[str, Any] = {}
        if symbol:
            params["symbol"] = symbol
        return self._request("GET", "/api/v3/openOrders", params=params)

    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Cancel a specific order by orderId."""
        return self._request(
            "DELETE",
            "/api/v3/order",
            params={"symbol": symbol, "orderId": order_id},
        )
