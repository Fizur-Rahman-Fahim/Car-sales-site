import { ArrowUpRight, Gauge, Heart } from "lucide-react";
import { Link } from "react-router-dom";

import type { Car } from "../api/types";
import { formatCurrency } from "../lib/format";

export function CarCard({
  car,
  onWishlist,
  wishlisted = false,
}: {
  car: Car;
  onWishlist?: (car: Car) => void;
  wishlisted?: boolean;
}) {
  const image =
    car.images.find((item) => item.is_primary)?.image ?? car.images[0]?.image;

  return (
    <article className="group overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm transition hover:-translate-y-1 hover:shadow-xl">
      <div className="relative aspect-[16/10] overflow-hidden bg-slate-100">
        {image ? (
          <img
            src={image}
            alt={car.images.find((item) => item.image === image)?.alt_text || car.title}
            loading="lazy"
            className="size-full object-cover transition duration-500 group-hover:scale-105"
          />
        ) : (
          <div className="grid size-full place-items-center bg-gradient-to-br from-slate-200 to-blue-100 text-6xl">
            🚘
          </div>
        )}
        <span className="absolute left-4 top-4 rounded-full bg-white/90 px-3 py-1 text-xs font-bold uppercase tracking-wide text-slate-700">
          {car.condition}
        </span>
        {onWishlist && (
          <button
            type="button"
            aria-label={wishlisted ? "Remove from wishlist" : "Add to wishlist"}
            aria-pressed={wishlisted}
            onClick={() => onWishlist(car)}
            className="absolute right-4 top-4 grid size-10 place-items-center rounded-full bg-white text-slate-700 shadow transition hover:text-rose-600"
          >
            <Heart
              size={18}
              fill={wishlisted ? "currentColor" : "none"}
              className={wishlisted ? "text-rose-600" : ""}
            />
          </button>
        )}
        {car.status !== "available" && (
          <span className="absolute bottom-4 left-4 rounded-full bg-slate-950/80 px-3 py-1 text-xs font-bold capitalize text-white">
            {car.status}
          </span>
        )}
      </div>
      <div className="p-5">
        <p className="text-xs font-bold uppercase tracking-[0.16em] text-blue-700">
          {car.brand_name} · {car.model_year}
        </p>
        <h3 className="mt-2 truncate text-lg font-extrabold text-slate-900">
          {car.title}
        </h3>
        <div className="mt-4 flex items-center justify-between gap-3">
          <p className="text-xl font-black text-slate-900">
            {formatCurrency(car.price)}
          </p>
          <span className="flex items-center gap-1 text-xs text-slate-500">
            <Gauge size={14} aria-hidden="true" />
            {car.mileage_km.toLocaleString("en-BD")} km
          </span>
        </div>
        <div className="mt-5 flex items-center justify-between border-t border-slate-100 pt-4 text-sm">
          <span className="text-slate-500">
            {car.transmission} · {car.fuel_type}
          </span>
          <Link
            to={`/cars/${car.slug}`}
            className="inline-flex items-center gap-1 font-bold text-blue-800"
          >
            Details <ArrowUpRight size={15} aria-hidden="true" />
          </Link>
        </div>
      </div>
    </article>
  );
}
