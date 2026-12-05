import type { ReactNode } from "react";
import { CheckCircle2, Sparkles } from "lucide-react";
import { ThemeToggle } from "../components/ui/ThemeToggle";

export function AuthSplitLayout({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-screen bg-surface-canvasLight dark:bg-surface-canvasDark lg:grid lg:grid-cols-12">
      {/* Left SaaS Brand Panel */}
      <div className="relative hidden flex-col justify-between overflow-hidden bg-slate-950 p-10 text-white lg:col-span-5 lg:flex xl:p-14">
        <div className="pointer-events-none absolute -left-20 -top-20 h-80 w-80 rounded-full bg-brand-600/30 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-24 right-0 h-96 w-96 rounded-full bg-sky-500/20 blur-3xl" />

        <div className="relative z-10 flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-brand-500 to-sky-500 shadow-glow">
            <Sparkles className="h-5 w-5 text-white" />
          </div>
          <div>
            <p className="text-lg font-bold tracking-tight">CareerX AI</p>
            <p className="text-xs text-slate-400">Placement Intelligence</p>
          </div>
        </div>

        <div className="relative z-10 space-y-6">
          <div className="inline-flex items-center gap-2 rounded-full border border-brand-400/30 bg-brand-500/10 px-3 py-1 text-xs font-semibold text-brand-300">
            <span>Career Readiness OS</span>
          </div>
          <h2 className="text-3xl font-extrabold leading-tight tracking-tight xl:text-4xl">
            Turn daily preparation into measurable placement readiness.
          </h2>
          <p className="text-sm leading-relaxed text-slate-300">
            Track coding velocity, aptitude accuracy, weak topics, ATS resume fit,
            and AI-guided interview readiness in one unified student workspace.
          </p>

          <ul className="space-y-3 pt-2 text-sm text-slate-200">
            {[
              "Real-time Placement Readiness Score (0–100)",
              "Automated weak-topic detection & focused daily plans",
              "PostgreSQL + FastAPI backend with JWT security",
            ].map((item) => (
              <li key={item} className="flex items-center gap-2.5">
                <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>

        <p className="relative z-10 text-xs text-slate-500">
          CareerX AI · Intelligent Career Development Platform
        </p>
      </div>

      {/* Right Auth Form Panel */}
      <div className="flex flex-col justify-between p-6 sm:p-10 lg:col-span-7">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2.5 lg:hidden">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-brand-500 to-sky-500 text-white">
              <Sparkles className="h-4 w-4" />
            </div>
            <span className="text-base font-bold text-slate-900 dark:text-white">
              CareerX AI
            </span>
          </div>
          <div className="ml-auto">
            <ThemeToggle />
          </div>
        </div>

        {children}

        <div className="text-center text-xs text-slate-400 lg:text-left">
          Protected with JWT Bearer Auth &amp; bcrypt hashing
        </div>
      </div>
    </div>
  );
}
