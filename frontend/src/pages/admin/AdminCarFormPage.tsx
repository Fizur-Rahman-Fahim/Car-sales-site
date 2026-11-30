import { useEffect, useState, type ChangeEvent } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Helmet } from "react-helmet-async";
import { Link, useNavigate, useParams } from "react-router-dom";
import toast from "react-hot-toast";
import { z } from "zod";

import {
  createCar,
  deleteCarImage,
  getCarFormOptions,
  updateCar,
  uploadCarImage,
  type CarInput,
} from "../../api/admin";
import { getCar } from "../../api/catalog";
import { getApiErrorMessage, getApiFieldErrors } from "../../api/client";
import type { Car } from "../../api/types";
import { ErrorState, LoadingPage } from "../../components/PageStates";

const schema = z.object({
  brand: z.number().int().positive("Choose a make."),
  category: z.number().int().positive("Choose a body type."),
  title: z.string().trim().min(2).max(200),
  model_year: z.number().int().min(1990).max(new Date().getFullYear() + 1),
  price: z
    .string()
    .trim()
    .regex(/^\d+(?:\.\d{1,2})?$/, "Enter a valid BDT price.")
    .refine((value) => Number(value) > 0, "Price must be greater than zero."),
  fuel_type: z.enum(["petrol", "diesel", "octane", "hybrid", "electric", "cng"]),
  transmission: z.enum(["manual", "automatic"]),
  mileage_km: z.number().int().min(0),
  engine_cc: z.string().regex(/^\d*$/, "Enter a whole number for engine size."),
  color: z.string().trim().min(1).max(40),
  condition: z.enum(["new", "used"]),
  description: z.string().trim().min(1),
  features: z.array(z.number().int().positive()),
  status: z.enum(["available", "booked", "sold", "hidden"]),
  is_featured: z.boolean(),
});

type FormValues = z.infer<typeof schema>;

const allowedTypes = new Set(["image/jpeg", "image/png", "image/webp"]);
const maxImageBytes = 3 * 1024 * 1024;

export default function AdminCarFormPage() {
  const { slug } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [imageFiles, setImageFiles] = useState<File[]>([]);
  const [saving, setSaving] = useState(false);
  const options = useQuery({
    queryKey: ["admin-car-form-options"],
    queryFn: getCarFormOptions,
  });
  const carQuery = useQuery({
    queryKey: ["car", slug],
    queryFn: () => getCar(slug ?? ""),
    enabled: Boolean(slug),
  });
  const form = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      brand: 0,
      category: 0,
      title: "",
      model_year: new Date().getFullYear(),
      price: "",
      fuel_type: "petrol",
      transmission: "automatic",
      mileage_km: 0,
      engine_cc: "",
      color: "",
      condition: "used",
      description: "",
      features: [],
      status: "available",
      is_featured: false,
    },
  });

  useEffect(() => {
    const car = carQuery.data;
    if (!car) return;
    form.reset({
      brand: car.brand,
      category: car.category,
      title: car.title,
      model_year: car.model_year,
      price: car.price,
      fuel_type: car.fuel_type,
      transmission: car.transmission,
      mileage_km: car.mileage_km,
      engine_cc: car.engine_cc ? String(car.engine_cc) : "",
      color: car.color,
      condition: car.condition,
      description: car.description,
      features: car.features,
      status: car.status,
      is_featured: car.is_featured,
    });
  }, [carQuery.data, form]);

  if (options.isPending || (slug && carQuery.isPending)) {
    return <LoadingPage label="Loading car editor" />;
  }
  if (options.isError || (slug && carQuery.isError)) {
    return (
      <ErrorState
        message="Car details or catalog options could not be loaded."
        onRetry={() => {
          void options.refetch();
          if (slug) void carQuery.refetch();
        }}
      />
    );
  }

  const car = carQuery.data;
  const existingImageCount = car?.images.length ?? 0;
  const imageLimitExceeded = existingImageCount + imageFiles.length > 5;
  const invalidFiles = imageFiles.filter(
    (file) => !allowedTypes.has(file.type) || file.size > maxImageBytes,
  );
  const imageSelectionError = imageLimitExceeded
    ? "A car can have at most 5 images."
    : invalidFiles.length
      ? "Images must be JPEG, PNG, or WebP and 3 MB or smaller."
      : "";

  const selectImages = (event: ChangeEvent<HTMLInputElement>) => {
    setImageFiles(Array.from(event.currentTarget.files ?? []));
  };

  const save = async (values: FormValues) => {
    if (imageSelectionError) {
      toast.error(imageSelectionError);
      return;
    }

    const payload: CarInput = {
      ...values,
      title: values.title.trim(),
      price: values.price.trim(),
      engine_cc: values.engine_cc ? Number(values.engine_cc) : null,
      color: values.color.trim(),
      description: values.description.trim(),
    };

    setSaving(true);
    try {
      const savedCar = car
        ? await updateCar(car.slug, payload)
        : await createCar(payload);

      for (let index = 0; index < imageFiles.length; index += 1) {
        const file = imageFiles[index];
        try {
          await uploadCarImage(savedCar.slug, file, {
            alt_text: `${savedCar.title} image ${existingImageCount + index + 1}`,
            is_primary: existingImageCount + index === 0,
            position: existingImageCount + index,
          });
        } catch (error) {
          setImageFiles(imageFiles.slice(index));
          toast.error(
            `Car details were saved, but ${file.name} could not be uploaded: ${getApiErrorMessage(error)}`,
          );
          await Promise.all([
            queryClient.invalidateQueries({ queryKey: ["car", savedCar.slug] }),
            queryClient.invalidateQueries({ queryKey: ["admin-cars"] }),
          ]);
          navigate(`/admin/cars/${encodeURIComponent(savedCar.slug)}`, {
            replace: true,
          });
          return;
        }
      }

      setImageFiles([]);
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["car", savedCar.slug] }),
        queryClient.invalidateQueries({ queryKey: ["admin-cars"] }),
        queryClient.invalidateQueries({ queryKey: ["cars"] }),
      ]);
      toast.success(car ? "Car details updated." : "Car added to inventory.");
      navigate("/admin/cars");
    } catch (error) {
      for (const [field, message] of Object.entries(getApiFieldErrors(error))) {
        if (field in schema.shape) {
          form.setError(field as keyof FormValues, { message });
        }
      }
      toast.error(getApiErrorMessage(error));
    } finally {
      setSaving(false);
    }
  };

  const removeImage = async (image: Car["images"][number]) => {
    if (!car) return;
    try {
      await deleteCarImage(car.slug, image.id);
      await queryClient.invalidateQueries({ queryKey: ["car", car.slug] });
      await queryClient.invalidateQueries({ queryKey: ["admin-cars"] });
      toast.success("Image removed.");
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  };

  return (
    <>
      <Helmet>
        <title>{car ? "Edit car" : "Add a car"} | CarVault</title>
      </Helmet>
      <div className="mx-auto max-w-4xl space-y-6">
        <header className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <Link className="text-sm font-bold text-blue-800" to="/admin/cars">
              ← Back to inventory
            </Link>
            <h2 className="mt-2 text-2xl font-black">
              {car ? "Edit vehicle" : "Add a vehicle"}
            </h2>
          </div>
        </header>

        <form
          className="space-y-6 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7"
          onSubmit={form.handleSubmit(save)}
          noValidate
        >
          <section className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="form-label" htmlFor="brand">Make</label>
              <select
                className="form-control"
                id="brand"
                {...form.register("brand", { valueAsNumber: true })}
              >
                <option value={0}>Select a make</option>
                {options.data?.brands.results.map((brand) => (
                  <option key={brand.id} value={brand.id}>{brand.name}</option>
                ))}
              </select>
              {form.formState.errors.brand && (
                <p className="form-error">{form.formState.errors.brand.message}</p>
              )}
            </div>
            <div>
              <label className="form-label" htmlFor="category">Body type</label>
              <select
                className="form-control"
                id="category"
                {...form.register("category", { valueAsNumber: true })}
              >
                <option value={0}>Select a body type</option>
                {options.data?.categories.results.map((category) => (
                  <option key={category.id} value={category.id}>{category.name}</option>
                ))}
              </select>
              {form.formState.errors.category && (
                <p className="form-error">{form.formState.errors.category.message}</p>
              )}
            </div>
            <div>
              <label className="form-label" htmlFor="title">Vehicle name</label>
              <input className="form-control" id="title" {...form.register("title")} />
              {form.formState.errors.title && (
                <p className="form-error">{form.formState.errors.title.message}</p>
              )}
            </div>
            <div>
              <label className="form-label" htmlFor="model_year">Model year</label>
              <input
                className="form-control"
                id="model_year"
                max={new Date().getFullYear() + 1}
                min="1990"
                type="number"
                {...form.register("model_year", { valueAsNumber: true })}
              />
              {form.formState.errors.model_year && (
                <p className="form-error">{form.formState.errors.model_year.message}</p>
              )}
            </div>
            <div>
              <label className="form-label" htmlFor="price">Price (BDT)</label>
              <input
                className="form-control"
                id="price"
                inputMode="decimal"
                {...form.register("price")}
              />
              {form.formState.errors.price && (
                <p className="form-error">{form.formState.errors.price.message}</p>
              )}
            </div>
            <div>
              <label className="form-label" htmlFor="status">Catalog status</label>
              <select className="form-control" id="status" {...form.register("status")}>
                {car && (car.status === "booked" || car.status === "sold") ? (
                  <option value={car.status}>
                    {car.status} (managed by bookings)
                  </option>
                ) : (
                  <>
                    <option value="available">Available</option>
                    <option value="hidden">Hidden</option>
                  </>
                )}
              </select>
              {form.formState.errors.status && (
                <p className="form-error">{form.formState.errors.status.message}</p>
              )}
            </div>
            <div>
              <label className="form-label" htmlFor="fuel_type">Fuel</label>
              <select className="form-control" id="fuel_type" {...form.register("fuel_type")}>
                {["petrol", "diesel", "octane", "hybrid", "electric", "cng"].map((item) => (
                  <option key={item} value={item}>{item.toUpperCase()}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="form-label" htmlFor="transmission">Transmission</label>
              <select
                className="form-control"
                id="transmission"
                {...form.register("transmission")}
              >
                <option value="automatic">Automatic</option>
                <option value="manual">Manual</option>
              </select>
            </div>
            <div>
              <label className="form-label" htmlFor="mileage_km">Mileage (km)</label>
              <input
                className="form-control"
                id="mileage_km"
                min="0"
                type="number"
                {...form.register("mileage_km", { valueAsNumber: true })}
              />
            </div>
            <div>
              <label className="form-label" htmlFor="engine_cc">Engine size (cc)</label>
              <input
                className="form-control"
                id="engine_cc"
                min="0"
                type="number"
                {...form.register("engine_cc")}
              />
            </div>
            <div>
              <label className="form-label" htmlFor="color">Color</label>
              <input className="form-control" id="color" {...form.register("color")} />
            </div>
            <div>
              <label className="form-label" htmlFor="condition">Condition</label>
              <select className="form-control" id="condition" {...form.register("condition")}>
                <option value="used">Used</option>
                <option value="new">New</option>
              </select>
            </div>
          </section>

          <div>
            <label className="form-label" htmlFor="description">Description</label>
            <textarea
              className="form-control min-h-32 resize-y"
              id="description"
              {...form.register("description")}
            />
            {form.formState.errors.description && (
              <p className="form-error">{form.formState.errors.description.message}</p>
            )}
          </div>

          <fieldset>
            <legend className="form-label">Features</legend>
            <select
              aria-label="Features"
              className="form-control min-h-28"
              multiple
              value={form.watch("features").map(String)}
              onChange={(event) =>
                form.setValue(
                  "features",
                  Array.from(event.currentTarget.selectedOptions, (option) =>
                    Number(option.value),
                  ),
                  { shouldDirty: true },
                )
              }
            >
              {options.data?.features.results.map((feature) => (
                <option key={feature.id} value={feature.id}>{feature.name}</option>
              ))}
            </select>
          </fieldset>

          <label className="flex items-center gap-3 text-sm font-semibold text-slate-700">
            <input type="checkbox" {...form.register("is_featured")} />
            Feature this car on the home page
          </label>

          {car && (
            <section>
              <h3 className="font-black">Current images ({car.images.length} / 5)</h3>
              <div className="mt-3 grid gap-3 sm:grid-cols-2">
                {car.images.map((image) => (
                  <article className="flex items-center gap-3 rounded-xl border p-3" key={image.id}>
                    <img
                      alt={image.alt_text || car.title}
                      className="size-20 rounded-lg object-cover"
                      loading="lazy"
                      src={image.image}
                    />
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-semibold">{image.alt_text || car.title}</p>
                      {image.is_primary && <p className="text-xs text-blue-800">Primary image</p>}
                    </div>
                    <button
                      className="button-secondary text-red-700"
                      onClick={() => void removeImage(image)}
                      type="button"
                    >
                      Remove
                    </button>
                  </article>
                ))}
              </div>
            </section>
          )}

          <div>
            <label className="form-label" htmlFor="car-images">Add images</label>
            <input
              accept="image/jpeg,image/png,image/webp"
              className="form-control"
              id="car-images"
              multiple
              onChange={selectImages}
              type="file"
            />
            <p className="mt-2 text-xs text-slate-500">
              JPEG, PNG, or WebP; up to 3 MB each and 5 images per car.
            </p>
            {imageFiles.length > 0 && (
              <p className="mt-2 text-sm text-slate-600">
                Selected: {imageFiles.map((file) => file.name).join(", ")}
              </p>
            )}
            {imageSelectionError && (
              <p className="form-error" role="alert">{imageSelectionError}</p>
            )}
          </div>

          <div className="flex flex-wrap justify-end gap-3 border-t border-slate-100 pt-5">
            <Link className="button-secondary" to="/admin/cars">Cancel</Link>
            <button
              className="button-primary"
              disabled={saving || Boolean(imageSelectionError)}
              type="submit"
            >
              {saving ? "Saving…" : car ? "Save changes" : "Create car"}
            </button>
          </div>
        </form>
      </div>
    </>
  );
}
