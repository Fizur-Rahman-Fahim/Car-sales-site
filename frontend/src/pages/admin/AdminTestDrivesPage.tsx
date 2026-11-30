import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Helmet } from "react-helmet-async";
import { Link } from "react-router-dom";
import toast from "react-hot-toast";

import { getAdminTestDrives, updateAdminTestDrive } from "../../api/admin";
import { getApiErrorMessage } from "../../api/client";
import type { TestDriveRequest } from "../../api/types";
import { EmptyState, ErrorState, LoadingPage } from "../../components/PageStates";
import { StatusBadge } from "../../components/StatusBadge";
import { formatDate, formatDateTime } from "../../lib/format";

const pageSize = 20;

export default function AdminTestDrivesPage() {
  const queryClient = useQueryClient();
  const [status, setStatus] = useState<TestDriveRequest["status"] | "">("");
  const [page, setPage] = useState(1);
  const [notes, setNotes] = useState<Record<string, string>>({});
  const filters = { page, page_size: pageSize, status: status || undefined };
  const requests = useQuery({
    queryKey: ["admin-test-drives", filters],
    queryFn: () => getAdminTestDrives(filters),
  });
  const update = useMutation({
    mutationFn: ({
      id,
      nextStatus,
    }: {
      id: string;
      nextStatus: "approved" | "rejected" | "completed";
    }) =>
      updateAdminTestDrive(id, {
        status: nextStatus,
        admin_note: notes[id] ?? "",
      }),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["admin-test-drives"] }),
        queryClient.invalidateQueries({ queryKey: ["test-drives"] }),
      ]);
      toast.success("Test-drive request updated.");
    },
    onError: (error) => toast.error(getApiErrorMessage(error)),
  });

  if (requests.isPending) return <LoadingPage label="Loading test-drive requests" />;
  if (requests.isError) {
    return (
      <ErrorState
        message="Test-drive requests could not be loaded."
        onRetry={() => void requests.refetch()}
      />
    );
  }

  const totalPages = Math.ceil(requests.data.count / pageSize);

  return (
    <>
      <Helmet>
        <title>Manage test drives | CarVault</title>
      </Helmet>
      <div className="space-y-5">
        <header className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h2 className="text-2xl font-black">Test-drive requests</h2>
            <p className="mt-1 text-sm text-slate-600">
              Approve, decline, or complete customer appointments.
            </p>
          </div>
          <label className="sr-only" htmlFor="test-drive-status">Filter requests</label>
          <select
            className="form-control max-w-56"
            id="test-drive-status"
            onChange={(event) => {
              setPage(1);
              setStatus(event.target.value as TestDriveRequest["status"] | "");
            }}
            value={status}
          >
            <option value="">All statuses</option>
            {["pending", "approved", "rejected", "completed", "cancelled"].map((item) => (
              <option key={item} value={item}>{item}</option>
            ))}
          </select>
        </header>

        {requests.data.results.length === 0 ? (
          <EmptyState
            title="No test-drive requests"
            message="Requests matching this status will appear here."
          />
        ) : (
          <div className="space-y-3">
            {requests.data.results.map((request) => (
              <article
                className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
                key={request.id}
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <Link
                      className="font-black text-blue-800 hover:underline"
                      to={`/cars/${encodeURIComponent(request.car_slug)}`}
                    >
                      {request.car_brand} · {request.car_title}
                    </Link>
                    <p className="mt-1 text-sm text-slate-700">
                      {formatDate(request.preferred_date)} · {request.preferred_time_slot}
                    </p>
                    <p className="mt-1 text-sm text-slate-600">
                      Contact: <a className="font-semibold underline" href={`tel:${request.phone}`}>{request.phone}</a>
                    </p>
                    {request.message && (
                      <p className="mt-2 text-sm text-slate-500">{request.message}</p>
                    )}
                    <p className="mt-2 text-xs text-slate-400">
                      Submitted {formatDateTime(request.created_at)}
                    </p>
                  </div>
                  <StatusBadge status={request.status} />
                </div>

                {request.admin_note && (
                  <p className="mt-3 rounded-lg bg-blue-50 p-3 text-sm text-blue-900">
                    Team note: {request.admin_note}
                  </p>
                )}
                {["pending", "approved"].includes(request.status) && (
                  <div className="mt-4 grid gap-3 border-t border-slate-100 pt-4 sm:grid-cols-[1fr_auto]">
                    <div>
                      <label className="form-label" htmlFor={`drive-note-${request.id}`}>
                        Internal note
                      </label>
                      <input
                        className="form-control"
                        id={`drive-note-${request.id}`}
                        maxLength={1000}
                        onChange={(event) =>
                          setNotes((current) => ({
                            ...current,
                            [request.id]: event.target.value,
                          }))
                        }
                        value={notes[request.id] ?? request.admin_note ?? ""}
                      />
                    </div>
                    <div className="flex flex-wrap items-end gap-2">
                      {request.status === "pending" ? (
                        <>
                          <button
                            className="button-primary"
                            disabled={update.isPending}
                            onClick={() => update.mutate({ id: request.id, nextStatus: "approved" })}
                            type="button"
                          >
                            Approve
                          </button>
                          <button
                            className="button-secondary text-red-700"
                            disabled={update.isPending}
                            onClick={() => update.mutate({ id: request.id, nextStatus: "rejected" })}
                            type="button"
                          >
                            Decline
                          </button>
                        </>
                      ) : (
                        <button
                          className="button-primary"
                          disabled={update.isPending}
                          onClick={() => update.mutate({ id: request.id, nextStatus: "completed" })}
                          type="button"
                        >
                          Mark completed
                        </button>
                      )}
                    </div>
                  </div>
                )}
              </article>
            ))}
          </div>
        )}
        {totalPages > 1 && (
          <nav className="flex items-center justify-center gap-3" aria-label="Test-drive pages">
            <button
              className="button-secondary"
              disabled={page <= 1}
              onClick={() => setPage((value) => Math.max(1, value - 1))}
              type="button"
            >
              Previous
            </button>
            <span className="text-sm text-slate-600">Page {page} of {totalPages}</span>
            <button
              className="button-secondary"
              disabled={page >= totalPages}
              onClick={() => setPage((value) => Math.min(totalPages, value + 1))}
              type="button"
            >
              Next
            </button>
          </nav>
        )}
      </div>
    </>
  );
}
