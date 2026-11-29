import { CalendarClock, ChevronRight, ClipboardList } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { Helmet } from "react-helmet-async";
import { Link } from "react-router-dom";

import { getBookings } from "../api/commerce";
import { EmptyState, ErrorState, LoadingPage } from "../components/PageStates";
import { StatusBadge } from "../components/StatusBadge";
import { formatCurrency, formatDateTime } from "../lib/format";

export default function BookingsPage() {
  const bookings = useQuery({
    queryKey: ["bookings"],
    queryFn: getBookings,
  });

  if (bookings.isPending) return <LoadingPage label="Loading your bookings" />;
  if (bookings.isError) {
    return (
      <ErrorState
        message="Your bookings could not be loaded."
        onRetry={() => void bookings.refetch()}
      />
    );
  }

  return (
    <>
      <Helmet>
        <title>My bookings | CarVault</title>
      </Helmet>
      <section className="mx-auto max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
        <p className="text-sm font-bold uppercase tracking-[0.16em] text-blue-700">
          Your CarVault account
        </p>
        <h1 className="mt-2 text-3xl font-black">My bookings</h1>
        <p className="mt-2 text-slate-600">
          Review booking details, complete payment, or download an invoice.
        </p>
        <div className="mt-8">
          {bookings.data.results.length === 0 ? (
            <EmptyState
              title="No bookings yet"
              message="When you book a car, you’ll find its payment and status details here."
            />
          ) : (
            <div className="space-y-4">
              {bookings.data.results.map((booking) => (
                <article
                  className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6"
                  key={booking.id}
                >
                  <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-3">
                        <StatusBadge status={booking.status} />
                        <span className="text-sm font-semibold text-slate-500">
                          {booking.booking_no}
                        </span>
                      </div>
                      <Link
                        className="mt-3 block text-xl font-black text-slate-900 hover:text-blue-800"
                        to={`/bookings/${booking.id}`}
                      >
                        {booking.car_title}
                      </Link>
                      <p className="mt-1 text-sm text-slate-500">
                        {booking.car_brand} · Created {formatDateTime(booking.created_at)}
                      </p>
                    </div>
                    <div className="flex items-center justify-between gap-4 sm:justify-end">
                      <div className="sm:text-right">
                        <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                          {booking.status === "pending_payment"
                            ? "Advance due"
                            : "Advance amount"}
                        </p>
                        <p className="mt-1 text-lg font-black">
                          {formatCurrency(booking.booking_amount)}
                        </p>
                      </div>
                      <Link
                        aria-label={`View booking ${booking.booking_no}`}
                        className="grid size-11 shrink-0 place-items-center rounded-xl border border-slate-200 text-slate-700 hover:border-blue-300 hover:text-blue-800"
                        to={`/bookings/${booking.id}`}
                      >
                        <ChevronRight size={20} aria-hidden="true" />
                      </Link>
                    </div>
                  </div>
                  {booking.status === "pending_payment" && (
                    <div className="mt-5 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-4 text-sm text-amber-900">
                      <CalendarClock size={17} aria-hidden="true" />
                      Complete payment before the reservation expires.
                    </div>
                  )}
                </article>
              ))}
            </div>
          )}
        </div>
        <Link className="button-secondary mt-7" to="/cars">
          <ClipboardList size={17} aria-hidden="true" /> Browse available cars
        </Link>
      </section>
    </>
  );
}
