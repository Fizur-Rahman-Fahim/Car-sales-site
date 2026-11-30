import { lazy, Suspense } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";

import { GuestRoute, ProtectedRoute } from "./auth/ProtectedRoute";
import { SiteLayout } from "./components/SiteLayout";
import { LoadingPage } from "./components/PageStates";

const HomePage = lazy(() => import("./pages/HomePage"));
const CarsPage = lazy(() => import("./pages/CarsPage"));
const CarDetailPage = lazy(() => import("./pages/CarDetailPage"));
const LoginPage = lazy(() => import("./pages/LoginPage"));
const RegisterPage = lazy(() => import("./pages/RegisterPage"));
const VerifyEmailPage = lazy(() => import("./pages/VerifyEmailPage"));
const ForgotPasswordPage = lazy(() => import("./pages/ForgotPasswordPage"));
const ResetPasswordPage = lazy(() => import("./pages/ResetPasswordPage"));
const BookingsPage = lazy(() => import("./pages/BookingsPage"));
const BookingDetailPage = lazy(() => import("./pages/BookingDetailPage"));
const PaymentResultPage = lazy(() => import("./pages/PaymentResultPage"));
const ProfilePage = lazy(() => import("./pages/ProfilePage"));
const WishlistPage = lazy(() => import("./pages/WishlistPage"));
const TestDrivesPage = lazy(() => import("./pages/TestDrivesPage"));
const NotFoundPage = lazy(() => import("./pages/NotFoundPage"));
const AdminLayout = lazy(() => import("./pages/admin/AdminLayout"));
const AdminDashboardPage = lazy(() => import("./pages/admin/AdminDashboardPage"));
const AdminCarsPage = lazy(() => import("./pages/admin/AdminCarsPage"));
const AdminCarFormPage = lazy(() => import("./pages/admin/AdminCarFormPage"));
const AdminBookingsPage = lazy(() => import("./pages/admin/AdminBookingsPage"));
const AdminPaymentsPage = lazy(() => import("./pages/admin/AdminPaymentsPage"));
const AdminTestDrivesPage = lazy(
  () => import("./pages/admin/AdminTestDrivesPage"),
);
const AdminUsersPage = lazy(() => import("./pages/admin/AdminUsersPage"));

export function App() {
  return (
    <BrowserRouter>
      <Suspense fallback={<LoadingPage />}>
        <Routes>
          <Route element={<SiteLayout />}>
            <Route index element={<HomePage />} />
            <Route path="cars" element={<CarsPage />} />
            <Route path="cars/:slug" element={<CarDetailPage />} />
            <Route element={<GuestRoute />}>
              <Route path="login" element={<LoginPage />} />
              <Route path="register" element={<RegisterPage />} />
            </Route>
            <Route path="verify-email" element={<VerifyEmailPage />} />
            <Route path="forgot-password" element={<ForgotPasswordPage />} />
            <Route path="reset-password" element={<ResetPasswordPage />} />
            <Route element={<ProtectedRoute roles={["customer"]} />}>
              <Route path="wishlist" element={<WishlistPage />} />
              <Route path="bookings" element={<BookingsPage />} />
              <Route path="bookings/:id" element={<BookingDetailPage />} />
              <Route path="payment/result" element={<PaymentResultPage />} />
              <Route path="test-drives" element={<TestDrivesPage />} />
            </Route>
            <Route element={<ProtectedRoute />}>
              <Route path="profile" element={<ProfilePage />} />
            </Route>
            <Route element={<ProtectedRoute roles={["staff", "admin"]} />}>
              <Route path="admin" element={<AdminLayout />}>
                <Route index element={<AdminDashboardPage />} />
                <Route path="cars" element={<AdminCarsPage />} />
                <Route path="cars/new" element={<AdminCarFormPage />} />
                <Route path="cars/:slug" element={<AdminCarFormPage />} />
                <Route path="bookings" element={<AdminBookingsPage />} />
                <Route path="test-drives" element={<AdminTestDrivesPage />} />
                <Route element={<ProtectedRoute roles={["admin"]} />}>
                  <Route path="payments" element={<AdminPaymentsPage />} />
                  <Route path="users" element={<AdminUsersPage />} />
                </Route>
              </Route>
            </Route>
            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Routes>
      </Suspense>
    </BrowserRouter>
  );
}
