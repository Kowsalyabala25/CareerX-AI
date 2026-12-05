import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  ArrowLeft,
  ArrowRight,
  Award,
  Bookmark,
  CalendarCheck,
  CheckCircle2,
  Clock,
  History,
  Layers,
  PlayCircle,
  Timer,
  XCircle,
} from "lucide-react";
import { Badge } from "../../components/ui/Badge";
import { ProgressBar } from "../../components/ui/ProgressBar";
import { assessmentService, quizService } from "../../services/careerxService";
import type {
  AssessmentCatalogResponse,
  QuizAttemptResult,
  QuizAttemptSummary,
  QuizDetail,
  QuizSummary,
  TopicAssessmentHistoryItem,
  TopicAssessmentResult,
  TopicAssessmentSession,
  TopicCatalogItem,
  WeeklyAssessmentCatalog,
} from "../../types/api";

function formatTimer(sec: number): string {
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

export function QuizzesPage() {
  const [searchParams] = useSearchParams();
  const initialTab = searchParams.get("tab") === "weekly" ? "weekly" : "assessments";
  const [section, setSection] = useState<"assessments" | "weekly" | "quick_quizzes" | "history">(
    initialTab
  );
  const [catFilter, setCatFilter] = useState<"All" | "Java" | "DSA" | "Aptitude">("All");

  // Topic-Wise & Weekly Assessments State
  const [catalog, setCatalog] = useState<AssessmentCatalogResponse | null>(null);
  const [weeklyCatalog, setWeeklyCatalog] = useState<WeeklyAssessmentCatalog | null>(null);
  const [weeklyCounts, setWeeklyCounts] = useState<Record<"Java" | "DSA" | "Aptitude", number>>({
    Java: 15,
    DSA: 15,
    Aptitude: 20,
  });
  const [topicHistory, setTopicHistory] = useState<TopicAssessmentHistoryItem[]>([]);
  const [selectedConfig, setSelectedConfig] = useState<
    Record<string, { difficulty: "all" | "beginner" | "intermediate" | "advanced"; count: number; duration: number }>
  >({});

  // Active One-Question-At-A-Time Runner
  const [activeSession, setActiveSession] = useState<TopicAssessmentSession | null>(null);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [selections, setSelections] = useState<Record<number, number | null>>({});
  const [markedReview, setMarkedReview] = useState<Record<number, boolean>>({});
  const [remainingSeconds, setRemainingSeconds] = useState(0);
  const [totalSeconds, setTotalSeconds] = useState(0);
  const [topicResult, setTopicResult] = useState<TopicAssessmentResult | null>(null);

  // Legacy Quick Quizzes State
  const [quickQuizzes, setQuickQuizzes] = useState<QuizSummary[]>([]);
  const [quickHistory, setQuickHistory] = useState<QuizAttemptSummary[]>([]);
  const [activeQuickQuiz, setActiveQuickQuiz] = useState<QuizDetail | null>(null);
  const [quickAnswers, setQuickAnswers] = useState<Record<number, number>>({});
  const [quickResult, setQuickResult] = useState<QuizAttemptResult | null>(null);

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    try {
      const [catRes, weeklyRes, histRes, qList, qHist] = await Promise.all([
        assessmentService.getCatalog(),
        assessmentService.getWeeklyCatalog(),
        assessmentService.listHistory(),
        quizService.listQuizzes(),
        quizService.listHistory(),
      ]);
      setCatalog(catRes);
      setWeeklyCatalog(weeklyRes);
      setTopicHistory(histRes);
      setQuickQuizzes(qList);
      setQuickHistory(qHist);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load assessments.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const getCfg = (item: TopicCatalogItem) => {
    const key = `${item.category}:${item.topic}`;
    return (
      selectedConfig[key] ?? {
        difficulty: "all" as const,
        count: Math.min(10, item.total_questions),
        duration: 10,
      }
    );
  };

  const setCfg = (
    item: TopicCatalogItem,
    patch: Partial<{ difficulty: "all" | "beginner" | "intermediate" | "advanced"; count: number; duration: number }>
  ) => {
    const key = `${item.category}:${item.topic}`;
    const prev = getCfg(item);
    setSelectedConfig((all) => ({ ...all, [key]: { ...prev, ...patch } }));
  };

  const handleStartTopicAssessment = async (item: TopicCatalogItem) => {
    const cfg = getCfg(item);
    setError(null);
    try {
      const session = await assessmentService.startAssessment({
        category: item.category,
        topic: item.topic,
        difficulty: cfg.difficulty,
        question_count: cfg.count,
        duration_minutes: cfg.duration,
      });
      setActiveSession(session);
      setTopicResult(null);
      setCurrentIdx(0);
      setSelections({});
      setMarkedReview({});
      const total = session.duration_minutes * 60;
      setTotalSeconds(total);
      setRemainingSeconds(total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start assessment.");
    }
  };

  const handleStartWeeklyTest = async (category: "Java" | "DSA" | "Aptitude") => {
    setError(null);
    try {
      const qCount = weeklyCounts[category] ?? 15;
      const session = await assessmentService.startWeeklyTest(category, qCount);
      setActiveSession(session);
      setTopicResult(null);
      setCurrentIdx(0);
      setSelections({});
      setMarkedReview({});
      const total = session.duration_minutes * 60;
      setTotalSeconds(total);
      setRemainingSeconds(total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start weekly test.");
    }
  };

  const handleSelectOption = (itemId: number, optIdx: number) => {
    setSelections((prev) => ({ ...prev, [itemId]: optIdx }));
    if (activeSession) {
      void assessmentService.saveProgress(activeSession.id, {
        item_id: itemId,
        selected_option_index: optIdx,
      });
    }
  };

  const handleToggleMarkReview = (itemId: number) => {
    const next = !markedReview[itemId];
    setMarkedReview((prev) => ({ ...prev, [itemId]: next }));
    if (activeSession) {
      void assessmentService.saveProgress(activeSession.id, {
        item_id: itemId,
        marked_for_review: next,
      });
    }
  };

  const handleSubmitTopicAssessment = useCallback(
    async (timedOut = false) => {
      if (!activeSession || submitting) return;
      setSubmitting(true);
      try {
        const answers = activeSession.questions.map((q) => ({
          item_id: q.item_id,
          selected_option_index: selections[q.item_id] ?? null,
          marked_for_review: Boolean(markedReview[q.item_id]),
        }));
        const result = await assessmentService.submitAssessment(activeSession.id, {
          answers,
          time_taken_seconds: Math.max(1, totalSeconds - remainingSeconds),
          timed_out: timedOut,
        });
        setTopicResult(result);
        setActiveSession(null);
        await loadAll();
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to submit assessment.");
      } finally {
        setSubmitting(false);
      }
    },
    [activeSession, loadAll, markedReview, remainingSeconds, selections, submitting, totalSeconds]
  );

  // Countdown Timer for Active Topic Assessment
  useEffect(() => {
    if (!activeSession) return;
    if (remainingSeconds <= 0) {
      void handleSubmitTopicAssessment(true);
      return;
    }
    const id = window.setInterval(() => setRemainingSeconds((s) => s - 1), 1000);
    return () => window.clearInterval(id);
  }, [activeSession, remainingSeconds, handleSubmitTopicAssessment]);

  const handleStartQuickQuiz = async (slug: string) => {
    const detail = await quizService.getQuiz(slug);
    setActiveQuickQuiz(detail);
    setQuickAnswers({});
    setQuickResult(null);
    const total = detail.duration_minutes * 60;
    setTotalSeconds(total);
    setRemainingSeconds(total);
  };

  const handleSubmitQuickQuiz = async () => {
    if (!activeQuickQuiz || submitting) return;
    setSubmitting(true);
    try {
      const res = await quizService.submitQuiz(activeQuickQuiz.slug, {
        answers: activeQuickQuiz.questions.map((q) => ({
          question_id: q.id,
          selected_option_index: quickAnswers[q.id] ?? null,
        })),
        time_taken_seconds: 60,
        timed_out: false,
      });
      setQuickResult(res);
      setActiveQuickQuiz(null);
      await loadAll();
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return <div className="cx-card h-80 animate-pulse p-6" />;
  }

  // 1. Active One-Question-At-A-Time Topic Assessment Runner
  if (activeSession) {
    const q = activeSession.questions[currentIdx];
    const answeredCount = activeSession.questions.filter(
      (it) => selections[it.item_id] !== undefined && selections[it.item_id] !== null
    ).length;
    const markedCount = activeSession.questions.filter(
      (it) => markedReview[it.item_id]
    ).length;

    return (
      <div className="space-y-5 animate-fade-up">
        <div className="cx-card flex flex-wrap items-center justify-between gap-3 p-4">
          <div>
            <div className="flex items-center gap-2">
              <Badge tone="brand">{activeSession.category}</Badge>
              <Badge tone="cyan">{activeSession.topic}</Badge>
            </div>
            <p className="mt-1 text-xs text-slate-500">
              Question {currentIdx + 1} of {activeSession.question_count} · {answeredCount} answered · {markedCount} marked for review
            </p>
          </div>

          <div className="flex items-center gap-3">
            <div
              className={`flex items-center gap-1.5 rounded-xl px-3 py-1.5 font-mono text-sm font-bold ${
                remainingSeconds <= 60
                  ? "bg-rose-50 text-rose-600 dark:bg-rose-500/15 dark:text-rose-300"
                  : "bg-brand-50 text-brand-700 dark:bg-brand-500/15 dark:text-brand-300"
              }`}
            >
              <Clock className="h-4 w-4" />
              <span>{formatTimer(remainingSeconds)}</span>
            </div>

            <button
              type="button"
              disabled={submitting}
              onClick={() => void handleSubmitTopicAssessment(false)}
              className="cx-btn-primary text-xs"
            >
              {submitting ? "Grading..." : "Submit Assessment"}
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          {/* Question Card */}
          <div className="cx-card flex flex-col justify-between p-6 lg:col-span-8">
            <div>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs font-bold text-brand-600 dark:text-brand-400">
                    Q{currentIdx + 1}
                  </span>
                  <Badge tone="slate">{q.subtopic}</Badge>
                  <Badge tone="amber">{q.difficulty}</Badge>
                </div>

                <button
                  type="button"
                  onClick={() => handleToggleMarkReview(q.item_id)}
                  className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-semibold transition-colors ${
                    markedReview[q.item_id]
                      ? "border-amber-400 bg-amber-50 text-amber-700 dark:border-amber-500/50 dark:bg-amber-500/15 dark:text-amber-300"
                      : "border-slate-200 text-slate-600 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300"
                  }`}
                >
                  <Bookmark className="h-3.5 w-3.5" />
                  {markedReview[q.item_id] ? "Marked for Review" : "Mark for Review"}
                </button>
              </div>

              <p className="mt-4 text-base font-bold leading-relaxed text-slate-900 dark:text-white">
                {q.prompt}
              </p>

              {q.code_snippet && (
                <pre className="mt-3 overflow-x-auto rounded-xl bg-slate-950 p-4 font-mono text-xs text-slate-100">
                  {q.code_snippet}
                </pre>
              )}

              <div className="mt-5 space-y-2.5">
                {q.options.map((opt, optIdx) => {
                  const isSelected = selections[q.item_id] === optIdx;
                  return (
                    <button
                      key={optIdx}
                      type="button"
                      onClick={() => handleSelectOption(q.item_id, optIdx)}
                      className={`flex w-full items-center gap-3 rounded-xl border px-4 py-3 text-left text-sm transition-all ${
                        isSelected
                          ? "border-brand-500 bg-brand-50 font-semibold text-brand-800 dark:bg-brand-500/20 dark:text-brand-200"
                          : "border-slate-200 hover:border-brand-300 dark:border-slate-800 dark:text-slate-200"
                      }`}
                    >
                      <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-current font-mono text-xs font-bold">
                        {String.fromCharCode(65 + optIdx)}
                      </span>
                      <span>{opt}</span>
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="mt-6 flex items-center justify-between border-t border-slate-100 pt-4 dark:border-slate-800">
              <button
                type="button"
                disabled={currentIdx === 0}
                onClick={() => setCurrentIdx((i) => Math.max(0, i - 1))}
                className="cx-btn-secondary px-3.5 py-2 text-xs disabled:opacity-40"
              >
                <ArrowLeft className="h-4 w-4" /> Previous
              </button>

              <button
                type="button"
                disabled={currentIdx >= activeSession.questions.length - 1}
                onClick={() =>
                  setCurrentIdx((i) => Math.min(activeSession.questions.length - 1, i + 1))
                }
                className="cx-btn-primary px-3.5 py-2 text-xs disabled:opacity-40"
              >
                Next <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          </div>

          {/* Question Navigator Palette */}
          <aside className="cx-card p-5 lg:col-span-4">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
              Question Navigator
            </h3>
            <div className="mt-3 grid grid-cols-5 gap-2">
              {activeSession.questions.map((it, idx) => {
                const isAns =
                  selections[it.item_id] !== undefined && selections[it.item_id] !== null;
                const isRev = Boolean(markedReview[it.item_id]);
                const isCur = idx === currentIdx;

                let cls =
                  "border-slate-200 bg-white text-slate-600 dark:border-slate-700 dark:bg-surface-elevatedDark dark:text-slate-300";
                if (isRev) {
                  cls =
                    "border-amber-400 bg-amber-100 text-amber-800 dark:border-amber-500/60 dark:bg-amber-500/20 dark:text-amber-300";
                } else if (isAns) {
                  cls =
                    "border-emerald-400 bg-emerald-100 text-emerald-800 dark:border-emerald-500/50 dark:bg-emerald-500/20 dark:text-emerald-300";
                }

                return (
                  <button
                    key={it.item_id}
                    type="button"
                    onClick={() => setCurrentIdx(idx)}
                    className={`rounded-xl border py-2 font-mono text-xs font-bold transition-all ${cls} ${
                      isCur ? "ring-2 ring-brand-500 ring-offset-1 dark:ring-offset-slate-900" : ""
                    }`}
                  >
                    {idx + 1}
                  </button>
                );
              })}
            </div>

            <div className="mt-5 space-y-2 border-t border-slate-100 pt-4 text-[11px] text-slate-500 dark:border-slate-800 dark:text-slate-400">
              <p className="flex items-center gap-2">
                <span className="h-3 w-3 rounded bg-emerald-400" /> Answered ({answeredCount})
              </p>
              <p className="flex items-center gap-2">
                <span className="h-3 w-3 rounded bg-amber-400" /> Marked for Review ({markedCount})
              </p>
              <p className="flex items-center gap-2">
                <span className="h-3 w-3 rounded border border-slate-400" /> Unanswered (
                {activeSession.question_count - answeredCount})
              </p>
            </div>
          </aside>
        </div>
      </div>
    );
  }

  // 2. Topic Assessment Post-Submission Review
  if (topicResult) {
    return (
      <div className="space-y-5 animate-fade-up">
        <div className="cx-card p-6">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <Badge tone={topicResult.score_percent >= 70 ? "emerald" : "amber"}>
                {topicResult.timed_out ? "Auto-Submitted (Time Expired)" : "Assessment Complete"}
              </Badge>
              <h2 className="mt-2 text-2xl font-bold text-slate-900 dark:text-white">
                {topicResult.category} → {topicResult.topic}
              </h2>
              <p className="mt-1 text-xs text-slate-500">
                Correct: {topicResult.correct_count} · Incorrect: {topicResult.incorrect_count} · Unanswered: {topicResult.unanswered_count} · Time: {formatTimer(topicResult.time_taken_seconds)} · +{topicResult.xp_earned} XP
              </p>
            </div>

            <div className="flex items-center gap-4">
              <div className="text-right">
                <p className="font-mono text-4xl font-extrabold text-brand-600 dark:text-brand-300">
                  {topicResult.score_percent}%
                </p>
                <p className="text-xs text-slate-500">Accuracy</p>
              </div>
              <button
                type="button"
                onClick={() => setTopicResult(null)}
                className="cx-btn-secondary text-xs"
              >
                <ArrowLeft className="h-4 w-4" /> Back to Catalog
              </button>
            </div>
          </div>

          {topicResult.newly_unlocked_badges.length > 0 && (
            <div className="mt-4 flex items-center gap-2 rounded-xl border border-brand-200 bg-brand-50 px-3.5 py-2.5 text-xs font-semibold text-brand-700 dark:border-brand-500/30 dark:bg-brand-500/15 dark:text-brand-300">
              <Award className="h-4 w-4" />
              Badge Unlocked: {topicResult.newly_unlocked_badges.join(", ")}
            </div>
          )}
        </div>

        <div className="space-y-3">
          {topicResult.review.map((item, idx) => (
            <div key={item.item_id} className="cx-card p-5">
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-start gap-2.5">
                  {item.is_correct ? (
                    <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-500" />
                  ) : (
                    <XCircle className="mt-0.5 h-5 w-5 shrink-0 text-rose-500" />
                  )}
                  <div>
                    <p className="text-sm font-bold text-slate-900 dark:text-white">
                      {idx + 1}. {item.prompt}
                    </p>
                    <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                      Your Answer:{" "}
                      <span className="font-semibold">
                        {item.selected_option_index !== null
                          ? item.options[item.selected_option_index]
                          : "Unanswered"}
                      </span>{" "}
                      · Correct Answer:{" "}
                      <span className="font-semibold text-emerald-600 dark:text-emerald-400">
                        {item.options[item.correct_option_index]}
                      </span>
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-1.5">
                  <Badge tone="slate">{item.subtopic}</Badge>
                  <Badge tone="amber">{item.difficulty}</Badge>
                </div>
              </div>
              <div className="mt-3 rounded-xl border border-slate-200/80 bg-slate-50/70 p-3 text-xs leading-relaxed text-slate-700 dark:border-slate-800 dark:bg-surface-elevatedDark/50 dark:text-slate-300">
                <strong>Explanation: </strong>
                {item.explanation}
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  // 3. Legacy Quick Quiz Active / Result View
  if (activeQuickQuiz) {
    return (
      <div className="space-y-4 animate-fade-up">
        <div className="cx-card flex items-center justify-between p-4">
          <h2 className="text-base font-bold text-slate-900 dark:text-white">
            {activeQuickQuiz.title}
          </h2>
          <button
            type="button"
            disabled={submitting}
            onClick={() => void handleSubmitQuickQuiz()}
            className="cx-btn-primary text-xs"
          >
            Submit Quick Quiz
          </button>
        </div>
        {activeQuickQuiz.questions.map((q, i) => (
          <div key={q.id} className="cx-card p-5">
            <p className="text-sm font-bold text-slate-900 dark:text-white">
              {i + 1}. {q.prompt}
            </p>
            <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-2">
              {q.options.map((opt, oi) => (
                <button
                  key={oi}
                  type="button"
                  onClick={() => setQuickAnswers((p) => ({ ...p, [q.id]: oi }))}
                  className={`rounded-xl border px-3 py-2 text-left text-xs ${
                    quickAnswers[q.id] === oi
                      ? "border-brand-500 bg-brand-50 dark:bg-brand-500/20"
                      : "border-slate-200 dark:border-slate-800"
                  }`}
                >
                  {opt}
                </button>
              ))}
            </div>
          </div>
        ))}
      </div>
    );
  }

  if (quickResult) {
    return (
      <div className="space-y-4 animate-fade-up">
        <div className="cx-card flex items-center justify-between p-6">
          <div>
            <h2 className="text-xl font-bold text-slate-900 dark:text-white">
              {quickResult.quiz_title} — {quickResult.score_percent}%
            </h2>
            <p className="text-xs text-slate-500">
              {quickResult.correct_count}/{quickResult.total_questions} correct
            </p>
          </div>
          <button type="button" onClick={() => setQuickResult(null)} className="cx-btn-secondary text-xs">
            Back
          </button>
        </div>
        {quickResult.review.map((r, i) => (
          <div key={r.question_id} className="cx-card p-4 text-xs">
            <p className="font-bold text-slate-900 dark:text-white">{i + 1}. {r.prompt}</p>
            <p className="mt-1 text-emerald-600 dark:text-emerald-400">
              Correct: {r.options[r.correct_option_index]}
            </p>
            <p className="mt-1 text-slate-600 dark:text-slate-300">{r.explanation}</p>
          </div>
        ))}
      </div>
    );
  }

  // 4. Main Catalog View
  const filteredTopics = (catalog?.topics ?? []).filter(
    (t) => catFilter === "All" || t.category === catFilter
  );

  return (
    <div className="space-y-6 animate-fade-up">
      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
          {error}
        </div>
      )}

      {/* Bank Summary Header */}
      {catalog && (
        <div className="cx-card flex flex-wrap items-center justify-between gap-4 p-5">
          <div>
            <div className="flex items-center gap-2">
              <Badge tone="brand">{catalog.total_questions} Bank Questions</Badge>
              {Object.entries(catalog.category_counts).map(([cat, cnt]) => (
                <Badge key={cat} tone="cyan">
                  {cat}: {cnt} Qs
                </Badge>
              ))}
            </div>
            <h2 className="mt-2 text-lg font-bold text-slate-900 dark:text-white">
              Topic-Wise Timed Assessments &amp; Question Bank
            </h2>
          </div>

          <div className="flex flex-wrap gap-2">
            {[
              { key: "assessments", label: "Topic Assessments", icon: Layers },
              {
                key: "weekly",
                label: `Weekly Tests (${weeklyCatalog?.completed_count ?? 0}/${weeklyCatalog?.total_count ?? 3})`,
                icon: CalendarCheck,
              },
              { key: "quick_quizzes", label: "CS & Mixed Quizzes", icon: Timer },
              { key: "history", label: `History (${topicHistory.length + quickHistory.length})`, icon: History },
            ].map((t) => {
              const Icon = t.icon;
              return (
                <button
                  key={t.key}
                  type="button"
                  onClick={() => setSection(t.key as typeof section)}
                  className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-semibold transition-all ${
                    section === t.key
                      ? "bg-brand-600 text-white"
                      : "border border-slate-200 bg-white text-slate-600 dark:border-slate-800 dark:bg-surface-dark dark:text-slate-300"
                  }`}
                >
                  <Icon className="h-3.5 w-3.5" />
                  {t.label}
                </button>
              );
            })}
          </div>
        </div>
      )}

      {section === "assessments" && (
        <>
          <div className="flex flex-wrap gap-2">
            {(["All", "Java", "DSA", "Aptitude"] as const).map((cat) => (
              <button
                key={cat}
                type="button"
                onClick={() => setCatFilter(cat)}
                className={`rounded-xl px-3.5 py-1.5 text-xs font-semibold transition-colors ${
                  catFilter === cat
                    ? "bg-brand-50 text-brand-700 dark:bg-brand-500/20 dark:text-brand-300"
                    : "text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800"
                }`}
              >
                {cat === "All"
                  ? "All Categories"
                  : `${cat} (${catalog?.category_counts[cat] ?? 0} Qs)`}
              </button>
            ))}
          </div>

          <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-3">
            {filteredTopics.map((item) => {
              const cfg = getCfg(item);
              return (
                <article
                  key={`${item.category}-${item.topic}`}
                  className="cx-card-interactive flex flex-col justify-between p-5"
                >
                  <div>
                    <div className="flex items-center justify-between gap-2">
                      <Badge tone="brand">{item.category}</Badge>
                      <span className="font-mono text-xs font-semibold text-slate-500">
                        {item.total_questions} Questions
                      </span>
                    </div>

                    <h3 className="mt-2.5 text-base font-bold text-slate-900 dark:text-white">
                      {item.topic} Assessment
                    </h3>
                    <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">
                      Covers: {item.subtopics.slice(0, 4).join(", ")}
                    </p>

                    {item.best_score !== null && (
                      <div className="mt-3">
                        <div className="mb-1 flex justify-between text-[11px]">
                          <span className="text-slate-500">Best ({item.attempts_count} attempts)</span>
                          <span className="font-mono font-bold text-emerald-600 dark:text-emerald-400">
                            {item.best_score}%
                          </span>
                        </div>
                        <ProgressBar value={item.best_score} colorClass="bg-emerald-500" heightClass="h-1.5" />
                      </div>
                    )}

                    {/* Configurable Difficulty, Count, Duration */}
                    <div className="mt-4 grid grid-cols-3 gap-2 text-xs">
                      <div>
                        <label className="mb-1 block text-[10px] font-semibold uppercase text-slate-400">
                          Level
                        </label>
                        <select
                          value={cfg.difficulty}
                          onChange={(e) =>
                            setCfg(item, {
                              difficulty: e.target.value as typeof cfg.difficulty,
                            })
                          }
                          className="cx-input py-1.5 text-[11px]"
                        >
                          <option value="all">Mixed</option>
                          {item.beginner_count > 0 && <option value="beginner">Beginner ({item.beginner_count})</option>}
                          {item.intermediate_count > 0 && <option value="intermediate">Interm. ({item.intermediate_count})</option>}
                          {item.advanced_count > 0 && <option value="advanced">Adv. ({item.advanced_count})</option>}
                        </select>
                      </div>

                      <div>
                        <label className="mb-1 block text-[10px] font-semibold uppercase text-slate-400">
                          Questions
                        </label>
                        <select
                          value={cfg.count}
                          onChange={(e) =>
                            setCfg(item, { count: Number(e.target.value) })
                          }
                          className="cx-input py-1.5 text-[11px]"
                        >
                          {[5, 8, 10, 12, 15].map((n) => (
                            <option key={n} value={Math.min(n, item.total_questions)}>
                              {Math.min(n, item.total_questions)} Qs
                            </option>
                          ))}
                        </select>
                      </div>

                      <div>
                        <label className="mb-1 block text-[10px] font-semibold uppercase text-slate-400">
                          Timer
                        </label>
                        <select
                          value={cfg.duration}
                          onChange={(e) =>
                            setCfg(item, { duration: Number(e.target.value) })
                          }
                          className="cx-input py-1.5 text-[11px]"
                        >
                          {[5, 10, 15, 20].map((m) => (
                            <option key={m} value={m}>
                              {m} min
                            </option>
                          ))}
                        </select>
                      </div>
                    </div>
                  </div>

                  <button
                    type="button"
                    onClick={() => void handleStartTopicAssessment(item)}
                    className="cx-btn-primary mt-4 w-full py-2 text-xs"
                  >
                    <PlayCircle className="h-4 w-4" />
                    Start Topic Assessment
                  </button>
                </article>
              );
            })}
          </div>
        </>
      )}

      {section === "weekly" && weeklyCatalog && (
        <div className="space-y-5">
          <div className="cx-card flex flex-wrap items-center justify-between gap-4 p-5">
            <div>
              <div className="flex items-center gap-2">
                <Badge tone="brand">{weeklyCatalog.week_key}</Badge>
                <span className="text-xs font-semibold text-slate-500 dark:text-slate-400">
                  {weeklyCatalog.week_label}
                </span>
              </div>
              <h3 className="mt-2 text-lg font-bold text-slate-900 dark:text-white">
                Weekly Java, DSA &amp; Aptitude Benchmarks (15–20 Questions)
              </h3>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                Complete all 3 timed benchmarks this week. XP is awarded once per track per week to prevent duplicate farming.
              </p>
            </div>
            <div className="min-w-[200px]">
              <div className="mb-1 flex justify-between text-xs font-semibold">
                <span className="text-slate-600 dark:text-slate-300">Weekly Completion</span>
                <span className="font-mono text-brand-600 dark:text-brand-300">
                  {weeklyCatalog.completed_count}/{weeklyCatalog.total_count}
                </span>
              </div>
              <ProgressBar
                value={(weeklyCatalog.completed_count / Math.max(1, weeklyCatalog.total_count)) * 100}
              />
            </div>
          </div>

          <div className="grid grid-cols-1 gap-5 md:grid-cols-3">
            {weeklyCatalog.tests.map((wt) => {
              const selectedCount = weeklyCounts[wt.category] ?? wt.question_count;
              return (
                <article
                  key={wt.category}
                  className="cx-card-interactive flex flex-col justify-between p-5"
                >
                  <div>
                    <div className="flex items-center justify-between gap-2">
                      <Badge tone={wt.completed ? "emerald" : "brand"}>
                        {wt.completed ? "Completed This Week" : `${wt.category} Track`}
                      </Badge>
                      <span className="font-mono text-xs font-bold text-brand-600 dark:text-brand-300">
                        {wt.xp_already_claimed ? "XP Claimed" : `Up to +${wt.xp_reward} XP`}
                      </span>
                    </div>

                    <h4 className="mt-3 text-base font-bold text-slate-900 dark:text-white">
                      {wt.title}
                    </h4>
                    <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                      {wt.description}
                    </p>

                    {wt.best_score !== null && (
                      <div className="mt-4 rounded-xl border border-emerald-200/70 bg-emerald-50/60 p-3 dark:border-emerald-500/20 dark:bg-emerald-500/10">
                        <div className="flex items-center justify-between text-xs">
                          <span className="font-medium text-emerald-700 dark:text-emerald-300">
                            Best Weekly Score ({wt.attempts_count} run{wt.attempts_count === 1 ? "" : "s"})
                          </span>
                          <span className="font-mono font-bold text-emerald-700 dark:text-emerald-300">
                            {wt.best_score}%
                          </span>
                        </div>
                      </div>
                    )}

                    <div className="mt-4 grid grid-cols-2 gap-2 text-xs">
                      <div>
                        <label className="mb-1 block text-[10px] font-semibold uppercase text-slate-400">
                          Questions
                        </label>
                        <select
                          value={selectedCount}
                          onChange={(e) =>
                            setWeeklyCounts((prev) => ({
                              ...prev,
                              [wt.category]: Number(e.target.value),
                            }))
                          }
                          className="cx-input py-1.5 text-xs"
                        >
                          <option value={15}>15 Questions</option>
                          <option value={18}>18 Questions</option>
                          <option value={20}>20 Questions</option>
                        </select>
                      </div>
                      <div>
                        <label className="mb-1 block text-[10px] font-semibold uppercase text-slate-400">
                          Timer Limit
                        </label>
                        <div className="cx-input flex items-center gap-1.5 bg-slate-50 py-1.5 font-mono text-xs dark:bg-surface-elevatedDark">
                          <Clock className="h-3.5 w-3.5 text-slate-400" />
                          {wt.duration_minutes} min
                        </div>
                      </div>
                    </div>
                  </div>

                  <div className="mt-5 flex gap-2">
                    <button
                      type="button"
                      onClick={() => void handleStartWeeklyTest(wt.category)}
                      className="cx-btn-primary flex-1 py-2 text-xs"
                    >
                      <PlayCircle className="h-4 w-4" />
                      {wt.completed ? "Retake Test" : "Start Weekly Test"}
                    </button>
                    {wt.latest_attempt_id && (
                      <button
                        type="button"
                        onClick={async () => {
                          const detail = await assessmentService.getAttemptDetail(wt.latest_attempt_id!);
                          setTopicResult(detail);
                        }}
                        className="cx-btn-secondary px-3 py-2 text-xs"
                      >
                        Review
                      </button>
                    )}
                  </div>
                </article>
              );
            })}
          </div>
        </div>
      )}

      {section === "quick_quizzes" && (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {quickQuizzes.map((qz) => (
            <div key={qz.slug} className="cx-card flex flex-col justify-between p-5">
              <div>
                <Badge tone="cyan">{qz.category}</Badge>
                <h3 className="mt-2 text-base font-bold text-slate-900 dark:text-white">
                  {qz.title}
                </h3>
                <p className="mt-1 text-xs text-slate-500">{qz.description}</p>
              </div>
              <button
                type="button"
                onClick={() => void handleStartQuickQuiz(qz.slug)}
                className="cx-btn-secondary mt-4 text-xs"
              >
                Launch Quiz ({qz.question_count} Qs)
              </button>
            </div>
          ))}
        </div>
      )}

      {section === "history" && (
        <div className="cx-card divide-y divide-slate-200/70 overflow-hidden dark:divide-slate-800">
          {topicHistory.length === 0 && quickHistory.length === 0 ? (
            <p className="p-6 text-sm text-slate-500">
              No assessment history yet. Complete any topic assessment to view your attempt log.
            </p>
          ) : (
            topicHistory.map((att) => (
              <div
                key={att.id}
                className="flex flex-wrap items-center justify-between gap-3 px-6 py-4 text-xs"
              >
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge tone="brand">{att.category}</Badge>
                    {att.assessment_type === "weekly" && (
                      <Badge tone="emerald">Weekly · {att.week_key}</Badge>
                    )}
                    {att.assessment_type === "aptitude_speed" && (
                      <Badge tone="cyan">Speed Game</Badge>
                    )}
                    {att.assessment_type === "weak_topic" && (
                      <Badge tone="amber">Weak-Topic Drill</Badge>
                    )}
                    <span className="text-sm font-bold text-slate-900 dark:text-white">
                      {att.topic}
                    </span>
                  </div>
                  <p className="mt-1 text-slate-500">
                    {att.correct_count}/{att.question_count} correct · {formatTimer(att.time_taken_seconds)} · +{att.xp_earned} XP
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <span className="font-mono text-lg font-bold text-slate-900 dark:text-white">
                    {att.score_percent}%
                  </span>
                  <button
                    type="button"
                    onClick={async () => {
                      const detail = await assessmentService.getAttemptDetail(att.id);
                      setTopicResult(detail);
                    }}
                    className="cx-btn-secondary px-3 py-1.5 text-xs"
                  >
                    Review Answers
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
