import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import { HelmetProvider } from "react-helmet-async";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type { Booking } from "../api/types";
import { getBooking } from "../api/commerce";
import PaymentResultPage from "./PaymentResultPage";

vi.mock("../api/commerce", () => ({
  getBooking: vi.fn(),
}));

const pendingBooking: Booking = {
  id: "booking-1",
  booking_no: "CV-2026-001",
  user_id: "user-1",
  car: "car-1",
  car_title: "Honda Civic",
  car_slug: "honda-civic",
  car_brand: "Honda",
  status: "pending_payment",
  price_snapshot: "2800000.00",
  booking_percentage: "15.00",
  booking_amount: "420000.00",
  remaining_amount: "2380000.00",
  expires_at: "2030-01-01T10:30:00Z",
  confirmed_at: null,
  cancelled_at: null,
  completed_at: null,
  cancel_reason: "",
  created_at: "2030-01-01T10:00:00Z",
  updated_at: "2030-01-01T10:00:00Z",
};

describe("PaymentResultPage", () => {
  beforeEach(() => {
    vi.mocked(getBooking).mockResolvedValue(pendingBooking);
  });

  it("uses the booking API status instead of the gateway query string", async () => {
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    render(
      <QueryClientProvider client={queryClient}>
        <HelmetProvider>
          <MemoryRouter
            initialEntries={[
              "/payment/result?status=success&booking=booking-1",
            ]}
          >
            <PaymentResultPage />
          </MemoryRouter>
        </HelmetProvider>
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Payment is being verified" })).toBeTruthy();
    });
    expect(screen.queryByRole("heading", { name: "Payment confirmed" })).toBeNull();
    expect(getBooking).toHaveBeenCalledWith("booking-1");
    queryClient.clear();
  });
});
