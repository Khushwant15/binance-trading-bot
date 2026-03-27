"""
Binance Futures Testnet REST client.

Wraps raw HMAC-signed requests so the rest of the app never
has to think about signing, timestamps, or HTTP details.
"""

from __future__ import annotations

import hashlib
import hmac
import time
from typing import Any, Optional
from urllib.parse import urlencode

import requests

from bot.logging_config import setup_logger

TESTNET_BASE_URL = "https://testnet.binancefuture.com"

logger = setup_logger("trading_bot.client")


class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, code: int, msg: str):
        self.code = code
        self.msg = msg
        super().__init__(f"Binance API error {code}: {msg}")


class BinanceClient:
    """
    Lightweight Binance Futures USDT-M Testnet client.

    Parameters
    ----------
    api_key : str
        Your Binance Futures Testnet API key.
    api_secret : str
        Your Binance Futures Testnet secret key.
    base_url : str
        Base URL (defaults to testnet).
    timeout : int
        HTTP request timeout in seconds.
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = TESTNET_BASE_URL,
        timeout: int = 10,
    ):
        if not api_key or not api_secret:
            raise ValueError("API key and secret must not be empty.")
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
        logger.debug("BinanceClient initialised (base_url=%s)", self._base_url)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _sign(self, params: dict) -> dict:
        """Add timestamp + HMAC-SHA256 signature to a params dict."""
        params["timestamp"] = int(time.time() * 1000)
        query_string = urlencode(params)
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
        path: str,
        params: Optional[dict] = None,
        signed: bool = False,
    ) -> Any:
        """
        Execute an HTTP request, log it, and parse the response.

        Raises
        ------
        BinanceAPIError
            When the API returns a JSON error body.
        requests.exceptions.RequestException
            On network-level failures.
        """
        url = f"{self._base_url}{path}"
        params = params or {}

        if signed:
            params = self._sign(params)

        logger.debug("REQUEST %s %s | params=%s", method.upper(), url, params)

        try:
            if method.upper() == "GET":
                response = self._session.get(url, params=params, timeout=self._timeout)
            elif method.upper() == "POST":
                response = self._session.post(url, data=params, timeout=self._timeout)
            elif method.upper() == "DELETE":
                response = self._session.delete(url, params=params, timeout=self._timeout)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

            logger.debug(
                "RESPONSE %s %s | status=%d | body=%s",
                method.upper(),
                url,
                response.status_code,
                response.text[:2000],  # truncate huge bodies in logs
            )

            data = response.json()

        except requests.exceptions.Timeout:
            logger.error("Request timed out: %s %s", method.upper(), url)
            raise
        except requests.exceptions.ConnectionError as exc:
            logger.error("Connection error for %s %s: %s", method.upper(), url, exc)
            raise
        except requests.exceptions.RequestException as exc:
            logger.error("Request failed for %s %s: %s", method.upper(), url, exc)
            raise

        # Binance error responses contain a numeric "code" < 0
        if isinstance(data, dict) and "code" in data and int(data["code"]) < 0:
            err = BinanceAPIError(data["code"], data.get("msg", "Unknown error"))
            logger.error("API error: %s", err)
            raise err

        return data

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def ping(self) -> bool:
        """Return True if the testnet is reachable."""
        try:
            self._request("GET", "/fapi/v1/ping")
            logger.info("Ping successful — testnet is reachable.")
            return True
        except Exception as exc:
            logger.warning("Ping failed: %s", exc)
            return False

    def get_server_time(self) -> int:
        """Return testnet server time in milliseconds."""
        data = self._request("GET", "/fapi/v1/time")
        return data["serverTime"]

    def get_exchange_info(self) -> dict:
        """Return full exchange info (symbols, filters, etc.)."""
        return self._request("GET", "/fapi/v1/exchangeInfo")

    def get_account(self) -> dict:
        """Return futures account information (requires auth)."""
        return self._request("GET", "/fapi/v2/account", signed=True)

    def get_position_risk(self, symbol: Optional[str] = None) -> list:
        """Return open positions."""
        params = {}
        if symbol:
            params["symbol"] = symbol
        return self._request("GET", "/fapi/v2/positionRisk", params=params, signed=True)

    def place_order(self, **kwargs) -> dict:
        """
        Place a new order.

        Keyword arguments map directly to Binance /fapi/v1/order params:
          symbol, side, type, quantity, price, stopPrice, timeInForce, etc.
        """
        logger.info(
            "Placing order: symbol=%s side=%s type=%s qty=%s price=%s",
            kwargs.get("symbol"),
            kwargs.get("side"),
            kwargs.get("type"),
            kwargs.get("quantity"),
            kwargs.get("price", "N/A"),
        )
        result = self._request("POST", "/fapi/v1/order", params=kwargs, signed=True)
        logger.info("Order placed successfully: orderId=%s status=%s", result.get("orderId"), result.get("status"))
        return result

    def cancel_order(self, symbol: str, order_id: int) -> dict:
        """Cancel an open order by ID."""
        params = {"symbol": symbol, "orderId": order_id}
        return self._request("DELETE", "/fapi/v1/order", params=params, signed=True)

    def get_order(self, symbol: str, order_id: int) -> dict:
        """Query a single order."""
        params = {"symbol": symbol, "orderId": order_id}
        return self._request("GET", "/fapi/v1/order", params=params, signed=True)

    def get_open_orders(self, symbol: Optional[str] = None) -> list:
        """Return all open orders, optionally filtered by symbol."""
        params = {}
        if symbol:
            params["symbol"] = symbol
        return self._request("GET", "/fapi/v1/openOrders", params=params, signed=True)
