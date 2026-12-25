import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import React from "react";
import { ErrorBoundary } from "@/components/ErrorBoundary";

function Boom({ shouldThrow }: { shouldThrow: boolean }) {
  if (shouldThrow) {
    throw new Error("Simulated render crash");
  }
  return <div>Healthy child</div>;
}

describe("ErrorBoundary component", () => {
  it("catches render errors and recovers when reset is clicked", () => {
    const spy = vi.spyOn(console, "error").mockImplementation(() => {});
    const { rerender } = render(
      <ErrorBoundary title="Chat Error">
        <Boom shouldThrow={true} />
      </ErrorBoundary>
    );

    expect(screen.getByText("Chat Error")).toBeInTheDocument();
    expect(screen.getByText(/unexpected display error/i)).toBeInTheDocument();

    rerender(
      <ErrorBoundary title="Chat Error">
        <Boom shouldThrow={false} />
      </ErrorBoundary>
    );
    fireEvent.click(screen.getByRole("button", { name: /try again/i }));
    expect(screen.getByText("Healthy child")).toBeInTheDocument();
    spy.mockRestore();
  });
});
