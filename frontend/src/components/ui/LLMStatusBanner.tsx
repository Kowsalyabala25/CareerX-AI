import { useEffect, useState } from "react";
import { AlertTriangle, Cpu } from "lucide-react";
import { mentorService } from "../../services/careerxService";
import type { LLMStatus } from "../../types/api";
import { Badge } from "./Badge";

export function LLMStatusBanner() {
  const [status, setStatus] = useState<LLMStatus | null>(null);
  const [fetchError, setFetchError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    mentorService
      .getStatus()
      .then((res) => {
        if (active) {
          setStatus(res);
          setFetchError(null);
        }
      })
      .catch((err) => {
        if (active) {
          setFetchError(
            err instanceof Error
              ? err.message
              : "Backend API unreachable. Start the FastAPI server on port 8000."
          );
        }
      });
    return () => {
      active = false;
    };
  }, []);

  if (fetchError) {
    return (
      <div className="flex items-start gap-3 rounded-xl border border-rose-300/80 bg-rose-50/80 px-4 py-3 text-xs text-rose-900 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-200">
        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600 dark:text-rose-400" />
        <div>
          <p className="font-bold">AI Backend Connection Error</p>
          <p className="mt-0.5 leading-relaxed">{fetchError}</p>
        </div>
      </div>
    );
  }

  if (!status) return null;

  if (status.configured) {
    return (
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-emerald-200/80 bg-emerald-50/70 px-4 py-2.5 text-xs dark:border-emerald-500/30 dark:bg-emerald-500/10">
        <div className="flex items-center gap-2 text-emerald-800 dark:text-emerald-200">
          <Cpu className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
          <span className="font-semibold">{status.message}</span>
        </div>
        <Badge tone="emerald">Live LLM Connected</Badge>
      </div>
    );
  }

  return (
    <div className="flex items-start gap-3 rounded-xl border border-amber-300/80 bg-amber-50/80 px-4 py-3 text-xs text-amber-900 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-200">
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400" />
      <div>
        <p className="font-bold">Gemini / LLM API Key Not Configured</p>
        <p className="mt-0.5 leading-relaxed">
          {status.message} Create <code className="font-mono font-semibold">backend/.env</code> with{" "}
          <code className="font-mono font-semibold">GEMINI_API_KEY=your_key</code> (and{" "}
          <code className="font-mono font-semibold">LLM_PROVIDER=gemini</code>) and restart the backend server.
        </p>
      </div>
    </div>
  );
}
