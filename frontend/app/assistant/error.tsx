"use client";

export default function AssistantError({
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-background p-6 text-center">
      <div className="glass-panel max-w-md rounded-3xl p-8">
        <h2 className="text-xl font-semibold text-foreground">Unable to load Beacon Assistant</h2>
        <p className="mt-2 text-sm text-muted-foreground">
          An unexpected error occurred while rendering the assistant interface.
        </p>
        <button
          type="button"
          onClick={reset}
          className="mt-6 rounded-xl bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90"
        >
          Reload Assistant
        </button>
      </div>
    </div>
  );
}
