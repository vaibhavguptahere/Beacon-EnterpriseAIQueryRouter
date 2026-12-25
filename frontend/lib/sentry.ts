const SENSITIVE_HEADERS = new Set(["authorization", "cookie", "set-cookie", "x-api-key"]);

export function scrubSentryEvent<T extends Record<string, any>>(event: T): T {
  if (!event || typeof event !== "object") return event;

  if (event.request && typeof event.request === "object") {
    if ("data" in event.request) {
      event.request.data = "[REDACTED]";
    }
    if ("cookies" in event.request) {
      event.request.cookies = "[REDACTED]";
    }
    if ("query_string" in event.request) {
      event.request.query_string = "[REDACTED]";
    }
    if (event.request.headers && typeof event.request.headers === "object") {
      const cleaned: Record<string, unknown> = {};
      for (const [k, v] of Object.entries(event.request.headers)) {
        cleaned[k] = SENSITIVE_HEADERS.has(k.toLowerCase()) ? "[REDACTED]" : v;
      }
      event.request.headers = cleaned;
    }
  }

  if (event.user && typeof event.user === "object") {
    delete event.user.email;
    delete event.user.ip_address;
  }

  return event;
}
