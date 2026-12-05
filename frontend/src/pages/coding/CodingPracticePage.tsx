import { useCallback, useEffect, useMemo, useState, type KeyboardEvent } from "react";
import { useSearchParams } from "react-router-dom";
import {
  Award,
  CheckCircle2,
  Clock,
  Code2,
  History,
  Lightbulb,
  Play,
  RotateCcw,
  Send,
  Sparkles,
  Terminal,
  XCircle,
} from "lucide-react";
import { Badge } from "../../components/ui/Badge";
import { codingService } from "../../services/careerxService";
import type {
  CodeRunResponse,
  CodingLanguage,
  CodingProblemDetail,
  CodingProblemSummary,
  CodingSubmission,
} from "../../types/api";

const DIFFICULTY_TONE = {
  beginner: "emerald",
  intermediate: "amber",
  advanced: "rose",
} as const;

const LANGUAGE_LABELS: Record<CodingLanguage, string> = {
  python: "Python 3",
  java: "Java 21",
  c: "C (GCC 13)",
  cpp: "C++ (GCC 13)",
};

function formatDuration(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

export function CodingPracticePage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [problems, setProblems] = useState<CodingProblemSummary[]>([]);
  const [difficultyFilter, setDifficultyFilter] = useState("all");
  const [topicFilter, setTopicFilter] = useState("all");
  const [searchQuery, setSearchQuery] = useState("");

  const [activeProblem, setActiveProblem] = useState<CodingProblemDetail | null>(null);
  const [language, setLanguage] = useState<CodingLanguage>("python");
  const [code, setCode] = useState("");
  const [customStdin, setCustomStdin] = useState("");
  const [useCustomStdin, setUseCustomStdin] = useState(false);

  const [leftTab, setLeftTab] = useState<"description" | "hints" | "submissions">("description");
  const [revealedHints, setRevealedHints] = useState(0);
  const [showExplanation, setShowExplanation] = useState(false);

  const [submissions, setSubmissions] = useState<CodingSubmission[]>([]);
  const [runResult, setRunResult] = useState<CodeRunResponse | null>(null);
  const [submitResult, setSubmitResult] = useState<CodingSubmission | null>(null);
  const [running, setRunning] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [loadingProblem, setLoadingProblem] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [elapsedSeconds, setElapsedSeconds] = useState(0);

  const loadProblems = useCallback(async () => {
    const list = await codingService.listProblems();
    setProblems(list);
    return list;
  }, []);

  const selectProblem = useCallback(
    async (slug: string) => {
      setLoadingProblem(true);
      setError(null);
      setRunResult(null);
      setSubmitResult(null);
      setRevealedHints(0);
      setShowExplanation(false);
      setElapsedSeconds(0);
      try {
        const [detail, hist] = await Promise.all([
          codingService.getProblem(slug),
          codingService.listSubmissions(slug),
        ]);
        setActiveProblem(detail);
        setSubmissions(hist);
        setCode(detail.starter_code[language] ?? detail.starter_code.python ?? "");
        setSearchParams({ problem: slug }, { replace: true });
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load problem.");
      } finally {
        setLoadingProblem(false);
      }
    },
    [language, setSearchParams]
  );

  useEffect(() => {
    let active = true;
    loadProblems()
      .then((list) => {
        if (!active || list.length === 0) return;
        const requestedSlug = searchParams.get("problem");
        const initial = list.find((p) => p.slug === requestedSlug) ?? list[0];
        void selectProblem(initial.slug);
      })
      .catch((err) => {
        if (active) {
          setError(err instanceof Error ? err.message : "Unable to load coding problems.");
          setLoadingProblem(false);
        }
      });
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Active solve timer
  useEffect(() => {
    if (!activeProblem) return;
    const timer = window.setInterval(() => {
      setElapsedSeconds((prev) => prev + 1);
    }, 1000);
    return () => window.clearInterval(timer);
  }, [activeProblem?.slug]);

  const topics = useMemo(() => {
    const unique = Array.from(new Set(problems.map((p) => p.topic)));
    return ["all", ...unique];
  }, [problems]);

  const filteredProblems = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return problems.filter((p) => {
      if (difficultyFilter !== "all" && p.difficulty !== difficultyFilter) return false;
      if (topicFilter !== "all" && p.topic !== topicFilter) return false;
      if (
        q &&
        !p.title.toLowerCase().includes(q) &&
        !p.topic.toLowerCase().includes(q) &&
        !p.subtopic.toLowerCase().includes(q)
      ) {
        return false;
      }
      return true;
    });
  }, [problems, difficultyFilter, topicFilter, searchQuery]);

  const handleLanguageChange = (nextLang: CodingLanguage) => {
    setLanguage(nextLang);
    if (activeProblem) {
      setCode(activeProblem.starter_code[nextLang] ?? "");
    }
    setRunResult(null);
    setSubmitResult(null);
  };

  const handleEditorKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Tab") {
      e.preventDefault();
      const target = e.currentTarget;
      const start = target.selectionStart;
      const end = target.selectionEnd;
      const updated = code.slice(0, start) + "    " + code.slice(end);
      setCode(updated);
      window.requestAnimationFrame(() => {
        target.selectionStart = target.selectionEnd = start + 4;
      });
    }
  };

  const handleRunCode = async () => {
    if (!activeProblem || !code.trim()) return;
    setRunning(true);
    setSubmitResult(null);
    setError(null);
    try {
      const res = await codingService.runCode(activeProblem.slug, {
        language,
        source_code: code,
        custom_stdin: useCustomStdin ? customStdin : undefined,
      });
      setRunResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Execution failed.");
    } finally {
      setRunning(false);
    }
  };

  const handleSubmitCode = async () => {
    if (!activeProblem || !code.trim()) return;
    setSubmitting(true);
    setRunResult(null);
    setError(null);
    try {
      const res = await codingService.submitCode(activeProblem.slug, {
        language,
        source_code: code,
        time_taken_seconds: elapsedSeconds,
      });
      setSubmitResult(res);
      const [updatedProblems, updatedHistory, updatedDetail] = await Promise.all([
        loadProblems(),
        codingService.listSubmissions(activeProblem.slug),
        codingService.getProblem(activeProblem.slug),
      ]);
      setProblems(updatedProblems);
      setSubmissions(updatedHistory);
      setActiveProblem(updatedDetail);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Submission evaluation failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-5 animate-fade-up">
      {/* Problem Selector Bar */}
      <div className="cx-card p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={difficultyFilter}
              onChange={(e) => setDifficultyFilter(e.target.value)}
              className="cx-input w-auto py-1.5 text-xs"
              aria-label="Filter by difficulty"
            >
              <option value="all">All Levels</option>
              <option value="beginner">Beginner</option>
              <option value="intermediate">Intermediate</option>
              <option value="advanced">Advanced</option>
            </select>

            <select
              value={topicFilter}
              onChange={(e) => setTopicFilter(e.target.value)}
              className="cx-input w-auto py-1.5 text-xs"
              aria-label="Filter by topic"
            >
              {topics.map((t) => (
                <option key={t} value={t}>
                  {t === "all" ? "All Topics" : t}
                </option>
              ))}
            </select>

            <input
              type="text"
              placeholder="Search 50+ problems..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="cx-input w-48 py-1.5 text-xs"
              aria-label="Search coding problems"
            />
          </div>

          <div className="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
            <Code2 className="h-4 w-4 text-brand-500" />
            <span>
              Showing {filteredProblems.length} · {problems.filter((p) => p.solved).length}/{problems.length} Solved
            </span>
          </div>
        </div>

        <div className="mt-3 flex gap-2 overflow-x-auto pb-1">
          {filteredProblems.map((prob) => {
            const isActive = activeProblem?.slug === prob.slug;
            return (
              <button
                key={prob.slug}
                type="button"
                onClick={() => void selectProblem(prob.slug)}
                className={`flex shrink-0 items-center gap-2 rounded-xl border px-3 py-2 text-left text-xs transition-all ${
                  isActive
                    ? "border-brand-500 bg-brand-50 text-brand-700 dark:bg-brand-500/15 dark:text-brand-300"
                    : "border-slate-200 bg-slate-50/60 text-slate-700 hover:border-brand-300 dark:border-slate-800 dark:bg-surface-elevatedDark/50 dark:text-slate-300"
                }`}
              >
                {prob.solved && (
                  <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-emerald-500" />
                )}
                <span className="font-semibold">{prob.title}</span>
                <Badge tone={DIFFICULTY_TONE[prob.difficulty]}>{prob.difficulty}</Badge>
              </button>
            );
          })}
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
          {error}
        </div>
      )}

      {/* Main Split Workspace */}
      {loadingProblem || !activeProblem ? (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          <div className="cx-card h-[520px] animate-pulse lg:col-span-5" />
          <div className="cx-card h-[520px] animate-pulse lg:col-span-7" />
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          {/* Left Panel: Problem Details, Hints, Submissions */}
          <section className="cx-card flex flex-col overflow-hidden lg:col-span-5">
            <div className="flex border-b border-slate-200/80 px-4 pt-3 dark:border-slate-800">
              {[
                { key: "description", label: "Problem" },
                { key: "hints", label: `Hints (${activeProblem.hints.length})` },
                { key: "submissions", label: `Submissions (${submissions.length})` },
              ].map((tab) => (
                <button
                  key={tab.key}
                  type="button"
                  onClick={() =>
                    setLeftTab(tab.key as "description" | "hints" | "submissions")
                  }
                  className={`border-b-2 px-3 pb-2.5 text-xs font-semibold transition-colors ${
                    leftTab === tab.key
                      ? "border-brand-500 text-brand-600 dark:text-brand-300"
                      : "border-transparent text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200"
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            <div className="flex-1 space-y-4 overflow-y-auto p-5">
              {leftTab === "description" && (
                <>
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge tone={DIFFICULTY_TONE[activeProblem.difficulty]}>
                        {activeProblem.difficulty}
                      </Badge>
                      <Badge tone="cyan">{activeProblem.topic}</Badge>
                      <Badge tone="slate">{activeProblem.subtopic}</Badge>
                      <Badge tone="brand">+{activeProblem.xp_reward} XP</Badge>
                      {activeProblem.solved && <Badge tone="emerald">Solved</Badge>}
                    </div>
                    <h2 className="mt-2.5 text-xl font-bold text-slate-900 dark:text-white">
                      {activeProblem.title}
                    </h2>
                  </div>

                  <p className="text-sm leading-relaxed text-slate-700 dark:text-slate-300">
                    {activeProblem.description}
                  </p>

                  <div className="space-y-3 rounded-xl border border-slate-200/80 bg-slate-50/70 p-3.5 text-xs dark:border-slate-800 dark:bg-surface-elevatedDark/50">
                    <div>
                      <p className="font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                        Input Format
                      </p>
                      <p className="mt-1 whitespace-pre-line text-slate-700 dark:text-slate-300">
                        {activeProblem.input_format}
                      </p>
                    </div>
                    <div>
                      <p className="font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                        Output Format
                      </p>
                      <p className="mt-1 whitespace-pre-line text-slate-700 dark:text-slate-300">
                        {activeProblem.output_format}
                      </p>
                    </div>
                    <div>
                      <p className="font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                        Constraints
                      </p>
                      <p className="mt-1 whitespace-pre-line font-mono text-slate-700 dark:text-slate-300">
                        {activeProblem.constraints}
                      </p>
                    </div>
                  </div>

                  <div className="space-y-2.5">
                    <p className="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                      Sample Test Cases ({activeProblem.total_test_cases} total evaluated)
                    </p>
                    {activeProblem.sample_test_cases.map((tc, i) => (
                      <div
                        key={i}
                        className="rounded-xl border border-slate-200/80 bg-slate-50/70 p-3 font-mono text-xs dark:border-slate-800 dark:bg-surface-elevatedDark/60"
                      >
                        <p className="text-[11px] font-semibold text-slate-500">
                          Sample #{i + 1}
                        </p>
                        <p className="mt-1 text-slate-800 dark:text-slate-200">
                          <span className="text-slate-400">Input: </span>
                          <span className="whitespace-pre-wrap">{tc.input.trim()}</span>
                        </p>
                        <p className="mt-1 text-emerald-600 dark:text-emerald-400">
                          <span className="text-slate-400">Expected: </span>
                          {tc.expected}
                        </p>
                      </div>
                    ))}
                  </div>
                </>
              )}

              {leftTab === "hints" && (
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
                      <Lightbulb className="h-4 w-4 text-amber-500" />
                      Progressive Hints
                    </h3>
                    {revealedHints < activeProblem.hints.length && (
                      <button
                        type="button"
                        onClick={() => setRevealedHints((c) => c + 1)}
                        className="cx-btn-secondary px-3 py-1.5 text-xs"
                      >
                        Reveal Next Hint
                      </button>
                    )}
                  </div>

                  {revealedHints === 0 ? (
                    <p className="rounded-xl border border-dashed border-slate-300 p-4 text-xs text-slate-500 dark:border-slate-700 dark:text-slate-400">
                      Try designing your approach first, or click "Reveal Next Hint" for a nudge.
                    </p>
                  ) : (
                    <ul className="space-y-2.5">
                      {activeProblem.hints.slice(0, revealedHints).map((hint, idx) => (
                        <li
                          key={idx}
                          className="rounded-xl border border-amber-200/80 bg-amber-50/70 p-3 text-xs text-amber-900 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-200"
                        >
                          <span className="font-bold">Hint {idx + 1}: </span>
                          {hint}
                        </li>
                      ))}
                    </ul>
                  )}

                  <div className="border-t border-slate-200 pt-4 dark:border-slate-800">
                    <button
                      type="button"
                      onClick={() => setShowExplanation((prev) => !prev)}
                      className="cx-btn-secondary text-xs"
                    >
                      {showExplanation ? "Hide Approach Explanation" : "View Solution Explanation"}
                    </button>

                    {showExplanation && (
                      <div className="mt-3 space-y-2 rounded-xl border border-brand-200 bg-brand-50/60 p-4 text-xs dark:border-brand-500/30 dark:bg-brand-500/10">
                        <p className="leading-relaxed text-slate-800 dark:text-slate-200">
                          {activeProblem.explanation}
                        </p>
                        <div className="flex flex-wrap gap-3 pt-1 font-mono text-[11px] text-brand-700 dark:text-brand-300">
                          <span>Time: {activeProblem.time_complexity}</span>
                          <span>Space: {activeProblem.space_complexity}</span>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              )}

              {leftTab === "submissions" && (
                <div className="space-y-3">
                  <h3 className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
                    <History className="h-4 w-4 text-brand-500" />
                    Submission History
                  </h3>
                  {submissions.length === 0 ? (
                    <p className="rounded-xl border border-dashed border-slate-300 p-4 text-xs text-slate-500 dark:border-slate-700">
                      No submissions recorded yet for this problem.
                    </p>
                  ) : (
                    <ul className="space-y-2.5">
                      {submissions.map((sub) => (
                        <li
                          key={sub.id}
                          className="rounded-xl border border-slate-200/80 p-3 text-xs dark:border-slate-800"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <div className="flex items-center gap-2">
                              <Badge tone={sub.is_accepted ? "emerald" : "rose"}>
                                {sub.status.replace("_", " ")}
                              </Badge>
                              <span className="font-mono font-semibold uppercase text-slate-600 dark:text-slate-300">
                                {sub.language}
                              </span>
                            </div>
                            <span className="font-mono text-slate-500">
                              {sub.passed_tests}/{sub.total_tests} ({sub.accuracy_percent}%)
                            </span>
                          </div>
                          <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500 dark:text-slate-400">
                            <span>
                              Runtime: {sub.runtime_ms}ms · Solve time: {formatDuration(sub.time_taken_seconds)}
                            </span>
                            <button
                              type="button"
                              onClick={() => {
                                setLanguage(sub.language);
                                setCode(sub.source_code);
                              }}
                              className="font-semibold text-brand-600 hover:underline dark:text-brand-400"
                            >
                              Load into editor
                            </button>
                          </div>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              )}
            </div>
          </section>

          {/* Right Panel: Code Editor & Evaluation Console */}
          <section className="cx-card flex flex-col overflow-hidden lg:col-span-7">
            {/* Editor Toolbar */}
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200/80 px-4 py-3 dark:border-slate-800">
              <div className="flex items-center gap-2">
                <select
                  value={language}
                  onChange={(e) => handleLanguageChange(e.target.value as CodingLanguage)}
                  className="cx-input w-auto py-1.5 text-xs font-semibold"
                  aria-label="Programming language"
                >
                  {(Object.keys(LANGUAGE_LABELS) as CodingLanguage[]).map((lang) => (
                    <option key={lang} value={lang}>
                      {LANGUAGE_LABELS[lang]}
                    </option>
                  ))}
                </select>

                <button
                  type="button"
                  onClick={() =>
                    setCode(activeProblem.starter_code[language] ?? "")
                  }
                  className="cx-btn-secondary px-2.5 py-1.5 text-xs"
                  title="Reset to starter code"
                >
                  <RotateCcw className="h-3.5 w-3.5" />
                  Reset
                </button>
              </div>

              <div className="flex items-center gap-3">
                <div className="flex items-center gap-1.5 rounded-lg bg-slate-100 px-2.5 py-1 font-mono text-xs text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                  <Clock className="h-3.5 w-3.5 text-brand-500" />
                  <span>{formatDuration(elapsedSeconds)}</span>
                </div>

                <button
                  type="button"
                  disabled={running || submitting}
                  onClick={() => void handleRunCode()}
                  className="cx-btn-secondary px-3 py-1.5 text-xs"
                >
                  <Play className="h-3.5 w-3.5 text-emerald-500" />
                  {running ? "Running..." : "Run Tests"}
                </button>

                <button
                  type="button"
                  disabled={running || submitting}
                  onClick={() => void handleSubmitCode()}
                  className="cx-btn-primary px-3.5 py-1.5 text-xs"
                >
                  <Send className="h-3.5 w-3.5" />
                  {submitting ? "Evaluating..." : "Submit"}
                </button>
              </div>
            </div>

            {/* Code Textarea */}
            <div className="relative bg-slate-950">
              <textarea
                value={code}
                onChange={(e) => setCode(e.target.value)}
                onKeyDown={handleEditorKeyDown}
                spellCheck={false}
                rows={15}
                aria-label="Code editor"
                className="w-full resize-y bg-slate-950 p-4 font-mono text-xs leading-6 text-slate-100 focus:outline-none sm:text-[13px]"
              />
            </div>

            {/* Custom Stdin Toggle */}
            <div className="border-t border-slate-200/80 px-4 py-2.5 dark:border-slate-800">
              <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-slate-600 dark:text-slate-300">
                <input
                  type="checkbox"
                  checked={useCustomStdin}
                  onChange={(e) => setUseCustomStdin(e.target.checked)}
                  className="rounded border-slate-300 text-brand-600 focus:ring-brand-500"
                />
                Test with custom stdin
              </label>
              {useCustomStdin && (
                <textarea
                  rows={2}
                  value={customStdin}
                  onChange={(e) => setCustomStdin(e.target.value)}
                  placeholder="Enter custom input lines..."
                  className="cx-input mt-2 font-mono text-xs"
                />
              )}
            </div>

            {/* Evaluation Output Console */}
            {(runResult || submitResult) && (
              <div className="border-t border-slate-200/80 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-surface-elevatedDark/40">
                {submitResult && (
                  <div className="space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        {submitResult.is_accepted ? (
                          <CheckCircle2 className="h-5 w-5 text-emerald-500" />
                        ) : (
                          <XCircle className="h-5 w-5 text-rose-500" />
                        )}
                        <span className="text-sm font-bold text-slate-900 dark:text-white">
                          {submitResult.is_accepted
                            ? "Accepted — All Test Cases Passed"
                            : `Status: ${submitResult.status.replace("_", " ").toUpperCase()}`}
                        </span>
                      </div>
                      <div className="flex items-center gap-2 font-mono text-xs">
                        <Badge tone={submitResult.is_accepted ? "emerald" : "amber"}>
                          {submitResult.passed_tests}/{submitResult.total_tests} Passed (
                          {submitResult.accuracy_percent}%)
                        </Badge>
                        <Badge tone="slate">{submitResult.runtime_ms}ms</Badge>
                        <Badge tone="cyan">{submitResult.execution_engine}</Badge>
                      </div>
                    </div>

                    {submitResult.newly_unlocked_badges.length > 0 && (
                      <div className="flex items-center gap-2 rounded-xl border border-brand-200 bg-brand-50 px-3 py-2 text-xs font-semibold text-brand-700 dark:border-brand-500/30 dark:bg-brand-500/15 dark:text-brand-300">
                        <Award className="h-4 w-4" />
                        Badge Unlocked: {submitResult.newly_unlocked_badges.join(", ")}
                      </div>
                    )}

                    {submitResult.error_message && (
                      <pre className="overflow-x-auto rounded-xl bg-slate-950 p-3 font-mono text-xs text-rose-300">
                        {submitResult.error_message}
                      </pre>
                    )}

                    <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                      {submitResult.test_results.map((tc) => (
                        <div
                          key={tc.case_number}
                          className={`rounded-xl border p-2.5 text-xs ${
                            tc.passed
                              ? "border-emerald-200 bg-emerald-50/70 dark:border-emerald-500/30 dark:bg-emerald-500/10"
                              : "border-rose-200 bg-rose-50/70 dark:border-rose-500/30 dark:bg-rose-500/10"
                          }`}
                        >
                          <div className="flex items-center justify-between font-semibold">
                            <span>
                              Case #{tc.case_number} {tc.is_hidden ? "(Hidden)" : "(Sample)"}
                            </span>
                            <span className="font-mono">{tc.status}</span>
                          </div>
                          {!tc.is_hidden && tc.actual_output !== null && (
                            <div className="mt-1.5 space-y-0.5 font-mono text-[11px]">
                              <p>Expected: {tc.expected_output}</p>
                              <p>Actual: {tc.actual_output || "(empty)"}</p>
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {runResult && (
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-300">
                        <Terminal className="h-4 w-4 text-brand-500" />
                        Run Output ({runResult.engine} · {runResult.runtime_ms}ms)
                      </span>
                      <Badge tone={runResult.status === "accepted" || runResult.status === "ok" ? "emerald" : "rose"}>
                        {runResult.status.replace("_", " ")}
                      </Badge>
                    </div>

                    {(runResult.compile_output || runResult.stderr) && (
                      <pre className="overflow-x-auto rounded-xl bg-slate-950 p-3 font-mono text-xs text-rose-300">
                        {runResult.compile_output || runResult.stderr}
                      </pre>
                    )}

                    {useCustomStdin && (
                      <pre className="overflow-x-auto rounded-xl bg-slate-950 p-3 font-mono text-xs text-emerald-300">
                        {runResult.stdout || "(no output)"}
                      </pre>
                    )}

                    {runResult.results.length > 0 && (
                      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                        {runResult.results.map((tc) => (
                          <div
                            key={tc.case_number}
                            className={`rounded-xl border p-2.5 text-xs ${
                              tc.passed
                                ? "border-emerald-200 bg-emerald-50/70 dark:border-emerald-500/30 dark:bg-emerald-500/10"
                                : "border-rose-200 bg-rose-50/70 dark:border-rose-500/30 dark:bg-rose-500/10"
                            }`}
                          >
                            <div className="flex items-center justify-between font-semibold">
                              <span>Sample #{tc.case_number}</span>
                              <span>{tc.passed ? "Passed" : tc.status}</span>
                            </div>
                            <div className="mt-1 font-mono text-[11px]">
                              <p>Expected: {tc.expected_output}</p>
                              <p>Actual: {tc.actual_output || "(empty)"}</p>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            )}

            {!runResult && !submitResult && (
              <div className="flex items-center gap-2 border-t border-slate-200/80 px-4 py-2.5 text-xs text-slate-500 dark:border-slate-800 dark:text-slate-400">
                <Sparkles className="h-3.5 w-3.5 text-brand-500" />
                <span>
                  Click <strong>Run Tests</strong> to verify sample cases or{" "}
                  <strong>Submit</strong> to evaluate against all hidden cases and update your readiness score.
                </span>
              </div>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
