import logging
import time
from urllib.parse import urlparse

import requests
from django.conf import settings
from rest_framework.exceptions import APIException

logger = logging.getLogger(__name__)


class GatewayUnavailable(APIException):
    status_code = 502
    default_detail = "The payment gateway is temporarily unavailable."
    default_code = "gateway_unavailable"


class SSLCommerzClient:
    timeout = (3.05, 15)

    @property
    def base_url(self) -> str:
        if settings.SSLCOMMERZ_IS_SANDBOX:
            return "https://sandbox.sslcommerz.com"
        return "https://securepay.sslcommerz.com"

    def initiate_session(self, payload: dict) -> str:
        response = self._request(
            "POST",
            "/gwprocess/v4/api.php",
            data=payload,
        )
        gateway_url = response.get("GatewayPageURL")
        parsed_url = urlparse(gateway_url or "")
        if (
            response.get("status") != "SUCCESS"
            or parsed_url.scheme != "https"
            or not parsed_url.hostname
            or not (
                parsed_url.hostname == "sslcommerz.com"
                or parsed_url.hostname.endswith(".sslcommerz.com")
            )
        ):
            raise GatewayUnavailable()
        return gateway_url

    def validate_payment(self, val_id: str) -> dict:
        return self._request(
            "GET",
            "/validator/api/validationserverAPI.php",
            params={
                "val_id": val_id,
                "store_id": settings.SSLCOMMERZ_STORE_ID,
                "store_passwd": settings.SSLCOMMERZ_STORE_PASSWORD,
                "format": "json",
            },
            retries=2,
        )

    def initiate_refund(
        self,
        *,
        bank_tran_id: str,
        refund_trans_id: str,
        amount: str,
        remarks: str,
    ) -> dict:
        return self._request(
            "GET",
            "/validator/api/merchantTransIDvalidationAPI.php",
            params={
                "bank_tran_id": bank_tran_id,
                "refund_trans_id": refund_trans_id,
                "refund_amount": amount,
                "refund_remarks": remarks,
                "store_id": settings.SSLCOMMERZ_STORE_ID,
                "store_passwd": settings.SSLCOMMERZ_STORE_PASSWORD,
                "v": "1",
                "format": "json",
            },
        )

    def query_refund(self, refund_ref_id: str) -> dict:
        return self._request(
            "GET",
            "/validator/api/merchantTransIDvalidationAPI.php",
            params={
                "refund_ref_id": refund_ref_id,
                "store_id": settings.SSLCOMMERZ_STORE_ID,
                "store_passwd": settings.SSLCOMMERZ_STORE_PASSWORD,
                "format": "json",
            },
            retries=2,
        )

    def _request(self, method: str, path: str, *, retries: int = 0, **kwargs) -> dict:
        retryable_statuses = {429, 500, 502, 503, 504}
        for attempt in range(retries + 1):
            try:
                response = requests.request(
                    method,
                    f"{self.base_url}{path}",
                    timeout=self.timeout,
                    **kwargs,
                )
                if response.status_code in retryable_statuses and attempt < retries:
                    time.sleep(min(0.1 * (2**attempt), 0.5))
                    continue
                response.raise_for_status()
                payload = response.json()
            except (requests.RequestException, ValueError):
                if attempt < retries:
                    time.sleep(min(0.1 * (2**attempt), 0.5))
                    continue
                logger.warning("SSLCommerz request failed (%s %s)", method, path)
                raise GatewayUnavailable() from None
            if not isinstance(payload, dict):
                logger.warning("SSLCommerz returned an invalid response (%s)", path)
                raise GatewayUnavailable()
            return payload
        logger.warning("SSLCommerz request exhausted retries (%s %s)", method, path)
        raise GatewayUnavailable()
