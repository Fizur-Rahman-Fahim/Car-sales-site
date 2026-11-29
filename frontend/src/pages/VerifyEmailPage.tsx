import { useEffect, useRef, useState } from "react";
import { BadgeCheck, CircleX, MailCheck } from "lucide-react";
import { Helmet } from "react-helmet-async";
import { Link, useSearchParams } from "react-router-dom";

import { getApiErrorMessage } from "../api/client";
import { verifyEmail } from "../api/accounts";

type VerificationState = "loading" | "success" | "error";

export default function VerifyEmailPage() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token");
  const [state, setState] = useState<VerificationState>(
    token ? "loading" : "error",
  );
  const [message, setMessage] = useState(
    token ? "Verifying your email…" : "This verification link is incomplete.",
  );
  const started = useRef(false);

  useEffect(() => {
    if (!token || started.current) return;
    started.current = true;
    verifyEmail(token)
      .then(() => {
        setState("success");
        setMessage("Your email is verified. You can now sign in and book a car.");
      })
      .catch((error: unknown) => {
        setState("error");
        setMessage(getApiErrorMessage(error));
      });
  }, [token]);

  return (
    <>
      <Helmet>
        <title>Verify email | CarVault</title>
      </Helmet>
      <section className="mx-auto max-w-xl px-4 py-20 text-center">
        <div
          className={`mx-auto grid size-16 place-items-center rounded-2xl ${
            state === "success"
              ? "bg-emerald-100 text-emerald-700"
              : state === "error"
                ? "bg-red-100 text-red-700"
                : "bg-blue-100 text-blue-700"
          }`}
        >
          {state === "success" ? (
            <BadgeCheck aria-hidden="true" />
          ) : state === "error" ? (
            <CircleX aria-hidden="true" />
          ) : (
            <MailCheck aria-hidden="true" />
          )}
        </div>
        <h1 className="mt-6 text-3xl font-black">
          {state === "success"
            ? "Email verified"
            : state === "error"
              ? "Couldn’t verify email"
              : "Checking your email"}
        </h1>
        <p className="mt-3 text-slate-600" role="status">
          {message}
        </p>
        {state !== "loading" && (
          <Link className="button-primary mt-7" to="/login">
            Continue to sign in
          </Link>
        )}
      </section>
    </>
  );
}
