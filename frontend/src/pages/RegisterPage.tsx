import { useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { GoogleLogin, type CredentialResponse } from "@react-oauth/google";
import { useForm } from "react-hook-form";
import { Helmet } from "react-helmet-async";
import { Link, useNavigate } from "react-router-dom";
import { z } from "zod";
import toast from "react-hot-toast";

import { getApiErrorMessage, getApiFieldErrors } from "../api/client";
import { loginWithGoogle, register as registerAccount } from "../api/accounts";
import { useAuth } from "../auth/AuthProvider";
import { AuthPanel } from "../components/AuthPanel";

const schema = z.object({
  full_name: z.string().trim().min(2, "Enter your full name.").max(150),
  email: z.string().email("Enter a valid email address."),
  phone: z
    .string()
    .regex(/^(01\d{9}|\+8801\d{9})$/, "Use a valid Bangladesh mobile number.")
    .optional()
    .or(z.literal("")),
  password: z.string().min(12, "Use at least 12 characters."),
});

type RegisterValues = z.infer<typeof schema>;

export default function RegisterPage() {
  const navigate = useNavigate();
  const { setUser } = useAuth();
  const [busy, setBusy] = useState(false);
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors },
  } = useForm<RegisterValues>({ resolver: zodResolver(schema) });
  const googleEnabled = Boolean(import.meta.env.VITE_GOOGLE_CLIENT_ID);

  const submit = handleSubmit(async (values) => {
    setBusy(true);
    try {
      await registerAccount(values);
      toast.success("Account created. Check your email to verify it.");
      navigate("/login", { replace: true });
    } catch (error) {
      const fieldErrors = getApiFieldErrors(error);
      for (const field of ["full_name", "email", "phone", "password"] as const) {
        if (fieldErrors[field]) setError(field, { message: fieldErrors[field] });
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
      toast.success("Your account is ready.");
      navigate("/", { replace: true });
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <Helmet>
        <title>Create account | CarVault</title>
      </Helmet>
      <AuthPanel
        title="Create your account"
        description="Save cars, request test drives, and keep every booking in one place."
      >
        <form className="space-y-4" onSubmit={submit} noValidate>
          <div>
            <label className="form-label" htmlFor="full_name">
              Full name
            </label>
            <input
              autoComplete="name"
              className="form-control"
              id="full_name"
              aria-invalid={Boolean(errors.full_name)}
              {...register("full_name")}
            />
            {errors.full_name && (
              <p className="form-error">{errors.full_name.message}</p>
            )}
          </div>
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
            <label className="form-label" htmlFor="phone">
              Mobile number <span className="font-normal text-slate-400">(optional)</span>
            </label>
            <input
              autoComplete="tel"
              className="form-control"
              id="phone"
              placeholder="01XXXXXXXXX"
              aria-invalid={Boolean(errors.phone)}
              {...register("phone")}
            />
            {errors.phone && (
              <p className="form-error">{errors.phone.message}</p>
            )}
          </div>
          <div>
            <label className="form-label" htmlFor="password">
              Password
            </label>
            <input
              autoComplete="new-password"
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
            {busy ? "Creating account…" : "Create account"}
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
        <p className="mt-6 text-center text-sm text-slate-600">
          Already have an account?{" "}
          <Link className="font-bold text-blue-800 hover:underline" to="/login">
            Sign in
          </Link>
        </p>
      </AuthPanel>
    </>
  );
}
