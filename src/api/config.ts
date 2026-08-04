// md:DaemonConfig
export interface DaemonConfig {
  baseUrl: string;
  username?: string | undefined;
  password?: string | undefined;
}

// md:DEFAULT_DAEMON_URL
export const DEFAULT_DAEMON_URL = "http://127.0.0.1:8080";

// md:fn normalizeBaseUrl
export function normalizeBaseUrl(raw: string): string {
  const trimmed = raw.trim();
  if (trimmed === "") {
    throw new Error("daemon base URL is empty");
  }
  const parsed = new URL(trimmed);
  if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
    throw new Error(
      `daemon base URL must be http or https, got ${parsed.protocol}`,
    );
  }
  return parsed.origin + parsed.pathname.replace(/\/+$/, "");
}

// md:fn webSocketUrl
export function webSocketUrl(baseUrl: string, path: string): string {
  const url = new URL(path.replace(/^\/+/, ""), normalizeBaseUrl(baseUrl) + "/");
  url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
  return url.toString();
}

// md:fn loadDaemonConfig
export function loadDaemonConfig(env: ImportMetaEnv, origin: string): DaemonConfig {
  return {
    baseUrl: normalizeBaseUrl(env.VITE_KEEPLIN_DAEMON_URL || origin),
    username: env.VITE_KEEPLIN_DAEMON_USERNAME || undefined,
    password: env.VITE_KEEPLIN_DAEMON_PASSWORD || undefined,
  };
}
