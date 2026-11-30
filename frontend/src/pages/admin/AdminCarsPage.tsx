import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Helmet } from "react-helmet-async";
import { Plus, Search } from "lucide-react";
import toast from "react-hot-toast";

import {
  deleteCar,
  getAdminCars,
  updateCar,
} from "../../api/admin";
import { getApiErrorMessage } from "../../api/client";
import type { Car } from "../../api/types";
import { useAuth } from "../../auth/AuthProvider";
import { EmptyState, ErrorState, LoadingPage } from "../../components/PageStates";
import { StatusBadge } from "../../components/StatusBadge";
import { formatCurrency } from "../../lib/format";

const pageSize = 20;

export default function AdminCarsPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [searchText, setSearchText] = useState("");
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState<Car["status"] | "">("");
  const [page, setPage] = useState(1);
  const filters = {
    page,
    page_size: pageSize,
    search: search || undefined,
    status: status || undefined,
  };
  const cars = useQuery({
    queryKey: ["admin-cars", filters],
    queryFn: () => getAdminCars(filters),
  });
  const refreshCars = async () => {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ["admin-cars"] }),
      queryClient.invalidateQueries({ queryKey: ["cars"] }),
    ]);
  };
  const changeStatus = useMutation({
    mutationFn: ({ car, next }: { car: Car; next: Car["status"] }) =>
      updateCar(car.slug, { status: next }),
    onSuccess: async () => {
      await refreshCars();
      toast.success("Car visibility updated.");
    },
    onError: (error) => toast.error(getApiErrorMessage(error)),
  });
  const removeCar = useMutation({
    mutationFn: deleteCar,
    onSuccess: async () => {
      await refreshCars();
      toast.success("Car removed from the catalog.");
    },
    onError: (error) => toast.error(getApiErrorMessage(error)),
  });

  if (cars.isPending) return <LoadingPage label="Loading inventory" />;
  if (cars.isError) {
    return (
      <ErrorState
        message="The car inventory could not be loaded."
        onRetry={() => void cars.refetch()}
      />
    );
  }

  const totalPages = Math.ceil(cars.data.count / pageSize);

  return (
    <>
      <Helmet>
        <title>Manage cars | CarVault</title>
      </Helmet>
      <div className="space-y-5">
        <header className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h2 className="text-2xl font-black">Car inventory</h2>
            <p className="mt-1 text-sm text-slate-600">
              {cars.data.count.toLocaleString("en-BD")} vehicles
            </p>
          </div>
          <Link className="button-primary" to="/admin/cars/new">
            <Plus size={17} aria-hidden="true" /> Add a car
          </Link>
        </header>

        <form
          className="grid gap-3 rounded-2xl border border-slate-200 bg-white p-4 sm:grid-cols-[1fr_180px_auto]"
          onSubmit={(event) => {
            event.preventDefault();
            setPage(1);
            setSearch(searchText.trim());
          }}
        >
          <label className="sr-only" htmlFor="admin-car-search">
            Search inventory
          </label>
          <div className="relative">
            <Search
              className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
              size={17}
              aria-hidden="true"
            />
            <input
              className="form-control pl-10"
              id="admin-car-search"
              value={searchText}
              onChange={(event) => setSearchText(event.target.value)}
              placeholder="Search title or make"
            />
          </div>
          <label className="sr-only" htmlFor="admin-car-status">
            Filter by status
          </label>
          <select
            className="form-control"
            id="admin-car-status"
            value={status}
            onChange={(event) => {
              setPage(1);
              setStatus(event.target.value as Car["status"] | "");
            }}
          >
            <option value="">All statuses</option>
            <option value="available">Available</option>
            <option value="booked">Booked</option>
            <option value="sold">Sold</option>
            <option value="hidden">Hidden</option>
          </select>
          <button className="button-secondary" type="submit">
            Search
          </button>
        </form>

        {cars.data.results.length === 0 ? (
          <EmptyState
            title="No cars found"
            message="Try another search or add a vehicle to the inventory."
          />
        ) : (
          <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white shadow-sm">
            <table className="w-full min-w-[720px] text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-4 py-3">Vehicle</th>
                  <th className="px-4 py-3">Price</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Images</th>
                  <th className="px-4 py-3">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {cars.data.results.map((car) => (
                  <tr key={car.id}>
                    <td className="px-4 py-4">
                      <Link
                        className="font-bold text-slate-900 hover:text-blue-800"
                        to={`/admin/cars/${encodeURIComponent(car.slug)}`}
                      >
                        {car.brand_name} · {car.title}
                      </Link>
                      <p className="mt-1 text-xs text-slate-500">
                        {car.model_year} · {car.category_name}
                      </p>
                    </td>
                    <td className="whitespace-nowrap px-4 py-4 font-semibold">
                      {formatCurrency(car.price)}
                    </td>
                    <td className="px-4 py-4">
                      <StatusBadge status={car.status} />
                    </td>
                    <td className="px-4 py-4">{car.images.length} / 5</td>
                    <td className="px-4 py-4">
                      <div className="flex flex-wrap gap-2">
                        <Link
                          className="button-secondary"
                          to={`/admin/cars/${encodeURIComponent(car.slug)}`}
                        >
                          Edit
                        </Link>
                        {(car.status === "available" || car.status === "hidden") && (
                          <button
                            className="button-secondary"
                            disabled={changeStatus.isPending}
                            onClick={() =>
                              changeStatus.mutate({
                                car,
                                next:
                                  car.status === "hidden" ? "available" : "hidden",
                              })
                            }
                            type="button"
                          >
                            {car.status === "hidden" ? "Show" : "Hide"}
                          </button>
                        )}
                        {user?.role === "admin" && (
                          <button
                            className="button-secondary text-red-700"
                            disabled={removeCar.isPending}
                            onClick={() => {
                              if (window.confirm(`Remove ${car.title} from the catalog?`)) {
                                removeCar.mutate(car.slug);
                              }
                            }}
                            type="button"
                          >
                            Delete
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {totalPages > 1 && (
          <nav className="flex items-center justify-center gap-3" aria-label="Inventory pages">
            <button
              className="button-secondary"
              disabled={page <= 1}
              onClick={() => setPage((value) => Math.max(1, value - 1))}
              type="button"
            >
              Previous
            </button>
            <span className="text-sm text-slate-600">
              Page {page} of {totalPages}
            </span>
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
