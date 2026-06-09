"""
client.py — Low-level Binance Futures Testnet REST client.

Handles:
  - HMAC-SHA256 request signing
  - Timestamping
  - HTTP session management (retries + timeouts)
  - Raw request/response logging
"""

from __future__ import annotations

import hashlib
import hmac
import time
from typing import Any, Optional
from urllib.parse import urlencode

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .logging_config import setup_logger

BASE_URL = "https://testnet.binancefuture.com"
RECV_WINDOW = 5000  # ms
TIMEOUT = 10  # seconds

logger = setup_logger("trading_bot.client")


def _build_session() -> requests.Session:
    session = requests.Session()
    retry = Retry(
        total=3,
        backoff_factor=0.5,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET", "POST", "DELETE"],
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


class BinanceFuturesClient:
    """Thin wrapper around the Binance Futures REST API (Testnet)."""

    def __init__(self, api_key: str, api_secret: str, base_url: str = BASE_URL):
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must not be empty.")
        self._api_key = api_key
        self._api_secret = api_secret.encode()
        self._base_url = base_url.rstrip("/")
        self._session = _build_session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self._api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.debug("BinanceFuturesClient initialised — base_url=%s", self._base_url)

    # ── Signing ────────────────────────────────────────────────────────────

    def _sign(self, params: dict) -> dict:
        params["timestamp"] = int(time.time() * 1000)
        params["recvWindow"] = RECV_WINDOW
        query = urlencode(params)
        signature = hmac.new(
            self._api_secret, query.encode(), hashlib.sha256
        ).hexdigest()
        params["signature"] = signature
        return params

    # ── HTTP helpers ───────────────────────────────────────────────────────

    def _get(self, path: str, params: Optional[dict] = None, signed: bool = False) -> Any:
        params = params or {}
        if signed:
            params = self._sign(params)
        url = f"{self._base_url}{path}"
        logger.debug("GET %s | params=%s", url, {k: v for k, v in params.items() if k != "signature"})
        try:
            resp = self._session.get(url, params=params, timeout=TIMEOUT)
            return self._handle_response(resp)
        except requests.exceptions.RequestException as exc:
            logger.error("Network error on GET %s: %s", path, exc)
            raise

    def _post(self, path: str, params: Optional[dict] = None, signed: bool = True) -> Any:
        params = params or {}
        if signed:
            params = self._sign(params)
        url = f"{self._base_url}{path}"
        logger.debug(
            "POST %s | body=%s",
            url,
            {k: v for k, v in params.items() if k != "signature"},
        )
        try:
            resp = self._session.post(url, data=params, timeout=TIMEOUT)
            return self._handle_response(resp)
        except requests.exceptions.RequestException as exc:
            logger.error("Network error on POST %s: %s", path, exc)
            raise

    @staticmethod
    def _handle_response(resp: requests.Response) -> Any:
        logger.debug("Response %s: %s", resp.status_code, resp.text[:500])
        try:
            data = resp.json()
        except ValueError:
            resp.raise_for_status()
            return resp.text

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            # Binance error envelope
            code = data.get("code")
            msg = data.get("msg", "Unknown error")
            logger.error("Binance API error %s: %s", code, msg)
            raise BinanceAPIError(code=code, message=msg)

        resp.raise_for_status()
        return data

    # ── Public API endpoints ───────────────────────────────────────────────

    def ping(self) -> dict:
        """Test connectivity."""
        return self._get("/fapi/v1/ping")

    def get_server_time(self) -> int:
        data = self._get("/fapi/v1/time")
        return data["serverTime"]

    def get_account(self) -> dict:
        return self._get("/fapi/v2/account", signed=True)

    def get_exchange_info(self, symbol: Optional[str] = None) -> dict:
        params = {}
        if symbol:
            params["symbol"] = symbol
        return self._get("/fapi/v1/exchangeInfo", params=params)

    # ── Order endpoints ────────────────────────────────────────────────────

    def place_order(self, **kwargs) -> dict:
        """
        Place a new order. kwargs are passed directly as POST params.
        Required keys: symbol, side, type, quantity
        Optional:      price, stopPrice, timeInForce, reduceOnly, newClientOrderId
        """
        return self._post("/fapi/v1/order", params=kwargs)

    def get_order(self, symbol: str, order_id: int) -> dict:
        return self._get(
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
            signed=True,
        )

    def cancel_order(self, symbol: str, order_id: int) -> dict:
        params = self._sign({"symbol": symbol, "orderId": order_id})
        url = f"{self._base_url}/fapi/v1/order"
        resp = self._session.delete(url, params=params, timeout=TIMEOUT)
        return self._handle_response(resp)

    def get_open_orders(self, symbol: Optional[str] = None) -> list:
        params = {}
        if symbol:
            params["symbol"] = symbol
        return self._get("/fapi/v1/openOrders", params=params, signed=True)


class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error envelope."""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"[{code}] {message}")
