"""Sending replies through the WhatsApp Cloud API, and checking Meta's signature."""

import hashlib
import hmac
import logging

import httpx

logger = logging.getLogger(__name__)

API_URL = "https://graph.facebook.com/v27.0"
MAX_REPLY = 4096  # WhatsApp's limit for a text message


class WhatsAppError(Exception):
    pass


def meta_error_code(response: httpx.Response) -> int | None:
    try:
        return int(response.json()["error"]["code"])
    except (ValueError, KeyError, TypeError):
        return None


def valid_signature(app_secret: str, body: bytes, header: str) -> bool:
    expected = "sha256=" + hmac.new(app_secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.encode(), header.encode())


class WhatsAppCloud:
    def __init__(
        self, access_token: str, timeout: float, transport: httpx.AsyncBaseTransport | None = None
    ) -> None:
        self.access_token = access_token
        self.timeout = timeout
        self.transport = transport

    async def send_text(self, phone_number_id: str, recipient: dict[str, str], text: str) -> None:
        """`recipient` is {"to": "+91..."}, or {"recipient": user_id} for a hidden number."""
        body = {"messaging_product": "whatsapp", "recipient_type": "individual", **recipient}
        body |= {"type": "text", "text": {"body": text[:MAX_REPLY]}}
        try:
            async with httpx.AsyncClient(timeout=self.timeout, transport=self.transport) as http:
                response = await http.post(
                    f"{API_URL}/{phone_number_id}/messages",
                    json=body,
                    headers={"Authorization": f"Bearer {self.access_token}"},
                )
                response.raise_for_status()
        except httpx.HTTPStatusError as error:
            status, code = error.response.status_code, meta_error_code(error.response)
            raise WhatsAppError(f"HTTP {status}, Meta error {code}") from error
        except httpx.HTTPError as error:
            raise WhatsAppError(type(error).__name__) from error


class FakeWhatsApp:
    """Local testing without a Meta account: replies are logged, personal data masked."""

    async def send_text(self, phone_number_id: str, recipient: dict[str, str], text: str) -> None:
        logger.info("fake WhatsApp reply: %s", text)
