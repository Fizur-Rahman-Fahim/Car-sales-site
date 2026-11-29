import { Component, type ReactNode } from "react";
import { AlertTriangle } from "lucide-react";

interface ErrorBoundaryState {
  hasError: boolean;
}

export class ErrorBoundary extends Component<
  { children: ReactNode },
  ErrorBoundaryState
> {
  state: ErrorBoundaryState = { hasError: false };

  static getDerivedStateFromError(): ErrorBoundaryState {
    return { hasError: true };
  }

  render() {
    if (this.state.hasError) {
      return (
        <main className="mx-auto my-24 max-w-xl rounded-3xl bg-white p-8 text-center shadow">
          <AlertTriangle className="mx-auto text-amber-600" />
          <h1 className="mt-4 text-2xl font-black">Something went wrong</h1>
          <p className="mt-2 text-slate-600">
            Reload the page to continue browsing.
          </p>
          <button
            className="button-primary mt-6"
            onClick={() => window.location.reload()}
            type="button"
          >
            Reload page
          </button>
        </main>
      );
    }
    return this.props.children;
  }
}
