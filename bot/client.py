"""
client.py — Binance Futures Testnet API client wrapper
Handles authentication, request signing, and raw HTTP communication.
"""

import hashlib
import hmac
import logging
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

logger = logging.getLogger(__name__)

BASE_URL = "https://testnet.binancefuture.com"


class BinanceClientError(Exception):
    """Raised when the Binance API returns an error response."""


class NetworkError(Exception):
    """Raised on network / connection failures."""


class BinanceClient:
    """Thin wrapper around the Binance Futures Testnet REST API."""

    def __init__(self, api_key: str, api_secret: str, base_url: str = BASE_URL):
        self.api_key = api_key
        self.api_secret = api_secret.encode()
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update(
            {
                "X-MBX-APIKEY": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _sign(self, params: Dict[str, Any]) -> str:
        """Return HMAC-SHA256 signature for the given parameter dict."""
        query = urlencode(params)
        return hmac.new(self.api_secret, query.encode(), hashlib.sha256).hexdigest()

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = True,
    ) -> Dict[str, Any]:
        """
        Send an HTTP request and return the parsed JSON response.

        Args:
            method:   HTTP verb ("GET", "POST", …)
            endpoint: API path, e.g. "/fapi/v1/order"
            params:   Query / body parameters
            signed:   Whether to append a timestamp + signature

        Raises:
            BinanceClientError: API-level error (bad symbol, bad params, …)
            NetworkError:       Connection / timeout failure
        """
        params = params or {}

        if signed:
            params["timestamp"] = int(time.time() * 1000)
            params["signature"] = self._sign(params)

        url = self.base_url + endpoint

        logger.debug("→ %s %s  params=%s", method, url, params)

        try:
            if method == "GET":
                response = self.session.get(url, params=params, timeout=10)
            elif method == "POST":
                response = self.session.post(url, data=params, timeout=10)
            elif method == "DELETE":
                response = self.session.delete(url, params=params, timeout=10)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network connection error: %s", exc)
            raise NetworkError(f"Connection error: {exc}") from exc
        except requests.exceptions.Timeout as exc:
            logger.error("Request timed out: %s", exc)
            raise NetworkError(f"Request timed out: {exc}") from exc
        except requests.exceptions.RequestException as exc:
            logger.error("Unexpected request error: %s", exc)
            raise NetworkError(f"Request failed: {exc}") from exc

        logger.debug("← %d  body=%s", response.status_code, response.text[:500])

        try:
            data = response.json()
        except ValueError:
            raise BinanceClientError(
                f"Non-JSON response [{response.status_code}]: {response.text[:200]}"
            )

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            msg = data.get("msg", "Unknown API error")
            logger.error("API error %s: %s", data["code"], msg)
            raise BinanceClientError(f"API error {data['code']}: {msg}")

        return data

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def get_exchange_info(self) -> Dict[str, Any]:
        """Return exchange-wide trading rules and symbol information."""
        return self._request("GET", "/fapi/v1/exchangeInfo", signed=False)

    def get_account(self) -> Dict[str, Any]:
        """Return account balance and position information."""
        return self._request("GET", "/fapi/v2/account")

    def place_order(self, **kwargs) -> Dict[str, Any]:
        """
        Place a futures order.

        Commonly used kwargs:
            symbol      – e.g. "BTCUSDT"
            side        – "BUY" | "SELL"
            type        – "MARKET" | "LIMIT" | "STOP" | …
            quantity    – base asset quantity
            price       – required for LIMIT orders
            timeInForce – "GTC" | "IOC" | "FOK"  (required for LIMIT)
            stopPrice   – required for STOP / STOP_MARKET
        """
        return self._request("POST", "/fapi/v1/order", params=kwargs)

    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Cancel an open order by orderId."""
        return self._request(
            "DELETE",
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
        )

    def get_open_orders(self, symbol: Optional[str] = None) -> Dict[str, Any]:
        """Return all open orders, optionally filtered by symbol."""
        params = {}
        if symbol:
            params["symbol"] = symbol
        return self._request("GET", "/fapi/v1/openOrders", params=params)

    def place_algo_order(self, **kwargs) -> Dict[str, Any]:
        """
        Place a conditional (algo) order via the new Algo Order API.

        Required as of 2025-12-09 for: STOP_MARKET, TAKE_PROFIT_MARKET,
        STOP, TAKE_PROFIT, TRAILING_STOP_MARKET.

        Key differences from place_order():
            - Endpoint: /fapi/v1/algoOrder
            - algoType must be "CONDITIONAL"
            - Uses triggerPrice instead of stopPrice
        """
        return self._request("POST", "/fapi/v1/algoOrder", params=kwargs)
