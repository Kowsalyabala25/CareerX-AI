import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  ArrowLeft,
  Award,
  Bug,
  Calendar,
  CheckCircle2,
  Clock,
  Crown,
  Flame,
  History,
  Lock,
  PlayCircle,
  Send,
  Sparkles,
  Target,
  Terminal,
  Trophy,
  XCircle,
  Zap,
} from "lucide-react";
import { Badge } from "../../components/ui/Badge";
import { ProgressBar } from "../../components/ui/ProgressBar";
import { assessmentService, gamificationService } from "../../services/careerxService";
import type {
  ChallengeSubmitResult,
  ChallengeType,
  DailyGameCard,
  GamificationOverview,
  GamifiedChallenge,
  TopicAssessmentResult,
  TopicAssessmentSession,
} from "../../types/api";

const TYPE_LABELS: Record<ChallengeType, string> = {
  daily_coding: "Daily Coding",
  debugging: "Debugging Game",
  find_output: "Predict Output",
  identify_error: "Find the Error",
};

function formatClock(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

export function GamifiedLearningPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [overview, setOverview] = useState<GamificationOverview | null>(null);
  const [activeTab, setActiveTab] = useState<"arena" | "badges" | "leaderboard">("arena");
  const [typeFilter, setTypeFilter] = useState<string>(searchParams.get("type") || "all");
  const [selectedChallenge, setSelectedChallenge] = useState<GamifiedChallenge | null>(null);

  const [codeDraft, setCodeDraft] = useState("");
  const [selectedOption, setSelectedOption] = useState<number | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<ChallengeSubmitResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [elapsedSec, setElapsedSec] = useState(0);

  // Quick Timed Daily Games (Aptitude Speed Test & Weak-Topic Challenge)
  const [quickSession, setQuickSession] = useState<TopicAssessmentSession | null>(null);
  const [quickSelections, setQuickSelections] = useState<Record<number, number | null>>({});
  const [quickRemaining, setQuickRemaining] = useState(0);
  const [quickTotalSec, setQuickTotalSec] = useState(0);
  const [quickResult, setQuickResult] = useState<TopicAssessmentResult | null>(null);
  const [quickSubmitting, setQuickSubmitting] = useState(false);

  const loadOverview = useCallback(
    async (filterType = typeFilter) => {
      try {
        const res = await gamificationService.getOverview(filterType);
        setOverview(res);
        setError(null);
        return res;
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load challenges.");
        return null;
      } finally {
        setLoading(false);
      }
    },
    [typeFilter]
  );

  const handleLaunchQuickGame = useCallback(async (gameType: "aptitude_speed" | "weak_topic") => {
    setError(null);
    setQuickResult(null);
    try {
      const session = await gamificationService.startQuickGame(gameType);
      setQuickSession(session);
      setQuickSelections({});
      const total = session.duration_minutes * 60;
      setQuickTotalSec(total);
      setQuickRemaining(total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not launch daily game.");
    }
  }, []);

  useEffect(() => {
    const slugParam = searchParams.get("slug");
    const quickParam = searchParams.get("quick");

    if (quickParam === "aptitude_speed" || quickParam === "weak_topic") {
      void handleLaunchQuickGame(quickParam);
      setSearchParams({}, { replace: true });
    }

    void loadOverview(typeFilter).then((res) => {
      if (res && res.challenges.length > 0) {
        const target = slugParam
          ? res.challenges.find((c) => c.slug === slugParam) ?? res.challenges[0]
          : res.challenges[0];
        setSelectedChallenge(target);
        setCodeDraft(target.code_snippet);
        setSelectedOption(null);
        setResult(null);
      }
    });
  }, [typeFilter, loadOverview, searchParams, setSearchParams, handleLaunchQuickGame]);

  useEffect(() => {
    if (!selectedChallenge) return;
    setElapsedSec(0);
    const id = window.setInterval(() => setElapsedSec((s) => s + 1), 1000);
    return () => window.clearInterval(id);
  }, [selectedChallenge?.slug]);

  const handleSubmitQuickGame = useCallback(
    async (timedOut = false) => {
      if (!quickSession || quickSubmitting) return;
      setQuickSubmitting(true);
      try {
        const answers = quickSession.questions.map((q) => ({
          item_id: q.item_id,
          selected_option_index: quickSelections[q.item_id] ?? null,
          marked_for_review: false,
        }));
        const res = await assessmentService.submitAssessment(quickSession.id, {
          answers,
          time_taken_seconds: Math.max(1, quickTotalSec - quickRemaining),
          timed_out: timedOut,
        });
        setQuickResult(res);
        setQuickSession(null);
        await loadOverview(typeFilter);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to submit daily game.");
      } finally {
        setQuickSubmitting(false);
      }
    },
    [
      loadOverview,
      quickRemaining,
      quickSelections,
      quickSession,
      quickSubmitting,
      quickTotalSec,
      typeFilter,
    ]
  );

  useEffect(() => {
    if (!quickSession) return;
    if (quickRemaining <= 0) {
      void handleSubmitQuickGame(true);
      return;
    }
    const id = window.setInterval(() => setQuickRemaining((s) => s - 1), 1000);
    return () => window.clearInterval(id);
  }, [quickSession, quickRemaining, handleSubmitQuickGame]);

  const handleSelectChallenge = (ch: GamifiedChallenge) => {
    setQuickSession(null);
    setQuickResult(null);
    setSelectedChallenge(ch);
    setCodeDraft(ch.code_snippet);
    setSelectedOption(null);
    setResult(null);
    setError(null);
  };

  const handlePlayDailyGameCard = (card: DailyGameCard) => {
    if (card.game_type === "aptitude_speed" || card.game_type === "weak_topic") {
      void handleLaunchQuickGame(card.game_type);
      return;
    }
    setQuickSession(null);
    setQuickResult(null);
    setActiveTab("arena");
    setTypeFilter(card.game_type);
    if (overview && card.challenge_slug) {
      const target = overview.challenges.find((c) => c.slug === card.challenge_slug);
      if (target) handleSelectChallenge(target);
    }
  };

  const handleSubmit = async () => {
    if (!selectedChallenge) return;
    setSubmitting(true);
    setError(null);
    try {
      const isCodeChallenge =
        selectedChallenge.challenge_type === "daily_coding" ||
        selectedChallenge.challenge_type === "debugging";

      const res = await gamificationService.submitChallenge(selectedChallenge.slug, {
        source_code: isCodeChallenge ? codeDraft : undefined,
        selected_option_index: isCodeChallenge ? undefined : selectedOption,
        time_taken_seconds: elapsedSec,
      });
      setResult(res);
      await loadOverview(typeFilter);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Evaluation failed.");
    } finally {
      setSubmitting(false);
    }
  };

  if (loading && !overview) {
    return <div className="cx-card h-80 animate-pulse p-6" />;
  }

  // Active Aptitude Speed Test / Weak-Topic Challenge Runner
  if (quickSession) {
    return (
      <div className="space-y-5 animate-fade-up">
        <div className="cx-card flex flex-wrap items-center justify-between gap-3 p-5">
          <div>
            <Badge tone="brand">
              {quickSession.assessment_type === "aptitude_speed"
                ? "Aptitude Speed Test"
                : "Weak-Topic Challenge"}
            </Badge>
            <h2 className="mt-1.5 text-lg font-bold text-slate-900 dark:text-white">
              {quickSession.category} · {quickSession.topic}
            </h2>
            <p className="text-xs text-slate-500">
              {quickSession.question_count} questions · real-time grading + streak credit
            </p>
          </div>
          <div className="flex items-center gap-3">
            <div
              className={`flex items-center gap-1.5 rounded-xl px-3 py-1.5 font-mono text-sm font-bold ${
                quickRemaining <= 45
                  ? "bg-rose-50 text-rose-600 dark:bg-rose-500/15 dark:text-rose-300"
                  : "bg-slate-100 text-slate-800 dark:bg-slate-800 dark:text-slate-100"
              }`}
            >
              <Clock className="h-4 w-4" />
              {formatClock(quickRemaining)}
            </div>
            <button
              type="button"
              disabled={quickSubmitting}
              onClick={() => void handleSubmitQuickGame(false)}
              className="cx-btn-primary text-xs"
            >
              {quickSubmitting ? "Grading..." : "Finish & Claim XP"}
            </button>
          </div>
        </div>

        <div className="space-y-4">
          {quickSession.questions.map((q, idx) => (
            <div key={q.item_id} className="cx-card p-5">
              <div className="mb-2 flex items-center gap-2 text-[11px]">
                <Badge tone="cyan">{q.topic}</Badge>
                <Badge tone="slate">{q.difficulty}</Badge>
              </div>
              <p className="text-sm font-bold text-slate-900 dark:text-white">
                {idx + 1}. {q.prompt}
              </p>
              {q.code_snippet && (
                <pre className="mt-3 overflow-x-auto rounded-xl bg-slate-950 p-3.5 font-mono text-xs text-slate-100">
                  {q.code_snippet}
                </pre>
              )}
              <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-2">
                {q.options.map((opt, oi) => (
                  <button
                    key={oi}
                    type="button"
                    onClick={() =>
                      setQuickSelections((prev) => ({ ...prev, [q.item_id]: oi }))
                    }
                    className={`flex items-center gap-2.5 rounded-xl border px-3.5 py-2.5 text-left text-xs transition-all ${
                      quickSelections[q.item_id] === oi
                        ? "border-brand-500 bg-brand-50 font-semibold text-brand-800 dark:bg-brand-500/20 dark:text-brand-200"
                        : "border-slate-200 hover:border-brand-300 dark:border-slate-800 dark:text-slate-300"
                    }`}
                  >
                    <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-md border border-current font-mono text-[10px] font-bold">
                      {String.fromCharCode(65 + oi)}
                    </span>
                    <span>{opt}</span>
                  </button>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  // Quick Game Post-Submit Review
  if (quickResult) {
    return (
      <div className="space-y-4 animate-fade-up">
        <div className="cx-card flex flex-wrap items-center justify-between gap-4 p-6">
          <div>
            <Badge tone={quickResult.score_percent >= 60 ? "emerald" : "amber"}>
              {quickResult.assessment_type === "aptitude_speed"
                ? "Aptitude Speed Test Complete"
                : "Weak-Topic Challenge Complete"}
            </Badge>
            <h2 className="mt-2 text-xl font-bold text-slate-900 dark:text-white">
              {quickResult.category} · {quickResult.topic} — {quickResult.score_percent}%
            </h2>
            <p className="mt-1 text-xs text-slate-500">
              {quickResult.correct_count}/{quickResult.question_count} correct ·{" "}
              {formatClock(quickResult.time_taken_seconds)} · +{quickResult.xp_earned} XP
              {quickResult.xp_earned === 0 ? " (Today's reward already claimed)" : ""}
            </p>
          </div>
          <button
            type="button"
            onClick={() => setQuickResult(null)}
            className="cx-btn-secondary text-xs"
          >
            <ArrowLeft className="h-4 w-4" /> Back to Daily Games
          </button>
        </div>
        {quickResult.review.map((r, i) => (
          <div key={r.item_id} className="cx-card p-5">
            <div className="flex items-start gap-2.5">
              {r.is_correct ? (
                <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-500" />
              ) : (
                <XCircle className="mt-0.5 h-5 w-5 shrink-0 text-rose-500" />
              )}
              <div>
                <p className="text-sm font-bold text-slate-900 dark:text-white">
                  {i + 1}. {r.prompt}
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  Correct Answer:{" "}
                  <span className="font-semibold text-emerald-600 dark:text-emerald-400">
                    {r.options[r.correct_option_index]}
                  </span>
                </p>
                <p className="mt-2 rounded-xl bg-slate-50 p-3 text-xs text-slate-700 dark:bg-surface-elevatedDark/50 dark:text-slate-300">
                  <strong>Explanation: </strong>
                  {r.explanation}
                </p>
              </div>
            </div>
          </div>
        ))}
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-fade-up">
      {/* Top XP & Level / Daily Streak / Challenges Cleared Summary */}
      {overview && (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <div className="cx-card p-5">
            <div className="flex items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-50 text-brand-600 dark:bg-brand-500/15 dark:text-brand-300">
                  <Zap className="h-5 w-5" />
                </div>
                <div>
                  <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
                    Total XP &amp; Level
                  </p>
                  <p className="font-mono text-2xl font-bold text-slate-900 dark:text-white">
                    {overview.xp_points} XP
                  </p>
                </div>
              </div>
              {overview.level_info && (
                <Badge tone="brand">
                  Lv {overview.level_info.level_number} · {overview.level_info.level_name}
                </Badge>
              )}
            </div>
            {overview.level_info && (
              <div className="mt-3">
                <ProgressBar value={overview.level_info.progress_percent} heightClass="h-1.5" />
                <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">
                  {overview.level_info.next_level_name
                    ? `${overview.level_info.xp_to_next_level} XP to ${overview.level_info.next_level_name}`
                    : "Top placement tier achieved!"}
                </p>
              </div>
            )}
          </div>

          <div className="cx-card p-5">
            <div className="flex items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-amber-50 text-amber-600 dark:bg-amber-500/15 dark:text-amber-300">
                  <Flame className="h-5 w-5" />
                </div>
                <div>
                  <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
                    Daily Learning Streak
                  </p>
                  <p className="font-mono text-2xl font-bold text-slate-900 dark:text-white">
                    {overview.streak_days} Days
                  </p>
                </div>
              </div>
              <Badge tone={overview.streak_active_today ? "emerald" : "amber"}>
                Best: {overview.longest_streak}d
              </Badge>
            </div>
            <div className="mt-3 flex items-center justify-between gap-1">
              {overview.weekly_calendar.map((d) => (
                <div
                  key={d.date}
                  title={`${d.date}: ${d.activities_count} eligible activities`}
                  className={`flex flex-1 flex-col items-center rounded-lg py-1 text-[10px] font-semibold ${
                    d.completed
                      ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-500/20 dark:text-emerald-300"
                      : d.is_today
                      ? "border border-amber-300 text-amber-700 dark:border-amber-500/40 dark:text-amber-300"
                      : "bg-slate-100 text-slate-400 dark:bg-slate-800/70"
                  }`}
                >
                  <span>{d.day_label[0]}</span>
                  <span>{d.completed ? "✓" : "·"}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="cx-card flex items-center gap-4 p-5">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600 dark:bg-emerald-500/15 dark:text-emerald-300">
              <Trophy className="h-5 w-5" />
            </div>
            <div>
              <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
                Daily Games &amp; Challenges
              </p>
              <p className="font-mono text-2xl font-bold text-slate-900 dark:text-white">
                {overview.daily_games.filter((g) => g.completed_today).length} / 6 Today
              </p>
              <p className="text-[11px] text-slate-500">
                {overview.challenges_completed}/{overview.challenges.length} arena challenges cleared
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Today's 6 Daily Learning Games Strip */}
      {overview && overview.daily_games.length > 0 && (
        <section className="cx-card p-5">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="flex items-center gap-2 text-base font-bold text-slate-900 dark:text-white">
                <Target className="h-4 w-4 text-brand-500" />
                Today&apos;s 6 Daily Learning Games
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Complete any daily game to earn XP (deduplicated) and mark today on your streak calendar.
              </p>
            </div>
            <Badge tone="brand">
              {overview.daily_games.filter((g) => g.completed_today).length}/6 Completed Today
            </Badge>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {overview.daily_games.map((game) => (
              <div
                key={game.game_type}
                className="flex flex-col justify-between rounded-xl border border-slate-200/80 p-4 transition-colors hover:border-brand-300 dark:border-slate-800 dark:hover:border-brand-500/40"
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <Badge tone={game.completed_today ? "emerald" : "amber"}>
                      {game.completed_today ? "Done Today" : `+${game.xp_reward} XP`}
                    </Badge>
                    <span className="truncate text-[11px] font-medium text-slate-500">
                      {game.target_topic}
                    </span>
                  </div>
                  <h3 className="mt-2 text-sm font-bold text-slate-900 dark:text-white">
                    {game.title}
                  </h3>
                  <p className="mt-0.5 text-xs font-medium text-brand-600 dark:text-brand-300">
                    {game.subtitle}
                  </p>
                  <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">
                    {game.description}
                  </p>
                </div>

                <button
                  type="button"
                  onClick={() => handlePlayDailyGameCard(game)}
                  className="cx-btn-secondary mt-3 w-full py-1.5 text-xs"
                >
                  <PlayCircle className="h-3.5 w-3.5" />
                  {game.completed_today ? "Play Again (Practice)" : "Play Game"}
                </button>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Navigation Tabs */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex gap-2">
          {[
            { key: "arena", label: "Challenge Arena" },
            { key: "badges", label: "XP Ledger & Badges" },
            { key: "leaderboard", label: "Leaderboard" },
          ].map((tab) => (
            <button
              key={tab.key}
              type="button"
              onClick={() => setActiveTab(tab.key as "arena" | "badges" | "leaderboard")}
              className={`rounded-xl px-4 py-2 text-xs font-semibold transition-all ${
                activeTab === tab.key
                  ? "bg-brand-600 text-white shadow-sm"
                  : "border border-slate-200 bg-white text-slate-600 hover:bg-slate-50 dark:border-slate-800 dark:bg-surface-dark dark:text-slate-300"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {activeTab === "arena" && (
          <div className="flex flex-wrap gap-1.5">
            {[
              { key: "all", label: "All Modes" },
              { key: "daily_coding", label: "Daily Coding" },
              { key: "debugging", label: "Debugging" },
              { key: "find_output", label: "Predict Output" },
              { key: "identify_error", label: "Find Error" },
            ].map((f) => (
              <button
                key={f.key}
                type="button"
                onClick={() => setTypeFilter(f.key)}
                className={`rounded-lg px-2.5 py-1.5 text-xs font-medium transition-colors ${
                  typeFilter === f.key
                    ? "bg-brand-50 text-brand-700 dark:bg-brand-500/20 dark:text-brand-300"
                    : "text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800"
                }`}
              >
                {f.label}
              </button>
            ))}
          </div>
        )}
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
          {error}
        </div>
      )}

      {/* Arena Tab */}
      {activeTab === "arena" && overview && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <div className="space-y-3 lg:col-span-4">
            {overview.challenges.map((ch) => {
              const isSelected = selectedChallenge?.slug === ch.slug;
              return (
                <button
                  key={ch.slug}
                  type="button"
                  onClick={() => handleSelectChallenge(ch)}
                  className={`w-full rounded-2xl border p-4 text-left transition-all ${
                    isSelected
                      ? "border-brand-500 bg-brand-50/70 dark:bg-brand-500/15"
                      : "border-slate-200/80 bg-white hover:border-brand-300 dark:border-slate-800 dark:bg-surface-dark"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <Badge tone={ch.is_daily_featured ? "amber" : "brand"}>
                      {TYPE_LABELS[ch.challenge_type]}
                    </Badge>
                    <div className="flex items-center gap-1.5">
                      {ch.completed && <CheckCircle2 className="h-4 w-4 text-emerald-500" />}
                      <span className="font-mono text-xs font-bold text-brand-600 dark:text-brand-300">
                        {ch.completed ? "Cleared" : `+${ch.xp_reward} XP`}
                      </span>
                    </div>
                  </div>
                  <h3 className="mt-2 text-sm font-bold text-slate-900 dark:text-white">
                    {ch.title}
                  </h3>
                  <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                    {ch.language.toUpperCase()} · {ch.topic}
                  </p>
                </button>
              );
            })}
          </div>

          {selectedChallenge && (
            <div className="cx-card space-y-5 p-6 lg:col-span-8">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone="brand">
                    {TYPE_LABELS[selectedChallenge.challenge_type]}
                  </Badge>
                  <Badge tone="cyan">{selectedChallenge.language.toUpperCase()}</Badge>
                  <Badge tone="slate">{selectedChallenge.difficulty}</Badge>
                </div>
                <h2 className="mt-2.5 text-xl font-bold text-slate-900 dark:text-white">
                  {selectedChallenge.title}
                </h2>
                <p className="mt-1.5 text-sm text-slate-600 dark:text-slate-300">
                  {selectedChallenge.prompt}
                </p>
              </div>

              {selectedChallenge.challenge_type === "daily_coding" ||
              selectedChallenge.challenge_type === "debugging" ? (
                <div className="space-y-3">
                  <div className="flex items-center justify-between text-xs text-slate-500">
                    <span className="flex items-center gap-1.5 font-semibold">
                      <Bug className="h-4 w-4 text-brand-500" />
                      Interactive Sandbox Editor ({selectedChallenge.language.toUpperCase()})
                    </span>
                    <button
                      type="button"
                      onClick={() => setCodeDraft(selectedChallenge.code_snippet)}
                      className="text-brand-600 hover:underline dark:text-brand-400"
                    >
                      Reset snippet
                    </button>
                  </div>
                  <textarea
                    rows={12}
                    value={codeDraft}
                    onChange={(e) => setCodeDraft(e.target.value)}
                    spellCheck={false}
                    className="w-full rounded-xl bg-slate-950 p-4 font-mono text-xs leading-6 text-slate-100 focus:outline-none focus:ring-2 focus:ring-brand-500"
                  />
                </div>
              ) : (
                <div className="space-y-4">
                  <pre className="overflow-x-auto rounded-xl bg-slate-950 p-4 font-mono text-xs leading-6 text-slate-100">
                    {selectedChallenge.code_snippet}
                  </pre>

                  <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                    {selectedChallenge.options.map((opt, idx) => (
                      <button
                        key={idx}
                        type="button"
                        onClick={() => setSelectedOption(idx)}
                        className={`flex items-center gap-3 rounded-xl border px-3.5 py-3 text-left text-xs font-medium transition-all ${
                          selectedOption === idx
                            ? "border-brand-500 bg-brand-50 text-brand-800 dark:bg-brand-500/20 dark:text-brand-200"
                            : "border-slate-200 hover:border-brand-300 dark:border-slate-800 dark:text-slate-300"
                        }`}
                      >
                        <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-lg border border-current font-mono text-[11px] font-bold">
                          {String.fromCharCode(65 + idx)}
                        </span>
                        <span className="font-mono">{opt}</span>
                      </button>
                    ))}
                  </div>
                </div>
              )}

              <div className="flex justify-end">
                <button
                  type="button"
                  disabled={submitting}
                  onClick={() => void handleSubmit()}
                  className="cx-btn-primary"
                >
                  <Send className="h-4 w-4" />
                  {submitting ? "Evaluating..." : "Evaluate & Claim XP"}
                </button>
              </div>

              {result && (
                <div
                  className={`space-y-3 rounded-xl border p-4 ${
                    result.is_correct
                      ? "border-emerald-200 bg-emerald-50/70 dark:border-emerald-500/30 dark:bg-emerald-500/10"
                      : "border-rose-200 bg-rose-50/70 dark:border-rose-500/30 dark:bg-rose-500/10"
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      {result.is_correct ? (
                        <CheckCircle2 className="h-5 w-5 text-emerald-500" />
                      ) : (
                        <XCircle className="h-5 w-5 text-rose-500" />
                      )}
                      <span className="text-sm font-bold text-slate-900 dark:text-white">
                        {result.feedback}
                      </span>
                    </div>
                    <Badge tone={result.xp_earned > 0 ? "brand" : "slate"}>
                      {result.xp_earned > 0
                        ? `+${result.xp_earned} XP`
                        : result.is_correct
                        ? "0 XP (Already claimed)"
                        : "0 XP"}
                    </Badge>
                  </div>

                  {result.newly_unlocked_badges.length > 0 && (
                    <div className="flex items-center gap-2 text-xs font-semibold text-brand-700 dark:text-brand-300">
                      <Award className="h-4 w-4" />
                      New Badge Unlocked: {result.newly_unlocked_badges.join(", ")}
                    </div>
                  )}

                  <p className="text-xs leading-relaxed text-slate-700 dark:text-slate-300">
                    <strong>Explanation: </strong>
                    {result.explanation}
                  </p>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* Badges & XP Ledger Tab */}
      {activeTab === "badges" && overview && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {overview.badges.map((badge) => (
              <div
                key={badge.code}
                className={`cx-card p-5 ${!badge.earned ? "opacity-65" : ""}`}
              >
                <div className="flex items-start justify-between gap-3">
                  <div
                    className={`flex h-11 w-11 items-center justify-center rounded-xl ${
                      badge.earned
                        ? "bg-brand-600 text-white shadow-glow"
                        : "bg-slate-100 text-slate-400 dark:bg-slate-800"
                    }`}
                  >
                    {badge.earned ? (
                      <Sparkles className="h-5 w-5" />
                    ) : (
                      <Lock className="h-5 w-5" />
                    )}
                  </div>
                  <Badge tone={badge.earned ? "emerald" : "slate"}>
                    {badge.earned ? "Unlocked" : `+${badge.xp_bonus} XP`}
                  </Badge>
                </div>
                <h3 className="mt-3 text-base font-bold text-slate-900 dark:text-white">
                  {badge.name}
                </h3>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                  {badge.description}
                </p>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="cx-card p-5">
              <h3 className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
                <History className="h-4 w-4 text-brand-500" />
                Recent XP History (Deduplicated Ledger)
              </h3>
              {overview.xp_history.length === 0 ? (
                <p className="mt-3 text-xs text-slate-500">
                  No XP earned yet. Solve a problem or complete any daily game to earn XP.
                </p>
              ) : (
                <ul className="mt-3 divide-y divide-slate-200/70 dark:divide-slate-800">
                  {overview.xp_history.map((tx) => (
                    <li
                      key={tx.id}
                      className="flex items-center justify-between gap-2 py-2.5 text-xs"
                    >
                      <span className="text-slate-700 dark:text-slate-300">
                        {tx.description}
                      </span>
                      <span className="font-mono font-bold text-emerald-600 dark:text-emerald-400">
                        +{tx.amount} XP
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="cx-card p-5">
              <h3 className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
                <Calendar className="h-4 w-4 text-amber-500" />
                How Students Earn XP
              </h3>
              <ul className="mt-3 space-y-2.5 text-xs">
                {overview.xp_rules.map((rule) => (
                  <li
                    key={rule.activity}
                    className="rounded-xl border border-slate-200/70 p-3 dark:border-slate-800"
                  >
                    <div className="flex items-center justify-between gap-2 font-semibold text-slate-900 dark:text-white">
                      <span>{rule.activity}</span>
                      <span className="font-mono text-brand-600 dark:text-brand-300">
                        {rule.xp}
                      </span>
                    </div>
                    <p className="mt-0.5 text-[11px] text-slate-500 dark:text-slate-400">
                      {rule.rule}
                    </p>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}

      {/* Leaderboard Tab */}
      {activeTab === "leaderboard" && overview && (
        <div className="cx-card overflow-hidden">
          <div className="flex items-center justify-between border-b border-slate-200/80 px-6 py-4 dark:border-slate-800">
            <h2 className="flex items-center gap-2 text-base font-bold text-slate-900 dark:text-white">
              <Crown className="h-4 w-4 text-amber-500" />
              Placement Readiness &amp; XP Leaderboard
            </h2>
            <span className="flex items-center gap-1 text-xs text-slate-500">
              <Terminal className="h-3.5 w-3.5" />
              Live DB Rankings
            </span>
          </div>
          <div className="divide-y divide-slate-200/70 dark:divide-slate-800">
            {overview.leaderboard.map((row) => (
              <div
                key={`${row.rank}-${row.full_name}`}
                className={`flex flex-wrap items-center justify-between gap-4 px-6 py-4 ${
                  row.is_current_user ? "bg-brand-50/60 dark:bg-brand-500/10" : ""
                }`}
              >
                <div className="flex items-center gap-4">
                  <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-slate-100 font-mono text-sm font-bold text-slate-800 dark:bg-slate-800 dark:text-slate-200">
                    #{row.rank}
                  </span>
                  <div>
                    <p className="text-sm font-bold text-slate-900 dark:text-white">
                      {row.full_name}{" "}
                      {row.is_current_user && (
                        <Badge tone="brand" className="ml-1">
                          You
                        </Badge>
                      )}
                    </p>
                    <p className="text-xs text-slate-500 dark:text-slate-400">{row.college}</p>
                  </div>
                </div>
                <div className="flex items-center gap-5 font-mono text-xs">
                  <span className="text-amber-600 dark:text-amber-400">
                    {row.streak_days}d streak
                  </span>
                  <span className="text-slate-600 dark:text-slate-300">
                    {row.overall_readiness_score}% ready
                  </span>
                  <span className="text-sm font-bold text-brand-600 dark:text-brand-300">
                    {row.xp_points} XP
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
