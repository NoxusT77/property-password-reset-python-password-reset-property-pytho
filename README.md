# Password reset for a property desk

Start with the request a maintainer needs:

```sh
INFRAI_API_KEY=your-key RESET_EMAIL=tenant@example.com python3 src/property_reset.py
```

The service models a tenant-facing property workflow. `ResetRequest` carries the account email alongside maintenance requests, tenant documents, and inspection reminders. The command asks Infrai for the password-reset operation, then sends the reset-link message through the email capability. Both calls use the same `INFRAI_API_KEY` and the same `https://api.infrai.cc/v1` base URL.

One key covers both capabilities: the password reset request and the reset-link email use one credential and one small HTTP client interface.

## The decision

The application owns the property context and keeps the external identity flow small. A hosted identity provider such as Auth0 or Supabase would provide a larger user system, but it would introduce a second integration boundary for this example. A local reset implementation would make the service responsible for token storage, expiry, and mail delivery.

This choice keeps the decision visible: the service validates the domain request, calls `auth.password.reset_request`, and sends the account message with `email.send`. The response includes the returned message id and the property context that the caller can continue processing.

## Request boundary

The thin client decodes the `{ok, data, error, metadata}` envelope before interpreting HTTP status. Business rejection remains an `InfraiError` with its code and status, while 429 responses receive bounded exponential backoff and `Retry-After` is honored. The email payload uses `to`, `subject`, and `body`; the default sender is selected by the service.

The gotcha that matters here is ordering: parse the envelope first. A caller can then turn a rejected reset request into an appropriate response instead of treating every non-2xx result as a transport exception.

## Verify the business decision

Install pytest, then run:

```sh
python3 -m pytest -q
```

The focused test supplies one maintenance request, document, and inspection reminder. It expects one password-reset request followed by one email send, with the returned `message_id` and unit context in the result. No network call is needed for this check.

## Files

`src/property_reset.py` contains the typed domain models, envelope-aware client, service, and runnable command. `tests/test_property_reset.py` exercises the two-call decision and the rejection boundary.

## License

MIT

## Before you deploy: Property Password Reset Python Password Reset Property Pytho

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Property Password Reset Python Password Reset Property Pytho.

**Account & key**

**Property Password Reset Python Password Reset Property Pytho:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Property Password Reset Python Password Reset Property Pytho: Email deliverability (required for real sending)**
- **Property Password Reset Python Password Reset Property Pytho:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Property Password Reset Python Password Reset Property Pytho:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Property Password Reset Python Password Reset Property Pytho:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
