import { AlertCircle, LoaderCircle, RefreshCw } from "lucide-react";

export function LoadingPage({ label = "Loading" }: { label?: string }) {
  return (
    <div
      className="flex min-h-[48vh] items-center justify-center gap-3 text-slate-600"
      role="status"
    >
      <LoaderCircle className="animate-spin text-blue-700" aria-hidden="true" />
      <span>{label}…</span>
    </div>
  );
}

export function ErrorState({
  title = "We couldn’t load this page",
  message = "Please try again in a moment.",
  onRetry,
}: {
  title?: string;
  message?: string;
  onRetry?: () => void;
}) {
  return (
    <section className="mx-auto my-16 max-w-xl rounded-3xl border border-red-100 bg-white p-8 text-center shadow-sm">
      <AlertCircle className="mx-auto mb-4 text-red-600" aria-hidden="true" />
      <h2 className="text-xl font-bold text-slate-900">{title}</h2>
      <p className="mt-2 text-slate-600">{message}</p>
      {onRetry && (
        <button className="button-secondary mt-6" onClick={onRetry} type="button">
          <RefreshCw size={16} aria-hidden="true" />
          Try again
        </button>
      )}
    </section>
  );
}

export function EmptyState({
  title,
  message,
}: {
  title: string;
  message: string;
}) {
  return (
    <div className="rounded-3xl border border-dashed border-slate-300 bg-white p-10 text-center">
      <h2 className="text-lg font-bold text-slate-900">{title}</h2>
      <p className="mt-2 text-slate-600">{message}</p>
    </div>
  );
}

export function SkeletonCard() {
  return (
    <div className="overflow-hidden rounded-3xl border border-slate-100 bg-white">
      <div className="aspect-[16/10] animate-pulse bg-slate-200" />
      <div className="space-y-3 p-5">
        <div className="h-4 w-2/3 animate-pulse rounded bg-slate-200" />
        <div className="h-4 w-1/3 animate-pulse rounded bg-slate-100" />
      </div>
    </div>
  );
}
