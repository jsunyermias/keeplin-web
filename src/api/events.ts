// md:Overview
import { webSocketUrl } from "./config";
import type { DaemonConfig } from "./config";
import type { StreamFrame } from "./types";

// md:ChangeStreamHandlers
export interface ChangeStreamHandlers {
  onFrame: (frame: StreamFrame) => void;
  onMalformedFrame?: (raw: string, error: unknown) => void;
  onStatus?: (status: ChangeStreamStatus) => void;
}

// md:ChangeStreamStatus
export type ChangeStreamStatus = "connecting" | "open" | "closed";

// md:ChangeStreamOptions
export interface ChangeStreamOptions {
  reconnectDelayMs?: number;
  maxReconnectDelayMs?: number;
  createSocket?: (url: string) => WebSocket;
}

// md:DEFAULT_RECONNECT_DELAY_MS
export const DEFAULT_RECONNECT_DELAY_MS = 1_000;

// md:MAX_RECONNECT_DELAY_MS
export const MAX_RECONNECT_DELAY_MS = 30_000;

// md:fn parseFrame
export function parseFrame(raw: string): StreamFrame {
  const parsed: unknown = JSON.parse(raw);
  if (typeof parsed !== "object" || parsed === null) {
    throw new Error("change frame is not a JSON object");
  }
  return parsed as StreamFrame;
}

// md:fn nextReconnectDelay
export function nextReconnectDelay(current: number, max: number): number {
  return Math.min(current * 2, max);
}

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
