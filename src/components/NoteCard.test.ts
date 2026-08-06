// md:Overview
import { expect, test } from "vitest";

import { formatUpdated } from "./NoteCard";

// md:fn format_updated_falls_back_to_the_raw_string_when_unparseable
test("format_updated_falls_back_to_the_raw_string_when_unparseable", () => {
  expect(formatUpdated("not a timestamp")).toBe("not a timestamp");
  expect(formatUpdated("")).toBe("");
});

// md:fn format_updated_never_renders_the_invalid_date_marker
test("format_updated_never_renders_the_invalid_date_marker", () => {
  for (const value of ["2026-08-05T09:00:00Z", "not a timestamp", "", "0"]) {
    expect(formatUpdated(value)).not.toMatch(/Invalid Date/);
  }
});

// md:fn format_updated_shortens_a_parseable_timestamp
test("format_updated_shortens_a_parseable_timestamp", () => {
  const iso = "2026-08-05T09:00:00Z";
  const label = formatUpdated(iso);
  expect(label).not.toBe(iso);
  expect(label.length).toBeLessThan(iso.length);
});
