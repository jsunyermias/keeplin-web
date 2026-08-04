# Security

Security posture of `keeplin-web`. This document is part of the Graphify corpus
(`.graphifyignore` retains it), so it is written to be read on its own.

`keeplin-web` is pre-release software. Nothing here should be read as a claim that it is
production-ready.

## Threat model

**What this application is.** A browser client for **one local, self-hosted
`keeplin-daemon`**, expected to run on the same machine as the user, reached over loopback.

**Assets.** The user's notes, notebooks, tags and attachments; the HTTP Basic credentials
configured for the daemon, if any.

**Trust boundaries.** Exactly one: the HTTP/WebSocket connection between the browser and
the daemon. There is no server component in this repository, no third-party service, and no
outbound request to any host other than the configured daemon.

**In scope.** Credential exposure through the build; transport confidentiality; injection
through URL construction; what the daemon is trusted to enforce.

**Explicitly out of scope.** Multi-user access control, sharing and per-device
authentication all belong to `keeplin-srv`, which this repository does not target. An
attacker with local access to the machine running the daemon is out of scope: they can read
the notes directly.

## Build-time configuration is public

**`VITE_`-prefixed environment variables are inlined into the shipped bundle as string
literals.** Anyone who can fetch the JavaScript can read them. This is how Vite works, not
a defect, and it has one consequence that must not be forgotten:

> `VITE_KEEPLIN_DAEMON_PASSWORD` must never carry a credential that protects anything
> reachable from another host.

The variable exists because the intended deployment is a single-user daemon on a trusted
machine, where the credential protects nothing beyond that machine. For any other
deployment, leave both credential variables unset and put an authenticating reverse proxy
in front of the daemon.

The same applies to `VITE_KEEPLIN_DAEMON_URL`: an internal hostname placed there is
disclosed to anyone served the bundle.

## Same-origin deployment

`keeplin-daemon` sends no CORS headers, so the browser blocks any cross-origin request to
it. The application defaults to the origin that served it, and the deployment is expected
to place the built assets and the daemon behind one origin.

This is worth reading as a security property rather than only an inconvenience: the browser
refusing cross-origin access to an unprotected local daemon is the same-origin policy doing
its job. Relaxing it — by adding a permissive `CorsLayer` to the daemon — would make the
daemon reachable from **any** page the user visits, since a loopback address is reachable
from every origin. If CORS is ever added upstream it must be a strict allowlist, and it is
an ADR-level decision in `jsunyermias/keeplin`.

The development proxy in `vite.config.ts` is a development convenience only. It binds
loopback and is never part of a build.

## Transport

HTTP Basic sends credentials Base64-encoded, which is **encoding, not encryption**. Over
plain `http:` to `127.0.0.1` that is acceptable — the traffic does not leave the machine.
Over any other transport it is not, and the deployment needs `https:`.

`normalizeBaseUrl` rejects every scheme but `http:` and `https:`, so `file:` and
`javascript:` URLs cannot enter the application through configuration.

`webSocketUrl` derives the socket scheme from the base URL by matching `https:` **exactly**
and defaulting to `ws:` otherwise. The test is written as an exact match rather than a
string transform so it can only fail in the safe direction for the two schemes
`normalizeBaseUrl` admits: a transform that failed to recognize its input would silently
downgrade a secure connection to plaintext.

## Known limitation: WebSocket authentication

A browser `WebSocket` constructor accepts no headers, so the HTTP Basic credential that
`http.ts` attaches to every REST call **cannot** be attached to the `/ws` handshake.

Against an authenticated daemon the socket connects only if the browser replays a cached
Basic credential for the origin — behaviour that varies by browser and cannot be relied
on. The observable symptom is the connection status badge stuck cycling
`connecting → closed` while REST calls succeed normally.

This is a real limitation of targeting the local daemon from a browser, not a bug to be
fixed in this repository. Resolving it properly needs a daemon-side change — a ticket
issued over REST and presented as a query parameter, or a subprotocol-based scheme — which
is a `keeplin` decision and would require an ADR there.

## Credential handling

- **All-or-nothing.** `basicAuthHeader` returns a header only when both username and
  password are present, mirroring the daemon's own middleware, which enforces
  authentication only when configured with both. A half-configured client and a
  half-configured daemon agree on "no authentication" rather than disagreeing.
- **Empty is unset.** `loadDaemonConfig` uses `||` rather than `??`, so the empty string
  Vite supplies for a blank `.env` entry is treated as absent. `??` would preserve `""` and
  send `Basic OnNlY3JldA==`, producing a 401 that looks like a wrong password rather than a
  missing one.
- **UTF-8 encoding.** Credentials are encoded to UTF-8 bytes before Base64, because `btoa`
  throws on any code point above U+00FF. A non-ASCII password would otherwise crash the
  request rather than being sent. Covered by a regression test.
- **Never logged.** No module logs a `DaemonConfig`, an `Authorization` header or a
  `Headers` object. `DaemonError` carries the request URL, which by construction contains
  no credential — HTTP Basic travels in a header, never in the URL.

## Injection surfaces

- **Query parameters** go through `URLSearchParams.set`, which percent-encodes key and
  value. A search term containing `&` or `#` cannot inject an extra parameter.
- **Path segments** are interpolated into template literals (`/notes/${id}`) without
  encoding. This is safe **only because** every id in this application originates from the
  daemon as a well-formed UUID. A user-supplied path segment would need
  `encodeURIComponent`, and that is the rule for any future endpoint taking one.
- **Rendering.** React escapes interpolated text by default. There is no
  `dangerouslySetInnerHTML` anywhere in this repository, and adding one — for example to
  render a note body as Markdown — requires sanitization and an ADR.
- **No `eval`, no `new Function`, no dynamic script injection.**

## What the daemon enforces, not this client

This client performs no authorization and no validation of note content. It does not
pre-check body-format limits, it does not decide what a user may read, and it does not
enforce tombstone semantics. All of that is `keeplin-daemon`'s, and a compromised or
modified client cannot obtain more than the daemon grants it.

Client-side checks in this repository exist to produce good error messages, never to
enforce a boundary.

## Dependencies

The production dependency set is deliberately minimal: `react` and `react-dom`. Everything
else is a development dependency and is absent from the shipped bundle.

`package-lock.json` is committed and CI installs with `npm ci`, so the dependency tree is
reproducible and a change to it is visible in the diff.

No automated vulnerability audit runs in CI yet. `npm audit --omit=dev` is the intended
gate; wiring it in is outstanding work, and until then dependency risk is unmonitored.

## Reporting a vulnerability

Report privately to the maintainer through GitHub's security advisory flow for
`jsunyermias/keeplin-web`, or by opening a minimal issue that says a security report exists
without disclosing detail. Please do not open a public issue containing exploit detail
before the maintainer has responded.
