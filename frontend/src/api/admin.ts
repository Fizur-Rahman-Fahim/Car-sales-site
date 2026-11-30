import { api } from "./client";
import type {
  AdminPayment,
  AdminUser,
  Booking,
  Brand,
  Car,
  Category,
  DashboardStats,
  Feature,
  Paginated,
  TestDriveRequest,
} from "./types";

export interface AdminListFilters {
  page?: number;
  page_size?: number;
  search?: string;
}

export interface AdminBookingFilters extends AdminListFilters {
  status?: Booking["status"];
}

export interface AdminPaymentFilters extends AdminListFilters {
  status?: AdminPayment["status"];
}

export interface AdminTestDriveFilters extends AdminListFilters {
  status?: TestDriveRequest["status"];
}

export type CarInput = Omit<
  Car,
  | "id"
  | "slug"
  | "brand_name"
  | "category_name"
  | "images"
  | "created_by"
  | "created_at"
  | "updated_at"
>;

export async function getDashboardStats(): Promise<DashboardStats> {
  const response = await api.get<DashboardStats>("/admin/dashboard/stats/");
  return response.data;
}

export async function getAdminUsers(
  filters: AdminListFilters = {},
): Promise<Paginated<AdminUser>> {
  const response = await api.get<Paginated<AdminUser>>("/admin/users/", {
    params: filters,
  });
  return response.data;
}

export async function updateAdminUser(
  id: string,
  changes: Partial<Pick<AdminUser, "role" | "is_active">>,
): Promise<AdminUser> {
  const response = await api.patch<AdminUser>(`/admin/users/${id}/`, changes);
  return response.data;
}

export async function getAdminCars(
  filters: AdminListFilters & { status?: Car["status"] } = {},
): Promise<Paginated<Car>> {
  const response = await api.get<Paginated<Car>>("/cars/", {
    params: filters,
  });
  return response.data;
}

export async function createCar(input: CarInput): Promise<Car> {
  const response = await api.post<Car>("/cars/", input);
  return response.data;
}

export async function updateCar(
  slug: string,
  input: Partial<CarInput>,
): Promise<Car> {
  const response = await api.patch<Car>(
    `/cars/${encodeURIComponent(slug)}/`,
    input,
  );
  return response.data;
}

export async function deleteCar(slug: string): Promise<void> {
  await api.delete(`/cars/${encodeURIComponent(slug)}/`);
}

export async function uploadCarImage(
  slug: string,
  file: File,
  values: { alt_text: string; is_primary: boolean; position: number },
): Promise<Car["images"][number]> {
  const form = new FormData();
  form.append("image", file);
  form.append("alt_text", values.alt_text);
  form.append("is_primary", String(values.is_primary));
  form.append("position", String(values.position));
  const response = await api.post<Car["images"][number]>(
    `/cars/${encodeURIComponent(slug)}/images/`,
    form,
  );
  return response.data;
}

export async function deleteCarImage(
  slug: string,
  imageId: number,
): Promise<void> {
  await api.delete(
    `/cars/${encodeURIComponent(slug)}/images/${imageId}/`,
  );
}

export async function getAdminBookings(
  filters: AdminBookingFilters = {},
): Promise<Paginated<Booking>> {
  const response = await api.get<Paginated<Booking>>("/bookings/", {
    params: filters,
  });
  return response.data;
}

export async function completeBooking(id: string): Promise<Booking> {
  const response = await api.post<Booking>(`/bookings/${id}/complete/`);
  return response.data;
}

export async function cancelAdminBooking(
  id: string,
  reason: string,
): Promise<Booking> {
  const response = await api.post<Booking>(`/bookings/${id}/cancel/`, { reason });
  return response.data;
}

export async function getAdminPayments(
  filters: AdminPaymentFilters = {},
): Promise<Paginated<AdminPayment>> {
  const response = await api.get<Paginated<AdminPayment>>("/admin/payments/", {
    params: filters,
  });
  return response.data;
}

export async function refundPayment(
  id: string,
  values: { amount: string; remarks: string },
): Promise<AdminPayment> {
  const response = await api.post<AdminPayment>(
    `/admin/payments/${id}/refund/`,
    values,
  );
  return response.data;
}

export async function getAdminTestDrives(
  filters: AdminTestDriveFilters = {},
): Promise<Paginated<TestDriveRequest>> {
  const response = await api.get<Paginated<TestDriveRequest>>("/test-drives/", {
    params: filters,
  });
  return response.data;
}

export async function updateAdminTestDrive(
  id: string,
  values: {
    status: "approved" | "rejected" | "completed";
    admin_note?: string;
  },
): Promise<TestDriveRequest> {
  const response = await api.patch<TestDriveRequest>(
    `/test-drives/${id}/`,
    values,
  );
  return response.data;
}

export async function getCarFormOptions(): Promise<{
  brands: Paginated<Brand>;
  categories: Paginated<Category>;
  features: Paginated<Feature>;
}> {
  const [brands, categories, features] = await Promise.all([
    api.get<Paginated<Brand>>("/brands/", { params: { page_size: 50 } }),
    api.get<Paginated<Category>>("/categories/", { params: { page_size: 50 } }),
    api.get<Paginated<Feature>>("/features/", { params: { page_size: 50 } }),
  ]);
  return {
    brands: brands.data,
    categories: categories.data,
    features: features.data,
  };
}
