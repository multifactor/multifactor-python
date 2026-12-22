# Generated from apps/api/public/openapi.json by sdks/generator. Do not edit.

from __future__ import annotations

from typing import Any, Dict, List, Literal, NotRequired, Optional, TypedDict, Union

__all__ = [
    "Access",
    "Account",
    "AccountList",
    "AccountReason",
    "AccountService",
    "AccountStatus",
    "ConfirmPortal",
    "CreatePortal",
    "CreatePortalCustom",
    "CreatePortalForm",
    "CreatePortalPurpose",
    "CreateWebhookEndpoint",
    "Custom",
    "Deleted",
    "ErrorCode",
    "ErrorError",
    "ErrorObject",
    "Event",
    "EventEvent",
    "EventList",
    "EventType",
    "KeyedCode",
    "LimitError",
    "LimitErrorError",
    "LimitErrorErrorLimit",
    "Locked",
    "LogLine",
    "LogLineList",
    "LogLineOutcome",
    "LogLineRequest",
    "Portal",
    "PortalForm",
    "PortalPurpose",
    "PortalReason",
    "PortalStatus",
    "SecretLocks",
    "SecretLocksLock",
    "SendEvent",
    "Service",
    "ServiceCustom",
    "ServiceCustomAction",
    "ServiceCustomGroup",
    "ServiceList",
    "ServiceSupport",
    "Session",
    "SessionClaimedBy",
    "SessionEndedReason",
    "SessionList",
    "SessionMode",
    "SessionStatus",
    "SessionsStatus",
    "StartSession",
    "StartSessionCustom",
    "StartSessionLink",
    "StartSessionMode",
    "UpdateAccount",
    "UpdateAccountCustom",
    "UpdateWebhookEndpoint",
    "Usage",
    "UsageAccount",
    "UsageBandwidth",
    "UsagePlan",
    "UsageSession",
    "UsageStop",
    "UsageStopLimit",
    "ViewerEnded",
    "ViewerToken",
    "WebhookAccountAccessChanged",
    "WebhookAccountConnected",
    "WebhookAccountDisconnected",
    "WebhookAccountDisconnectedReason",
    "WebhookAccountNeedsRepair",
    "WebhookAccountRepaired",
    "WebhookAppSuspended",
    "WebhookAppUnsuspended",
    "WebhookDelivery",
    "WebhookDeliveryList",
    "WebhookDeliveryStatus",
    "WebhookEndpoint",
    "WebhookEndpointList",
    "WebhookEndpointSecret",
    "WebhookEndpointWithSecret",
    "WebhookEvent",
    "WebhookPortalAbandoned",
    "WebhookPortalAbandonedReason",
    "WebhookPortalCompleted",
    "WebhookSessionEnded",
    "WebhookSessionEndedReason",
    "WebhookSessionStarted",
    "WebhookTest",
]

ErrorCode = Literal["invalid_request", "level_not_offered", "unauthorized", "key_sent_whole", "key_revoked", "secret_replaced", "app_suspended", "opener_not_allowed", "app_cannot_connect", "not_found", "account_limit", "bandwidth_limit", "account_needs_repair", "account_archived", "account_ended", "portal_ended", "idempotency_conflict", "webhook_endpoint_limit", "no_live_view", "replay_past_period", "rate_limited", "internal_error"]
"""Every error code, each with its own entry at https://multifactor.com/docs/api/errors#<code>."""

Access = Literal["read_only", "read_write", "full", "custom"]
"""An access level: Read only, Read and write, Full access, or Custom (the actions in `custom`)."""

EventType = Literal["account.connected", "account.access_changed", "account.needs_repair", "account.repaired", "account.disconnected", "portal.completed", "portal.abandoned", "session.started", "session.ended", "app.suspended", "app.unsuspended"]
"""A kind of event an endpoint may choose."""

WebhookAccountDisconnectedReason = Literal["disconnected_by_app", "stopped_by_person", "expired", "disconnected_by_multifactor", "app_deleted", "account_deleted", "unconfirmed"]

WebhookPortalAbandonedReason = Literal["declined", "cancelled", "expired", "account_limit", "unconfirmed"]

WebhookSessionEndedReason = Literal["tab_closed", "idle", "ended_by_app", "time_ran_out", "unused", "ended_by_person", "share_stopped", "share_expired", "access_lowered", "needs_repair", "account_archived", "account_deleted", "app_deleted", "key_revoked", "app_suspended", "bandwidth_used_up"]

ServiceSupport = Literal["full", "partial"]
"""`full`: every level it lists works. `partial`: it works with Full access only, or with limits."""

PortalPurpose = Literal["connect", "repair", "change"]
"""`connect` a new account (the default), `repair` an account whose sign-in stopped working, or `change` an account to more access or a later end."""

PortalForm = Literal["popup", "phone", "page"]
"""`popup` from a listed page (the default); `phone` for a phone app, opened in the phone's own browser sheet; `page` where no popup can open, as a whole page from a form a listed page posts."""

PortalStatus = Literal["open", "completed", "abandoned", "cancelled", "ended"]
"""Where the portal is."""

PortalReason = Literal["declined", "cancelled", "expired", "account_limit", "unconfirmed"]
"""Why it did not complete; null otherwise."""

CreatePortalPurpose = Literal["connect", "repair", "change"]
"""`connect` a new account (the default), `repair` an account whose sign-in stopped working, or `change` an account to more access or a later end."""

CreatePortalForm = Literal["popup", "phone", "page"]
"""`popup` from a listed page (the default); `phone` for a phone app, opened in the phone's own browser sheet; `page` where no popup can open, as a whole page from a form a listed page posts."""

AccountStatus = Literal["working", "needs_repair", "archived", "ended", "stopped"]
"""`working`; `needs_repair`, when its sign-in stopped working; `archived`, while the person keeps it archived; `ended`, at its end date; `stopped`, when sharing was stopped."""

AccountReason = Literal["disconnected_by_app", "stopped_by_person", "expired", "disconnected_by_multifactor", "app_deleted", "account_deleted", "unconfirmed"]
"""Why it ended or was stopped; null otherwise."""

SessionStatus = Literal["waiting", "live", "ended"]
"""`waiting` to be claimed, `live`, or `ended`."""

SessionMode = Literal["browser", "header"]
"""`browser` (the default): entered by a cookie or a typed key, with a live view and a replay. `header`: for a tool that keeps no cookies, entered by a request header, with no live view and no replay."""

SessionEndedReason = Literal["tab_closed", "idle", "ended_by_app", "time_ran_out", "unused", "ended_by_person", "share_stopped", "share_expired", "access_lowered", "needs_repair", "account_archived", "account_deleted", "app_deleted", "key_revoked", "app_suspended", "bandwidth_used_up"]
"""Why it ended; null until it ends."""

StartSessionMode = Literal["browser", "header"]
"""`browser` (the default): entered by a cookie or a typed key, with a live view and a replay. `header`: for a tool that keeps no cookies, entered by a request header, with no live view and no replay."""

LogLineOutcome = Literal["allowed", "blocked", "ended"]

WebhookDeliveryStatus = Literal["pending", "delivered", "failed"]

EventEvent = Literal["account.connected", "account.access_changed", "account.needs_repair", "account.repaired", "account.disconnected", "portal.completed", "portal.abandoned", "session.started", "session.ended", "app.suspended", "app.unsuspended", "test"]

UsagePlan = Literal["free", "starter", "growth", "scale", "enterprise"]
"""The organization's developer plan."""

LimitErrorErrorLimit = Literal["api_calls_per_minute", "new_sessions_per_minute", "account_sessions_per_minute", "sessions_at_a_time", "connected_accounts", "bandwidth"]
"""Which limit."""

UsageStopLimit = Literal["connected_accounts", "bandwidth"]

SessionsStatus = Literal["waiting", "live", "ended"]
"""`waiting` to be claimed, `live`, or `ended`."""


class WebhookAccountConnected(TypedDict):
    id: str
    event: Literal["account.connected"]
    at: str
    account: str


class WebhookAccountAccessChanged(TypedDict):
    id: str
    event: Literal["account.access_changed"]
    at: str
    account: str


class WebhookAccountNeedsRepair(TypedDict):
    id: str
    event: Literal["account.needs_repair"]
    at: str
    account: str


class WebhookAccountRepaired(TypedDict):
    id: str
    event: Literal["account.repaired"]
    at: str
    account: str


class WebhookAccountDisconnected(TypedDict):
    id: str
    event: Literal["account.disconnected"]
    at: str
    account: str
    reason: WebhookAccountDisconnectedReason


class WebhookPortalCompleted(TypedDict):
    id: str
    event: Literal["portal.completed"]
    at: str
    portal: str
    account: str


class WebhookPortalAbandoned(TypedDict):
    id: str
    event: Literal["portal.abandoned"]
    at: str
    portal: str
    reason: WebhookPortalAbandonedReason


class WebhookSessionStarted(TypedDict):
    id: str
    event: Literal["session.started"]
    at: str
    session: str
    account: str


class WebhookSessionEnded(TypedDict):
    id: str
    event: Literal["session.ended"]
    at: str
    session: str
    account: str
    reason: WebhookSessionEndedReason


class WebhookAppSuspended(TypedDict):
    id: str
    event: Literal["app.suspended"]
    at: str
    app: str


class WebhookAppUnsuspended(TypedDict):
    id: str
    event: Literal["app.unsuspended"]
    at: str
    app: str


class WebhookTest(TypedDict):
    id: str
    event: Literal["test"]
    at: str
    app: str


class Service(TypedDict):
    """A site Multifactor lists."""
    id: str
    name: str
    domains: List[str]
    logo_url: str
    support: ServiceSupport
    access: List[Access]
    sign_in_methods: List[str]
    custom: Optional[ServiceCustom]


class ServiceList(TypedDict):
    data: List[Service]
    next_cursor: Optional[str]


class ErrorObject(TypedDict):
    """The one error shape."""
    error: ErrorError


class LimitError(TypedDict):
    """The error of a 402 or a 429: the one shape, with which limit was reached, the count now, the number allowed, and when it starts again."""
    error: LimitErrorError


class Custom(TypedDict):
    """What Custom access allows: groups and actions by their lasting ids, as the service lists them."""
    groups: List[str]
    actions: List[str]


class Portal(TypedDict):
    """A request for one person to share one account with the app, repair it, or give it more access. It names no person."""
    id: str
    purpose: PortalPurpose
    services: Optional[List[str]]
    access: Access
    custom: Optional[Custom]
    expires_at: Optional[str]
    form: PortalForm
    url: Optional[str]
    status: PortalStatus
    reason: Optional[PortalReason]
    account: Optional[str]
    open_until: str
    created_at: str


class CreatePortal(TypedDict):
    purpose: NotRequired[CreatePortalPurpose]
    services: NotRequired[List[str]]
    access: NotRequired[Access]
    custom: NotRequired[CreatePortalCustom]
    expires_at: NotRequired[Optional[str]]
    account: NotRequired[str]
    form: NotRequired[CreatePortalForm]
    return_url: NotRequired[str]
    n: str
    api_half: str
    page_half: NotRequired[str]
    app_value_fingerprint: NotRequired[str]
    secret_version: int


class ConfirmPortal(TypedDict):
    receipt: str
    app_value: NotRequired[str]


class Locked(TypedDict):
    """The share's key, locked with the portal's two halves. Only the SDK, with the app's secret, opens it."""
    m: str
    iv: str
    ct: str


class Account(TypedDict):
    """One person's account on one service, shared with the app. Nothing else about the person."""
    id: str
    service: AccountService
    identifier: str
    access: Access
    custom: Optional[Custom]
    expires_at: Optional[str]
    status: AccountStatus
    reason: Optional[AccountReason]
    portal: str
    connected_at: str
    n: str
    share_key: Locked
    secret_version: int


class AccountList(TypedDict):
    data: List[Account]
    next_cursor: Optional[str]


class UpdateAccount(TypedDict):
    access: NotRequired[Access]
    custom: NotRequired[UpdateAccountCustom]
    expires_at: NotRequired[str]


class SecretLocks(TypedDict):
    """The app's secret, every version, each locked to the calling key's kept half. The SDK reads it and opens the versions it needs; our API cannot open them."""
    app: str
    key: str
    secret_version: int
    locks: List[SecretLocksLock]


class Session(TypedDict):
    """One run of the app's agent on one account, one visit long."""
    id: str
    account: str
    status: SessionStatus
    address: str
    mode: SessionMode
    created_at: str
    started_at: Optional[str]
    ended_at: Optional[str]
    ended_reason: Optional[SessionEndedReason]
    expires_at: str
    actions: int
    blocked: int
    claimed_by: Optional[SessionClaimedBy]


class KeyedCode(TypedDict):
    """Proves that the start comes from the app: made by the SDK with the share's code key. Our API passes it on; it cannot make one."""
    at: int
    nonce: str
    mac: str


class StartSession(TypedDict):
    account: str
    access: NotRequired[Access]
    custom: NotRequired[StartSessionCustom]
    expires_in: NotRequired[str]
    mode: NotRequired[StartSessionMode]
    link: StartSessionLink
    code: KeyedCode
    secret_version: int
    start_token: str


class SessionList(TypedDict):
    data: List[Session]
    next_cursor: Optional[str]


class LogLine(TypedDict):
    """One thing the agent did."""
    line: int
    at: str
    text: str
    outcome: LogLineOutcome
    reason: Optional[str]
    level: Access
    requests: List[LogLineRequest]


class LogLineList(TypedDict):
    data: List[LogLine]
    next_cursor: Optional[str]


class ViewerToken(TypedDict):
    token: str
    expires_at: str


class ViewerEnded(TypedDict):
    session: str
    views_ended_at: str


class WebhookEndpoint(TypedDict):
    """Where the app's events are sent. Up to five; `https` only. Its secret is never in this answer."""
    id: str
    url: str
    events: Union[Literal["all"], List[EventType]]
    enabled: bool
    failing_since: Optional[str]
    created_at: str


class WebhookEndpointList(TypedDict):
    data: List[WebhookEndpoint]
    next_cursor: Optional[str]


class WebhookEndpointWithSecret(WebhookEndpoint):
    """Where the app's events are sent. Up to five; `https` only. Its secret is never in this answer."""
    secret: str


class CreateWebhookEndpoint(TypedDict):
    url: str
    events: NotRequired[Union[Literal["all"], List[EventType]]]


class UpdateWebhookEndpoint(TypedDict):
    url: NotRequired[str]
    events: NotRequired[Union[Literal["all"], List[EventType]]]
    enabled: NotRequired[bool]


class Deleted(TypedDict):
    id: str
    deleted: Literal[True]


class WebhookEndpointSecret(TypedDict):
    secret: str


class WebhookDelivery(TypedDict):
    """One event sent to one endpoint."""
    id: str
    event: str
    endpoint: str
    url: str
    request_body: str
    status: WebhookDeliveryStatus
    attempts: int
    response_status: Optional[int]
    response_body: Optional[str]
    last_attempt_at: Optional[str]
    next_attempt_at: Optional[str]
    delivered_at: Optional[str]
    created_at: str


class WebhookDeliveryList(TypedDict):
    data: List[WebhookDelivery]
    next_cursor: Optional[str]


class Event(TypedDict):
    """A thin event: its id, its kind, when, and the id of what it is about. Ask the API for the thing as it is now."""
    id: str
    event: EventEvent
    at: str
    account: NotRequired[str]
    portal: NotRequired[str]
    session: NotRequired[str]
    app: NotRequired[str]
    reason: NotRequired[str]


class EventList(TypedDict):
    data: List[Event]
    next_cursor: Optional[str]


class SendEvent(TypedDict):
    endpoint: str


class Usage(TypedDict):
    """The organization's plan and its three counts against it, counted across all of its apps, with this app's part."""
    plan: UsagePlan
    accounts: UsageAccount
    bandwidth: UsageBandwidth
    sessions: UsageSession
    stop: Optional[UsageStop]


class UsageAccount(TypedDict):
    used: int
    allowed: Optional[int]
    app: int


class UsageBandwidth(TypedDict):
    used: int
    allowed: Optional[int]
    app: int
    resets_at: str


class UsageSession(TypedDict):
    used: int
    allowed: Optional[int]
    app: int


class LogLineRequest(TypedDict):
    method: str
    url: str
    status: Optional[int]


class StartSessionLink(TypedDict):
    """The session link, made by the SDK. Our API never receives the session's key."""
    id: str
    verifier: str
    wrapped: Locked


class SecretLocksLock(TypedDict):
    version: int
    lock: Locked


class AccountService(TypedDict):
    id: str
    domain: str


class LimitErrorError(TypedDict):
    code: str
    message: str
    docs_url: str
    limit: LimitErrorErrorLimit
    used: int
    allowed: int
    resets_at: Optional[str]


class ErrorError(TypedDict):
    code: str
    message: str
    docs_url: str
    request_id: NotRequired[str]


class ServiceCustom(TypedDict):
    """Where it has Custom: its groups and actions, by their lasting ids. Null where it has no Custom."""
    groups: List[ServiceCustomGroup]
    actions: List[ServiceCustomAction]


class ServiceCustomGroup(TypedDict):
    id: str
    name: str
    actions: List[str]


class ServiceCustomAction(TypedDict):
    id: str
    name: str


class CreatePortalCustom(Custom):
    pass


class UpdateAccountCustom(Custom):
    pass


class SessionClaimedBy(TypedDict):
    """Who claimed it: their network address and browser."""
    ip: str
    browser: str


class StartSessionCustom(Custom):
    pass


class UsageStop(TypedDict):
    """The stop in force, if any."""
    limit: UsageStopLimit
    since: str
    resets_at: Optional[str]


WebhookEvent = Union[WebhookAccountConnected, WebhookAccountAccessChanged, WebhookAccountNeedsRepair, WebhookAccountRepaired, WebhookAccountDisconnected, WebhookPortalCompleted, WebhookPortalAbandoned, WebhookSessionStarted, WebhookSessionEnded, WebhookAppSuspended, WebhookAppUnsuspended, WebhookTest]
"""An event a webhook endpoint receives."""
