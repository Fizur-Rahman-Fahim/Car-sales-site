import { useMemo, type FormEvent } from "react";
import { Filter, Search, SlidersHorizontal } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { Helmet } from "react-helmet-async";
import { useSearchParams } from "react-router-dom";

import { getBrands, getCars, getCategories } from "../api/catalog";
import type { CarFilters } from "../api/catalog";
import { CarCard } from "../components/CarCard";
import {
  EmptyState,
  ErrorState,
  LoadingPage,
  SkeletonCard,
} from "../components/PageStates";

const pageSize = 12;

export default function CarsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const brands = useQuery({ queryKey: ["brands"], queryFn: getBrands });
  const categories = useQuery({ queryKey: ["categories"], queryFn: getCategories });
  const filters = useMemo<CarFilters>(() => {
    const numberOrUndefined = (key: string) => {
      const value = searchParams.get(key);
      return value ? Number(value) : undefined;
    };
    return {
      page: numberOrUndefined("page") ?? 1,
      page_size: pageSize,
      search: searchParams.get("search") || undefined,
      brand: numberOrUndefined("brand"),
      category: numberOrUndefined("category"),
      min_price: searchParams.get("min_price") || undefined,
      max_price: searchParams.get("max_price") || undefined,
      min_year: searchParams.get("min_year") || undefined,
      max_year: searchParams.get("max_year") || undefined,
      fuel_type: searchParams.get("fuel_type") || undefined,
      transmission: searchParams.get("transmission") || undefined,
      condition: searchParams.get("condition") || undefined,
      ordering: searchParams.get("ordering") || "-created_at",
    };
  }, [searchParams]);
  const cars = useQuery({
    queryKey: ["cars", filters],
    queryFn: () => getCars(filters),
  });

  const applyFilters = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const formData = new FormData(event.currentTarget);
    const next = new URLSearchParams();
    for (const key of [
      "search",
      "brand",
      "category",
      "min_price",
      "max_price",
      "min_year",
      "max_year",
      "fuel_type",
      "transmission",
      "condition",
      "ordering",
    ]) {
      const value = String(formData.get(key) ?? "").trim();
      if (value) next.set(key, value);
    }
    setSearchParams(next);
  };

  const changePage = (page: number) => {
    const next = new URLSearchParams(searchParams);
    if (page > 1) next.set("page", String(page));
    else next.delete("page");
    setSearchParams(next);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const totalPages = cars.data ? Math.ceil(cars.data.count / pageSize) : 0;
  const filtersFailed = brands.isError || categories.isError;

  return (
    <>
      <Helmet>
        <title>Browse cars | CarVault</title>
        <meta name="description" content="Search and filter the CarVault car collection." />
      </Helmet>
      <section className="bg-white">
        <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
          <p className="text-sm font-bold uppercase tracking-[0.16em] text-blue-700">
            Find your next drive
          </p>
          <h1 className="mt-2 text-4xl font-black tracking-tight">Browse cars</h1>
          <p className="mt-3 max-w-2xl text-slate-600">
            Compare the details, find the right fit, and book when you’re ready.
          </p>
        </div>
      </section>

      <section className="mx-auto grid max-w-7xl gap-7 px-4 py-8 sm:px-6 lg:grid-cols-[260px_1fr] lg:px-8">
        <aside>
          <form
            className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm"
            onSubmit={applyFilters}
          >
            <div className="mb-5 flex items-center gap-2">
              <SlidersHorizontal size={18} aria-hidden="true" />
              <h2 className="font-bold">Filters</h2>
            </div>
            {filtersFailed && (
              <p className="mb-4 text-sm text-red-700" role="alert">
                Some filter options could not be loaded. Try again later.
              </p>
            )}
            <div className="space-y-4">
              <div>
                <label className="form-label" htmlFor="search">
                  Search
                </label>
                <div className="relative">
                  <Search
                    className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                    size={17}
                    aria-hidden="true"
                  />
                  <input
                    className="form-control pl-10"
                    defaultValue={searchParams.get("search") ?? ""}
                    id="search"
                    name="search"
                    placeholder="Make, model, keyword"
                  />
                </div>
              </div>
              <div>
                <label className="form-label" htmlFor="brand">
                  Brand
                </label>
                <select
                  className="form-control"
                  defaultValue={searchParams.get("brand") ?? ""}
                  id="brand"
                  name="brand"
                >
                  <option value="">All brands</option>
                  {brands.data?.results.map((brand) => (
                    <option key={brand.id} value={brand.id}>
                      {brand.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="form-label" htmlFor="category">
                  Body type
                </label>
                <select
                  className="form-control"
                  defaultValue={searchParams.get("category") ?? ""}
                  id="category"
                  name="category"
                >
                  <option value="">All types</option>
                  {categories.data?.results.map((category) => (
                    <option key={category.id} value={category.id}>
                      {category.name}
                    </option>
                  ))}
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="form-label" htmlFor="min_price">
                    Min price
                  </label>
                  <input
                    className="form-control"
                    id="min_price"
                    min="0"
                    name="min_price"
                    placeholder="৳"
                    type="number"
                    defaultValue={searchParams.get("min_price") ?? ""}
                  />
                </div>
                <div>
                  <label className="form-label" htmlFor="max_price">
                    Max price
                  </label>
                  <input
                    className="form-control"
                    id="max_price"
                    min="0"
                    name="max_price"
                    placeholder="৳"
                    type="number"
                    defaultValue={searchParams.get("max_price") ?? ""}
                  />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="form-label" htmlFor="min_year">
                    From year
                  </label>
                  <input
                    className="form-control"
                    id="min_year"
                    min="1900"
                    max="2100"
                    name="min_year"
                    type="number"
                    defaultValue={searchParams.get("min_year") ?? ""}
                  />
                </div>
                <div>
                  <label className="form-label" htmlFor="max_year">
                    To year
                  </label>
                  <input
                    className="form-control"
                    id="max_year"
                    min="1900"
                    max="2100"
                    name="max_year"
                    type="number"
                    defaultValue={searchParams.get("max_year") ?? ""}
                  />
                </div>
              </div>
              <div>
                <label className="form-label" htmlFor="fuel_type">
                  Fuel
                </label>
                <select
                  className="form-control"
                  defaultValue={searchParams.get("fuel_type") ?? ""}
                  id="fuel_type"
                  name="fuel_type"
                >
                  <option value="">Any fuel</option>
                  <option value="petrol">Petrol</option>
                  <option value="diesel">Diesel</option>
                  <option value="hybrid">Hybrid</option>
                  <option value="electric">Electric</option>
                  <option value="cng">CNG</option>
                </select>
              </div>
              <div>
                <label className="form-label" htmlFor="transmission">
                  Transmission
                </label>
                <select
                  className="form-control"
                  defaultValue={searchParams.get("transmission") ?? ""}
                  id="transmission"
                  name="transmission"
                >
                  <option value="">Any transmission</option>
                  <option value="automatic">Automatic</option>
                  <option value="manual">Manual</option>
                </select>
              </div>
              <div>
                <label className="form-label" htmlFor="condition">
                  Condition
                </label>
                <select
                  className="form-control"
                  defaultValue={searchParams.get("condition") ?? ""}
                  id="condition"
                  name="condition"
                >
                  <option value="">Any condition</option>
                  <option value="new">New</option>
                  <option value="used">Used</option>
                  <option value="reconditioned">Reconditioned</option>
                </select>
              </div>
              <div>
                <label className="form-label" htmlFor="ordering">
                  Sort by
                </label>
                <select
                  className="form-control"
                  defaultValue={searchParams.get("ordering") ?? "-created_at"}
                  id="ordering"
                  name="ordering"
                >
                  <option value="-created_at">Newest first</option>
                  <option value="price">Price: low to high</option>
                  <option value="-price">Price: high to low</option>
                  <option value="-model_year">Newest model year</option>
                  <option value="model_year">Oldest model year</option>
                </select>
              </div>
              <button className="button-primary w-full" type="submit">
                <Filter size={16} aria-hidden="true" /> Apply filters
              </button>
            </div>
          </form>
        </aside>

        <div className="min-w-0">
          {cars.isPending ? (
            <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
              {Array.from({ length: 6 }, (_, index) => (
                <SkeletonCard key={index} />
              ))}
            </div>
          ) : cars.isError ? (
            <ErrorState
              message="The car collection is temporarily unavailable."
              onRetry={() => void cars.refetch()}
            />
          ) : cars.data.results.length ? (
            <>
              <p className="mb-5 text-sm text-slate-500" aria-live="polite">
                {cars.data.count.toLocaleString("en-BD")} cars found
              </p>
              <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
                {cars.data.results.map((car) => (
                  <CarCard car={car} key={car.id} />
                ))}
              </div>
              {totalPages > 1 && (
                <nav
                  className="mt-8 flex items-center justify-center gap-3"
                  aria-label="Car list pages"
                >
                  <button
                    className="button-secondary"
                    disabled={filters.page === 1}
                    onClick={() => changePage(filters.page! - 1)}
                    type="button"
                  >
                    Previous
                  </button>
                  <span className="text-sm font-semibold text-slate-600">
                    Page {filters.page} of {totalPages}
                  </span>
                  <button
                    className="button-secondary"
                    disabled={filters.page === totalPages}
                    onClick={() => changePage(filters.page! + 1)}
                    type="button"
                  >
                    Next
                  </button>
                </nav>
              )}
            </>
          ) : (
            <EmptyState
              title="No cars match these filters"
              message="Try widening your search or clearing one or more filters."
            />
          )}
        </div>
      </section>
    </>
  );
}
