import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ProtectedRoute } from "../../auth/ProtectedRoute";
import AdminLayout from "./AdminLayout";

const { mockUseAuth } = vi.hoisted(() => ({ mockUseAuth: vi.fn() }));
vi.mock("../../auth/AuthProvider", () => ({ useAuth: mockUseAuth }));

describe("staff management access", () => {
  beforeEach(() => {
    mockUseAuth.mockReturnValue({
      user: { role: "staff" },
      isLoading: false,
      hasError: false,
      retry: vi.fn(),
    });
  });

  it("shows staff tools without exposing admin-only links", () => {
    render(
      <MemoryRouter initialEntries={["/admin"]}>
        <Routes>
          <Route element={<ProtectedRoute roles={["staff", "admin"]} />}>
            <Route path="/admin" element={<AdminLayout />}>
              <Route index element={<p>Dashboard content</p>} />
            </Route>
          </Route>
        </Routes>
      </MemoryRouter>,
    );

    expect(screen.getByText("Dashboard content")).toBeTruthy();
    expect(screen.getByRole("link", { name: /cars/i })).toBeTruthy();
    expect(screen.queryByRole("link", { name: /payments/i })).toBeNull();
    expect(screen.queryByRole("link", { name: /users/i })).toBeNull();
  });

  it("redirects customers away from the management route", () => {
    mockUseAuth.mockReturnValue({
      user: { role: "customer" },
      isLoading: false,
      hasError: false,
      retry: vi.fn(),
    });

    render(
      <MemoryRouter initialEntries={["/admin"]}>
        <Routes>
          <Route element={<ProtectedRoute roles={["staff", "admin"]} />}>
            <Route path="/admin" element={<p>Forbidden management content</p>} />
          </Route>
          <Route path="/" element={<p>Home content</p>} />
        </Routes>
      </MemoryRouter>,
    );

    expect(screen.getByText("Home content")).toBeTruthy();
    expect(screen.queryByText("Forbidden management content")).toBeNull();
  });
});
