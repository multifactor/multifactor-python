# Generated from apps/api/public/openapi.json by sdks/generator. Do not edit.

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from .._core import ApiClient, Page, _segment

if TYPE_CHECKING:
    from .models import (
        Account,
        ConfirmPortal,
        CreatePortal,
        CreateWebhookEndpoint,
        Deleted,
        Event,
        EventType,
        LogLine,
        Portal,
        SecretLocks,
        SendEvent,
        Service,
        Session,
        SessionsStatus,
        StartSession,
        UpdateAccount,
        UpdateWebhookEndpoint,
        Usage,
        ViewerEnded,
        ViewerToken,
        WebhookDelivery,
        WebhookEndpoint,
        WebhookEndpointSecret,
        WebhookEndpointWithSecret,
    )

__all__ = [
    "AccountsResource",
    "EventsResource",
    "PortalsResource",
    "ServicesResource",
    "SessionsResource",
    "SessionsViewerTokensResource",
    "SessionsViewersResource",
    "UsageResource",
    "WebhookDeliveriesResource",
    "WebhookEndpointsResource",
]


class ServicesResource:
    def __init__(self, client: ApiClient) -> None:
        self._client = client

    def list(self, *, q: Optional[str] = None, limit: Optional[int] = None, cursor: Optional[str] = None) -> Page[Service]:
        """List services

        The sites Multifactor lists, a page at a time, with the access levels each has. Search with `q`, by name or domain.
        """
        return self._client.list("GET", "/v1/services", query={"q": q, "limit": limit, "cursor": cursor})

    def get(self, service_id: str) -> Service:
        """Get a service

        One service, with its access levels, sign-in methods, and, where it has Custom, its groups and actions.
        """
        return self._client.request("GET", f"/v1/services/{_segment(service_id)}")


class PortalsResource:
    def __init__(self, client: ApiClient) -> None:
        self._client = client

    def create(self, body: CreatePortal, *, idempotency_key: Optional[str] = None) -> Portal:
        """Create a portal

        Ask one person to share an account with the app (`connect`), to repair one (`repair`), or to give one more access (`change`). It names no person: the window asks who they are. The SDK derives the portal's two halves from the app's secret and sends `n`, the API's half, and `secret_version`. A level a service does not have is refused, never turned into Full access. At the plan's number of connected accounts, a `connect` portal is refused before the window opens.
        """
        return self._client.request("POST", "/v1/portals", body=body, idempotent=True, idempotency_key=idempotency_key)

    def get(self, portal_id: str) -> Portal:
        """Get a portal

        A portal and where it is: open, completed with its new account, abandoned, cancelled, or ended.
        """
        return self._client.request("GET", f"/v1/portals/{_segment(portal_id)}")

    def cancel(self, portal_id: str, *, idempotency_key: Optional[str] = None) -> Portal:
        """Cancel a portal

        End an open portal. Nothing it would have shared is shared.
        """
        return self._client.request("POST", f"/v1/portals/{_segment(portal_id)}/cancel", idempotent=True, idempotency_key=idempotency_key)

    def confirm(self, portal_id: str, body: ConfirmPortal, *, idempotency_key: Optional[str] = None) -> Portal:
        """Confirm a portal

        For a `phone` or `page` portal: the share takes effect only when the app's server confirms it, with the receipt the window added to the return link and, for `phone`, the one-time value the phone app kept. Both go in the body, never in an address. A share not confirmed within 10 minutes is undone.
        """
        return self._client.request("POST", f"/v1/portals/{_segment(portal_id)}/confirm", body=body, idempotent=True, idempotency_key=idempotency_key)


class AccountsResource:
    def __init__(self, client: ApiClient) -> None:
        self._client = client

    def list(self, *, limit: Optional[int] = None, cursor: Optional[str] = None) -> Page[Account]:
        """List accounts

        The app's connected accounts whose share has not ended, newest first. Keep each account's id beside your own user: it is the only way to know whose an account is.
        """
        return self._client.list("GET", "/v1/accounts", query={"limit": limit, "cursor": cursor})

    def get(self, account_id: str) -> Account:
        """Get an account

        One account: its service, its masked sign-in name, its access, its end, and whether it is working, needs repair, is archived, has ended, or was stopped.
        """
        return self._client.request("GET", f"/v1/accounts/{_segment(account_id)}")

    def update(self, account_id: str, body: UpdateAccount) -> Account:
        """Update an account

        Lower the app's access, or bring the share's end forward. Every running session above the new level, or past the new end, ends at once. More access is a `change` portal.
        """
        return self._client.request("PATCH", f"/v1/accounts/{_segment(account_id)}", body=body)

    def disconnect(self, account_id: str, *, idempotency_key: Optional[str] = None) -> Account:
        """Disconnect an account

        Stop sharing: the app can no longer use the account, and its running sessions end.
        """
        return self._client.request("POST", f"/v1/accounts/{_segment(account_id)}/disconnect", idempotent=True, idempotency_key=idempotency_key)

    def secret_locks(self) -> SecretLocks:
        """Get the app's secret, locked to this key

        Every version of the app's secret, each locked to the calling key's kept half, and the current version. The SDK reads it to open accounts and to make portals and sessions; you never call it yourself.
        """
        return self._client.request("GET", "/v1/secret_locks")


class SessionsViewerTokensResource:
    def __init__(self, client: ApiClient) -> None:
        self._client = client

    def create(self, session_id: str, *, idempotency_key: Optional[str] = None) -> ViewerToken:
        """Create a viewer token

        A token for one view of this session: its live view while it runs, or its replay for 14 days after. Spent on its first use, within 5 minutes. Who may watch is your call.
        """
        return self._client.request("POST", f"/v1/sessions/{_segment(session_id)}/viewer_tokens", idempotent=True, idempotency_key=idempotency_key)


class SessionsViewersResource:
    def __init__(self, client: ApiClient) -> None:
        self._client = client

    def end(self, session_id: str, *, idempotency_key: Optional[str] = None) -> ViewerEnded:
        """End every view of a session

        Every open view of the session ends within 15 minutes.
        """
        return self._client.request("POST", f"/v1/sessions/{_segment(session_id)}/viewers/end", idempotent=True, idempotency_key=idempotency_key)


class SessionsResource:
    def __init__(self, client: ApiClient) -> None:
        self._client = client
        self.viewer_tokens = SessionsViewerTokensResource(client)
        self.viewers = SessionsViewersResource(client)

    def list(self, *, account: Optional[str] = None, status: Optional[SessionsStatus] = None, limit: Optional[int] = None, cursor: Optional[str] = None) -> Page[Session]:
        """List sessions

        The app's sessions, newest first, kept for 30 days after they end. Narrow it to one account or one status.
        """
        return self._client.list("GET", "/v1/sessions", query={"account": account, "status": status, "limit": limit, "cursor": cursor})

    def start(self, body: StartSession, *, idempotency_key: Optional[str] = None) -> Session:
        """Start a session

        Start one visit by the app's agent to one account. The SDK makes the session's address and key itself, proves the start with the share's keyed code, and sends the current secret's start token; our API never sees the session's key. One hour unless asked, 24 hours at most, and never past the share's end. An account can have several sessions at a time, and each counts by itself toward the plan. One at a time is best: they share one sign-in, and some sites sign out an account that two browsers use at once.
        """
        return self._client.request("POST", "/v1/sessions", body=body, idempotent=True, idempotency_key=idempotency_key)

    def get(self, session_id: str) -> Session:
        """Get a session

        One session: its state, its times, its two counts, and why it ended.
        """
        return self._client.request("GET", f"/v1/sessions/{_segment(session_id)}")

    def end(self, session_id: str, *, idempotency_key: Optional[str] = None) -> Session:
        """End a session

        End a session at once. Only this session ends: the account's others go on. Never refused by a limit, so an app at its cap can always free a place.
        """
        return self._client.request("POST", f"/v1/sessions/{_segment(session_id)}/end", idempotent=True, idempotency_key=idempotency_key)

    def log(self, session_id: str, *, after: Optional[int] = None, limit: Optional[int] = None, cursor: Optional[str] = None) -> Page[LogLine]:
        """Read a session's log

        One line for each thing the agent did, allowed or blocked and why, with the requests behind it. Read on from any line with `after`, while the session runs. Kept for 30 days.
        """
        return self._client.list("GET", f"/v1/sessions/{_segment(session_id)}/log", query={"after": after, "limit": limit, "cursor": cursor})


class WebhookEndpointsResource:
    def __init__(self, client: ApiClient) -> None:
        self._client = client

    def list(self, *, limit: Optional[int] = None, cursor: Optional[str] = None) -> Page[WebhookEndpoint]:
        """List webhook endpoints

        The app's endpoints, up to five.
        """
        return self._client.list("GET", "/v1/webhook_endpoints", query={"limit": limit, "cursor": cursor})

    def create(self, body: CreateWebhookEndpoint, *, idempotency_key: Optional[str] = None) -> WebhookEndpointWithSecret:
        """Add a webhook endpoint

        Add an endpoint: an `https` address that is not a private network's, and its choice of events (all eleven by default). It answers the endpoint's new secret once.
        """
        return self._client.request("POST", "/v1/webhook_endpoints", body=body, idempotent=True, idempotency_key=idempotency_key)

    def get(self, endpoint_id: str) -> WebhookEndpoint:
        """Get a webhook endpoint

        One endpoint, and whether it is failing.
        """
        return self._client.request("GET", f"/v1/webhook_endpoints/{_segment(endpoint_id)}")

    def update(self, endpoint_id: str, body: UpdateWebhookEndpoint) -> WebhookEndpoint:
        """Update a webhook endpoint

        Change its address or its events, or turn a switched-off endpoint on again. A change takes effect at once.
        """
        return self._client.request("PATCH", f"/v1/webhook_endpoints/{_segment(endpoint_id)}", body=body)

    def delete(self, endpoint_id: str) -> Deleted:
        """Remove a webhook endpoint

        Nothing more is sent to it.
        """
        return self._client.request("DELETE", f"/v1/webhook_endpoints/{_segment(endpoint_id)}")

    def roll_secret(self, endpoint_id: str, *, idempotency_key: Optional[str] = None) -> WebhookEndpointWithSecret:
        """Roll a webhook endpoint's secret

        Make a new secret, answered once. The old one keeps working for 24 hours: until then each delivery carries two signatures, the new one first.
        """
        return self._client.request("POST", f"/v1/webhook_endpoints/{_segment(endpoint_id)}/roll_secret", idempotent=True, idempotency_key=idempotency_key)

    def get_secret(self, endpoint_id: str) -> WebhookEndpointSecret:
        """Get a webhook endpoint's secret

        The endpoint's current secret, to check each delivery's signature.
        """
        return self._client.request("GET", f"/v1/webhook_endpoints/{_segment(endpoint_id)}/secret")

    def test(self, endpoint_id: str, *, idempotency_key: Optional[str] = None) -> WebhookDelivery:
        """Send a test event

        Send a `test` event to this endpoint only, whatever events it chose.
        """
        return self._client.request("POST", f"/v1/webhook_endpoints/{_segment(endpoint_id)}/test", idempotent=True, idempotency_key=idempotency_key)


class WebhookDeliveriesResource:
    def __init__(self, client: ApiClient) -> None:
        self._client = client

    def list(self, *, endpoint: Optional[str] = None, event: Optional[str] = None, limit: Optional[int] = None, cursor: Optional[str] = None) -> Page[WebhookDelivery]:
        """List deliveries

        Where events went, what came back, and their tries, newest first.
        """
        return self._client.list("GET", "/v1/webhook_deliveries", query={"endpoint": endpoint, "event": event, "limit": limit, "cursor": cursor})

    def get(self, delivery_id: str) -> WebhookDelivery:
        """Get a delivery

        One delivery: where it went, what we sent, what came back, and its tries.
        """
        return self._client.request("GET", f"/v1/webhook_deliveries/{_segment(delivery_id)}")


class EventsResource:
    def __init__(self, client: ApiClient) -> None:
        self._client = client

    def list(self, *, type: Optional[EventType] = None, limit: Optional[int] = None, cursor: Optional[str] = None) -> Page[Event]:
        """List events

        The app's events of the last 30 days, newest first.
        """
        return self._client.list("GET", "/v1/events", query={"type": type, "limit": limit, "cursor": cursor})

    def get(self, event_id: str) -> Event:
        """Get an event

        One event of the last 30 days.
        """
        return self._client.request("GET", f"/v1/events/{_segment(event_id)}")

    def send(self, event_id: str, body: SendEvent, *, idempotency_key: Optional[str] = None) -> WebhookDelivery:
        """Send an event again

        Send an event of the last 30 days to one endpoint again. It keeps its id.
        """
        return self._client.request("POST", f"/v1/events/{_segment(event_id)}/send", body=body, idempotent=True, idempotency_key=idempotency_key)


class UsageResource:
    def __init__(self, client: ApiClient) -> None:
        self._client = client

    def get(self) -> Usage:
        """Get usage

        The organization's developer plan, and its three counts against it, counted across all of its apps: connected accounts, bandwidth this month, and sessions at a time, each with this app's part. And the stop in force, if any.
        """
        return self._client.request("GET", "/v1/usage")
