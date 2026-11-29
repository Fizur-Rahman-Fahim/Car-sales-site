import { Heart, Trash2 } from "lucide-react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Helmet } from "react-helmet-async";
import { Link } from "react-router-dom";
import toast from "react-hot-toast";

import { getApiErrorMessage } from "../api/client";
import { getWishlist, removeFromWishlist } from "../api/commerce";
import {
  EmptyState,
  ErrorState,
  LoadingPage,
} from "../components/PageStates";
import { StatusBadge } from "../components/StatusBadge";
import { formatCurrency } from "../lib/format";

export default function WishlistPage() {
  const queryClient = useQueryClient();
  const wishlist = useQuery({
    queryKey: ["wishlist"],
    queryFn: getWishlist,
  });
  const remove = useMutation({
    mutationFn: (carId: string) => removeFromWishlist(carId),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["wishlist"] });
      toast.success("Car removed from your wishlist.");
    },
    onError: (error) => toast.error(getApiErrorMessage(error)),
  });

  if (wishlist.isPending) return <LoadingPage label="Loading your wishlist" />;
  if (wishlist.isError) {
    return (
      <ErrorState
        message="Your wishlist could not be loaded."
        onRetry={() => void wishlist.refetch()}
      />
    );
  }

  return (
    <>
      <Helmet>
        <title>Wishlist | CarVault</title>
      </Helmet>
      <section className="mx-auto max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="flex items-center gap-3">
          <span className="grid size-12 place-items-center rounded-2xl bg-rose-50 text-rose-600">
            <Heart aria-hidden="true" fill="currentColor" />
          </span>
          <div>
            <h1 className="text-3xl font-black">Your wishlist</h1>
            <p className="mt-1 text-slate-600">Cars you’ve saved for later.</p>
          </div>
        </div>
        <div className="mt-8">
          {wishlist.data.results.length === 0 ? (
            <EmptyState
              title="Your wishlist is empty"
              message="Save a car from its details page to keep it close at hand."
            />
          ) : (
            <div className="space-y-4">
              {wishlist.data.results.map((item) => (
                <article
                  className="flex flex-col gap-5 rounded-3xl border border-slate-200 bg-white p-4 shadow-sm sm:flex-row sm:items-center"
                  key={item.id}
                >
                  <Link
                    className="aspect-[16/10] w-full shrink-0 overflow-hidden rounded-2xl bg-slate-100 sm:aspect-square sm:w-36"
                    to={`/cars/${item.car_slug}`}
                  >
                    {item.car_image ? (
                      <img
                        alt={item.car_title}
                        className="size-full object-cover"
                        loading="lazy"
                        src={item.car_image}
                      />
                    ) : (
                      <div className="grid size-full place-items-center text-5xl" aria-hidden="true">
                        🚘
                      </div>
                    )}
                  </Link>
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <p className="text-sm font-bold uppercase tracking-wide text-blue-800">
                        {item.car_brand}
                      </p>
                      <StatusBadge status={item.car_status} />
                    </div>
                    <Link
                      className="mt-2 block truncate text-xl font-black text-slate-900 hover:text-blue-800"
                      to={`/cars/${item.car_slug}`}
                    >
                      {item.car_title}
                    </Link>
                    <p className="mt-2 font-bold">{formatCurrency(item.car_price)}</p>
                  </div>
                  <div className="flex gap-2 sm:flex-col">
                    <Link
                      className="button-primary flex-1"
                      to={`/cars/${item.car_slug}`}
                    >
                      View details
                    </Link>
                    <button
                      aria-label={`Remove ${item.car_title} from wishlist`}
                      className="button-secondary"
                      disabled={remove.isPending}
                      onClick={() => remove.mutate(item.car_id)}
                      type="button"
                    >
                      <Trash2 size={17} aria-hidden="true" />
                    </button>
                  </div>
                </article>
              ))}
            </div>
          )}
        </div>
        <Link className="button-secondary mt-7" to="/cars">
          Browse more cars
        </Link>
      </section>
    </>
  );
}
