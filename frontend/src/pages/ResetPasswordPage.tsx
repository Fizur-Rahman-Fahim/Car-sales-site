import { useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { Helmet } from "react-helmet-async";
import { Link, useSearchParams } from "react-router-dom";
import { z } from "zod";
import toast from "react-hot-toast";

import { getApiErrorMessage } from "../api/client";
import { confirmPasswordReset } from "../api/accounts";
import { AuthPanel } from "../components/AuthPanel";

const schema = z
  .object({
    new_password: z.string().min(12, "Use at least 12 characters."),
    confirm_password: z.string(),
  })
  .refine((value) => value.new_password === value.confirm_password, {
    path: ["confirm_password"],
    message: "Passwords do not match.",
  });

type FormValues = z.infer<typeof schema>;

export default function ResetPasswordPage() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") ?? "";
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormValues>({ resolver: zodResolver(schema) });

  const submit = handleSubmit(async ({ new_password }) => {
    if (!token) {
      toast.error("The password reset link is missing its token.");
      return;
    }
    setBusy(true);
    try {
      await confirmPasswordReset(token, new_password);
      setDone(true);
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    } finally {
      setBusy(false);
    }
  });

  return (
    <>
      <Helmet>
        <title>Choose a new password | CarVault</title>
      </Helmet>
      <AuthPanel
        title={done ? "Password updated" : "Choose a new password"}
        description={
          done
            ? "Your password was changed. Sign in with your new password."
            : "Create a strong password that you have not used before."
        }
      >
        {!done && (
          <form className="space-y-5" onSubmit={submit} noValidate>
            <div>
              <label className="form-label" htmlFor="new_password">
                New password
              </label>
              <input
                autoComplete="new-password"
                className="form-control"
                id="new_password"
                type="password"
                aria-invalid={Boolean(errors.new_password)}
                {...register("new_password")}
              />
              {errors.new_password && (
                <p className="form-error">{errors.new_password.message}</p>
              )}
            </div>
            <div>
              <label className="form-label" htmlFor="confirm_password">
                Confirm password
              </label>
              <input
                autoComplete="new-password"
                className="form-control"
                id="confirm_password"
                type="password"
                aria-invalid={Boolean(errors.confirm_password)}
                {...register("confirm_password")}
              />
              {errors.confirm_password && (
                <p className="form-error">{errors.confirm_password.message}</p>
              )}
            </div>
            <button className="button-primary w-full" disabled={busy} type="submit">
              {busy ? "Updating…" : "Update password"}
            </button>
          </form>
        )}
        {done && (
          <Link className="button-primary mt-6 w-full" to="/login">
            Sign in
          </Link>
        )}
      </AuthPanel>
    </>
  );
}
