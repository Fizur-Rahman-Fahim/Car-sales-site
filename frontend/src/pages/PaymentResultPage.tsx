import { useQuery } from "@tanstack/react-query";
import { BadgeCheck, CircleAlert, LoaderCircle } from "lucide-react";
import { Helmet } from "react-helmet-async";
import { Link, useSearchParams } from "react-router-dom";

import { getBooking } from "../api/commerce";
import { Countdown } from "../components/Countdown";
import { ErrorState, LoadingPage } from "../components/PageStates";
import { formatCurrency } from "../lib/format";

export default function PaymentResultPage() {
  const [searchParams] = useSearchParams();
  const bookingId = searchParams.get("booking") ?? "";
  const booking = useQuery({
    queryKey: ["booking", bookingId],
    queryFn: () => getBooking(bookingId),
    enabled: Boolean(bookingId),
    refetchInterval: (query) =>
      query.state.data?.status === "pending_payment" ? 3000 : false,
  });

  if (!bookingId) {
    return (
      <ErrorState
        title="Booking reference missing"
        message="Return to your bookings to check the latest payment status."
      />
    );
  }
  if (booking.isPending) return <LoadingPage label="Verifying payment status" />;
  if (booking.isError || !booking.data) {
    return (
      <ErrorState
        title="Couldn’t verify this booking"
        message="Payment status is determined by the booking record. Please check your bookings or try again."
        onRetry={() => void booking.refetch()}
      />
    );
  }

  const item = booking.data;
  const paid = ["confirmed", "completed"].includes(item.status);
  const pending = item.status === "pending_payment";
  const expired = item.status === "expired";
  const cancelled = item.status === "cancelled";

  return (
    <>
      <Helmet>
        <title>Payment status | CarVault</title>
      </Helmet>
      <section className="mx-auto max-w-2xl px-4 py-16 sm:px-6">
        <div className="rounded-[2rem] border border-slate-200 bg-white p-7 text-center shadow-sm sm:p-10">
          <div
            className={`mx-auto grid size-16 place-items-center rounded-2xl ${
              paid
                ? "bg-emerald-100 text-emerald-700"
                : pending
                  ? "bg-amber-100 text-amber-800"
                  : "bg-slate-100 text-slate-700"
            }`}
          >
            {paid ? (
              <BadgeCheck aria-hidden="true" size={30} />
            ) : pending ? (
              <LoaderCircle aria-hidden="true" className="animate-spin" size={28} />
            ) : (
              <CircleAlert aria-hidden="true" size={28} />
            )}
          </div>
          <h1 className="mt-6 text-3xl font-black">
            {paid
              ? "Payment confirmed"
              : pending
                ? "Payment is being verified"
                : expired
                  ? "Booking expired"
                  : cancelled
                    ? "Booking cancelled"
                    : "Payment not completed"}
          </h1>
          <p className="mx-auto mt-3 max-w-lg text-slate-600">
            {paid
              ? "Your advance payment has been confirmed. Your booking is secure."
              : pending
                ? "We are checking the verified booking record. This page will update automatically."
                : expired
                  ? "The payment window has expired. Please browse available cars to start a new booking."
                  : cancelled
                    ? "This booking was cancelled. Contact the showroom if you need help."
                    : "The booking record does not show a confirmed payment. Check the booking details before retrying."}
          </p>
          {pending && (
            <div className="mx-auto mt-6 max-w-sm rounded-2xl bg-amber-50 p-4">
              <p className="mb-2 text-sm font-semibold text-amber-950">
                Advance payment: {formatCurrency(item.booking_amount)}
              </p>
              <Countdown expiresAt={item.expires_at} />
            </div>
          )}
          <p className="mt-6 text-sm text-slate-500">
            Booking reference: <span className="font-bold">{item.booking_no}</span>
          </p>
          <div className="mt-8 flex flex-wrap justify-center gap-3">
            <Link className="button-primary" to={`/bookings/${item.id}`}>
              View booking
            </Link>
            <Link className="button-secondary" to="/cars">
              Browse cars
            </Link>
          </div>
        </div>
      </section>
    </>
  );
}
