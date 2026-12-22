# Generated from apps/api/public/openapi.json by sdks/generator. Do not edit.

from __future__ import annotations

from typing import Optional

from .._core import ApiClient
from .resources import (
    AccountsResource,
    EventsResource,
    PortalsResource,
    ServicesResource,
    SessionsResource,
    UsageResource,
    WebhookDeliveriesResource,
    WebhookEndpointsResource,
)


class MultifactorBase:
    """Every call of the API, by resource. `Multifactor` adds what the SDK does by itself."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: Optional[str] = None,
        max_retries: int = 2,
        timeout: float = 60.0,
    ) -> None:
        self.client = ApiClient(
            api_key, base_url=base_url, max_retries=max_retries, timeout=timeout
        )
        self.services = ServicesResource(self.client)
        self.portals = PortalsResource(self.client)
        self.accounts = AccountsResource(self.client)
        self.sessions = SessionsResource(self.client)
        self.webhook_endpoints = WebhookEndpointsResource(self.client)
        self.webhook_deliveries = WebhookDeliveriesResource(self.client)
        self.events = EventsResource(self.client)
        self.usage = UsageResource(self.client)

    def close(self) -> None:
        """Close the HTTP connections this client holds."""
        self.client.close()

    def __enter__(self) -> "MultifactorBase":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
