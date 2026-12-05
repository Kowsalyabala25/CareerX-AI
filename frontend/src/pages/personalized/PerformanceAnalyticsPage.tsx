import { useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  BarChart3,
  BookOpen,
  CheckCircle2,
  Clock,
  Code2,
  Flame,
  Mic,
  TrendingUp,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Badge } from "../../components/ui/Badge";
import { ProgressBar } from "../../components/ui/ProgressBar";
import { ReadinessRing } from "../../components/ui/ReadinessRing";
import { personalizedService } from "../../services/careerxService";
import type { FullAnalytics } from "../../types/api";

function formatTimeSpent(seconds: number): string {
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  if (mins >= 60) {
    const hrs = Math.floor(mins / 60);
    return `${hrs}h ${mins % 60}m`;
  }
  return mins > 0 ? `${mins}m ${secs}s` : `${secs}s`;
}

export function PerformanceAnalyticsPage() {
  const [data, setData] = useState<FullAnalytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    personalizedService
      .getFullAnalytics()
      .then((res) => {
        if (active) setData(res);
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Unable to load analytics.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  if (loading) {
    return <div className="cx-card h-96 animate-pulse p-6" />;
  }

  if (error || !data) {
    return (
      <div className="cx-card p-6 text-sm text-rose-500">
        {error ?? "Analytics unavailable."}
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-fade-up">
      {/* Row 1: Placement Readiness & Real Activity Counters */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <section className="cx-card p-6 xl:col-span-5">
          <div className="flex items-center justify-between">
            <div>
              <Badge tone="brand">{data.placement_readiness.readiness_band}</Badge>
              <h2 className="mt-2 text-lg font-bold text-slate-900 dark:text-white">
                Placement Readiness
              </h2>
              <p className="mt-0.5 text-[11px] text-slate-500">
                35% Coding + 25% Assessments + 20% Interviews + 20% ATS
              </p>
            </div>
            <ReadinessRing score={data.placement_readiness.overall_score} size={108} strokeWidth={9} />
          </div>

          <div className="mt-5 grid grid-cols-2 gap-3 text-xs">
            {[
              { label: "Coding", val: data.placement_readiness.coding_score },
              { label: "Assessments", val: data.placement_readiness.aptitude_score },
              { label: "Interviews", val: data.placement_readiness.interview_score },
              { label: "Resume ATS", val: data.placement_readiness.resume_score },
            ].map((p) => (
              <div key={p.label} className="rounded-xl border border-slate-200/80 p-3 dark:border-slate-800">
                <div className="mb-1 flex justify-between">
                  <span className="text-slate-500">{p.label}</span>
                  <span className="font-mono font-bold">{p.val}%</span>
                </div>
                <ProgressBar value={p.val} heightClass="h-1.5" />
              </div>
            ))}
          </div>
        </section>

        <section className="cx-card p-6 xl:col-span-7">
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900 dark:text-white">
            <Flame className="h-4 w-4 text-amber-500" />
            Real Database Activity &amp; Question Totals
          </h2>

          <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
            {[
              { label: "Questions Attempted", val: `${data.question_stats.total_questions_attempted}` },
              { label: "Correct Answers", val: `${data.question_stats.correct_answers}` },
              { label: "Incorrect Answers", val: `${data.question_stats.incorrect_answers}` },
              { label: "Total Time Spent", val: formatTimeSpent(data.question_stats.total_time_spent_seconds) },
              { label: "Problems Solved", val: `${data.coding_stats.unique_solved}/${data.coding_stats.total_problems}` },
              { label: "Code Accuracy", val: `${data.coding_stats.accuracy_avg}%` },
              { label: "Assessments Taken", val: `${data.daily_activity.quiz_attempts}` },
              { label: "Active Streak / XP", val: `${data.daily_activity.streak_days}d · ${data.daily_activity.xp_points}` },
            ].map((stat) => (
              <div
                key={stat.label}
                className="rounded-xl border border-slate-200/80 bg-slate-50/70 p-3 dark:border-slate-800 dark:bg-surface-elevatedDark/50"
              >
                <p className="text-[11px] text-slate-500 dark:text-slate-400">{stat.label}</p>
                <p className="mt-1 font-mono text-lg font-bold text-slate-900 dark:text-white">
                  {stat.val}
                </p>
              </div>
            ))}
          </div>
        </section>
      </div>

      {/* Row 2: Improvement Over Time & Topic-Wise Accuracy */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <section className="cx-card p-6 lg:col-span-7">
          <h3 className="flex items-center gap-2 text-base font-bold text-slate-900 dark:text-white">
            <TrendingUp className="h-4 w-4 text-brand-500" />
            Improvement Over Time
          </h3>
          {data.readiness_trend.length === 0 ? (
            <div className="mt-4 flex h-56 items-center justify-center rounded-xl border border-dashed border-slate-200 p-6 text-center text-xs text-slate-500 dark:border-slate-800">
              No historical snapshots recorded yet. Complete coding problems or assessments to plot real progress over time.
            </div>
          ) : (
            <div className="mt-4 h-60 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={data.readiness_trend}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.18)" />
                  <XAxis dataKey="label" tick={{ fontSize: 12, fill: "#94A3B8" }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 12, fill: "#94A3B8" }} />
                  <Tooltip />
                  <Legend />
                  <Area type="monotone" dataKey="readiness_score" name="Readiness" stroke="#6366F1" fill="#6366F1" fillOpacity={0.18} />
                  <Area type="monotone" dataKey="coding_score" name="Coding" stroke="#38BDF8" fill="none" />
                  <Area type="monotone" dataKey="aptitude_score" name="Assessments" stroke="#10B981" fill="none" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}
        </section>

        <section className="cx-card p-6 lg:col-span-5">
          <h3 className="flex items-center gap-2 text-base font-bold text-slate-900 dark:text-white">
            <BarChart3 className="h-4 w-4 text-sky-500" />
            Category Assessment Averages
          </h3>
          {data.quiz_performance.length === 0 ? (
            <div className="mt-4 flex h-56 items-center justify-center rounded-xl border border-dashed border-slate-200 p-6 text-center text-xs text-slate-500 dark:border-slate-800">
              Complete Java, DSA, or Aptitude assessments to view category averages.
            </div>
          ) : (
            <div className="mt-4 h-60 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.quiz_performance}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.18)" />
                  <XAxis dataKey="category" tick={{ fontSize: 12, fill: "#94A3B8" }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 12, fill: "#94A3B8" }} />
                  <Tooltip />
                  <Bar dataKey="avg_score" name="Avg Score %" fill="#38BDF8" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </section>
      </div>

      {/* Row 3: Strongest Topics vs Weakest Topics */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="cx-card p-6">
          <h3 className="flex items-center gap-2 text-base font-bold text-slate-900 dark:text-white">
            <CheckCircle2 className="h-4 w-4 text-emerald-500" />
            Strongest Topics
          </h3>
          {data.strongest_topics.length === 0 ? (
            <p className="mt-4 text-xs text-slate-500">
              No topics above 60% recorded yet.
            </p>
          ) : (
            <div className="mt-4 space-y-3">
              {data.strongest_topics.map((t, i) => (
                <div key={i} className="rounded-xl border border-slate-200/80 p-3 dark:border-slate-800">
                  <div className="mb-1.5 flex items-center justify-between text-xs">
                    <span className="font-semibold text-slate-900 dark:text-white">
                      {t.topic}
                    </span>
                    <span className="font-mono font-bold text-emerald-600 dark:text-emerald-400">
                      {t.accuracy_percent}% ({t.attempts_count} checks)
                    </span>
                  </div>
                  <ProgressBar value={t.accuracy_percent} colorClass="bg-emerald-500" heightClass="h-1.5" />
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="cx-card p-6">
          <h3 className="flex items-center gap-2 text-base font-bold text-slate-900 dark:text-white">
            <AlertTriangle className="h-4 w-4 text-amber-500" />
            Weakest Topics
          </h3>
          {data.weakest_topics.length === 0 ? (
            <p className="mt-4 text-xs text-slate-500">
              No weak topics recorded yet. Attempt assessments or coding problems to populate diagnostics.
            </p>
          ) : (
            <div className="mt-4 space-y-3">
              {data.weakest_topics.map((t, i) => (
                <div key={i} className="rounded-xl border border-slate-200/80 p-3 dark:border-slate-800">
                  <div className="mb-1.5 flex items-center justify-between text-xs">
                    <span className="font-semibold text-slate-900 dark:text-white">
                      {t.topic} ({t.domain})
                    </span>
                    <span className="font-mono font-bold">{t.mastery_percent}%</span>
                  </div>
                  <ProgressBar
                    value={t.mastery_percent}
                    colorClass={t.impact_level === "critical" ? "bg-rose-500" : "bg-amber-500"}
                    heightClass="h-1.5"
                  />
                </div>
              ))}
            </div>
          )}
        </section>
      </div>

      {/* Row 4: Recent Assessment Scores, Interview Scores & Learning Progress */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="cx-card p-6">
          <h3 className="flex items-center gap-2 text-base font-bold text-slate-900 dark:text-white">
            <Mic className="h-4 w-4 text-brand-500" />
            Assessment &amp; Mock Interview Scores
          </h3>
          {data.assessment_scores.length === 0 && data.interview_scores.length === 0 ? (
            <p className="mt-4 text-xs text-slate-500">
              No assessment or interview scores recorded yet.
            </p>
          ) : (
            <ul className="mt-4 space-y-2.5 text-xs">
              {data.assessment_scores.slice(0, 5).map((a, idx) => (
                <li
                  key={idx}
                  className="flex items-center justify-between rounded-xl border border-slate-200/80 px-3.5 py-2.5 dark:border-slate-800"
                >
                  <div>
                    <p className="font-semibold text-slate-900 dark:text-white">{a.title}</p>
                    <p className="text-[11px] text-slate-500">
                      {a.correct_count}/{a.question_count} correct · {formatTimeSpent(a.time_taken_seconds)}
                    </p>
                  </div>
                  <Badge tone={a.score_percent >= 70 ? "emerald" : "amber"}>
                    {a.score_percent}%
                  </Badge>
                </li>
              ))}
              {data.interview_scores.map((iv) => (
                <li
                  key={`iv-${iv.id}`}
                  className="flex items-center justify-between rounded-xl border border-slate-200/80 px-3.5 py-2.5 dark:border-slate-800"
                >
                  <div>
                    <p className="font-semibold uppercase text-slate-900 dark:text-white">
                      {iv.interview_type} Mock Interview
                    </p>
                    <p className="text-[11px] text-slate-500">
                      Tech {iv.technical_score}% · Comm {iv.communication_score}%
                    </p>
                  </div>
                  <Badge tone="brand">{iv.overall_score}%</Badge>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="cx-card p-6">
          <h3 className="flex items-center gap-2 text-base font-bold text-slate-900 dark:text-white">
            <BookOpen className="h-4 w-4 text-brand-500" />
            Learning Track Progress &amp; Deltas
          </h3>
          <div className="mt-4 space-y-3">
            {data.learning_progress.map((m, i) => (
              <div key={i} className="rounded-xl border border-slate-200/80 p-3 dark:border-slate-800">
                <div className="mb-1.5 flex items-center justify-between text-xs">
                  <span className="font-semibold text-slate-900 dark:text-white">{m.title}</span>
                  <span className="font-mono text-slate-500">
                    {m.completed_units}/{m.total_units} ({m.progress_percent}%)
                  </span>
                </div>
                <ProgressBar value={m.progress_percent} heightClass="h-1.5" />
              </div>
            ))}
          </div>

          <div className="mt-4 flex flex-wrap gap-2 border-t border-slate-100 pt-3 dark:border-slate-800">
            {data.skill_improvement.map((item) => (
              <Badge key={item.metric} tone={item.delta >= 0 ? "emerald" : "rose"}>
                {item.delta >= 0 ? <ArrowUpRight className="h-3 w-3" /> : <ArrowDownRight className="h-3 w-3" />}
                {item.metric}: {item.delta >= 0 ? `+${item.delta}%` : `${item.delta}%`}
              </Badge>
            ))}
            <Badge tone="slate">
              <Code2 className="h-3 w-3" />
              Avg Code Time: {data.coding_stats.avg_solve_seconds}s
            </Badge>
            <Badge tone="slate">
              <Clock className="h-3 w-3" />
              Total Time: {formatTimeSpent(data.question_stats.total_time_spent_seconds)}
            </Badge>
          </div>
        </section>
      </div>
    </div>
  );
}
