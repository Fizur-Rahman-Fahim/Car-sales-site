import { expect, test, type Page } from "@playwright/test";

const car = {
  id: "c3593e4c-cb1d-4945-85d8-6d63d7977924",
  slug: "toyota-corolla-axio-2019",
  brand: 1,
  brand_name: "Toyota",
  category: 1,
  category_name: "Sedan",
  title: "Toyota Corolla Axio 2019",
  model_year: 2019,
  price: "2500000.00",
  fuel_type: "hybrid",
  transmission: "automatic",
  mileage_km: 24000,
  engine_cc: 1500,
  color: "White",
  condition: "used",
  description: "A well-maintained hybrid sedan.",
  features: [],
  images: [],
  status: "available",
  is_featured: true,
};

const customer = {
  id: "58c8ec0e-3c45-443a-8cd2-6d650af2b8a2",
  email: "customer@example.test",
  full_name: "Test Customer",
  phone: "01712345678",
  role: "customer",
  is_verified: true,
  profile: {
    avatar: null,
    avatar_url: "",
    address: "",
    city: "",
    bio: "",
  },
};

const bookingId = "e8f964e4-d7ce-4f2c-a9e1-4f3e7ec589a4";

function booking(status: "pending_payment" | "confirmed") {
  return {
    id: bookingId,
    booking_no: "BK-20261130-A1B2C3",
    user_id: customer.id,
    car: car.id,
    car_title: car.title,
    car_slug: car.slug,
    car_brand: car.brand_name,
    status,
    price_snapshot: car.price,
    booking_percentage: "15.00",
    booking_amount: "375000.00",
    remaining_amount: "2125000.00",
    expires_at: new Date(Date.now() + 60 * 60 * 1000).toISOString(),
    confirmed_at: status === "confirmed" ? new Date().toISOString() : null,
    cancelled_at: null,
    completed_at: null,
    cancel_reason: "",
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
  };
}

async function mockApi(page: Page, role?: "customer" | "staff" | "admin") {
  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname;

    if (path.endsWith("/users/me")) {
      if (!role) {
        await route.fulfill({
          status: 401,
          contentType: "application/json",
          body: JSON.stringify({ detail: "Authentication credentials were not provided." }),
        });
        return;
      }

      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          id: "58c8ec0e-3c45-443a-8cd2-6d650af2b8a2",
          email: "staff@example.test",
          full_name: "Test Staff",
          phone: "",
          role,
          is_verified: true,
          profile: {
            avatar: null,
            avatar_url: "",
            address: "",
            city: "",
            bio: "",
          },
        }),
      });
      return;
    }

    if (path.endsWith("/auth/refresh")) {
      await route.fulfill({ status: 401, body: "{}" });
      return;
    }

    if (path.endsWith("/auth/csrf")) {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ csrf_token: "test-csrf-token" }),
      });
      return;
    }

    if (path.endsWith("/cars/")) {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ count: 1, next: null, previous: null, results: [car] }),
      });
      return;
    }

    if (path.endsWith("/brands/")) {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          count: 1,
          next: null,
          previous: null,
          results: [{ id: 1, name: "Toyota", slug: "toyota", logo: null }],
        }),
      });
      return;
    }

    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ count: 0, next: null, previous: null, results: [] }),
    });
  });
}

async function mockCustomerJourneyApi(page: Page) {
  let loggedIn = false;
  let paymentConfirmed = false;

  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    const method = request.method();
    const fulfillJson = (status: number, body: unknown) =>
      route.fulfill({
        status,
        contentType: "application/json",
        body: JSON.stringify(body),
      });

    if (path.endsWith("/users/me")) {
      await fulfillJson(loggedIn ? 200 : 401, loggedIn ? customer : {});
      return;
    }

    if (path.endsWith("/auth/csrf")) {
      await fulfillJson(200, { csrf_token: "test-csrf-token" });
      return;
    }

    if (path.endsWith("/auth/refresh")) {
      await fulfillJson(401, {});
      return;
    }

    if (path.endsWith("/auth/register")) {
      await fulfillJson(201, customer);
      return;
    }

    if (path.endsWith("/auth/verify-email")) {
      await fulfillJson(200, { detail: "Email verified." });
      return;
    }

    if (path.endsWith("/auth/login")) {
      loggedIn = true;
      await fulfillJson(200, customer);
      return;
    }

    if (path.endsWith("/cars/") && method === "GET") {
      await fulfillJson(200, {
        count: 1,
        next: null,
        previous: null,
        results: [car],
      });
      return;
    }

    if (path.endsWith(`/cars/${car.slug}/`) && method === "GET") {
      await fulfillJson(200, car);
      return;
    }

    if (path.endsWith("/brands/")) {
      await fulfillJson(200, {
        count: 1,
        next: null,
        previous: null,
        results: [{ id: 1, name: "Toyota", slug: "toyota", logo: null }],
      });
      return;
    }

    if (path.endsWith("/bookings/") && method === "POST") {
      await fulfillJson(201, booking("pending_payment"));
      return;
    }

    if (path.endsWith(`/bookings/${bookingId}/`) && method === "GET") {
      await fulfillJson(
        200,
        booking(paymentConfirmed ? "confirmed" : "pending_payment"),
      );
      return;
    }

    if (path.endsWith("/payments/initiate/")) {
      paymentConfirmed = true;
      await fulfillJson(200, {
        payment_id: "252defb9-ae25-481b-9a7a-f4a6e5e06fd1",
        gateway_url:
          `http://127.0.0.1:4173/payment/result?status=failed&booking=${bookingId}`,
      });
      return;
    }

    await fulfillJson(200, {
      count: 0,
      next: null,
      previous: null,
      results: [],
    });
  });
}

test("customer can register, verify, browse, book, and verify a gateway result", async ({
  page,
}) => {
  await mockCustomerJourneyApi(page);
  await page.goto("/register");

  await page.getByLabel("Full name").fill(customer.full_name);
  await page.getByLabel("Email address").fill(customer.email);
  await page.getByLabel(/Mobile number/).fill(customer.phone);
  await page.getByLabel("Password").fill("correct-horse-battery-42");
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page).toHaveURL(/\/login$/);

  await page.goto("/verify-email?token=verified-token");
  await expect(page.getByRole("heading", { name: "Email verified" })).toBeVisible();
  await page.getByRole("link", { name: "Continue to sign in" }).click();
  await page.getByLabel("Email address").fill(customer.email);
  await page.getByLabel("Password").fill("correct-horse-battery-42");
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(
    page.getByRole("heading", { name: /Find a car that feels like/ }),
  ).toBeVisible();
  await page.getByLabel("Search cars").fill("Toyota");
  await page.getByRole("button", { name: "Find a car" }).click();
  await expect(page).toHaveURL(/\/cars\?search=Toyota$/);
  await page.getByRole("link", { name: "Details" }).click();

  await expect(
    page.getByRole("heading", { name: car.title }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Book this car" }).click();
  await expect(page).toHaveURL(new RegExp(`/bookings/${bookingId}$`));
  await page.getByRole("button", { name: "Pay online advance" }).click();

  await expect(page).toHaveURL(
    new RegExp(`/payment/result\\?status=failed&booking=${bookingId}$`),
  );
  await expect(
    page.getByRole("heading", { name: "Payment confirmed" }),
  ).toBeVisible();
});

test("unauthenticated customers are redirected from bookings to login", async ({
  page,
}) => {
  await mockApi(page);
  await page.goto("/bookings");

  await expect(page).toHaveURL(/\/login$/);
  await expect(
    page.getByRole("heading", { name: "Welcome back" }),
  ).toBeVisible();
});

test("staff cannot access admin-only payment screens", async ({ page }) => {
  await mockApi(page, "staff");
  await page.goto("/admin/payments");

  await expect(page).toHaveURL("http://127.0.0.1:4173/");
  await expect(
    page.getByRole("heading", { name: /Find a car that feels like/ }),
  ).toBeVisible();
});
