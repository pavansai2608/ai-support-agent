"""Razorpay payment links (test mode only) over the REST API, and webhook signatures.

https://razorpay.com/docs/api/payments/payment-links/create-standard/
https://razorpay.com/docs/api/payments/payment-links/fetch-id-standard/
https://razorpay.com/docs/webhooks/validate-test/
"""

import hashlib
import hmac
import re
from dataclasses import dataclass

import httpx

API = "https://api.razorpay.com/v1/payment_links"
FAKE_LINK = "plink_fake_"


class PaymentError(Exception):
    pass


@dataclass
class PaymentLink:
    id: str
    url: str


def customer_fields(contact: str) -> dict[str, str]:
    """Razorpay accepts a phone of 8 to 14 characters and a valid email."""
    fields = {}
    for value in (part.strip() for part in contact.split(",")):
        if "@" in value:
            fields["email"] = value
        else:
            phone = re.sub(r"[^\d+]", "", value)
            if 8 <= len(phone) <= 14:
                fields["contact"] = phone
    return fields


class Razorpay:
    def __init__(
        self,
        key_id: str,
        key_secret: str,
        timeout: float,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._auth = (key_id, key_secret)
        self._timeout = timeout
        self._transport = transport

    async def create_link(
        self, amount_paise: int, reference_id: str, description: str, contact: str
    ) -> PaymentLink:
        body = {
            "amount": amount_paise,
            "currency": "INR",
            "reference_id": reference_id,
            "description": description,
            "customer": customer_fields(contact),
            # The link is given in the chat, so Razorpay sends nothing itself.
            "notify": {"sms": False, "email": False},
        }
        try:
            async with httpx.AsyncClient(timeout=self._timeout, transport=self._transport) as http:
                response = await http.post(API, json=body, auth=self._auth)
            response.raise_for_status()
            data = response.json()
            return PaymentLink(data["id"], data["short_url"])
        except (httpx.HTTPError, ValueError, KeyError) as error:
            raise PaymentError(type(error).__name__) from error

    async def fetch_link(self, link_id: str) -> dict | None:
        """The link as Razorpay has it now. None when it does not know the link."""
        try:
            async with httpx.AsyncClient(timeout=self._timeout, transport=self._transport) as http:
                response = await http.get(f"{API}/{link_id}", auth=self._auth)
            if response.status_code in (400, 404):
                return None
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as error:
            raise PaymentError(type(error).__name__) from error


class FakePayments:
    """For local testing without Razorpay keys. The links do not work."""

    async def create_link(
        self, amount_paise: int, reference_id: str, description: str, contact: str
    ) -> PaymentLink:
        link_id = f"{FAKE_LINK}{reference_id}"[:40]
        return PaymentLink(link_id, f"https://payments.invalid/{link_id}")


def valid_signature(secret: str, body: bytes, signature: str) -> bool:
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.encode(), signature.encode())
