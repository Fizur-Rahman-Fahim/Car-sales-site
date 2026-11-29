import { useEffect, useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarDays, CarFront, CircleCheck } from "lucide-react";
import { useForm } from "react-hook-form";
import { Helmet } from "react-helmet-async";
import { Link, useSearchParams } from "react-router-dom";
import toast from "react-hot-toast";
import { z } from "zod";

import { getApiErrorMessage, getApiFieldErrors } from "../api/client";
import { getCar, getCars } from "../api/catalog";
import {
  createTestDrive,
  getTestDrives,
  updateTestDrive,
} from "../api/commerce";
import type { Car } from "../api/types";
import { useAuth } from "../auth/AuthProvider";
import { EmptyState, ErrorState, LoadingPage } from "../components/PageStates";
import { StatusBadge } from "../components/StatusBadge";
import { formatDate } from "../lib/format";

function localDate(value: Date): string {
  const year = value.getFullYear();
  const month = String(value.getMonth() + 1).padStart(2, "0");
  const day = String(value.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

const schema = z.object({
  car_id: z.string().min(1, "Choose a car."),
  preferred_date: z
    .string()
    .min(1, "Choose a preferred date.")
    .refine((value) => value > localDate(new Date()), "Choose a future date."),
  preferred_time_slot: z
    .string()
    .trim()
    .min(2, "Enter a preferred time.")
    .max(50, "Time preference must be 50 characters or fewer."),
  phone: z
    .string()
    .regex(/^(01\d{9}|\+8801\d{9})$/, "Use a valid Bangladesh mobile number."),
  message: z.string().max(1000, "Message must be 1,000 characters or fewer."),
});

type FormValues = z.infer<typeof schema>;

export default function TestDrivesPage() {
  const [searchParams] = useSearchParams();
  const carSlug = searchParams.get("car") ?? "";
  const [confirmingId, setConfirmingId] = useState<string | null>(null);
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const availableCars = useQuery({
    queryKey: ["cars", "test-drive-options"],
    queryFn: () => getCars({ page_size: 50, ordering: "-created_at" }),
  });
  const selectedCar = useQuery({
    queryKey: ["car", carSlug],
    queryFn: () => getCar(carSlug),
    enabled: Boolean(carSlug),
  });
  const requests = useQuery({
    queryKey: ["test-drives"],
    queryFn: getTestDrives,
  });
  const form = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      car_id: "",
      preferred_date: "",
      preferred_time_slot: "",
      phone: user?.phone ?? "",
      message: "",
    },
  });
  const cars: Car[] = availableCars.data?.results ?? [];
  const choices = [
    ...cars.filter((car) => car.status === "available"),
    ...(selectedCar.data?.status === "available" &&
    !cars.some((car) => car.id === selectedCar.data?.id)
      ? [selectedCar.data]
      : []),
  ];

  useEffect(() => {
    if (selectedCar.data?.status === "available") {
      form.setValue("car_id", selectedCar.data.id);
    }
  }, [form, selectedCar.data]);

  const createRequest = useMutation({
    mutationFn: (values: FormValues) =>
      createTestDrive({
        ...values,
        preferred_time_slot: values.preferred_time_slot.trim(),
        phone: values.phone.trim(),
        message: values.message.trim(),
      }),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["test-drives"] });
      toast.success("Test-drive request submitted.");
      form.reset({
        car_id: "",
        preferred_date: "",
        preferred_time_slot: "",
        phone: user?.phone ?? "",
        message: "",
      });
    },
    onError: (error) => {
      const fieldErrors = getApiFieldErrors(error);
      for (const field of [
        "car_id",
        "preferred_date",
        "preferred_time_slot",
        "phone",
        "message",
      ] as const) {
        if (fieldErrors[field]) {
          form.setError(field, { message: fieldErrors[field] });
        }
      }
      toast.error(getApiErrorMessage(error));
    },
  });
  const cancelRequest = useMutation({
    mutationFn: (requestId: string) => updateTestDrive(requestId, "cancelled"),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["test-drives"] });
      toast.success("Test-drive request cancelled.");
      setConfirmingId(null);
    },
    onError: (error) => toast.error(getApiErrorMessage(error)),
  });

  if (requests.isPending || availableCars.isPending) {
    return <LoadingPage label="Loading test-drive requests" />;
  }
  if (requests.isError || availableCars.isError) {
    return (
      <ErrorState
        message="Test-drive information could not be loaded."
        onRetry={() => {
          void requests.refetch();
          void availableCars.refetch();
        }}
      />
    );
  }

  const today = localDate(new Date());
  const tomorrow = new Date();
  tomorrow.setDate(tomorrow.getDate() + 1);
  const minimumDate = localDate(tomorrow);

  return (
    <>
      <Helmet>
        <title>Test drives | CarVault</title>
      </Helmet>
      <section className="mx-auto max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
        <p className="text-sm font-bold uppercase tracking-[0.16em] text-blue-700">
          Experience it before you decide
        </p>
        <h1 className="mt-2 text-3xl font-black">Test drives</h1>
        <p className="mt-2 max-w-2xl text-slate-600">
          Request a time that works for you. Our team will confirm your appointment.
        </p>

        <div className="mt-8 grid items-start gap-7 lg:grid-cols-[0.9fr_1.1fr]">
          <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
            <div className="flex items-center gap-3">
              <span className="grid size-10 place-items-center rounded-xl bg-blue-50 text-blue-800">
                <CalendarDays size={19} aria-hidden="true" />
              </span>
              <h2 className="text-xl font-black">Request a test drive</h2>
            </div>
            {selectedCar.isError && (
              <p className="mt-4 rounded-xl bg-amber-50 p-3 text-sm text-amber-900" role="alert">
                The selected car could not be found. Choose an available car below.
              </p>
            )}
            <form
              className="mt-6 space-y-4"
              onSubmit={form.handleSubmit((values) => createRequest.mutate(values))}
              noValidate
            >
              <div>
                <label className="form-label" htmlFor="car_id">
                  Car
                </label>
                <select
                  className="form-control"
                  id="car_id"
                  aria-invalid={Boolean(form.formState.errors.car_id)}
                  {...form.register("car_id")}
                >
                  <option value="">Select an available car</option>
                  {choices.map((car) => (
                    <option key={car.id} value={car.id}>
                      {car.brand_name} · {car.title} ({car.model_year})
                    </option>
                  ))}
                </select>
                {form.formState.errors.car_id && (
                  <p className="form-error">{form.formState.errors.car_id.message}</p>
                )}
                {choices.length === 0 && (
                  <p className="mt-2 text-sm text-slate-500">
                    No available cars can be requested right now.{" "}
                    <Link className="font-semibold text-blue-800 underline" to="/cars">
                      Browse the collection
                    </Link>
                  </p>
                )}
              </div>
              <div>
                <label className="form-label" htmlFor="preferred_date">
                  Preferred date
                </label>
                <input
                  className="form-control"
                  id="preferred_date"
                  min={minimumDate}
                  type="date"
                  aria-invalid={Boolean(form.formState.errors.preferred_date)}
                  {...form.register("preferred_date")}
                />
                {form.formState.errors.preferred_date && (
                  <p className="form-error">
                    {form.formState.errors.preferred_date.message}
                  </p>
                )}
              </div>
              <div>
                <label className="form-label" htmlFor="preferred_time_slot">
                  Preferred time
                </label>
                <input
                  className="form-control"
                  id="preferred_time_slot"
                  placeholder="For example, 10:00 AM–12:00 PM"
                  aria-invalid={Boolean(form.formState.errors.preferred_time_slot)}
                  {...form.register("preferred_time_slot")}
                />
                {form.formState.errors.preferred_time_slot && (
                  <p className="form-error">
                    {form.formState.errors.preferred_time_slot.message}
                  </p>
                )}
              </div>
              <div>
                <label className="form-label" htmlFor="phone">
                  Contact mobile
                </label>
                <input
                  autoComplete="tel"
                  className="form-control"
                  id="phone"
                  aria-invalid={Boolean(form.formState.errors.phone)}
                  {...form.register("phone")}
                />
                {form.formState.errors.phone && (
                  <p className="form-error">{form.formState.errors.phone.message}</p>
                )}
              </div>
              <div>
                <label className="form-label" htmlFor="message">
                  Note <span className="font-normal text-slate-400">(optional)</span>
                </label>
                <textarea
                  className="form-control min-h-24 resize-y"
                  id="message"
                  maxLength={1000}
                  {...form.register("message")}
                />
                {form.formState.errors.message && (
                  <p className="form-error">{form.formState.errors.message.message}</p>
                )}
              </div>
              <p className="text-xs text-slate-500">Today is {formatDate(today)}. Requests must be for a future date.</p>
              <button
                className="button-primary w-full"
                disabled={createRequest.isPending || choices.length === 0}
                type="submit"
              >
                {createRequest.isPending ? "Submitting…" : "Submit request"}
              </button>
            </form>
          </section>

          <section>
            <h2 className="text-xl font-black">Your requests</h2>
            <p className="mt-1 text-sm text-slate-500">
              The dealership will update your request status here.
            </p>
            <div className="mt-5 space-y-4">
              {requests.data.results.length === 0 ? (
                <EmptyState
                  title="No test-drive requests yet"
                  message="Your submitted requests and appointment updates will appear here."
                />
              ) : (
                requests.data.results.map((request) => (
                  <article
                    className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm"
                    key={request.id}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <StatusBadge status={request.status} />
                      <span className="text-sm text-slate-500">
                        {formatDate(request.preferred_date)}
                      </span>
                    </div>
                    <Link
                      className="mt-3 flex items-center gap-2 font-black text-slate-900 hover:text-blue-800"
                      to={`/cars/${request.car_slug}`}
                    >
                      <CarFront size={18} aria-hidden="true" />
                      {request.car_brand} · {request.car_title}
                    </Link>
                    <p className="mt-2 text-sm text-slate-600">
                      Preferred time: {request.preferred_time_slot}
                    </p>
                    {request.message && (
                      <p className="mt-2 text-sm text-slate-500">{request.message}</p>
                    )}
                    {["pending", "approved"].includes(request.status) && (
                      <div className="mt-4 border-t border-slate-100 pt-4">
                        {confirmingId === request.id ? (
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="mr-auto text-sm text-slate-600">
                              Cancel this request?
                            </span>
                            <button
                              className="button-primary"
                              disabled={cancelRequest.isPending}
                              onClick={() => cancelRequest.mutate(request.id)}
                              type="button"
                            >
                              Confirm
                            </button>
                            <button
                              className="button-secondary"
                              onClick={() => setConfirmingId(null)}
                              type="button"
                            >
                              Keep request
                            </button>
                          </div>
                        ) : (
                          <button
                            className="button-secondary"
                            onClick={() => setConfirmingId(request.id)}
                            type="button"
                          >
                            Cancel request
                          </button>
                        )}
                      </div>
                    )}
                    {request.status === "completed" && (
                      <p className="mt-4 flex items-center gap-2 border-t border-slate-100 pt-4 text-sm font-semibold text-emerald-800">
                        <CircleCheck size={17} aria-hidden="true" />
                        Test drive completed
                      </p>
                    )}
                  </article>
                ))
              )}
            </div>
          </section>
        </div>
      </section>
    </>
  );
}
