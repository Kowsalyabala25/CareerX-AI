import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  AlertCircle,
  CheckCircle2,
  FileCheck2,
  History,
  Info,
  Upload,
} from "lucide-react";
import { Badge } from "../../components/ui/Badge";
import { ProgressBar } from "../../components/ui/ProgressBar";
import { atsService } from "../../services/careerxService";
import type { ATSAnalysisReport } from "../../types/api";

export function ATSAnalyzerPage() {
  const [file, setFile] = useState<File | null>(null);
  const [targetRole, setTargetRole] = useState("Software Development Engineer");
  const [jobDescription, setJobDescription] = useState("");
  const [activeReport, setActiveReport] = useState<ATSAnalysisReport | null>(null);
  const [history, setHistory] = useState<ATSAnalysisReport[]>([]);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadHistory = useCallback(async () => {
    try {
      const list = await atsService.listHistory();
      setHistory(list);
      if (list.length > 0 && !activeReport) {
        setActiveReport(list[0]);
      }
    } catch {
      // ignore initial error
    }
  }, [activeReport]);

  useEffect(() => {
    void loadHistory();
  }, [loadHistory]);

  const handleAnalyze = async (e: FormEvent) => {
    e.preventDefault();
    if (!file) {
      setError("Please select a .pdf or .docx resume file.");
      return;
    }
    if (jobDescription.trim().length < 20) {
      setError("Please paste at least 20 characters of the target job description.");
      return;
    }
    setAnalyzing(true);
    setError(null);
    try {
      const report = await atsService.analyzeResume(
        file,
        jobDescription.trim(),
        targetRole.trim()
      );
      setActiveReport(report);
      const updated = await atsService.listHistory();
      setHistory(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to analyze resume.");
    } finally {
      setAnalyzing(false);
    }
  };

  return (
    <div className="space-y-6 animate-fade-up">
      {/* Transparency Disclaimer */}
      <div className="flex items-start gap-3 rounded-xl border border-sky-200/80 bg-sky-50/70 px-4 py-3 text-xs text-sky-900 dark:border-sky-500/30 dark:bg-sky-500/10 dark:text-sky-200">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-sky-600 dark:text-sky-400" />
        <p>
          <strong>Transparent Estimated Compatibility Score:</strong> Different employers configure proprietary ATS parsers and filters differently. This analyzer provides an{" "}
          <strong>estimated compatibility score</strong> (50% JD keyword match + 25% section completeness + 25% quantified impact) rather than reproducing any employer&apos;s proprietary system.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Upload & Job Description Form */}
        <form onSubmit={handleAnalyze} className="cx-card space-y-4 p-6 lg:col-span-5">
          <div className="flex items-center gap-2">
            <FileCheck2 className="h-5 w-5 text-brand-500" />
            <h2 className="text-base font-bold text-slate-900 dark:text-white">
              Upload Resume &amp; Compare JD
            </h2>
          </div>

          {error && (
            <div className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
              {error}
            </div>
          )}

          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              Resume File (.pdf or .docx, max 5 MB)
            </label>
            <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50/70 px-4 py-6 text-center transition-colors hover:border-brand-400 dark:border-slate-700 dark:bg-surface-elevatedDark/50">
              <Upload className="h-6 w-6 text-brand-500" />
              <span className="mt-2 text-xs font-semibold text-slate-700 dark:text-slate-200">
                {file ? file.name : "Choose PDF or DOCX resume"}
              </span>
              <input
                type="file"
                accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                onChange={(e) => setFile(e.target.files?.[0] ?? null)}
                className="hidden"
              />
            </label>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              Target Role
            </label>
            <input
              type="text"
              value={targetRole}
              onChange={(e) => setTargetRole(e.target.value)}
              className="cx-input text-xs"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              Job Description
            </label>
            <textarea
              rows={7}
              required
              placeholder="Paste the job description requirements, skills, and responsibilities here..."
              value={jobDescription}
              onChange={(e) => setJobDescription(e.target.value)}
              className="cx-input text-xs"
            />
          </div>

          <button
            type="submit"
            disabled={analyzing}
            className="cx-btn-primary w-full text-xs"
          >
            {analyzing ? "Extracting Text & Scoring..." : "Analyze Estimated Compatibility"}
          </button>

          {history.length > 0 && (
            <div className="border-t border-slate-200/80 pt-4 dark:border-slate-800">
              <p className="flex items-center gap-1.5 text-xs font-bold text-slate-600 dark:text-slate-300">
                <History className="h-3.5 w-3.5 text-brand-500" />
                Recent Scans ({history.length})
              </p>
              <ul className="mt-2 space-y-1.5">
                {history.slice(0, 5).map((item) => (
                  <li key={item.id}>
                    <button
                      type="button"
                      onClick={() => setActiveReport(item)}
                      className={`flex w-full items-center justify-between rounded-lg px-2.5 py-2 text-left text-xs ${
                        activeReport?.id === item.id
                          ? "bg-brand-50 text-brand-700 dark:bg-brand-500/15 dark:text-brand-300"
                          : "hover:bg-slate-100 dark:hover:bg-slate-800"
                      }`}
                    >
                      <span className="truncate font-medium">{item.filename}</span>
                      <span className="font-mono font-bold">{item.estimated_score}%</span>
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </form>

        {/* Analysis Report Panel */}
        <div className="lg:col-span-7">
          {!activeReport ? (
            <div className="cx-card flex h-96 flex-col items-center justify-center p-8 text-center">
              <FileCheck2 className="h-9 w-9 text-brand-500" />
              <h3 className="mt-3 text-base font-bold text-slate-900 dark:text-white">
                Ready for Resume Compatibility Analysis
              </h3>
              <p className="mt-1 max-w-md text-xs text-slate-500 dark:text-slate-400">
                Upload your PDF or DOCX resume and paste a job description to inspect keyword overlap, skill gaps, and section-wise feedback.
              </p>
            </div>
          ) : (
            <div className="space-y-5">
              {/* Transparent Score Card */}
              <section className="cx-card p-6">
                <div className="flex flex-wrap items-center justify-between gap-4">
                  <div>
                    <Badge tone="brand">Estimated ATS Compatibility</Badge>
                    <h3 className="mt-2 text-xl font-bold text-slate-900 dark:text-white">
                      {activeReport.filename} ({activeReport.file_type.toUpperCase()})
                    </h3>
                    <p className="mt-1 text-xs text-slate-500">
                      Target: {activeReport.target_role} · Extracted {activeReport.extracted_char_count.toLocaleString()} chars · Engine: {activeReport.ai_feedback_used}
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="font-mono text-4xl font-extrabold text-brand-600 dark:text-brand-300">
                      {activeReport.estimated_score}%
                    </p>
                    <p className="text-[11px] font-semibold uppercase text-slate-400">
                      Estimated Score
                    </p>
                  </div>
                </div>

                <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-3">
                  {[
                    {
                      label: "Keyword Match (50%)",
                      value: activeReport.keyword_match_score,
                      color: "bg-brand-500",
                    },
                    {
                      label: "Section Completeness (25%)",
                      value: activeReport.section_completeness_score,
                      color: "bg-sky-500",
                    },
                    {
                      label: "Quantified Impact (25%)",
                      value: activeReport.impact_metrics_score,
                      color: "bg-emerald-500",
                    },
                  ].map((m) => (
                    <div key={m.label}>
                      <div className="mb-1 flex justify-between text-xs">
                        <span className="text-slate-600 dark:text-slate-300">{m.label}</span>
                        <span className="font-mono font-bold">{m.value}%</span>
                      </div>
                      <ProgressBar value={m.value} colorClass={m.color} />
                    </div>
                  ))}
                </div>
              </section>

              {/* Matched vs Missing Keywords & Skill Gaps */}
              <section className="cx-card grid grid-cols-1 gap-5 p-6 sm:grid-cols-2">
                <div>
                  <h4 className="text-xs font-bold uppercase tracking-wider text-emerald-600 dark:text-emerald-400">
                    Matched Keywords ({activeReport.matched_keywords.length})
                  </h4>
                  <div className="mt-2.5 flex flex-wrap gap-1.5">
                    {activeReport.matched_keywords.length === 0 ? (
                      <span className="text-xs text-slate-400">None detected</span>
                    ) : (
                      activeReport.matched_keywords.map((kw) => (
                        <Badge key={kw} tone="emerald">
                          {kw}
                        </Badge>
                      ))
                    )}
                  </div>
                </div>

                <div>
                  <h4 className="text-xs font-bold uppercase tracking-wider text-rose-600 dark:text-rose-400">
                    Missing Keywords &amp; Skill Gaps ({activeReport.missing_keywords.length})
                  </h4>
                  <div className="mt-2.5 flex flex-wrap gap-1.5">
                    {activeReport.missing_keywords.length === 0 ? (
                      <span className="text-xs text-emerald-500">All key terms covered!</span>
                    ) : (
                      activeReport.missing_keywords.map((kw) => (
                        <Badge key={kw} tone="rose">
                          {kw}
                        </Badge>
                      ))
                    )}
                  </div>
                </div>
              </section>

              {/* Section-wise Feedback */}
              <section className="cx-card space-y-3 p-6">
                <h4 className="text-sm font-bold text-slate-900 dark:text-white">
                  Section-Wise Improvement Feedback
                </h4>
                {activeReport.section_feedback.map((item, idx) => (
                  <div
                    key={idx}
                    className="flex items-start gap-3 rounded-xl border border-slate-200/80 p-3.5 text-xs dark:border-slate-800"
                  >
                    {item.status === "strong" ? (
                      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" />
                    ) : (
                      <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-500" />
                    )}
                    <div>
                      <p className="font-bold text-slate-900 dark:text-white">
                        {item.section}
                      </p>
                      <p className="mt-0.5 text-slate-600 dark:text-slate-300">
                        {item.feedback}
                      </p>
                    </div>
                  </div>
                ))}
              </section>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
