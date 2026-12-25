import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import React from "react";

const mockPush = vi.fn();
const mockGetUser = vi.fn();
const mockGetSession = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: mockPush, refresh: vi.fn() }),
}));

vi.mock("next/link", () => ({
  default: ({ href, children, ...props }: any) => (
    <a href={href} {...props}>
      {children}
    </a>
  ),
}));

vi.mock("@/utils/supabase/client", () => ({
  createClient: () => ({
    auth: {
      getUser: mockGetUser,
      getSession: mockGetSession,
      signOut: vi.fn().mockResolvedValue({}),
    },
    from: vi.fn(() => ({
      select: vi.fn().mockReturnThis(),
      eq: vi.fn().mockReturnThis(),
      order: vi.fn().mockResolvedValue({ data: [] }),
      upsert: vi.fn().mockReturnThis(),
      single: vi.fn().mockResolvedValue({ data: null }),
    })),
  }),
}));

vi.mock("@/components/nexus/CursorGlow", () => ({
  CursorGlow: () => null,
}));

vi.mock("@/components/chat/ChatSidebar", () => ({
  ChatSidebar: () => <aside data-testid="chat-sidebar" />,
}));

import { NexusMessage } from "@/components/chat/NexusMessage";
import AssistantPage from "@/app/assistant/page";

describe("NexusMessage component", () => {
  it("renders message text, login prompt when required, and expandable sources", () => {
    render(
      <NexusMessage
        msg={{
          id: 1,
          role: "nexus",
          text: "Annual leave is 20 days.",
          requiresLogin: true,
          evidence: [{ source: "BT-HR-001.pdf (Page 2)", detail: "#" }],
        }}
      />
    );

    expect(screen.getByText("Annual leave is 20 days.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /login to continue/i })).toHaveAttribute("href", "/auth");

    fireEvent.click(screen.getByRole("button", { name: /sources/i }));
    expect(screen.getByText("BT-HR-001.pdf (Page 2)")).toBeInTheDocument();
  });
});

describe("AssistantPage chat workflow", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockGetUser.mockResolvedValue({ data: { user: null } });
    mockGetSession.mockResolvedValue({ data: { session: null } });
  });

  it("submits a query, shows loading state, and renders backend answer", async () => {
    const fetchMock = vi.fn().mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        success: true,
        domain: "HR",
        answer: "Employees get 20 days of annual leave.",
        sources: [{ title: "BT-HR-001.pdf (Page 1)", url: "#" }],
      }),
    });
    vi.stubGlobal("fetch", fetchMock);

    render(<AssistantPage />);

    const input = screen.getByPlaceholderText(/ask across hr, it and finance/i);
    fireEvent.change(input, { target: { value: "How many annual leaves?" } });
    fireEvent.click(screen.getByRole("button", { name: /send/i }));

    expect(screen.getByText("How many annual leaves?")).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText("Employees get 20 days of annual leave.")).toBeInTheDocument();
    });
    expect(fetchMock).toHaveBeenCalledWith(
      "http://localhost:8000/api/chat",
      expect.objectContaining({ method: "POST" })
    );
  });

  it("renders error fallback message when backend fetch fails", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValueOnce(new Error("Network down")));

    render(<AssistantPage />);

    const input = screen.getByPlaceholderText(/ask across hr, it and finance/i);
    fireEvent.change(input, { target: { value: "VPN is broken" } });
    fireEvent.click(screen.getByRole("button", { name: /send/i }));

    await waitFor(() => {
      expect(screen.getByText("Failed to connect to the backend server.")).toBeInTheDocument();
    });
  });

  it("renders backend error message when success is false", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          success: false,
          error: "You must be signed in to ask a message.",
        }),
      })
    );

    render(<AssistantPage />);

    const input = screen.getByPlaceholderText(/ask across hr, it and finance/i);
    fireEvent.change(input, { target: { value: "Check payroll" } });
    fireEvent.click(screen.getByRole("button", { name: /send/i }));

    await waitFor(() => {
      expect(screen.getByText("You must be signed in to ask a message.")).toBeInTheDocument();
    });
  });
});
