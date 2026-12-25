import { describe, it, expect } from "vitest";
import { scrubSentryEvent } from "@/lib/sentry";

describe("Frontend Sentry scrubber", () => {
  it("strips request payloads, auth headers, cookies, and user PII", () => {
    const scrubbed = scrubSentryEvent({
      request: {
        data: { message: "Confidential HR question" },
        cookies: { sb: "secret" },
        query_string: "q=secret",
        headers: {
          Authorization: "Bearer secret",
          Cookie: "a=b",
          Accept: "application/json",
        },
      },
      user: { id: "u-1", email: "user@example.com", ip_address: "127.0.0.1" },
    });

    expect(scrubbed.request.data).toBe("[REDACTED]");
    expect(scrubbed.request.cookies).toBe("[REDACTED]");
    expect(scrubbed.request.query_string).toBe("[REDACTED]");
    expect(scrubbed.request.headers.Authorization).toBe("[REDACTED]");
    expect(scrubbed.request.headers.Cookie).toBe("[REDACTED]");
    expect(scrubbed.request.headers.Accept).toBe("application/json");
    expect(scrubbed.user.email).toBeUndefined();
    expect(scrubbed.user.ip_address).toBeUndefined();
  });
});
