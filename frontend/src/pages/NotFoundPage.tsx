import { ArrowLeft, SearchX } from "lucide-react";
import { Helmet } from "react-helmet-async";
import { Link } from "react-router-dom";

export default function NotFoundPage() {
  return (
    <>
      <Helmet>
        <title>Page not found | CarVault</title>
      </Helmet>
      <section className="mx-auto max-w-xl px-4 py-24 text-center">
        <SearchX className="mx-auto text-blue-800" size={44} aria-hidden="true" />
        <p className="mt-6 text-sm font-bold uppercase tracking-[0.16em] text-blue-700">
          404 · Not found
        </p>
        <h1 className="mt-2 text-4xl font-black">This page took a wrong turn.</h1>
        <p className="mt-3 text-slate-600">
          The page may have moved, or the link may be incorrect.
        </p>
        <Link className="button-primary mt-7" to="/">
          <ArrowLeft size={16} aria-hidden="true" /> Back to home
        </Link>
      </section>
    </>
  );
}
