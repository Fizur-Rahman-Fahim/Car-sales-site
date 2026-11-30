import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Helmet } from "react-helmet-async";
import { Link } from "react-router-dom";
import toast from "react-hot-toast";

import {
  cancelAdminBooking,
  completeBooking,
  getAdminBookings,
} from "../../api/admin";
import { getApiErrorMessage } from "../../api/client";
import type { Booking } from "../../api/types";
import { useAuth } from "../../auth/AuthProvider";
import { EmptyState, ErrorState, LoadingPage } from "../../components/PageStates";
import { StatusBadge } from "../../components/StatusBadge";
import { formatCurrency, formatDateTime } from "../../lib/format";

const pageSize = 20;

export default function AdminBookingsPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [status, setStatus] = useState<Booking["status"] | "">("");
  const [page, setPage] = useState(1);
  const [cancelTarget, setCancelTarget] = useState<string | null>(null);
  const [cancelReason, setCancelReason] = useState("");
  const filters = { page, page_size: pageSize, status: status || undefined };
  const bookings = useQuery({
    queryKey: ["admin-bookings", filters],
    queryFn: () => getAdminBookings(filters),
  });
  const refresh = async () => {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ["admin-bookings"] }),
      queryClient.invalidateQueries({ queryKey: ["admin-dashboard"] }),
      queryClient.invalidateQueries({ queryKey: ["admin-cars"] }),
    ]);
  };
  const complete = useMutation({
    mutationFn: completeBooking,
    onSuccess: async () => {
      await refresh();
      toast.success("Booking marked as completed.");
    },
    onError: (error) => toast.error(getApiErrorMessage(error)),
  });
  const cancel = useMutation({
    mutationFn: ({ id, reason }: { id: string; reason: string }) =>
      cancelAdminBooking(id, reason),
    onSuccess: async () => {
      await refresh();
      setCancelTarget(null);
      setCancelReason("");
      toast.success("Booking cancelled.");
    },
    onError: (error) => toast.error(getApiErrorMessage(error)),
  });

  if (bookings.isPending) return <LoadingPage label="Loading bookings" />;
  if (bookings.isError) {
    return (
      <ErrorState
        message="Bookings could not be loaded."
        onRetry={() => void bookings.refetch()}
      />
    );
  }

  const totalPages = Math.ceil(bookings.data.count / pageSize);

  return (
    <>
      <Helmet>
        <title>Manage bookings | CarVault</title>
      </Helmet>
      <div className="space-y-5">
        <header className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h2 className="text-2xl font-black">Bookings</h2>
            <p className="mt-1 text-sm text-slate-600">
              Review and update dealership reservations.
            </p>
          </div>
          <label className="sr-only" htmlFor="booking-status">Filter bookings</label>
          <select
            className="form-control max-w-56"
            id="booking-status"
            value={status}
            onChange={(event) => {
              setPage(1);
              setStatus(event.target.value as Booking["status"] | "");
            }}
          >
            <option value="">All statuses</option>
            <option value="pending_payment">Pending payment</option>
            <option value="confirmed">Confirmed</option>
            <option value="completed">Completed</option>
            <option value="cancelled">Cancelled</option>
            <option value="expired">Expired</option>
          </select>
        </header>

        {bookings.data.results.length === 0 ? (
          <EmptyState
            title="No bookings found"
            message="Reservations matching this status will appear here."
          />
        ) : (
          <div className="space-y-3">
            {bookings.data.results.map((booking) => {
              const canCancel =
                booking.status === "pending_payment" ||
                (booking.status === "confirmed" && user?.role === "admin");
              return (
                <article
                  className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
                  key={booking.id}
                >
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <p className="font-black">{booking.booking_no}</p>
                      <Link
                        className="mt-1 inline-block text-sm font-semibold text-blue-800 hover:underline"
                        to={`/cars/${encodeURIComponent(booking.car_slug)}`}
                      >
                        {booking.car_brand} · {booking.car_title}
                      </Link>
                      <p className="mt-1 text-xs text-slate-500">
                        Created {formatDateTime(booking.created_at)}
                      </p>
                    </div>
                    <StatusBadge status={booking.status} />
                  </div>
                  <dl className="mt-4 grid gap-3 border-t border-slate-100 pt-4 text-sm sm:grid-cols-3">
                    <div>
                      <dt className="text-slate-500">Advance due</dt>
                      <dd className="mt-1 font-bold">{formatCurrency(booking.booking_amount)}</dd>
                    </div>
                    <div>
                      <dt className="text-slate-500">Showroom balance</dt>
                      <dd className="mt-1 font-bold">{formatCurrency(booking.remaining_amount)}</dd>
                    </div>
                    <div>
                      <dt className="text-slate-500">Payment deadline</dt>
                      <dd className="mt-1 font-semibold">{formatDateTime(booking.expires_at)}</dd>
                    </div>
                  </dl>
                  {(booking.status === "confirmed" || canCancel) && (
                    <div className="mt-4 flex flex-wrap gap-2 border-t border-slate-100 pt-4">
                      {booking.status === "confirmed" && (
                        <button
                          className="button-primary"
                          disabled={complete.isPending}
                          onClick={() => {
                            if (window.confirm(`Mark ${booking.booking_no} as completed?`)) {
                              complete.mutate(booking.id);
                            }
                          }}
                          type="button"
                        >
                          Mark completed
                        </button>
                      )}
                      {canCancel && (
                        <button
                          className="button-secondary text-red-700"
                          onClick={() => {
                            setCancelTarget(booking.id);
                            setCancelReason("");
                          }}
                          type="button"
                        >
                          Cancel booking
                        </button>
                      )}
                    </div>
                  )}
                  {cancelTarget === booking.id && (
                    <form
                      className="mt-4 flex flex-col gap-3 rounded-xl bg-red-50 p-4 sm:flex-row sm:items-end"
                      onSubmit={(event) => {
                        event.preventDefault();
                        cancel.mutate({ id: booking.id, reason: cancelReason.trim() });
                      }}
                    >
                      <div className="flex-1">
                        <label className="form-label" htmlFor={`cancel-reason-${booking.id}`}>
                          Cancellation reason
                        </label>
                        <input
                          className="form-control"
                          id={`cancel-reason-${booking.id}`}
                          maxLength={1000}
                          onChange={(event) => setCancelReason(event.target.value)}
                          value={cancelReason}
                        />
                      </div>
                      <button
                        className="button-primary"
                        disabled={cancel.isPending}
                        type="submit"
                      >
                        Confirm cancellation
                      </button>
                      <button
                        className="button-secondary"
                        onClick={() => setCancelTarget(null)}
                        type="button"
                      >
                        Keep booking
                      </button>
                    </form>
                  )}
                </article>
              );
            })}
          </div>
        )}

        {totalPages > 1 && (
          <nav className="flex items-center justify-center gap-3" aria-label="Booking pages">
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
