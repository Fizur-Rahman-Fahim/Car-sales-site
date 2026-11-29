import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { CarFront, ShieldCheck } from "lucide-react";

export function AuthPanel({
  title,
  description,
  children,
}: {
  title: string;
  description: string;
  children: ReactNode;
}) {
  return (
    <section className="mx-auto grid max-w-6xl gap-8 px-4 py-10 sm:px-6 lg:grid-cols-[0.9fr_1.1fr] lg:px-8 lg:py-16">
      <div className="relative hidden min-h-[530px] overflow-hidden rounded-[2rem] bg-[#102a56] p-10 text-white lg:flex lg:flex-col lg:justify-between">
        <div className="absolute -right-20 -top-20 size-80 rounded-full border-[50px] border-white/5" />
        <div className="relative">
          <Link to="/" className="inline-flex items-center gap-2 font-black">
            <CarFront aria-hidden="true" />
            CARVAULT
          </Link>
          <p className="mt-20 max-w-md text-4xl font-black leading-tight">
            The right car changes every road ahead.
          </p>
        </div>
        <div className="relative flex items-center gap-3 text-blue-100">
          <ShieldCheck aria-hidden="true" />
          <span>Secure accounts. Transparent booking.</span>
        </div>
      </div>
      <div className="mx-auto flex w-full max-w-xl flex-col justify-center rounded-[2rem] border border-slate-200 bg-white p-6 shadow-sm sm:p-10">
        <p className="text-sm font-bold uppercase tracking-[0.16em] text-blue-700">
          CarVault account
        </p>
        <h1 className="mt-3 text-3xl font-black tracking-tight text-slate-950">
          {title}
        </h1>
        <p className="mt-2 text-slate-600">{description}</p>
        <div className="mt-8">{children}</div>
      </div>
    </section>
  );
}
