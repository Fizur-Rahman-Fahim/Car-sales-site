import { api } from "./client";
import type {
  Booking,
  Paginated,
  PaymentInitiated,
  TestDriveRequest,
  WishlistItem,
} from "./types";

export async function createBooking(carId: string): Promise<Booking> {
  const response = await api.post<Booking>("/bookings/", { car_id: carId });
  return response.data;
}

export async function getBookings(): Promise<Paginated<Booking>> {
  const response = await api.get<Paginated<Booking>>("/bookings/");
  return response.data;
}

export async function getBooking(id: string): Promise<Booking> {
  const response = await api.get<Booking>(`/bookings/${id}/`);
  return response.data;
}

export async function cancelBooking(id: string, reason: string): Promise<Booking> {
  const response = await api.post<Booking>(`/bookings/${id}/cancel/`, { reason });
  return response.data;
}

export async function downloadInvoice(id: string): Promise<Blob> {
  const response = await api.get<Blob>(`/bookings/${id}/invoice/`, {
    responseType: "blob",
  });
  return response.data;
}

export async function initiatePayment(bookingId: string): Promise<PaymentInitiated> {
  const response = await api.post<PaymentInitiated>("/payments/initiate/", {
    booking_id: bookingId,
  });
  return response.data;
}

export async function getWishlist(): Promise<Paginated<WishlistItem>> {
  const response = await api.get<Paginated<WishlistItem>>("/wishlist/");
  return response.data;
}

export async function addToWishlist(carId: string): Promise<WishlistItem> {
  const response = await api.post<WishlistItem>("/wishlist/", { car_id: carId });
  return response.data;
}

export async function removeFromWishlist(carId: string): Promise<void> {
  await api.delete(`/wishlist/${carId}/`);
}

export async function getTestDrives(): Promise<Paginated<TestDriveRequest>> {
  const response =
    await api.get<Paginated<TestDriveRequest>>("/test-drives/");
  return response.data;
}

export async function createTestDrive(input: {
  car_id: string;
  preferred_date: string;
  preferred_time_slot: string;
  phone: string;
  message: string;
}): Promise<TestDriveRequest> {
  const response = await api.post<TestDriveRequest>("/test-drives/", input);
  return response.data;
}

export async function updateTestDrive(
  id: string,
  status: "cancelled",
): Promise<TestDriveRequest> {
  const response = await api.patch<TestDriveRequest>(`/test-drives/${id}/`, {
    status,
  });
  return response.data;
}
