"""Connected-device check for a vendor-issued client. No bundled credentials."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any, Literal
from urllib.parse import urlsplit


@dataclass(frozen=True, repr=False, eq=False)
class VendorAuthorization:
    """One tracker, authenticated HTTP session and vendor BLE adapter.

    The provider owns authentication, signing and the session lifetime.
    Neither the endpoint nor the adapter can come from a service call.
    """

    address: str
    session: Any
    endpoint: str
    type_code: str
    authorize_device: Callable[..., Awaitable[bool]]

    def __post_init__(self):
        url = urlsplit(self.endpoint)
        if (url.scheme != "https" or not url.hostname or url.username is not None
                or url.query or url.fragment or not self.address
                or not isinstance(self.type_code, str) or not self.type_code.strip()
                or not callable(getattr(self.session, "post", None))
                or not callable(self.authorize_device)):
            raise ValueError("Invalid vendor authorization configuration")

    async def check_mac(self, *, current: Callable[[], bool]) -> Literal["approved", "denied", "unavailable"]:
        """Connected callback 1c3804, independent of the enrollment valid field."""
        query = {"mac": self.address, "method": "checkMac", "typeCode": self.type_code}
        # 1c3e18 retries one upstream error, including HTTP errors forwarded
        # by 1c7a48. A delivered application refusal is never retried.
        for attempt in range(2):
            if not current():
                return "unavailable"
            try:
                async with self.session.post(
                    self.endpoint, params=query, allow_redirects=False
                ) as response:
                    if not 200 <= response.status < 300:
                        if attempt == 0:
                            continue
                        return "unavailable"
                    body = await response.json()
            except (OSError, TimeoutError, ValueError):
                # One transport retry, never repeat a device transaction.
                if attempt == 0:
                    continue
                return "unavailable"
            except Exception:
                # Do not propagate a vendor exception containing a URL or secret.
                return "unavailable"
            code = body.get("code") if isinstance(body, dict) else None
            if type(code) is not int or not -(2**31) <= code < 2**31:
                return "unavailable"
            return "approved" if code == 0 else "denied"
        return "unavailable"
