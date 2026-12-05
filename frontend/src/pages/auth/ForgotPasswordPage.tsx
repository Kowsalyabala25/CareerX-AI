import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, ArrowRight, CheckCircle2, Mail } from "lucide-react";
import { AuthSplitLayout } from "../../components/AuthSplitLayout";
import { ApiError } from "../../services/apiClient";
import { authService } from "../../services/authService";
import type { ForgotPasswordResponse } from "../../types/api";

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ForgotPasswordResponse | null>(null);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await authService.forgotPassword(email.trim());
      setResult(res);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.detail
          : "Unable to process password reset request right now."
      );
    } finally {
      setSubmitting(false);
    }
  };

  // Convert full origin dev link to relative SPA path when host matches
  const devRouteTarget = (() => {
    if (!result?.dev_reset_link) return null;
    try {
      const parsed = new URL(result.dev_reset_link);
      return `${parsed.pathname}${parsed.search}`;
    } catch {
      return result.dev_reset_link;
    }
  })();

  return (
    <AuthSplitLayout>
      <div className="mx-auto my-auto w-full max-w-md py-10 animate-fade-up">
        <div className="mb-8">
          <Link
            to="/login"
            className="mb-4 inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 transition-colors hover:text-brand-600 dark:text-slate-400"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to sign in
          </Link>
          <h1 className="text-2xl font-extrabold tracking-tight text-slate-900 sm:text-3xl dark:text-white">
            Forgot your password?
          </h1>
          <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
            Enter your registered student email and we will generate a secure,
            single-use password reset link.
          </p>
        </div>

        {error && (
          <div className="mb-5 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
            {error}
          </div>
        )}

        {result ? (
          <div className="space-y-4">
            <div className="rounded-xl border border-emerald-200 bg-emerald-50/80 p-4 dark:border-emerald-500/30 dark:bg-emerald-500/10">
              <div className="flex items-start gap-2.5">
                <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-600 dark:text-emerald-400" />
                <div className="space-y-1 text-sm text-emerald-900 dark:text-emerald-200">
                  <p className="font-semibold">{result.message}</p>
                  <p className="text-xs text-emerald-700 dark:text-emerald-300">
                    The reset link expires in {result.expires_in_minutes} minutes
                    and can only be used once.
                  </p>
                </div>
              </div>
            </div>

            {devRouteTarget && (
              <div className="rounded-xl border border-amber-200 bg-amber-50/80 p-4 text-xs dark:border-amber-500/30 dark:bg-amber-500/10">
                <p className="font-bold text-amber-800 dark:text-amber-300">
                  Development Email Preview (Local SMTP Not Configured)
                </p>
                <p className="mt-1 text-amber-700 dark:text-amber-200">
                  Click the button below to verify your token and set a new password:
                </p>
                <Link
                  to={devRouteTarget}
                  className="cx-btn-primary mt-3 inline-flex w-full justify-center py-2.5 text-xs"
                >
                  Open Secure Reset Link
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
            )}

            <button
              type="button"
              onClick={() => setResult(null)}
              className="cx-btn-secondary w-full py-2.5 text-xs"
            >
              Send to a different email
            </button>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label
                htmlFor="forgot-email"
                className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-300"
              >
                Student Email
              </label>
              <div className="relative">
                <Mail className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
                <input
                  id="forgot-email"
                  type="email"
                  required
                  autoComplete="email"
                  placeholder="you@university.edu"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="cx-input pl-10"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="cx-btn-primary w-full py-3"
            >
              {submitting ? "Sending reset link..." : "Send Reset Link"}
              <ArrowRight className="h-4 w-4" />
            </button>
          </form>
        )}
      </div>
    </AuthSplitLayout>
  );
}
