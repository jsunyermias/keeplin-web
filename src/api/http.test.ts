// md:Overview
import { expect, test } from "vitest";

import type { DaemonConfig } from "./config";
import { basicAuthHeader, buildUrl, readErrorMessage } from "./http";

// md:CONFIG
const CONFIG: DaemonConfig = { baseUrl: "http://127.0.0.1:8080" };

// md:fn build_url_joins_path_without_duplicating_separators
test("build_url_joins_path_without_duplicating_separators", () => {
  expect(buildUrl(CONFIG.baseUrl, "/notes")).toBe("http://127.0.0.1:8080/notes");
  expect(buildUrl("http://127.0.0.1:8080/", "notes")).toBe(
    "http://127.0.0.1:8080/notes",
  );
});

// md:fn build_url_drops_undefined_query_values
test("build_url_drops_undefined_query_values", () => {
  const url = buildUrl(CONFIG.baseUrl, "/notes", {
    page_size: 25,
    page_token: undefined,
  });
  expect(url).toBe("http://127.0.0.1:8080/notes?page_size=25");
});

// md:fn basic_auth_header_is_absent_without_both_credentials
test("basic_auth_header_is_absent_without_both_credentials", () => {
  expect(basicAuthHeader(CONFIG)).toBeUndefined();
  expect(basicAuthHeader({ ...CONFIG, username: "alice" })).toBeUndefined();
  expect(
    basicAuthHeader({ ...CONFIG, username: "alice", password: "s3cr3t" }),
  ).toBe("Basic YWxpY2U6czNjcjN0");
});

// md:fn basic_auth_header_encodes_non_ascii_credentials_as_utf8
test("basic_auth_header_encodes_non_ascii_credentials_as_utf8", () => {
  const header = basicAuthHeader({
    ...CONFIG,
    username: "josé",
    password: "s3cr3t",
  });
  expect(header).toBe("Basic am9zw6k6czNjcjN0");
});

// md:fn read_error_message_prefers_the_daemon_error_field
test("read_error_message_prefers_the_daemon_error_field", async () => {
  const response = new Response(JSON.stringify({ error: "not found" }), {
    status: 404,
  });
  await expect(readErrorMessage(response)).resolves.toBe("not found");
});

// md:fn read_error_message_falls_back_to_the_raw_body
test("read_error_message_falls_back_to_the_raw_body", async () => {
  const response = new Response("search unavailable", { status: 503 });
  await expect(readErrorMessage(response)).resolves.toBe("search unavailable");
});
