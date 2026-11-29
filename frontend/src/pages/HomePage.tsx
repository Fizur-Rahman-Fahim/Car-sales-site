import { useState, type FormEvent } from "react";
import { ArrowRight, BadgeCheck, Search, ShieldCheck, WalletCards } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { Helmet } from "react-helmet-async";
import { Link, useNavigate } from "react-router-dom";

import { getBrands, getCars } from "../api/catalog";
import { CarCard } from "../components/CarCard";
import { EmptyState, ErrorState, SkeletonCard } from "../components/PageStates";

export default function HomePage() {
  const navigate = useNavigate();
  const [search, setSearch] = useState("");
  const featured = useQuery({
    queryKey: ["cars", "featured"],
    queryFn: () => getCars({ is_featured: true, page_size: 6, ordering: "-created_at" }),
  });
  const brands = useQuery({
    queryKey: ["brands"],
    queryFn: getBrands,
  });

  const submitSearch = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const query = search.trim();
    navigate(query ? `/cars?search=${encodeURIComponent(query)}` : "/cars");
  };

  return (
    <>
      <Helmet>
        <title>CarVault — Find your next drive</title>
        <meta
          name="description"
          content="Browse quality cars, compare details, and book your next drive with CarVault."
        />
      </Helmet>
      <section className="relative overflow-hidden bg-[#102a56] text-white">
        <div className="absolute -right-32 top-10 size-[34rem] rounded-full border-[70px] border-white/[0.04]" />
        <div className="relative mx-auto grid max-w-7xl items-center gap-12 px-4 py-16 sm:px-6 md:py-24 lg:grid-cols-[1.05fr_0.95fr] lg:px-8">
          <div>
            <p className="inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-4 py-2 text-sm font-semibold text-blue-100">
              <BadgeCheck size={17} aria-hidden="true" />
              A better way to buy your next car
            </p>
            <h1 className="mt-7 max-w-2xl text-4xl font-black leading-[1.08] tracking-tight sm:text-6xl">
              Find a car that feels like{" "}
              <span className="text-blue-300">your kind of drive.</span>
            </h1>
            <p className="mt-6 max-w-xl text-lg leading-relaxed text-blue-100/85">
              Explore a carefully selected collection, book securely online, and
              take the next step with confidence.
            </p>
            <form
              className="mt-9 flex max-w-xl flex-col gap-2 rounded-2xl bg-white p-2 sm:flex-row"
              onSubmit={submitSearch}
              role="search"
            >
              <label className="sr-only" htmlFor="home-car-search">
                Search cars
              </label>
              <div className="flex min-h-12 flex-1 items-center gap-3 px-3 text-slate-400">
                <Search size={19} aria-hidden="true" />
                <input
                  className="w-full bg-transparent text-slate-900 outline-none placeholder:text-slate-400"
                  id="home-car-search"
                  onChange={(event) => setSearch(event.target.value)}
                  placeholder="Try Toyota, SUV, or a model"
                  value={search}
                />
              </div>
              <button className="button-primary sm:px-6" type="submit">
                Find a car
              </button>
            </form>
            <Link
              className="mt-6 inline-flex items-center gap-2 text-sm font-bold text-white hover:text-blue-200"
              to="/cars"
            >
              Browse all cars <ArrowRight size={16} aria-hidden="true" />
            </Link>
          </div>
          <div className="relative hidden min-h-[360px] items-center justify-center lg:flex">
            <div className="absolute inset-8 rotate-[-5deg] rounded-[3rem] bg-gradient-to-br from-blue-400/30 to-cyan-200/5" />
            <div className="relative w-full max-w-lg rounded-[2.5rem] border border-white/15 bg-white/10 p-8 shadow-2xl backdrop-blur-sm">
              <div className="flex items-center justify-between">
                <span className="rounded-full bg-emerald-300/15 px-3 py-1 text-xs font-bold uppercase tracking-wider text-emerald-200">
                  Your journey starts here
                </span>
                <span className="size-2 rounded-full bg-emerald-300" />
              </div>
              <div className="my-12 text-center text-8xl" aria-hidden="true">
                🚙
              </div>
              <div className="grid grid-cols-3 gap-3 border-t border-white/15 pt-5 text-center">
                <div>
                  <p className="text-xl font-black">Up to 15%</p>
                  <p className="mt-1 text-xs text-blue-100">online advance</p>
                </div>
                <div className="border-x border-white/15">
                  <p className="text-xl font-black">Secure</p>
                  <p className="mt-1 text-xs text-blue-100">online checkout</p>
                </div>
                <div>
                  <p className="text-xl font-black">Local</p>
                  <p className="mt-1 text-xs text-blue-100">showroom support</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="mx-auto grid max-w-7xl gap-4 px-4 py-8 sm:grid-cols-3 sm:px-6 lg:px-8">
        <div className="flex items-center gap-4 rounded-2xl border border-slate-200 bg-white p-5">
          <span className="grid size-11 shrink-0 place-items-center rounded-xl bg-blue-50 text-blue-800">
            <ShieldCheck aria-hidden="true" />
          </span>
          <div>
            <h2 className="font-bold">Secure booking</h2>
            <p className="mt-1 text-sm text-slate-500">Payments are verified by the gateway.</p>
          </div>
        </div>
        <div className="flex items-center gap-4 rounded-2xl border border-slate-200 bg-white p-5">
          <span className="grid size-11 shrink-0 place-items-center rounded-xl bg-emerald-50 text-emerald-700">
            <WalletCards aria-hidden="true" />
          </span>
          <div>
            <h2 className="font-bold">Clear payment split</h2>
            <p className="mt-1 text-sm text-slate-500">Online advance, remaining balance at the showroom.</p>
          </div>
        </div>
        <div className="flex items-center gap-4 rounded-2xl border border-slate-200 bg-white p-5">
          <span className="grid size-11 shrink-0 place-items-center rounded-xl bg-amber-50 text-amber-700">
            <BadgeCheck aria-hidden="true" />
          </span>
          <div>
            <h2 className="font-bold">A guided experience</h2>
            <p className="mt-1 text-sm text-slate-500">Request a test drive and get personal help.</p>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="mb-7 flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="text-sm font-bold uppercase tracking-[0.16em] text-blue-700">
              Handpicked for you
            </p>
            <h2 className="mt-2 text-3xl font-black tracking-tight">Featured cars</h2>
          </div>
          <Link className="button-secondary" to="/cars">
            View collection <ArrowRight size={16} aria-hidden="true" />
          </Link>
        </div>
        {featured.isPending ? (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {Array.from({ length: 3 }, (_, index) => (
              <SkeletonCard key={index} />
            ))}
          </div>
        ) : featured.isError ? (
          <ErrorState
            message="Featured cars are temporarily unavailable."
            onRetry={() => void featured.refetch()}
          />
        ) : featured.data.results.length ? (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {featured.data.results.slice(0, 3).map((car) => (
              <CarCard car={car} key={car.id} />
            ))}
          </div>
        ) : (
          <EmptyState
            title="New arrivals are on the way"
            message="Explore the full collection to find a car that suits you."
          />
        )}
      </section>

      <section className="mx-auto max-w-7xl px-4 pb-14 sm:px-6 lg:px-8">
        <div className="mb-6">
          <p className="text-sm font-bold uppercase tracking-[0.16em] text-blue-700">
            Explore the collection
          </p>
          <h2 className="mt-2 text-2xl font-black">Browse by brand</h2>
        </div>
        {brands.isError ? (
          <p className="text-sm text-red-700" role="alert">
            Car brands could not be loaded. Please try again later.
          </p>
        ) : brands.isPending ? (
          <p className="text-sm text-slate-500" role="status">
            Loading brands…
          </p>
        ) : brands.data.results.length ? (
          <div className="flex flex-wrap gap-3">
            {brands.data.results.map((brand) => (
              <Link
                className="inline-flex min-h-12 items-center gap-3 rounded-2xl border border-slate-200 bg-white px-4 py-2 font-bold text-slate-700 transition hover:border-blue-300 hover:text-blue-800"
                key={brand.id}
                to={`/cars?brand=${brand.id}`}
              >
                {brand.logo && (
                  <img
                    alt=""
                    className="size-7 rounded-lg object-contain"
                    loading="lazy"
                    src={brand.logo}
                  />
                )}
                {brand.name}
              </Link>
            ))}
          </div>
        ) : (
          <p className="text-sm text-slate-500">New brands are being added.</p>
        )}
      </section>
    </>
  );
}
