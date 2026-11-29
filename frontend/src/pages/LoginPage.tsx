import { useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { GoogleLogin, type CredentialResponse } from "@react-oauth/google";
import { useForm } from "react-hook-form";
import { Helmet } from "react-helmet-async";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { z } from "zod";
import toast from "react-hot-toast";

import { getApiErrorMessage, getApiFieldErrors } from "../api/client";
import { login, loginWithGoogle } from "../api/accounts";
import { AuthPanel } from "../components/AuthPanel";
import { useAuth } from "../auth/AuthProvider";

const schema = z.object({
  email: z.string().email("Enter a valid email address."),
  password: z.string().min(1, "Enter your password."),
});

type LoginValues = z.infer<typeof schema>;

export default function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { setUser } = useAuth();
  const [busy, setBusy] = useState(false);
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors },
  } = useForm<LoginValues>({ resolver: zodResolver(schema) });
  const googleEnabled = Boolean(import.meta.env.VITE_GOOGLE_CLIENT_ID);

  const finishLogin = (pathname?: string) => {
    const state = location.state as { from?: { pathname?: string } } | null;
    navigate(pathname ?? state?.from?.pathname ?? "/", { replace: true });
  };

  const submit = handleSubmit(async (values) => {
    setBusy(true);
    try {
      setUser(await login(values));
      toast.success("Welcome back.");
      finishLogin();
    } catch (error) {
      const fieldErrors = getApiFieldErrors(error);
      if (fieldErrors.email) {
        setError("email", { message: fieldErrors.email });
      } else if (fieldErrors.password) {
        setError("password", { message: fieldErrors.password });
      }
      toast.error(getApiErrorMessage(error));
    } finally {
      setBusy(false);
    }
  });

  const handleGoogle = async (credential: CredentialResponse) => {
    if (!credential.credential) {
      toast.error("Google did not provide a sign-in credential.");
      return;
    }
    setBusy(true);
    try {
      setUser(await loginWithGoogle(credential.credential));
      toast.success("Signed in with Google.");
      finishLogin();
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <Helmet>
        <title>Sign in | CarVault</title>
      </Helmet>
      <AuthPanel
        title="Welcome back"
        description="Sign in to manage your bookings and saved cars."
      >
        <form className="space-y-5" onSubmit={submit} noValidate>
          <div>
            <label className="form-label" htmlFor="email">
              Email address
            </label>
            <input
              autoComplete="email"
              className="form-control"
              id="email"
              type="email"
              aria-invalid={Boolean(errors.email)}
              {...register("email")}
            />
            {errors.email && (
              <p className="form-error">{errors.email.message}</p>
            )}
          </div>
          <div>
            <div className="mb-2 flex items-center justify-between">
              <label className="form-label mb-0" htmlFor="password">
                Password
              </label>
              <Link
                to="/forgot-password"
                className="text-sm font-semibold text-blue-800 hover:underline"
              >
                Forgot password?
              </Link>
            </div>
            <input
              autoComplete="current-password"
              className="form-control"
              id="password"
              type="password"
              aria-invalid={Boolean(errors.password)}
              {...register("password")}
            />
            {errors.password && (
              <p className="form-error">{errors.password.message}</p>
            )}
          </div>
          <button className="button-primary w-full" disabled={busy} type="submit">
            {busy ? "Signing in…" : "Sign in"}
          </button>
        </form>

        {googleEnabled && (
          <>
            <div className="my-6 flex items-center gap-3 text-xs font-semibold uppercase tracking-wider text-slate-400">
              <span className="h-px flex-1 bg-slate-200" />
              or continue with
              <span className="h-px flex-1 bg-slate-200" />
            </div>
            <div className="flex justify-center">
              <GoogleLogin
                onSuccess={handleGoogle}
                onError={() => toast.error("Google sign-in could not be started.")}
                useOneTap={false}
                theme="outline"
                shape="rectangular"
              />
            </div>
          </>
        )}

        <p className="mt-7 text-center text-sm text-slate-600">
          New to CarVault?{" "}
          <Link className="font-bold text-blue-800 hover:underline" to="/register">
            Create an account
          </Link>
        </p>
      </AuthPanel>
    </>
  );
}
