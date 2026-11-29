import { useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { Helmet } from "react-helmet-async";
import { Link } from "react-router-dom";
import { z } from "zod";
import toast from "react-hot-toast";

import { getApiErrorMessage } from "../api/client";
import { requestPasswordReset } from "../api/accounts";
import { AuthPanel } from "../components/AuthPanel";

const schema = z.object({ email: z.string().email("Enter a valid email address.") });
type FormValues = z.infer<typeof schema>;

export default function ForgotPasswordPage() {
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormValues>({ resolver: zodResolver(schema) });

  const submit = handleSubmit(async ({ email }) => {
    setBusy(true);
    try {
      await requestPasswordReset(email);
      setSent(true);
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    } finally {
      setBusy(false);
    }
  });

  return (
    <>
      <Helmet>
        <title>Reset password | CarVault</title>
      </Helmet>
      <AuthPanel
        title={sent ? "Check your inbox" : "Reset your password"}
        description={
          sent
            ? "If an account exists for that email, a reset link is on its way."
            : "Enter the email address linked to your CarVault account."
        }
      >
        {!sent && (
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
            <button className="button-primary w-full" disabled={busy} type="submit">
              {busy ? "Sending…" : "Send reset link"}
            </button>
          </form>
        )}
        <p className="mt-6 text-center text-sm">
          <Link className="font-bold text-blue-800 hover:underline" to="/login">
            Back to sign in
          </Link>
        </p>
      </AuthPanel>
    </>
  );
}
