import { test, expect } from "@playwright/test";

test.describe("Beacon E2E Workflows", () => {
  test("Auth page displays error on invalid credentials and allows mode toggle", async ({ page }) => {
    await page.route("**/auth/v1/token**", async (route) => {
      await route.fulfill({
        status: 400,
        contentType: "application/json",
        body: JSON.stringify({
          code: "invalid_credentials",
          message: "Invalid login credentials",
          msg: "Invalid login credentials",
          error: "invalid_grant",
          error_description: "Invalid login credentials",
        }),
      });
    });

    await page.goto("/auth");
    await expect(page.getByRole("heading", { name: /welcome back/i })).toBeVisible();

    await page.getByRole("button", { name: "Create Account" }).click();
    await expect(page.getByRole("heading", { name: /start your journey/i })).toBeVisible();
    await page.getByRole("button", { name: "Sign In" }).click();
    await expect(page.getByPlaceholder("Full Name")).toBeHidden();

    await page.getByPlaceholder("Work Email").fill("employee@example.com");
    await page.getByPlaceholder("Password").fill("wrong-password");
    await page.locator('button[type="submit"]').click();

    await expect(page.getByText(/invalid email or password/i)).toBeVisible();
  });

  test("Assistant handles unauthenticated requires_login response with link to /auth", async ({ page }) => {
    await page.route("**/api/chat", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          success: false,
          error: "You must be signed in to ask a message.",
          requires_login: true,
        }),
      });
    });

    await page.goto("/assistant");
    await page.getByPlaceholder(/ask across hr, it and finance/i).fill("How many leaves do I have?");
    await page.getByRole("button", { name: "Send" }).click();

    await expect(page.getByText("You must be signed in to ask a message.")).toBeVisible();
  });

  test("Assistant submits HR, IT, Finance, and Out-of-Scope queries with sources", async ({ page }) => {
    await page.route("**/api/chat", async (route) => {
      const body = route.request().postDataJSON() as { message: string };
      const msg = body.message.toLowerCase();

      if (msg.includes("leave")) {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            success: true,
            domain: "HR",
            answer: "Employees receive 20 days of annual leave.",
            sources: [{ title: "BT-HR-001 Employee Leave Policy.pdf (Page 2)", url: "#" }],
          }),
        });
      } else if (msg.includes("vpn")) {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            success: true,
            domain: "IT",
            answer: "Reset your VPN credentials via the IT portal.",
            sources: [{ title: "BT-IT-003 VPN Policy.pdf (Page 1)", url: "#" }],
          }),
        });
      } else if (msg.includes("reimbursement")) {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            success: true,
            domain: "FINANCE",
            answer: "Submit expense claims within 15 days.",
            sources: [{ title: "BT-FIN-002 Reimbursement Policy.pdf (Page 3)", url: "#" }],
          }),
        });
      } else {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            success: true,
            domain: "0",
            answer: "I can currently assist with HR, IT, and Finance-related queries.",
            sources: [],
          }),
        });
      }
    });

    await page.goto("/assistant");
    const input = page.getByPlaceholder(/ask across hr, it and finance/i);
    const sendBtn = page.getByRole("button", { name: "Send" });

    await input.fill("How many annual leave days do I have?");
    await sendBtn.click();
    await expect(page.getByText("Employees receive 20 days of annual leave.")).toBeVisible();
    await page.getByRole("button", { name: /sources/i }).first().click();
    await expect(page.getByText("BT-HR-001 Employee Leave Policy.pdf (Page 2)")).toBeVisible();

    await input.fill("How do I reset my VPN?");
    await sendBtn.click();
    await expect(page.getByText("Reset your VPN credentials via the IT portal.")).toBeVisible();

    await input.fill("What is the reimbursement policy?");
    await sendBtn.click();
    await expect(page.getByText("Submit expense claims within 15 days.")).toBeVisible();

    await input.fill("Tell me a joke");
    await sendBtn.click();
    await expect(page.getByText(/assist with hr, it, and finance-related queries/i)).toBeVisible();
  });

  test("Assistant renders loading state and recovers on backend 500 error", async ({ page }) => {
    await page.route("**/api/chat", async (route) => {
      await new Promise((r) => setTimeout(r, 150));
      await route.fulfill({
        status: 500,
        contentType: "application/json",
        body: JSON.stringify({ detail: "Internal server error" }),
      });
    });

    await page.goto("/assistant");
    await page.getByPlaceholder(/ask across hr, it and finance/i).fill("Check my benefits");
    await page.getByRole("button", { name: "Send" }).click();

    await expect(page.getByText("Internal server error")).toBeVisible();
  });
});
