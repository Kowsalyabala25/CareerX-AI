import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  Building2,
  GraduationCap,
  Lock,
  Mail,
  Sparkles,
  Target,
  User,
} from "lucide-react";
import { useAuth } from "../../contexts/AuthContext";
import { ApiError } from "../../services/apiClient";
import { ThemeToggle } from "../../components/ui/ThemeToggle";

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [college, setCollege] = useState("");
  const [branch, setBranch] = useState("Computer Science");
  const [graduationYear, setGraduationYear] = useState(2027);
  const [targetRole, setTargetRole] = useState("Software Development Engineer");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    if (password.length < 8) {
      setError("Password must be at least 8 characters long.");
      return;
    }

    setSubmitting(true);
    try {
      await register({
        full_name: fullName.trim(),
        email: email.trim(),
        password,
        college: college.trim(),
        branch: branch.trim(),
        graduation_year: graduationYear,
        target_role: targetRole.trim(),
      });
      navigate("/dashboard");
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.detail
          : "Unable to register. Verify the backend server is running."
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-surface-canvasLight px-4 py-6 sm:px-8 dark:bg-surface-canvasDark">
      <div className="mx-auto flex max-w-5xl items-center justify-between">
        <Link to="/login" className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-brand-500 to-sky-500 text-white shadow-glow">
            <Sparkles className="h-4 w-4" />
          </div>
          <div>
            <span className="text-base font-bold text-slate-900 dark:text-white">
              CareerX AI
            </span>
          </div>
        </Link>
        <ThemeToggle />
      </div>

      <div className="mx-auto mt-8 max-w-2xl animate-fade-up">
        <div className="cx-card p-6 sm:p-10">
          <div className="mb-7">
            <span className="inline-flex items-center rounded-full bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-700 dark:bg-brand-500/15 dark:text-brand-300">
              Student Onboarding
            </span>
            <h1 className="mt-3 text-2xl font-extrabold tracking-tight text-slate-900 sm:text-3xl dark:text-white">
              Create your CareerX AI workspace
            </h1>
            <p className="mt-1.5 text-sm text-slate-500 dark:text-slate-400">
              Your profile initializes a personalized placement readiness score,
              daily prep tasks, and role-aligned skill roadmap.
            </p>
          </div>

          {error && (
            <div className="mb-5 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-5">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label
                  htmlFor="reg-name"
                  className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-300"
                >
                  Full Name
                </label>
                <div className="relative">
                  <User className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
                  <input
                    id="reg-name"
                    type="text"
                    required
                    minLength={2}
                    placeholder="Priya Sharma"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    className="cx-input pl-10"
                  />
                </div>
              </div>

              <div>
                <label
                  htmlFor="reg-email"
                  className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-300"
                >
                  Email Address
                </label>
                <div className="relative">
                  <Mail className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
                  <input
                    id="reg-email"
                    type="email"
                    required
                    placeholder="priya@college.edu"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="cx-input pl-10"
                  />
                </div>
              </div>
            </div>

            <div>
              <label
                htmlFor="reg-password"
                className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-300"
              >
                Password (min. 8 characters)
              </label>
              <div className="relative">
                <Lock className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
                <input
                  id="reg-password"
                  type="password"
                  required
                  minLength={8}
                  placeholder="Create a strong password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="cx-input pl-10"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label
                  htmlFor="reg-college"
                  className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-300"
                >
                  College / University
                </label>
                <div className="relative">
                  <Building2 className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
                  <input
                    id="reg-college"
                    type="text"
                    placeholder="e.g. NIT / IIIT / State Univ"
                    value={college}
                    onChange={(e) => setCollege(e.target.value)}
                    className="cx-input pl-10"
                  />
                </div>
              </div>

              <div>
                <label
                  htmlFor="reg-branch"
                  className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-300"
                >
                  Branch / Specialization
                </label>
                <div className="relative">
                  <GraduationCap className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
                  <input
                    id="reg-branch"
                    type="text"
                    required
                    value={branch}
                    onChange={(e) => setBranch(e.target.value)}
                    className="cx-input pl-10"
                  />
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label
                  htmlFor="reg-role"
                  className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-300"
                >
                  Target Role
                </label>
                <div className="relative">
                  <Target className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
                  <select
                    id="reg-role"
                    value={targetRole}
                    onChange={(e) => setTargetRole(e.target.value)}
                    className="cx-input pl-10"
                  >
                    <option value="Software Development Engineer">
                      Software Development Engineer
                    </option>
                    <option value="Full Stack Developer">
                      Full Stack Developer
                    </option>
                    <option value="Backend Engineer">Backend Engineer</option>
                    <option value="Data Scientist / ML Engineer">
                      Data Scientist / ML Engineer
                    </option>
                    <option value="Data Analyst">Data Analyst</option>
                  </select>
                </div>
              </div>

              <div>
                <label
                  htmlFor="reg-grad"
                  className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-300"
                >
                  Graduation Year
                </label>
                <input
                  id="reg-grad"
                  type="number"
                  min={2024}
                  max={2032}
                  value={graduationYear}
                  onChange={(e) => setGraduationYear(Number(e.target.value))}
                  className="cx-input"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="cx-btn-primary w-full py-3"
            >
              {submitting
                ? "Provisioning workspace..."
                : "Create Account & Launch Dashboard"}
              <ArrowRight className="h-4 w-4" />
            </button>
          </form>

          <p className="mt-6 text-center text-sm text-slate-500 dark:text-slate-400">
            Already registered?{" "}
            <Link
              to="/login"
              className="font-semibold text-brand-600 hover:text-brand-500 dark:text-brand-400"
            >
              Sign in here
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
