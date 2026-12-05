import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  ArrowLeft,
  CheckCircle2,
  Database,
  Layers,
  Server,
} from "lucide-react";
import { Badge } from "../../components/ui/Badge";
import { modulesService } from "../../services/careerxService";
import type { ModuleContract } from "../../types/api";

export function ModuleWorkspacePage({ slug }: { slug: string }) {
  const navigate = useNavigate();
  const [contract, setContract] = useState<ModuleContract | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    modulesService
      .getContract(slug)
      .then((res) => {
        if (active) {
          setContract(res);
          setError(null);
        }
      })
      .catch((err) => {
        if (active) {
          setError(err instanceof Error ? err.message : "Failed to load module contract.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [slug]);

  if (loading) {
    return <div className="cx-card h-72 animate-pulse p-6" />;
  }

  if (error || !contract) {
    return (
      <div className="cx-card p-6">
        <p className="text-sm text-rose-500">{error ?? "Module not found."}</p>
        <button
          type="button"
          onClick={() => navigate("/dashboard")}
          className="cx-btn-secondary mt-4"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Dashboard
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-fade-up">
      <div className="cx-card p-6 sm:p-8">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-2xl">
            <div className="flex items-center gap-2">
              <Badge tone="brand">{contract.stage} Module</Badge>
              <Badge tone="cyan">API Contract Active</Badge>
            </div>
            <h2 className="mt-3 text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
              {contract.title}
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
              {contract.summary}
            </p>
          </div>
          <button
            type="button"
            onClick={() => navigate("/dashboard")}
            className="cx-btn-secondary text-xs"
          >
            <ArrowLeft className="h-4 w-4" />
            Return to Dashboard
          </button>
        </div>

        <div className="mt-8 grid grid-cols-1 gap-5 lg:grid-cols-3">
          {/* Planned FastAPI Endpoints */}
          <div className="rounded-xl border border-slate-200/80 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-surface-elevatedDark/60">
            <h3 className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
              <Server className="h-4 w-4 text-brand-500" />
              Backend API Endpoints
            </h3>
            <ul className="mt-3 space-y-2">
              {contract.planned_endpoints.map((ep) => (
                <li
                  key={ep}
                  className="rounded-lg border border-slate-200/80 bg-white px-3 py-2 font-mono text-xs text-slate-700 dark:border-slate-700/80 dark:bg-surface-dark dark:text-slate-200"
                >
                  {ep}
                </li>
              ))}
            </ul>
          </div>

          {/* PostgreSQL Data Dependencies */}
          <div className="rounded-xl border border-slate-200/80 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-surface-elevatedDark/60">
            <h3 className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
              <Database className="h-4 w-4 text-sky-500" />
              Database Models Linked
            </h3>
            <ul className="mt-3 space-y-2">
              {contract.data_dependencies.map((dep) => (
                <li
                  key={dep}
                  className="flex items-center gap-2 rounded-lg border border-slate-200/80 bg-white px-3 py-2 font-mono text-xs text-slate-700 dark:border-slate-700/80 dark:bg-surface-dark dark:text-slate-200"
                >
                  <Layers className="h-3.5 w-3.5 text-sky-500" />
                  {dep}
                </li>
              ))}
            </ul>
          </div>

          {/* Capabilities */}
          <div className="rounded-xl border border-slate-200/80 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-surface-elevatedDark/60">
            <h3 className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
              <CheckCircle2 className="h-4 w-4 text-emerald-500" />
              Integrated Capabilities
            </h3>
            <ul className="mt-3 space-y-2.5">
              {contract.capabilities.map((cap) => (
                <li
                  key={cap}
                  className="flex items-start gap-2 text-xs leading-relaxed text-slate-700 dark:text-slate-300"
                >
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-500" />
                  <span>{cap}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
