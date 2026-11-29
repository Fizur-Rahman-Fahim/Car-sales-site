import { useState } from "react";
import { ArrowLeft, CalendarDays, Check, Heart, ShieldCheck } from "lucide-react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Helmet } from "react-helmet-async";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import toast from "react-hot-toast";

import { getApiErrorMessage } from "../api/client";
import { getCar, getFeatures } from "../api/catalog";
import {
  addToWishlist,
  createBooking,
  getWishlist,
  removeFromWishlist,
} from "../api/commerce";
import { useAuth } from "../auth/AuthProvider";
import { ErrorState, LoadingPage } from "../components/PageStates";
import { formatCurrency } from "../lib/format";

export default function CarDetailPage() {
  const { slug = "" } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
  const queryClient = useQueryClient();
  const { user } = useAuth();
  const [activeImage, setActiveImage] = useState(0);
  const carQuery = useQuery({
    queryKey: ["car", slug],
    queryFn: () => getCar(slug),
    enabled: Boolean(slug),
  });
  const features = useQuery({
    queryKey: ["features"],
    queryFn: getFeatures,
    enabled: Boolean(carQuery.data?.features.length),
  });
  const wishlist = useQuery({
    queryKey: ["wishlist"],
    queryFn: getWishlist,
    enabled: user?.role === "customer",
  });
  const car = carQuery.data;
  const isWishlisted = Boolean(
    car && wishlist.data?.results.some((item) => item.car_id === car.id),
  );

  const booking = useMutation({
    mutationFn: (carId: string) => createBooking(carId),
    onSuccess: async (created) => {
      await queryClient.invalidateQueries({ queryKey: ["cars"] });
      await queryClient.invalidateQueries({ queryKey: ["bookings"] });
      toast.success("Booking created. Complete payment to secure this car.");
      navigate(`/bookings/${created.id}`);
    },
    onError: (error) => toast.error(getApiErrorMessage(error)),
  });
  const wishlistMutation = useMutation({
    mutationFn: async () => {
      if (!car) return;
      if (isWishlisted) await removeFromWishlist(car.id);
      else await addToWishlist(car.id);
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["wishlist"] });
      toast.success(isWishlisted ? "Removed from wishlist." : "Saved to wishlist.");
    },
    onError: (error) => toast.error(getApiErrorMessage(error)),
  });

  if (carQuery.isPending) return <LoadingPage label="Loading car details" />;
  if (carQuery.isError || !car) {
    return (
      <ErrorState
        title="Car details unavailable"
        message="This car may no longer be listed. Browse the collection to see available cars."
        onRetry={() => void carQuery.refetch()}
      />
    );
  }

  const images = car.images.length ? car.images : [];
  const selectedImage = images[activeImage]?.image;

  const requireCustomer = () => {
    if (!user) {
      navigate("/login", {
        state: { from: { pathname: location.pathname } },
      });
      return false;
    }
    if (user.role !== "customer") {
      toast.error("Only customer accounts can book or save cars.");
      return false;
    }
    return true;
  };

  const startBooking = () => {
    if (!requireCustomer()) return;
    if (!user?.is_verified) {
      toast.error("Verify your email before creating a booking.");
      return;
    }
    booking.mutate(car.id);
  };

  const toggleWishlist = () => {
    if (requireCustomer()) wishlistMutation.mutate();
  };

  return (
    <>
      <Helmet>
        <title>{car.title} | CarVault</title>
        <meta name="description" content={`${car.model_year} ${car.brand_name} ${car.title} details and booking.`} />
      </Helmet>
      <div className="mx-auto max-w-7xl px-4 py-7 sm:px-6 lg:px-8">
        <Link
          className="inline-flex items-center gap-2 text-sm font-semibold text-slate-600 hover:text-blue-800"
          to="/cars"
        >
          <ArrowLeft size={16} aria-hidden="true" /> Browse cars
        </Link>
        <div className="mt-6 grid gap-8 lg:grid-cols-[1.15fr_0.85fr]">
          <div>
            <div className="relative aspect-[16/11] overflow-hidden rounded-[2rem] bg-slate-100">
              {selectedImage ? (
                <img
                  alt={images[activeImage]?.alt_text || car.title}
                  className="size-full object-cover"
                  src={selectedImage}
                />
              ) : (
                <div className="grid size-full place-items-center bg-gradient-to-br from-slate-200 to-blue-100 text-8xl" aria-hidden="true">
                  🚘
                </div>
              )}
              {car.status !== "available" && (
                <span className="absolute left-5 top-5 rounded-full bg-slate-950/85 px-4 py-2 text-sm font-bold capitalize text-white">
                  {car.status}
                </span>
              )}
            </div>
            {images.length > 1 && (
              <div className="mt-3 grid grid-cols-4 gap-3 sm:grid-cols-6">
                {images.map((image, index) => (
                  <button
                    aria-label={`View image ${index + 1}`}
                    aria-pressed={activeImage === index}
                    className={`aspect-[4/3] overflow-hidden rounded-xl border-2 ${
                      activeImage === index ? "border-blue-700" : "border-transparent"
                    }`}
                    key={image.id}
                    onClick={() => setActiveImage(index)}
                    type="button"
                  >
                    <img
                      alt=""
                      className="size-full object-cover"
                      src={image.image}
                    />
                  </button>
                ))}
              </div>
            )}
            <div className="mt-8">
              <h2 className="text-2xl font-black">About this car</h2>
              <p className="mt-4 whitespace-pre-line leading-relaxed text-slate-600">
                {car.description || "Contact our team for more information about this car."}
              </p>
              {car.features.length > 0 && (
                <div className="mt-7">
                  <h3 className="font-bold">Features</h3>
                  {features.isPending ? (
                    <p className="mt-3 text-sm text-slate-500">Loading features…</p>
                  ) : features.isError ? (
                    <p className="mt-3 text-sm text-red-700" role="alert">
                      Features could not be loaded.{" "}
                      <button
                        className="font-semibold underline"
                        onClick={() => void features.refetch()}
                        type="button"
                      >
                        Try again
                      </button>
                    </p>
                  ) : (
                    <div className="mt-3 flex flex-wrap gap-2">
                      {features.data.results
                        .filter((feature) => car.features.includes(feature.id))
                        .map((feature) => (
                          <span
                            className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-3 py-1.5 text-sm text-slate-700"
                            key={feature.id}
                          >
                            <Check size={14} aria-hidden="true" /> {feature.name}
                          </span>
                        ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>

          <aside className="h-fit rounded-[2rem] border border-slate-200 bg-white p-6 shadow-sm sm:p-8 lg:sticky lg:top-28">
            <p className="text-sm font-bold uppercase tracking-[0.16em] text-blue-700">
              {car.brand_name} · {car.category_name}
            </p>
            <h1 className="mt-3 text-3xl font-black leading-tight">{car.title}</h1>
            <p className="mt-4 text-3xl font-black text-blue-900">
              {formatCurrency(car.price)}
            </p>
            <div className="mt-6 grid grid-cols-2 gap-3">
              {[
                ["Year", String(car.model_year)],
                ["Condition", car.condition],
                ["Fuel", car.fuel_type],
                ["Transmission", car.transmission],
                ["Mileage", `${car.mileage_km.toLocaleString("en-BD")} km`],
                ["Engine", car.engine_cc ? `${car.engine_cc} cc` : "—"],
                ["Color", car.color || "—"],
              ].map(([label, value]) => (
                <div className="rounded-xl bg-slate-50 p-3" key={label}>
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    {label}
                  </p>
                  <p className="mt-1 font-bold capitalize text-slate-800">{value}</p>
                </div>
              ))}
            </div>
            <div className="mt-6 rounded-2xl bg-blue-50 p-4">
              <div className="flex gap-3">
                <ShieldCheck className="mt-0.5 shrink-0 text-blue-800" size={19} aria-hidden="true" />
                <div>
                  <p className="font-bold text-blue-950">Simple, secure booking</p>
                  <p className="mt-1 text-sm leading-relaxed text-blue-900/80">
                    An online advance of up to 15% is paid first. The remaining
                    balance is settled at the showroom. Exact amounts are confirmed
                    by the server before payment.
                  </p>
                </div>
              </div>
            </div>
            <div className="mt-6 grid gap-3">
              <button
                className="button-primary w-full"
                disabled={car.status !== "available" || booking.isPending}
                onClick={startBooking}
                type="button"
              >
                {booking.isPending ? "Creating booking…" : "Book this car"}
              </button>
              <Link
                className="button-secondary w-full"
                to={`/test-drives?car=${encodeURIComponent(car.slug)}`}
              >
                <CalendarDays size={17} aria-hidden="true" /> Request a test drive
              </Link>
              <button
                className="button-secondary w-full"
                disabled={wishlistMutation.isPending}
                onClick={toggleWishlist}
                type="button"
              >
                <Heart
                  size={17}
                  fill={isWishlisted ? "currentColor" : "none"}
                  className={isWishlisted ? "text-rose-600" : ""}
                  aria-hidden="true"
                />
                {isWishlisted ? "Remove from wishlist" : "Save to wishlist"}
              </button>
            </div>
            {car.status !== "available" && (
              <p className="mt-3 text-center text-sm text-slate-500">
                This car is not currently available to book.
              </p>
            )}
          </aside>
        </div>
      </div>
    </>
  );
}
