import { useEffect, useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  Eye,
  EyeOff,
  Lock,
  XCircle,
} from "lucide-react";
import { AuthSplitLayout } from "../../components/AuthSplitLayout";
import { ApiError } from "../../services/apiClient";
import { authService } from "../../services/authService";

export function ResetPasswordPage() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token")?.trim() ?? "";

  const [checking, setChecking] = useState(true);
  const [tokenValid, setTokenValid] = useState(false);
  const [emailHint, setEmailHint] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState("");

  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showNew, setShowNew] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [doneMessage, setDoneMessage] = useState<string | null>(null);

  useEffect(() => {
    if (!token) {
      setChecking(false);
      setTokenValid(false);
      setStatusMessage("Missing reset token. Please request a fresh password reset link.");
      return;
    }

    let cancelled = false;
    void authService
      .validateResetToken(token)
      .then((res) => {
        if (cancelled) return;
        setTokenValid(res.valid);
        setEmailHint(res.email_hint);
        setStatusMessage(res.message);
      })
      .catch(() => {
        if (cancelled) return;
        setTokenValid(false);
        setStatusMessage("Unable to verify reset link.");
      })
      .finally(() => {
        if (!cancelled) setChecking(false);
      });

    return () => {
      cancelled = true;
    };
  }, [token]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);

    if (newPassword.length < 8) {
      setError("New password must be at least 8 characters long.");
      return;
    }
    if (newPassword !== confirmPassword) {
      setError("Passwords do not match. Please re-enter cleanly.");
      return;
    }

    setSubmitting(true);
    try {
      const res = await authService.confirmPasswordReset(token, newPassword);
      setDoneMessage(res.message);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.detail
          : "Unable to reset password. Request a fresh link."
      );
    } finally {
      setSubmitting(false);
    }
  };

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
            Set a new password
          </h1>
          {emailHint && (
            <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
              Verified account:{" "}
              <span className="font-mono font-semibold text-slate-700 dark:text-slate-200">
                {emailHint}
              </span>
            </p>
          )}
        </div>

        {checking ? (
          <div className="cx-card flex items-center justify-center p-8 text-sm text-slate-500">
            Verifying reset link...
          </div>
        ) : doneMessage ? (
          <div className="space-y-4">
            <div className="rounded-xl border border-emerald-200 bg-emerald-50/80 p-4 text-sm text-emerald-800 dark:border-emerald-500/30 dark:bg-emerald-500/10 dark:text-emerald-200">
              <div className="flex items-start gap-2.5">
                <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-500" />
                <p className="font-medium">{doneMessage}</p>
              </div>
            </div>
            <Link to="/login" className="cx-btn-primary w-full justify-center py-3">
              Sign in with New Password
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        ) : !tokenValid ? (
          <div className="space-y-4">
            <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
              <div className="flex items-start gap-2.5">
                <XCircle className="mt-0.5 h-5 w-5 shrink-0 text-rose-500" />
                <p>{statusMessage}</p>
              </div>
            </div>
            <Link
              to="/forgot-password"
              className="cx-btn-primary w-full justify-center py-3"
            >
              Request New Reset Link
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            {error && (
              <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
                {error}
              </div>
            )}

            <div>
              <label
                htmlFor="new-password"
                className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-300"
              >
                New Password
              </label>
              <div className="relative">
                <Lock className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
                <input
                  id="new-password"
                  type={showNew ? "text" : "password"}
                  required
                  minLength={8}
                  autoComplete="new-password"
                  placeholder="Minimum 8 characters"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  className="cx-input pl-10 pr-11"
                />
                <button
                  type="button"
                  onClick={() => setShowNew((prev) => !prev)}
                  aria-label={showNew ? "Hide new password" : "Show new password"}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded-lg p-1.5 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
                >
                  {showNew ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>

            <div>
              <label
                htmlFor="confirm-password"
                className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-300"
              >
                Confirm New Password
              </label>
              <div className="relative">
                <Lock className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
                <input
                  id="confirm-password"
                  type={showConfirm ? "text" : "password"}
                  required
                  minLength={8}
                  autoComplete="new-password"
                  placeholder="Re-enter your new password"
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  className="cx-input pl-10 pr-11"
                />
                <button
                  type="button"
                  onClick={() => setShowConfirm((prev) => !prev)}
                  aria-label={
                    showConfirm ? "Hide confirm password" : "Show confirm password"
                  }
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded-lg p-1.5 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
                >
                  {showConfirm ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="cx-btn-primary w-full py-3"
            >
              {submitting ? "Updating password..." : "Update Password"}
              <ArrowRight className="h-4 w-4" />
            </button>
          </form>
        )}
      </div>
    </AuthSplitLayout>
  );
}
