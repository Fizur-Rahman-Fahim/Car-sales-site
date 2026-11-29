import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import type { Car } from "../api/types";
import { CarCard } from "./CarCard";

const car: Car = {
  id: "car-1",
  slug: "honda-civic",
  brand: 1,
  brand_name: "Honda",
  category: 1,
  category_name: "Sedan",
  title: "Honda Civic",
  model_year: 2024,
  price: "2800000.00",
  fuel_type: "petrol",
  transmission: "automatic",
  mileage_km: 1200,
  engine_cc: 1500,
  color: "White",
  condition: "used",
  description: "Test car",
  features: [],
  images: [],
  status: "available",
  is_featured: false,
};

describe("CarCard", () => {
  it("links to the car detail page and displays its price", () => {
    render(
      <MemoryRouter>
        <CarCard car={car} />
      </MemoryRouter>,
    );

    expect(screen.getByRole("link", { name: /details/i }).getAttribute("href")).toBe(
      "/cars/honda-civic",
    );
    expect(screen.getByText(/2,800,000/)).toBeTruthy();
  });

  it("exposes the wishlist state and reports clicks", () => {
    const onWishlist = vi.fn();
    render(
      <MemoryRouter>
        <CarCard car={car} onWishlist={onWishlist} wishlisted />
      </MemoryRouter>,
    );

    const button = screen.getByRole("button", { name: "Remove from wishlist" });
    expect(button.getAttribute("aria-pressed")).toBe("true");
    fireEvent.click(button);
    expect(onWishlist).toHaveBeenCalledWith(car);
  });
});
