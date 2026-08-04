# `src/api/events.ts` — the daemon's change feed, with reconnection

Self-contained companion for `src/api/events.ts`. It documents **every code block of the
source file, in source order, with its complete code embedded** — a reader with only this
file must be able to understand and modify the module without opening anything else, so
project-wide conventions are deliberately re-explained here (hyper-redundancy is
intended).

**How to navigate**: every block in the source carries exactly one marker comment
`// md:<Header> > … > <Block header>` whose path is the header chain of its section here;
grep it in either direction. Each block section covers, in this fixed order:
**Identification**, **Code**, **What it does**, **Dependencies**, **Used by**,
**Repeated context**.

---

## Overview

**Identification** — file-level block: the imports. Marker `// md:Overview`.

**Code** — complete and verbatim:

```ts
// md:Overview
import { webSocketUrl } from "./config";
import type { DaemonConfig } from "./config";
import type { StreamFrame } from "./types";
```

**What it does** — `events.ts` owns the application's live connection to
`GET /ws`, the daemon's change feed. It is the counterpart to `http.ts`: `http.ts` asks,
`events.ts` listens.

**What the daemon's `/ws` is, and is not.** `keeplin-daemon`'s `stream_changes` is a
one-way broadcast of `Change` values: the daemon writes, the client reads, and anything
the client sends is ignored. It is **not** the collaborative line-editing protocol
(`CollabClientMsg` / `CollabServerMsg` in `keeplin-core::collab::protocol`); that protocol
is served by `keeplin-srv`, the multi-user server, which this repository does not target.
Presence and cursors against the local daemon are plain REST — `GET /notes/:id/presence`
and `PUT /notes/:id/cursor`. Reaching for the collab types here would be a design error,
not a missing feature.

**The reconnection state machine.** A dropped socket must not mean a dead UI, so the
module reconnects with capped exponential backoff:

```
connect ──open──> streaming ──close──> wait(delay) ──> connect
   ^                  |                                   |
   |                  └── delay reset to base ────────────┘
   └── delay doubled per failed attempt, capped at maxDelay
```

The delay resets to the base **on open**, not on close, so a connection that succeeds and
then drops immediately still backs off across repeated failures instead of hammering the
daemon once per second forever.

**Delivery guarantees, stated plainly.** The feed is lossy by design. The daemon's
broadcast channel drops events for a receiver that falls behind and sends
`{"type":"resync"}` instead; and any event that occurs while the socket is down is never
replayed. A consumer that applies frames incrementally and assumes it saw all of them will
silently diverge. The correct posture — the one `App.tsx` takes — is to treat every frame
as an invalidation signal and refetch, rather than as a delta to apply.

**Dependencies** —
- `webSocketUrl` (value import from `./config`) — derives the `ws:`/`wss:` endpoint from
  the HTTP base URL; expects: it throws on a non-HTTP base and only ever downgrades to
  `ws:` for an `http:` base.
- `DaemonConfig` (type-only import from `./config`) — supplies `baseUrl`; expects: already
  normalized.
- `StreamFrame` (type-only import from `./types`) — the union of everything the socket can
  deliver; expects: it stays a faithful mirror of what the daemon writes, since nothing
  mechanical connects the two.

**Used by** — `App.tsx`, to invalidate its note list when anything changes.

**Repeated context** — HTTP Basic credentials cannot be attached to a browser `WebSocket`
handshake: the constructor takes no headers. Against an authenticated daemon the socket
connects only if the browser replays a cached Basic credential for the origin. This is a
known limitation of targeting the local daemon and is recorded in `SECURITY.md`.

---

## ChangeStreamHandlers

**Identification** — exported interface `ChangeStreamHandlers`; marker
`// md:ChangeStreamHandlers`.

**Code** — complete and verbatim:

```ts
// md:ChangeStreamHandlers
export interface ChangeStreamHandlers {
  onFrame: (frame: StreamFrame) => void;
  onMalformedFrame?: (raw: string, error: unknown) => void;
  onStatus?: (status: ChangeStreamStatus) => void;
}
```

**What it does** — The consumer's side of the contract. `onFrame` is required — a stream
with no frame handler is a leak with no purpose. `onMalformedFrame` and `onStatus` are
optional and are invoked with optional chaining, so a consumer that only cares about data
writes one property.

`onMalformedFrame` receives the raw text alongside the error deliberately: the parse
failure alone cannot be diagnosed, and the raw frame is what identifies whether the daemon
drifted or a proxy corrupted the stream.

**Dependencies** —
- `StreamFrame` — the payload type of `onFrame`; expects: it covers both `Change` and
  `ResyncHint`, since the daemon sends both on the same socket.
- `ChangeStreamStatus` — the payload type of `onStatus`; expects: the three-state union
  below.

**Used by** — `openChangeStream`; `App.tsx` supplies `onFrame` and `onStatus`.

**Repeated context** — none.

---

## ChangeStreamStatus

**Identification** — exported union type `ChangeStreamStatus`; marker
`// md:ChangeStreamStatus`.

**Code** — complete and verbatim:

```ts
// md:ChangeStreamStatus
export type ChangeStreamStatus = "connecting" | "open" | "closed";
```

**What it does** — The three states a consumer can observe: `"connecting"` before each
attempt, `"open"` once the handshake completes, `"closed"` on every disconnect. There is
deliberately no `"error"` state: a WebSocket error is always followed by a close event, so
a separate error state would be transient, unobservable and misleading. `"closed"`
followed by `"connecting"` is what a retry looks like from outside.

**Dependencies** — none.

**Used by** — `ChangeStreamHandlers.onStatus`; `App.tsx` state, which renders it as a
`data-status` attribute styled by `App.module.css`.

**Repeated context** — the string values are also CSS selector values in
`App.module.css` (`.status[data-status="open"]`). Renaming a member here silently drops
the corresponding style rule — there is no compile-time link between the two.

---

## ChangeStreamOptions

**Identification** — exported interface `ChangeStreamOptions`; marker
`// md:ChangeStreamOptions`.

**Code** — complete and verbatim:

```ts
// md:ChangeStreamOptions
export interface ChangeStreamOptions {
  reconnectDelayMs?: number;
  maxReconnectDelayMs?: number;
  createSocket?: (url: string) => WebSocket;
}
```

**What it does** — Tuning and test seams. The two delay knobs override the backoff
defaults. `createSocket` is the injection point that makes this module testable: a test
supplies a fake and drives `onopen`/`onmessage`/`onclose` by hand, with no network and no
DOM. Without it, `openChangeStream` would be untestable outside a browser, which is why the
seam exists at all rather than being added later.

**Dependencies** —
- `WebSocket` (WHATWG, global) — the return type of `createSocket`; expects: a substitute
  need only implement `onopen`, `onmessage`, `onclose` and `close`.

**Used by** — `openChangeStream`.

**Repeated context** — none.

---

## DEFAULT_RECONNECT_DELAY_MS

**Identification** — exported constant `export const DEFAULT_RECONNECT_DELAY_MS`; marker
`// md:DEFAULT_RECONNECT_DELAY_MS`.

**Code** — complete and verbatim:

```ts
// md:DEFAULT_RECONNECT_DELAY_MS
export const DEFAULT_RECONNECT_DELAY_MS = 1_000;
```

**What it does** — The first retry waits one second: long enough not to spin against a
daemon that is restarting, short enough that a brief interruption is invisible to the
user. Written `1_000` with a numeric separator to make the magnitude unmistakable at a
glance.

**Dependencies** — none.

**Used by** — `openChangeStream`, as the default and as the reset value on open.

**Repeated context** — none.

---

## MAX_RECONNECT_DELAY_MS

**Identification** — exported constant `export const MAX_RECONNECT_DELAY_MS`; marker
`// md:MAX_RECONNECT_DELAY_MS`.

**Code** — complete and verbatim:

```ts
// md:MAX_RECONNECT_DELAY_MS
export const MAX_RECONNECT_DELAY_MS = 30_000;
```

**What it does** — The backoff ceiling: thirty seconds. Without a cap, doubling reaches
hours within twenty attempts and a laptop resumed from sleep would appear permanently
disconnected. Thirty seconds bounds the worst-case reconnection latency after a long
outage while keeping the steady-state request rate negligible.

**Dependencies** — none.

**Used by** — `openChangeStream`, as the default ceiling passed to `nextReconnectDelay`.

**Repeated context** — none.

---

## fn parseFrame

**Identification** — exported function
`export function parseFrame(raw: string): StreamFrame`; marker `// md:fn parseFrame`.

**Code** — complete and verbatim:

```ts
// md:fn parseFrame
export function parseFrame(raw: string): StreamFrame {
  const parsed: unknown = JSON.parse(raw);
  if (typeof parsed !== "object" || parsed === null) {
    throw new Error("change frame is not a JSON object");
  }
  return parsed as StreamFrame;
}
```

**What it does** — Decodes one socket message. It parses into `unknown` — never directly
into `StreamFrame` — then rejects anything that is not a non-null object before casting.
The `null` test is explicit because `typeof null === "object"`, so the `typeof` check alone
would admit `null` and every downstream property read would throw far from the cause.

The function throws on bad input rather than returning a sentinel, so `openChangeStream`
can route both the `SyntaxError` from `JSON.parse` and this module's own rejection through
a single `catch`.

The cast that follows the check is structural, not verified: a frame that is an object but
carries neither `op` nor `type` passes here and fails later at the consumer. Validating
every variant field-by-field would duplicate the daemon's schema in a second place that
could itself drift; the shallow check catches the failure modes that actually occur —
truncated frames, proxy-injected HTML, and the empty string.

**Dependencies** —
- `JSON.parse` — decode; expects: it throws `SyntaxError` on malformed input, which is
  half of this function's error contract.
- `StreamFrame` (from `./types`) — the cast target; expects: it mirrors what the daemon
  writes.

**Used by** — `openChangeStream`, inside the `onmessage` handler.

**Repeated context** — the daemon serializes each `Change` with `serde_json` and writes the
resync hint as a hardcoded literal, so a frame is always a JSON object and never an array
or a bare scalar.

---

## fn nextReconnectDelay

**Identification** — exported function
`export function nextReconnectDelay(current: number, max: number): number`; marker
`// md:fn nextReconnectDelay`.

**Code** — complete and verbatim:

```ts
// md:fn nextReconnectDelay
export function nextReconnectDelay(current: number, max: number): number {
  return Math.min(current * 2, max);
}
```

**What it does** — One step of capped exponential backoff: double, but never exceed `max`.
Extracted as a named pure function so the backoff policy is testable and reviewable
without constructing a socket — the reason it is not an inline expression at its single
call site.

Total: no state, no clamping surprises. If `current` already exceeds `max` it returns
`max`, so a mid-flight configuration change converges downward rather than staying stuck.

**Dependencies** —
- `Math.min` — the cap; expects: standard numeric minimum.

**Used by** — `openChangeStream`, after scheduling each retry.

**Repeated context** — the backoff has no random jitter. With a single self-hosted daemon
and one browser tab there is no thundering herd to spread out; adding jitter would make
the reconnection timing untestable for no benefit at this scale.

---

## fn openChangeStream

**Identification** — exported function
`export function openChangeStream(config: DaemonConfig, handlers: ChangeStreamHandlers, options?: ChangeStreamOptions): () => void`;
marker `// md:fn openChangeStream`.

**Code** — complete and verbatim:

```ts
// md:fn openChangeStream
export function openChangeStream(
  config: DaemonConfig,
  handlers: ChangeStreamHandlers,
  options: ChangeStreamOptions = {},
): () => void {
  const baseDelay = options.reconnectDelayMs ?? DEFAULT_RECONNECT_DELAY_MS;
  const maxDelay = options.maxReconnectDelayMs ?? MAX_RECONNECT_DELAY_MS;
  const createSocket =
    options.createSocket ?? ((url: string) => new WebSocket(url));
  const url = webSocketUrl(config.baseUrl, "/ws");
  let delay = baseDelay;
  let stopped = false;
  let socket: WebSocket | undefined;
  let timer: ReturnType<typeof setTimeout> | undefined;

  const connect = (): void => {
    if (stopped) {
      return;
    }
    handlers.onStatus?.("connecting");
    socket = createSocket(url);
    socket.onopen = () => {
      delay = baseDelay;
      handlers.onStatus?.("open");
    };
    socket.onmessage = (event: MessageEvent<string>) => {
      try {
        handlers.onFrame(parseFrame(event.data));
      } catch (error) {
        handlers.onMalformedFrame?.(event.data, error);
      }
    };
    socket.onclose = () => {
      handlers.onStatus?.("closed");
      if (stopped) {
        return;
      }
      timer = setTimeout(connect, delay);
      delay = nextReconnectDelay(delay, maxDelay);
    };
  };

  connect();

  return () => {
    stopped = true;
    if (timer !== undefined) {
      clearTimeout(timer);
    }
    socket?.close();
  };
}
```

**What it does** — Opens the change feed, keeps it open across disconnects, and returns a
disposer that stops it for good.

It resolves its options, computes the URL once (so a reconnect never re-derives it and
cannot drift), and defines `connect` as a closure over four pieces of mutable state:
`delay` (current backoff), `stopped` (the disposal latch), `socket` (the live socket) and
`timer` (a pending retry).

Per attempt: report `"connecting"`, create the socket, then install three handlers.
`onopen` resets `delay` to the base and reports `"open"`. `onmessage` parses and forwards,
routing any throw to `onMalformedFrame` — a malformed frame never breaks the stream, which
matters because one truncated message would otherwise end the session permanently.
`onclose` reports `"closed"` and, unless stopped, schedules the next attempt and doubles
the delay.

**The `stopped` latch is the correctness core.** It is checked in two places — at the top
of `connect` and inside `onclose` — because disposal can land at either point. Calling
`socket.close()` in the disposer triggers `onclose` asynchronously; without the check
there, disposal would schedule a reconnect and the stream would outlive the component that
owned it. The check at the top of `connect` covers the narrower race where a timer had
already fired. React 18+ Strict Mode mounts effects twice in development, so this path is
exercised on every dev page load, not only in edge cases.

`onerror` is deliberately not handled: the specification guarantees a `close` event after
every error, so the retry path already covers it and a second handler would double-count
failures and halve the effective backoff.

**Dependencies** —
- `webSocketUrl` (from `./config`) — the endpoint; expects: it throws on a bad base URL, so
  a misconfiguration fails here rather than producing an endless silent retry loop.
- `parseFrame` — decode; expects: it throws (rather than returning a sentinel) on anything
  that is not a JSON object, which is what the `catch` routes to `onMalformedFrame`.
- `nextReconnectDelay` — backoff step; expects: it never returns more than `max`, which is
  what bounds the worst-case reconnection latency.
- `DEFAULT_RECONNECT_DELAY_MS`, `MAX_RECONNECT_DELAY_MS` — defaults; expects: base ≤ max,
  otherwise the first doubling would immediately clamp.
- `WebSocket` (WHATWG, global) — transport; expects: `onclose` fires after every failure
  including a failed handshake, which is what makes the retry loop complete.
- `setTimeout` / `clearTimeout` (globals) — retry scheduling; expects: the handle type is
  written `ReturnType<typeof setTimeout>` because it is a number in the DOM and a
  `Timeout` object in Node, and Vitest runs this module under the `node` environment.

**Used by** — `App.tsx`, inside a `useEffect` whose cleanup is the returned disposer.

**Repeated context** — the returned disposer must be called. In React it is the effect
cleanup; anywhere else it is the caller's responsibility. Dropping it leaks a socket that
reconnects forever.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2;
CI publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the
same ignored `graphify-out/` layout locally. Download or generate the graph for this exact
commit before refreshing EXTRACTED relationships; local Graphify is never required to use
this companion.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- `openChangeStream` — defined here; the application's only WebSocket owner (INFERRED)
- `parseFrame` — defined here; the socket-side decode boundary (INFERRED)
- `ChangeStreamStatus` — defined here; rendered by `App.tsx` (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- `src/api/config.ts` — supplies `DaemonConfig` and `webSocketUrl` (INFERRED)
- `src/api/types.ts` — supplies `StreamFrame`, the wire contract of the feed (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- `src/App.tsx` — subscribes to the feed and renders its status (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated
elsewhere)

- This is the only module in the repository that constructs a `WebSocket`.
- The disposer is idempotent-safe: once called, no further reconnect is ever scheduled.
- A malformed frame is reported and skipped; it never terminates the stream.
- Backoff resets on a successful open, never on a close.
- The reconnect delay never exceeds `MAX_RECONNECT_DELAY_MS`.
- The feed is lossy: frames are invalidation signals, not deltas to apply.
- `/ws` is the daemon's one-way change broadcast, not the `keeplin-srv` collab protocol.

**Cross-repo contracts**

- `sync-change-envelope` — consumes the `Change` frames the daemon broadcasts, as defined
  by `keeplin-core::models::Change` and written by `keeplin-daemon`'s `stream_changes`.
  This repository is a read-only consumer: it never produces a frame.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | imports (`import …`) | `// md:Overview` |
| 2 | `ChangeStreamHandlers` interface | `// md:ChangeStreamHandlers` |
| 3 | `ChangeStreamStatus` union | `// md:ChangeStreamStatus` |
| 4 | `ChangeStreamOptions` interface | `// md:ChangeStreamOptions` |
| 5 | `DEFAULT_RECONNECT_DELAY_MS` constant | `// md:DEFAULT_RECONNECT_DELAY_MS` |
| 6 | `MAX_RECONNECT_DELAY_MS` constant | `// md:MAX_RECONNECT_DELAY_MS` |
| 7 | `parseFrame` function | `// md:fn parseFrame` |
| 8 | `nextReconnectDelay` function | `// md:fn nextReconnectDelay` |
| 9 | `openChangeStream` function | `// md:fn openChangeStream` |
