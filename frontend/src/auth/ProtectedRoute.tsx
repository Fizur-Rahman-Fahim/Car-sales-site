import { Navigate, Outlet, useLocation } from "react-router-dom";

import { useAuth } from "./AuthProvider";
import { ErrorState, LoadingPage } from "../components/PageStates";
import type { UserRole } from "../api/types";

export function ProtectedRoute({
  roles,
}: {
  roles?: UserRole[];
}) {
  const { user, isLoading, hasError, retry } = useAuth();
  const location = useLocation();

  if (isLoading) return <LoadingPage label="Checking your account" />;
  if (hasError) {
    return (
      <ErrorState
        title="We couldn’t verify your session"
        message="Check your connection and try again."
        onRetry={retry}
      />
    );
  }
  if (!user) {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }
  if (roles && !roles.includes(user.role)) {
    return <Navigate to="/" replace />;
  }
  return <Outlet />;
}

export function GuestRoute() {
  const { user, isLoading, hasError, retry } = useAuth();
  if (isLoading) return <LoadingPage label="Checking your account" />;
  if (hasError) {
    return (
      <ErrorState
        title="We couldn’t verify your session"
        message="Check your connection and try again."
        onRetry={retry}
      />
    );
  }
  return user ? <Navigate to="/" replace /> : <Outlet />;
}
