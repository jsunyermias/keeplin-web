// md:Overview
import type { DaemonConfig } from "./config";
import { normalizeBaseUrl } from "./config";

// md:DaemonErrorBody
export interface DaemonErrorBody {
  error: string;
}

// md:DaemonError
export class DaemonError extends Error {
  readonly status: number;
  readonly url: string;

  constructor(status: number, url: string, message: string) {
    super(message);
    this.name = "DaemonError";
    this.status = status;
    this.url = url;
  }
}

// md:QueryValue
export type QueryValue = string | number | boolean | undefined | null;

// md:Query
export type Query = Record<string, QueryValue>;

// md:fn buildUrl
export function buildUrl(baseUrl: string, path: string, query?: Query): string {
  const url = new URL(path.replace(/^\/+/, ""), normalizeBaseUrl(baseUrl) + "/");
  for (const [key, value] of Object.entries(query ?? {})) {
    if (value !== undefined && value !== null) {
      url.searchParams.set(key, String(value));
    }
  }
  return url.toString();
}

// md:fn basicAuthHeader
export function basicAuthHeader(config: DaemonConfig): string | undefined {
  if (config.username === undefined || config.password === undefined) {
    return undefined;
  }
  const bytes = new TextEncoder().encode(`${config.username}:${config.password}`);
  let binary = "";
  for (const byte of bytes) {
    binary += String.fromCharCode(byte);
  }
  return `Basic ${btoa(binary)}`;
}

// md:fn requestHeaders
export function requestHeaders(config: DaemonConfig, hasBody: boolean): Headers {
  const headers = new Headers({ Accept: "application/json" });
  const authorization = basicAuthHeader(config);
  if (authorization !== undefined) {
    headers.set("Authorization", authorization);
  }
  if (hasBody) {
    headers.set("Content-Type", "application/json");
  }
  return headers;
}

// md:fn readErrorMessage
export async function readErrorMessage(response: Response): Promise<string> {
  const text = await response.text();
  if (text === "") {
    return response.statusText || `HTTP ${response.status}`;
  }
  try {
    const parsed: unknown = JSON.parse(text);
    if (
      typeof parsed === "object" &&
      parsed !== null &&
      typeof (parsed as DaemonErrorBody).error === "string"
    ) {
      return (parsed as DaemonErrorBody).error;
    }
  } catch {
    return text;
  }
  return text;
}

// md:RequestOptions
export interface RequestOptions {
  method?: string | undefined;
  query?: Query | undefined;
  body?: unknown;
  signal?: AbortSignal | undefined;
}

// md:fn request
export async function request<T>(
  config: DaemonConfig,
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const url = buildUrl(config.baseUrl, path, options.query);
  const init: RequestInit = {
    method: options.method ?? "GET",
    headers: requestHeaders(config, options.body !== undefined),
  };
  if (options.body !== undefined) {
    init.body = JSON.stringify(options.body);
  }
  if (options.signal !== undefined) {
    init.signal = options.signal;
  }
  const response = await fetch(url, init);
  if (!response.ok) {
    throw new DaemonError(response.status, url, await readErrorMessage(response));
  }
  if (response.status === 204) {
    return undefined as T;
  }
  const text = await response.text();
  return (text === "" ? undefined : JSON.parse(text)) as T;
}
