import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import React from "react";

const mockPush = vi.fn();
const mockRefresh = vi.fn();
const mockSignInWithPassword = vi.fn();
const mockSignUp = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: mockPush, refresh: mockRefresh }),
}));

vi.mock("@/utils/supabase/client", () => ({
  createClient: () => ({
    auth: {
      signInWithPassword: mockSignInWithPassword,
      signUp: mockSignUp,
    },
    from: vi.fn(() => ({
      upsert: vi.fn().mockResolvedValue({ error: null }),
    })),
  }),
}));

import AuthPage from "@/app/auth/page";

describe("AuthPage authentication flows", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("signs in with valid credentials and redirects to /assistant", async () => {
    mockSignInWithPassword.mockResolvedValueOnce({
      data: { user: { id: "u-1", email: "user@example.com", user_metadata: { name: "User" } } },
      error: null,
    });

    render(<AuthPage />);

    fireEvent.change(screen.getByPlaceholderText("Work Email"), {
      target: { value: "user@example.com" },
    });
    fireEvent.change(screen.getByPlaceholderText("Password"), {
      target: { value: "Password123" },
    });
    const submitButtons = screen.getAllByRole("button", { name: /sign in/i });
    fireEvent.click(submitButtons[submitButtons.length - 1]);

    await waitFor(() => {
      expect(mockSignInWithPassword).toHaveBeenCalledWith({
        email: "user@example.com",
        password: "Password123",
      });
      expect(mockPush).toHaveBeenCalledWith("/assistant");
    });
  });

  it("displays an error message when login fails", async () => {
    mockSignInWithPassword.mockResolvedValueOnce({
      data: { user: null },
      error: { message: "Invalid login credentials" },
    });

    render(<AuthPage />);

    fireEvent.change(screen.getByPlaceholderText("Work Email"), {
      target: { value: "user@example.com" },
    });
    fireEvent.change(screen.getByPlaceholderText("Password"), {
      target: { value: "wrong" },
    });
    const submitButtons = screen.getAllByRole("button", { name: /sign in/i });
    fireEvent.click(submitButtons[submitButtons.length - 1]);

    await waitFor(() => {
      expect(screen.getByText(/invalid email or password/i)).toBeInTheDocument();
    });
  });
});
