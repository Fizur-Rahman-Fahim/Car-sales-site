import { useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Helmet } from "react-helmet-async";
import toast from "react-hot-toast";
import { z } from "zod";

import { getAdminPayments, refundPayment } from "../../api/admin";
import { getApiErrorMessage, getApiFieldErrors } from "../../api/client";
import type { AdminPayment } from "../../api/types";
import { EmptyState, ErrorState, LoadingPage } from "../../components/PageStates";
import { StatusBadge } from "../../components/StatusBadge";
import { formatCurrency, formatDateTime } from "../../lib/format";

const pageSize = 20;
const refundSchema = z.object({
  amount: z
    .string()
    .regex(/^\d+(?:\.\d{1,2})?$/, "Enter a valid refund amount.")
    .refine((value) => Number(value) > 0, "Refund must be greater than zero."),
  remarks: z.string().trim().min(1, "Enter a refund reason.").max(255),
});
type RefundValues = z.infer<typeof refundSchema>;

const paymentStatuses: AdminPayment["status"][] = [
  "initiated",
  "paid",
  "failed",
  "cancelled",
  "refund_pending",
  "refunded",
  "partially_refunded",
  "refund_failed",
];

export default function AdminPaymentsPage() {
  const queryClient = useQueryClient();
  const [status, setStatus] = useState<AdminPayment["status"] | "">("");
  const [page, setPage] = useState(1);
  const [searchText, setSearchText] = useState("");
  const [search, setSearch] = useState("");
  const [refundTarget, setRefundTarget] = useState<AdminPayment | null>(null);
  const filters = {
    page,
    page_size: pageSize,
    status: status || undefined,
    search: search || undefined,
  };
  const payments = useQuery({
    queryKey: ["admin-payments", filters],
    queryFn: () => getAdminPayments(filters),
  });
  const form = useForm<RefundValues>({
    resolver: zodResolver(refundSchema),
    defaultValues: { amount: "", remarks: "" },
  });
  const refund = useMutation({
    mutationFn: (values: RefundValues) => {
      if (!refundTarget) throw new Error("Choose a payment before requesting a refund.");
      return refundPayment(refundTarget.id, {
        amount: values.amount,
        remarks: values.remarks.trim(),
      });
    },
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["admin-payments"] }),
        queryClient.invalidateQueries({ queryKey: ["admin-dashboard"] }),
      ]);
      setRefundTarget(null);
      form.reset();
      toast.success("Refund request submitted or reconciled.");
    },
    onError: (error) => {
      for (const [field, message] of Object.entries(getApiFieldErrors(error))) {
        if (field === "amount" || field === "remarks") {
          form.setError(field, { message });
        }
      }
      toast.error(getApiErrorMessage(error));
    },
  });

  if (payments.isPending) return <LoadingPage label="Loading payments" />;
  if (payments.isError) {
    return (
      <ErrorState
        message="Payments could not be loaded."
        onRetry={() => void payments.refetch()}
      />
    );
  }

  const totalPages = Math.ceil(payments.data.count / pageSize);

  return (
    <>
      <Helmet>
        <title>Manage payments | CarVault</title>
      </Helmet>
      <div className="space-y-5">
        <header>
          <h2 className="text-2xl font-black">Payments and refunds</h2>
          <p className="mt-1 text-sm text-slate-600">
            Refunds are submitted to SSLCommerz; final status comes from the gateway.
          </p>
        </header>
        <form
          className="grid gap-3 rounded-2xl border border-slate-200 bg-white p-4 sm:grid-cols-[1fr_190px_auto]"
          onSubmit={(event) => {
            event.preventDefault();
            setPage(1);
            setSearch(searchText.trim());
          }}
        >
          <label className="sr-only" htmlFor="payment-search">Search payments</label>
          <input
            className="form-control"
            id="payment-search"
            maxLength={100}
            onChange={(event) => setSearchText(event.target.value)}
            placeholder="Transaction, booking, customer, or car"
            value={searchText}
          />
          <label className="sr-only" htmlFor="payment-status">Filter payments</label>
          <select
            className="form-control"
            id="payment-status"
            onChange={(event) => {
              setPage(1);
              setStatus(event.target.value as AdminPayment["status"] | "");
            }}
            value={status}
          >
            <option value="">All statuses</option>
            {paymentStatuses.map((item) => (
              <option key={item} value={item}>{item.replace(/_/g, " ")}</option>
            ))}
          </select>
          <button className="button-secondary" type="submit">Search</button>
        </form>

        {payments.data.results.length === 0 ? (
          <EmptyState
            title="No payments found"
            message="Try a different search or payment status."
          />
        ) : (
          <div className="space-y-3">
            {payments.data.results.map((payment) => (
              <article
                className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
                key={payment.id}
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <p className="font-black">{payment.booking_no}</p>
                    <p className="mt-1 text-sm text-slate-700">
                      {payment.customer_name} · {payment.car_title}
                    </p>
                    <p className="mt-1 text-xs text-slate-500">
                      {payment.tran_id} · {formatDateTime(payment.paid_at ?? payment.created_at)}
                    </p>
                  </div>
                  <StatusBadge status={payment.status} />
                </div>
                <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4">
                  <div className="text-sm">
                    <span className="text-slate-500">Payment: </span>
                    <strong>{formatCurrency(payment.amount)}</strong>
                    {payment.refund_amount && (
                      <span className="ml-3 text-slate-500">
                        Refund: {formatCurrency(payment.refund_amount)}
                      </span>
                    )}
                    {payment.refund_status && (
                      <span className="ml-3 text-slate-500">
                        Gateway: {payment.refund_status}
                      </span>
                    )}
                  </div>
                  {["paid", "refund_pending", "refund_failed"].includes(payment.status) && (
                    <button
                      className="button-secondary"
                      onClick={() => {
                        setRefundTarget(payment);
                        form.reset({
                          amount: payment.refund_amount ?? payment.amount,
                          remarks:
                            payment.status === "refund_pending"
                              ? "Refund status check"
                              : "",
                        });
                      }}
                      type="button"
                    >
                      {payment.status === "refund_pending" ? "Check refund" : "Refund"}
                    </button>
                  )}
                </div>
                {refundTarget?.id === payment.id && (
                  <form
                    className="mt-4 grid gap-3 rounded-xl bg-slate-50 p-4 sm:grid-cols-[1fr_2fr_auto]"
                    onSubmit={form.handleSubmit((values) => refund.mutate(values))}
                    noValidate
                  >
                    <div>
                      <label className="form-label" htmlFor="refund-amount">Amount (BDT)</label>
                      <input
                        className="form-control"
                        id="refund-amount"
                        inputMode="decimal"
                        {...form.register("amount")}
                      />
                      {form.formState.errors.amount && (
                        <p className="form-error">{form.formState.errors.amount.message}</p>
                      )}
                    </div>
                    <div>
                      <label className="form-label" htmlFor="refund-remarks">
                        Reason or status-check note
                      </label>
                      <input
                        className="form-control"
                        id="refund-remarks"
                        maxLength={255}
                        {...form.register("remarks")}
                      />
                      {form.formState.errors.remarks && (
                        <p className="form-error">{form.formState.errors.remarks.message}</p>
                      )}
                    </div>
                    <div className="flex items-end gap-2">
                      <button
                        className="button-primary"
                        disabled={refund.isPending}
                        type="submit"
                      >
                        {refund.isPending ? "Submitting…" : "Submit"}
                      </button>
                      <button
                        className="button-secondary"
                        onClick={() => setRefundTarget(null)}
                        type="button"
                      >
                        Close
                      </button>
                    </div>
                  </form>
                )}
              </article>
            ))}
          </div>
        )}

        {totalPages > 1 && (
          <nav className="flex items-center justify-center gap-3" aria-label="Payment pages">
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
