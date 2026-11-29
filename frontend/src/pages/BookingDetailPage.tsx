import { useState } from "react";
import { ArrowLeft, Download, LockKeyhole, ShieldCheck } from "lucide-react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Helmet } from "react-helmet-async";
import { Link, useParams } from "react-router-dom";
import toast from "react-hot-toast";
import { z } from "zod";

import { getApiErrorMessage } from "../api/client";
import {
  cancelBooking,
  downloadInvoice,
  getBooking,
  initiatePayment,
} from "../api/commerce";
import { Countdown } from "../components/Countdown";
import { ErrorState, LoadingPage } from "../components/PageStates";
import { StatusBadge } from "../components/StatusBadge";
import { formatCurrency, formatDateTime } from "../lib/format";
import { useAuth } from "../auth/AuthProvider";

const cancellationSchema = z.string().max(1000, "Reason must be 1,000 characters or fewer.");

export default function BookingDetailPage() {
  const { id = "" } = useParams();
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [showCancel, setShowCancel] = useState(false);
  const [reason, setReason] = useState("");
  const booking = useQuery({
    queryKey: ["booking", id],
    queryFn: () => getBooking(id),
    enabled: Boolean(id),
  });
  const cancel = useMutation({
    mutationFn: () => {
      const validated = cancellationSchema.safeParse(reason.trim());
      if (!validated.success) throw new Error(validated.error.issues[0]?.message);
      return cancelBooking(id, validated.data);
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["booking", id] });
      await queryClient.invalidateQueries({ queryKey: ["bookings"] });
      toast.success("Booking cancelled.");
      setShowCancel(false);
    },
    onError: (error) => toast.error(getApiErrorMessage(error)),
  });
  const pay = useMutation({
    mutationFn: () => initiatePayment(id),
    onSuccess: (payment) => {
      window.location.assign(payment.gateway_url);
    },
    onError: (error) => toast.error(getApiErrorMessage(error)),
  });
  const invoice = useMutation({
    mutationFn: () => downloadInvoice(id),
    onSuccess: (blob) => {
      const objectUrl = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = objectUrl;
      anchor.download = `${booking.data?.booking_no ?? "booking"}.pdf`;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(objectUrl);
    },
    onError: (error) => toast.error(getApiErrorMessage(error)),
  });

  if (booking.isPending) return <LoadingPage label="Loading booking details" />;
  if (booking.isError || !booking.data) {
    return (
      <ErrorState
        title="Booking not found"
        message="This booking may not exist or may not belong to your account."
        onRetry={() => void booking.refetch()}
      />
    );
  }

  const item = booking.data;
  const canCancel = ["pending_payment", "confirmed"].includes(item.status);
  const canPay =
    item.status === "pending_payment" &&
    new Date(item.expires_at).getTime() > Date.now() &&
    Boolean(user?.phone);

  return (
    <>
      <Helmet>
        <title>{item.booking_no} | CarVault</title>
      </Helmet>
      <section className="mx-auto max-w-4xl px-4 py-10 sm:px-6 lg:px-8">
        <Link
          className="inline-flex items-center gap-2 text-sm font-semibold text-slate-600 hover:text-blue-800"
          to="/bookings"
        >
          <ArrowLeft size={16} aria-hidden="true" /> All bookings
        </Link>
        <div className="mt-6 flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-sm font-semibold text-slate-500">{item.booking_no}</p>
            <h1 className="mt-1 text-3xl font-black">{item.car_title}</h1>
            <p className="mt-2 text-slate-600">
              {item.car_brand} · Created {formatDateTime(item.created_at)}
            </p>
          </div>
          <StatusBadge status={item.status} />
        </div>

        {item.status === "pending_payment" && (
          <div className="mt-6 flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-amber-200 bg-amber-50 p-5">
            <div>
              <p className="font-bold text-amber-950">Reservation payment window</p>
              <p className="mt-1 text-sm text-amber-900">
                Complete the advance payment before this reservation expires.
              </p>
            </div>
            <Countdown expiresAt={item.expires_at} />
          </div>
        )}

        <div className="mt-7 grid gap-6 lg:grid-cols-[1fr_0.85fr]">
          <article className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="text-lg font-black">Payment breakdown</h2>
            <dl className="mt-5 space-y-4">
              <div className="flex justify-between gap-4 text-sm">
                <dt className="text-slate-600">Car price at booking</dt>
                <dd className="font-semibold">{formatCurrency(item.price_snapshot)}</dd>
              </div>
              <div className="flex justify-between gap-4 border-t border-slate-100 pt-4 text-sm">
                <dt className="text-slate-600">Online advance</dt>
                <dd className="font-bold">{formatCurrency(item.booking_amount)}</dd>
              </div>
              <div className="flex justify-between gap-4 text-sm">
                <dt className="text-slate-600">Remaining at showroom</dt>
                <dd className="font-bold">{formatCurrency(item.remaining_amount)}</dd>
              </div>
            </dl>
            <div className="mt-6 rounded-2xl bg-slate-50 p-4 text-sm leading-relaxed text-slate-600">
              <div className="flex gap-3">
                <ShieldCheck className="mt-0.5 shrink-0 text-emerald-700" size={18} aria-hidden="true" />
                <p>
                  Booking amounts are calculated and confirmed by CarVault. The
                  remaining balance is paid at the showroom.
                </p>
              </div>
            </div>
          </article>

          <aside className="h-fit rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="text-lg font-black">Next steps</h2>
            <div className="mt-5 grid gap-3">
              {canPay && (
                <button
                  className="button-primary w-full"
                  disabled={pay.isPending}
                  onClick={() => pay.mutate()}
                  type="button"
                >
                  <LockKeyhole size={17} aria-hidden="true" />
                  {pay.isPending ? "Starting secure checkout…" : "Pay online advance"}
                </button>
              )}
              {item.status === "pending_payment" && !user?.phone && (
                <p className="rounded-xl bg-amber-50 p-4 text-sm leading-relaxed text-amber-950">
                  Add a mobile number to your profile before starting checkout.{" "}
                  <Link className="font-bold underline" to="/profile">
                    Update profile
                  </Link>
                </p>
              )}
              {["confirmed", "completed"].includes(item.status) && (
                <button
                  className="button-primary w-full"
                  disabled={invoice.isPending}
                  onClick={() => invoice.mutate()}
                  type="button"
                >
                  <Download size={17} aria-hidden="true" />
                  {invoice.isPending ? "Preparing invoice…" : "Download invoice"}
                </button>
              )}
              {canCancel && !showCancel && (
                <button
                  className="button-secondary w-full"
                  onClick={() => setShowCancel(true)}
                  type="button"
                >
                  Cancel booking
                </button>
              )}
              {showCancel && (
                <form
                  className="rounded-2xl border border-slate-200 p-4"
                  onSubmit={(event) => {
                    event.preventDefault();
                    cancel.mutate();
                  }}
                >
                  <label className="form-label" htmlFor="cancel-reason">
                    Reason <span className="font-normal text-slate-400">(optional)</span>
                  </label>
                  <textarea
                    className="form-control min-h-24 resize-y"
                    id="cancel-reason"
                    maxLength={1000}
                    onChange={(event) => setReason(event.target.value)}
                    value={reason}
                  />
                  <p className="mt-2 text-xs leading-relaxed text-slate-500">
                    Refund eligibility depends on the cancellation policy and booking status.
                  </p>
                  <div className="mt-4 flex gap-2">
                    <button
                      className="button-primary flex-1"
                      disabled={cancel.isPending}
                      type="submit"
                    >
                      {cancel.isPending ? "Cancelling…" : "Confirm cancellation"}
                    </button>
                    <button
                      className="button-secondary"
                      onClick={() => setShowCancel(false)}
                      type="button"
                    >
                      Keep
                    </button>
                  </div>
                </form>
              )}
              {item.status === "cancelled" && item.cancel_reason && (
                <p className="rounded-xl bg-slate-50 p-4 text-sm text-slate-600">
                  Cancellation note: {item.cancel_reason}
                </p>
              )}
              {!canPay &&
                !canCancel &&
                !["confirmed", "completed"].includes(item.status) && (
                  <p className="rounded-xl bg-slate-50 p-4 text-sm text-slate-600">
                    This booking is {item.status.replace(/_/g, " ")}. No further
                    action is available.
                  </p>
                )}
              <Link className="button-secondary w-full" to={`/cars/${item.car_slug}`}>
                View car details
              </Link>
            </div>
          </aside>
        </div>
      </section>
    </>
  );
}
