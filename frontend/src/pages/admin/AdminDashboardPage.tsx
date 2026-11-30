import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useQuery } from "@tanstack/react-query";
import { Helmet } from "react-helmet-async";

import { getDashboardStats } from "../../api/admin";
import { ErrorState, LoadingPage } from "../../components/PageStates";
import { formatCurrency } from "../../lib/format";

function MetricCard({
  label,
  value,
  detail,
}: {
  label: string;
  value: string;
  detail: string;
}) {
  return (
    <article className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <p className="text-sm font-semibold text-slate-500">{label}</p>
      <p className="mt-2 text-2xl font-black text-slate-950">{value}</p>
      <p className="mt-1 text-xs text-slate-500">{detail}</p>
    </article>
  );
}

function monthLabel(value: string) {
  const [year, month] = value.split("-").map(Number);
  return new Date(year, month - 1, 1).toLocaleDateString("en-BD", {
    month: "short",
  });
}

export default function AdminDashboardPage() {
  const stats = useQuery({
    queryKey: ["admin-dashboard"],
    queryFn: getDashboardStats,
  });

  if (stats.isPending) return <LoadingPage label="Loading dashboard" />;
  if (stats.isError) {
    return (
      <ErrorState
        message="Dashboard statistics could not be loaded."
        onRetry={() => void stats.refetch()}
      />
    );
  }

  const data = stats.data;
  const bookingStatuses = [
    { status: "Pending payment", count: data.bookings.pending_payment },
    { status: "Confirmed", count: data.bookings.confirmed },
    { status: "Completed", count: data.bookings.completed },
    { status: "Cancelled", count: data.bookings.cancelled },
    { status: "Expired", count: data.bookings.expired },
  ];

  return (
    <>
      <Helmet>
        <title>Admin dashboard | CarVault</title>
      </Helmet>
      <div className="space-y-7">
        <div>
          <h2 className="text-2xl font-black">Dashboard</h2>
          <p className="mt-1 text-sm text-slate-600">
            Current inventory, booking activity, and gross validated payments.
          </p>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <MetricCard
            label="Available cars"
            value={data.inventory.available.toLocaleString("en-BD")}
            detail={`${data.inventory.total.toLocaleString("en-BD")} vehicles in inventory`}
          />
          <MetricCard
            label="Active bookings"
            value={(data.bookings.pending_payment + data.bookings.confirmed).toLocaleString("en-BD")}
            detail={`${data.bookings.total.toLocaleString("en-BD")} bookings total`}
          />
          <MetricCard
            label="Registered customers"
            value={data.users.customer.toLocaleString("en-BD")}
            detail={`${data.users.total.toLocaleString("en-BD")} accounts total`}
          />
          <MetricCard
            label="Gross paid"
            value={formatCurrency(data.payments.gross_paid)}
            detail="Validated transactions, before refunds"
          />
        </div>
        <div className="grid gap-5 xl:grid-cols-2">
          <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="font-black">Monthly paid sales</h3>
            <p className="mt-1 text-sm text-slate-500">Gross BDT over the last 12 months</p>
            <div className="mt-5 h-72" role="img" aria-label="Monthly paid sales bar chart">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.monthly_paid_sales}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="month" tickFormatter={monthLabel} />
                  <YAxis
                    width={72}
                    tickFormatter={(value: number) =>
                      new Intl.NumberFormat("en-BD", {
                        notation: "compact",
                        maximumFractionDigits: 1,
                      }).format(value)
                    }
                  />
                  <Tooltip
                    labelFormatter={(value) => monthLabel(String(value))}
                    formatter={(value) => [formatCurrency(String(value)), "Gross paid"]}
                  />
                  <Bar dataKey="amount" fill="#1d4ed8" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </section>
          <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="font-black">Bookings by status</h3>
            <p className="mt-1 text-sm text-slate-500">All recorded bookings</p>
            <div className="mt-5 h-72" role="img" aria-label="Bookings by status bar chart">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={bookingStatuses} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                  <XAxis type="number" allowDecimals={false} />
                  <YAxis dataKey="status" type="category" width={115} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#0f766e" radius={[0, 6, 6, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </section>
        </div>
      </div>
    </>
  );
}
