import { useCallback, useEffect, useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertTriangle,
  ArrowUpRight,
  Award,
  Brain,
  Calendar,
  CalendarCheck,
  CheckCircle2,
  Circle,
  Code2,
  Flame,
  Gamepad2,
  HelpCircle,
  Lock,
  Plus,
  ShieldCheck,
  Sparkles,
  Target,
  Trash2,
  TrendingUp,
  Zap,
} from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Badge } from "../../components/ui/Badge";
import { ProgressBar } from "../../components/ui/ProgressBar";
import { ReadinessRing } from "../../components/ui/ReadinessRing";
import { dashboardService } from "../../services/careerxService";
import type { DashboardSummary, TaskCategory, TaskPriority } from "../../types/api";

const IMPACT_TONE = {
  critical: "rose",
  moderate: "amber",
  watch: "cyan",
} as const;

const PRIORITY_TONE = {
  high: "rose",
  medium: "amber",
  low: "slate",
} as const;

export function DashboardPage() {
  const navigate = useNavigate();
  const [data, setData] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showXpGuide, setShowXpGuide] = useState(false);

  const [newTaskTitle, setNewTaskTitle] = useState("");
  const [newTaskCategory, setNewTaskCategory] = useState<TaskCategory>("coding");
  const [newTaskPriority, setNewTaskPriority] = useState<TaskPriority>("medium");
  const [addingTask, setAddingTask] = useState(false);

  const loadDashboard = useCallback(async () => {
    try {
      const summary = await dashboardService.getSummary();
      setData(summary);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard data.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  const handleToggleTask = async (taskId: number, currentCompleted: boolean) => {
    try {
      await dashboardService.updateTask(taskId, {
        is_completed: !currentCompleted,
      });
      await loadDashboard();
    } catch {
      // ignore transient error
    }
  };

  const handleCreateTask = async (e: FormEvent) => {
    e.preventDefault();
    if (!newTaskTitle.trim()) return;
    setAddingTask(true);
    try {
      await dashboardService.createTask({
        title: newTaskTitle.trim(),
        category: newTaskCategory,
        priority: newTaskPriority,
        estimated_minutes: 25,
        route_path: newTaskCategory === "aptitude" ? "/quizzes" : `/${newTaskCategory}`,
      });
      setNewTaskTitle("");
      await loadDashboard();
    } finally {
      setAddingTask(false);
    }
  };

  const handleDeleteTask = async (taskId: number) => {
    await dashboardService.deleteTask(taskId);
    await loadDashboard();
  };

  if (loading) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-44 rounded-2xl bg-slate-200 dark:bg-slate-800" />
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
          <div className="h-56 rounded-2xl bg-slate-200 dark:bg-slate-800" />
          <div className="h-56 rounded-2xl bg-slate-200 dark:bg-slate-800" />
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="cx-card p-6 text-center">
        <p className="text-sm font-medium text-rose-600 dark:text-rose-400">
          {error ?? "Dashboard data unavailable."}
        </p>
        <button
          type="button"
          onClick={() => void loadDashboard()}
          className="cx-btn-primary mt-4"
        >
          Retry
        </button>
      </div>
    );
  }

  const completedTasksCount = data.daily_tasks.filter((t) => t.is_completed).length;
  const earnedBadgesCount = data.badges.filter((b) => b.earned).length;
  const dailyGamesDone = data.todays_challenges.filter((g) => g.completed_today).length;

  return (
    <div className="space-y-6 animate-fade-up">
      {/* Row 1: Overall Placement Readiness + Real Performance Trajectory */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <section className="cx-card relative overflow-hidden p-6 xl:col-span-5">
          <div className="pointer-events-none absolute -right-12 -top-12 h-40 w-40 rounded-full bg-brand-500/10 blur-2xl" />
          <div className="flex items-start justify-between gap-4">
            <div>
              <Badge tone="brand">{data.readiness.readiness_band}</Badge>
              <h2 className="mt-2.5 text-xl font-bold tracking-tight text-slate-900 dark:text-white">
                Placement Readiness Score
              </h2>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                Target Role:{" "}
                <span className="font-semibold text-slate-700 dark:text-slate-200">
                  {data.readiness.target_role}
                </span>
              </p>
            </div>
            <button
              type="button"
              onClick={() => navigate("/analytics")}
              className="inline-flex items-center gap-1 rounded-xl border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-600 hover:border-brand-400 hover:text-brand-600 dark:border-slate-700 dark:text-slate-300"
            >
              Full Analytics <ArrowUpRight className="h-3.5 w-3.5" />
            </button>
          </div>

          <div className="mt-6 flex flex-col items-center gap-6 sm:flex-row">
            <ReadinessRing score={data.readiness.overall_score} />

            <div className="w-full flex-1 space-y-3">
              {[
                { label: "Coding", value: data.readiness.coding_score, color: "bg-brand-500" },
                { label: "Aptitude", value: data.readiness.aptitude_score, color: "bg-sky-500" },
                { label: "Interviews", value: data.readiness.interview_score, color: "bg-amber-500" },
                { label: "Resume ATS", value: data.readiness.resume_score, color: "bg-emerald-500" },
              ].map((pillar) => (
                <div key={pillar.label}>
                  <div className="mb-1 flex items-center justify-between text-xs">
                    <span className="font-medium text-slate-600 dark:text-slate-300">
                      {pillar.label}
                    </span>
                    <span className="font-mono font-semibold text-slate-900 dark:text-white">
                      {pillar.value}%
                    </span>
                  </div>
                  <ProgressBar value={pillar.value} colorClass={pillar.color} heightClass="h-1.5" />
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="cx-card p-6 xl:col-span-7">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="flex items-center gap-2 text-base font-bold text-slate-900 dark:text-white">
                <TrendingUp className="h-4 w-4 text-brand-500" />
                Real Performance Analytics Trajectory
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Computed strictly from persisted submissions, quizzes, and assessments
              </p>
            </div>
            <div className="flex items-center gap-3 text-xs">
              <span className="flex items-center gap-1.5 text-slate-600 dark:text-slate-300">
                <span className="h-2.5 w-2.5 rounded-full bg-brand-500" />
                Readiness
              </span>
              <span className="flex items-center gap-1.5 text-slate-600 dark:text-slate-300">
                <span className="h-2.5 w-2.5 rounded-full bg-sky-400" />
                Coding
              </span>
              <span className="flex items-center gap-1.5 text-slate-600 dark:text-slate-300">
                <span className="h-2.5 w-2.5 rounded-full bg-emerald-400" />
                Aptitude
              </span>
            </div>
          </div>

          <div className="h-56 w-full">
            {data.performance_trend.length === 0 ? (
              <div className="flex h-full items-center justify-center rounded-xl border border-dashed border-slate-200 p-6 text-center text-xs text-slate-500 dark:border-slate-800 dark:text-slate-400">
                No historical snapshots yet. Solve a coding problem or complete an assessment to start plotting real progress.
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart
                  data={data.performance_trend}
                  margin={{ top: 8, right: 8, left: -20, bottom: 0 }}
                >
                  <defs>
                    <linearGradient id="readinessFill" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#6366F1" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#6366F1" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.18)" />
                  <XAxis
                    dataKey="label"
                    tick={{ fontSize: 12, fill: "#94A3B8" }}
                    axisLine={false}
                    tickLine={false}
                  />
                  <YAxis
                    domain={[0, 100]}
                    tick={{ fontSize: 12, fill: "#94A3B8" }}
                    axisLine={false}
                    tickLine={false}
                  />
                  <Tooltip
                    contentStyle={{
                      borderRadius: "12px",
                      border: "1px solid rgba(148,163,184,0.2)",
                      backgroundColor: "#0F172A",
                      color: "#F8FAFC",
                      fontSize: "12px",
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="readiness_score"
                    name="Readiness"
                    stroke="#6366F1"
                    strokeWidth={2.5}
                    fill="url(#readinessFill)"
                  />
                  <Area
                    type="monotone"
                    dataKey="coding_score"
                    name="Coding"
                    stroke="#38BDF8"
                    strokeWidth={2}
                    fill="none"
                  />
                  <Area
                    type="monotone"
                    dataKey="aptitude_score"
                    name="Aptitude"
                    stroke="#10B981"
                    strokeWidth={2}
                    fill="none"
                  />
                </AreaChart>
              </ResponsiveContainer>
            )}
          </div>
        </section>
      </div>

      {/* Row 2: XP & Levels + Daily Streak & Weekly Calendar */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* XP & Current Level */}
        <section className="cx-card p-6 lg:col-span-6">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="flex items-center gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-50 text-brand-600 dark:bg-brand-500/15 dark:text-brand-300">
                <Zap className="h-5 w-5" />
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <h2 className="text-base font-bold text-slate-900 dark:text-white">
                    XP &amp; Placement Level
                  </h2>
                  <Badge tone="brand">
                    Lv {data.xp_summary.level_number} · {data.xp_summary.level_name}
                  </Badge>
                </div>
                <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                  {data.xp_summary.next_level_name
                    ? `${data.xp_summary.xp_to_next_level} XP needed for ${data.xp_summary.next_level_name}`
                    : "Highest tier reached — Placement Ready!"}
                </p>
              </div>
            </div>

            <div className="text-right">
              <p className="font-mono text-2xl font-extrabold text-brand-600 dark:text-brand-300">
                {data.xp_summary.xp_points} XP
              </p>
              <button
                type="button"
                onClick={() => setShowXpGuide((prev) => !prev)}
                className="mt-0.5 inline-flex items-center gap-1 text-[11px] font-semibold text-slate-500 hover:text-brand-600 dark:text-slate-400"
              >
                <HelpCircle className="h-3 w-3" />
                {showXpGuide ? "Hide XP Guide" : "How to earn XP"}
              </button>
            </div>
          </div>

          <div className="mt-4">
            <ProgressBar value={data.xp_summary.progress_percent} heightClass="h-2" />
            <div className="mt-2 flex flex-wrap justify-between gap-1 text-[10px] font-medium text-slate-400">
              {data.xp_summary.levels.map((tier) => (
                <span
                  key={tier.name}
                  className={
                    tier.name === data.xp_summary.level_name
                      ? "font-bold text-brand-600 dark:text-brand-300"
                      : ""
                  }
                >
                  {tier.name} ({tier.min_xp}+)
                </span>
              ))}
            </div>
          </div>

          {showXpGuide ? (
            <div className="mt-4 space-y-2 rounded-xl border border-slate-200/80 bg-slate-50/70 p-3.5 text-xs dark:border-slate-800 dark:bg-surface-elevatedDark/50">
              <p className="font-bold text-slate-800 dark:text-slate-200">
                Verified XP Rules (Duplicate Rewards Blocked):
              </p>
              {data.xp_summary.how_to_earn.map((rule) => (
                <div key={rule.activity} className="flex items-start justify-between gap-3">
                  <div>
                    <p className="font-medium text-slate-700 dark:text-slate-200">
                      {rule.activity}
                    </p>
                    <p className="text-[11px] text-slate-500">{rule.rule}</p>
                  </div>
                  <span className="shrink-0 font-mono font-bold text-brand-600 dark:text-brand-300">
                    {rule.xp}
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <div className="mt-4 border-t border-slate-100 pt-3 dark:border-slate-800">
              <p className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-slate-400">
                Recent XP History
              </p>
              {data.xp_summary.recent_history.length === 0 ? (
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  No XP awarded yet. Solve a problem or complete an assessment to begin earning XP.
                </p>
              ) : (
                <ul className="space-y-1.5">
                  {data.xp_summary.recent_history.slice(0, 4).map((tx) => (
                    <li
                      key={tx.id}
                      className="flex items-center justify-between gap-2 text-xs"
                    >
                      <span className="truncate text-slate-700 dark:text-slate-300">
                        {tx.description}
                      </span>
                      <span className="shrink-0 font-mono font-bold text-emerald-600 dark:text-emerald-400">
                        +{tx.amount} XP
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </section>

        {/* Daily Streaks & 7-Day Calendar */}
        <section className="cx-card p-6 lg:col-span-6">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="flex items-center gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-amber-50 text-amber-600 dark:bg-amber-500/15 dark:text-amber-300">
                <Flame className="h-5 w-5" />
              </div>
              <div>
                <h2 className="text-base font-bold text-slate-900 dark:text-white">
                  Daily Learning Streak
                </h2>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  {data.streak_summary.streak_active_today
                    ? "Today's eligible activity recorded!"
                    : "Complete 1 problem, quiz, or game today to log your streak day"}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <Badge tone={data.streak_summary.streak_active_today ? "emerald" : "amber"}>
                {data.streak_summary.current_streak}d Current
              </Badge>
              <Badge tone="slate">{data.streak_summary.longest_streak}d Longest</Badge>
            </div>
          </div>

          <div className="mt-5">
            <div className="mb-2 flex items-center justify-between text-xs">
              <span className="flex items-center gap-1.5 font-semibold text-slate-600 dark:text-slate-300">
                <Calendar className="h-3.5 w-3.5 text-brand-500" />
                Rolling 7-Day Activity Calendar
              </span>
              <span className="text-[11px] text-slate-400">
                {data.streak_summary.weekly_calendar.filter((d) => d.completed).length}/7 active days
              </span>
            </div>

            <div className="grid grid-cols-7 gap-2">
              {data.streak_summary.weekly_calendar.map((day) => (
                <div
                  key={day.date}
                  title={`${day.date}: ${day.activities_count} activities, +${day.xp_earned} XP`}
                  className={`flex flex-col items-center justify-center rounded-xl border py-2.5 text-center transition-colors ${
                    day.completed
                      ? "border-emerald-300 bg-emerald-50 text-emerald-700 dark:border-emerald-500/30 dark:bg-emerald-500/15 dark:text-emerald-300"
                      : day.is_today
                      ? "border-amber-300 bg-amber-50/70 text-amber-700 dark:border-amber-500/40 dark:bg-amber-500/10 dark:text-amber-300"
                      : "border-slate-200/80 bg-slate-50/60 text-slate-400 dark:border-slate-800 dark:bg-surface-elevatedDark/40"
                  }`}
                >
                  <span className="text-[10px] font-semibold uppercase">{day.day_label}</span>
                  <span className="my-1 font-mono text-xs font-bold">
                    {day.date.slice(-2)}
                  </span>
                  {day.completed ? (
                    <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                  ) : (
                    <Circle className="h-3.5 w-3.5 opacity-40" />
                  )}
                </div>
              ))}
            </div>
          </div>
        </section>
      </div>

      {/* Row 3: Real Coding Breakdown & Aptitude Performance */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Coding Performance (Unique Solved / Attempted / Failed Separated) */}
        <section className="cx-card-interactive p-6">
          <div className="flex items-start justify-between">
            <div className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-50 text-brand-600 dark:bg-brand-500/15 dark:text-brand-300">
                <Code2 className="h-5 w-5" />
              </div>
              <div>
                <h2 className="text-base font-bold text-slate-900 dark:text-white">
                  Coding Problems Solved
                </h2>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Unique solved out of {data.coding_performance.total_problems_available} DSA problems
                </p>
              </div>
            </div>
            <div className="text-right">
              <p className="font-mono text-2xl font-bold text-slate-900 dark:text-white">
                {data.coding_performance.total_solved}
              </p>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Unique solved ({data.coding_performance.score}%)
              </p>
            </div>
          </div>

          {/* Attempted vs Solved vs Failed breakdown */}
          <div className="mt-4 grid grid-cols-3 gap-2.5 text-center">
            <div className="rounded-xl border border-slate-200/80 bg-slate-50/70 p-2.5 dark:border-slate-800 dark:bg-surface-elevatedDark/50">
              <p className="font-mono text-lg font-bold text-slate-900 dark:text-white">
                {data.coding_performance.attempted_count}
              </p>
              <p className="text-[11px] font-medium text-slate-500">Attempted</p>
            </div>
            <div className="rounded-xl border border-emerald-200/70 bg-emerald-50/70 p-2.5 dark:border-emerald-500/20 dark:bg-emerald-500/10">
              <p className="font-mono text-lg font-bold text-emerald-700 dark:text-emerald-300">
                {data.coding_performance.total_solved}
              </p>
              <p className="text-[11px] font-medium text-emerald-600 dark:text-emerald-400">
                Solved
              </p>
            </div>
            <div className="rounded-xl border border-rose-200/70 bg-rose-50/70 p-2.5 dark:border-rose-500/20 dark:bg-rose-500/10">
              <p className="font-mono text-lg font-bold text-rose-700 dark:text-rose-300">
                {data.coding_performance.failed_count}
              </p>
              <p className="text-[11px] font-medium text-rose-600 dark:text-rose-400">
                Unsolved / Failed
              </p>
            </div>
          </div>

          <div className="mt-3 grid grid-cols-3 gap-2.5">
            {[
              {
                label: "Easy Solved",
                count: data.coding_performance.easy_solved,
                tone: "text-emerald-600 dark:text-emerald-400 bg-emerald-50/50 dark:bg-emerald-500/5 border-emerald-200/60 dark:border-emerald-500/20",
              },
              {
                label: "Medium Solved",
                count: data.coding_performance.medium_solved,
                tone: "text-amber-600 dark:text-amber-400 bg-amber-50/50 dark:bg-amber-500/5 border-amber-200/60 dark:border-amber-500/20",
              },
              {
                label: "Hard Solved",
                count: data.coding_performance.hard_solved,
                tone: "text-rose-600 dark:text-rose-400 bg-rose-50/50 dark:bg-rose-500/5 border-rose-200/60 dark:border-rose-500/20",
              },
            ].map((tier) => (
              <div key={tier.label} className={`rounded-xl border p-2.5 text-center ${tier.tone}`}>
                <p className="font-mono text-base font-bold">{tier.count}</p>
                <p className="text-[11px] font-medium">{tier.label}</p>
              </div>
            ))}
          </div>

          <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3 dark:border-slate-800">
            <span className="text-xs text-slate-500 dark:text-slate-400">
              {data.coding_performance.total_submissions} total code submissions logged
            </span>
            <button
              type="button"
              onClick={() => navigate("/coding")}
              className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:text-brand-500 dark:text-brand-400"
            >
              Open Practice <ArrowUpRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </section>

        {/* Aptitude Performance */}
        <section className="cx-card-interactive p-6">
          <div className="flex items-start justify-between">
            <div className="flex items-center gap-2">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-50 text-sky-600 dark:bg-sky-500/15 dark:text-sky-300">
                <Brain className="h-5 w-5" />
              </div>
              <div>
                <h2 className="text-base font-bold text-slate-900 dark:text-white">
                  Aptitude &amp; Assessment Performance
                </h2>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  {data.aptitude_performance.tests_taken} timed assessments completed
                </p>
              </div>
            </div>
            <div className="text-right">
              <p className="font-mono text-2xl font-bold text-slate-900 dark:text-white">
                {data.aptitude_performance.accuracy}%
              </p>
              <p className="text-xs text-slate-500 dark:text-slate-400">Avg accuracy</p>
            </div>
          </div>

          <div className="mt-5 space-y-3.5">
            {[
              {
                label: "Quantitative Aptitude",
                value: data.aptitude_performance.quant_percent,
                color: "bg-sky-500",
              },
              {
                label: "Logical Reasoning",
                value: data.aptitude_performance.logical_percent,
                color: "bg-emerald-500",
              },
              {
                label: "Verbal Ability",
                value: data.aptitude_performance.verbal_percent,
                color: "bg-brand-500",
              },
            ].map((section) => (
              <div key={section.label}>
                <div className="mb-1 flex items-center justify-between text-xs">
                  <span className="font-medium text-slate-600 dark:text-slate-300">
                    {section.label}
                  </span>
                  <span className="font-mono font-semibold text-slate-900 dark:text-white">
                    {section.value}%
                  </span>
                </div>
                <ProgressBar value={section.value} colorClass={section.color} />
              </div>
            ))}
          </div>

          <div className="mt-5 flex items-center justify-between border-t border-slate-100 pt-4 dark:border-slate-800">
            <span className="text-xs text-slate-500 dark:text-slate-400">
              Composite score: {data.aptitude_performance.score}%
            </span>
            <button
              type="button"
              onClick={() => navigate("/quizzes")}
              className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:text-brand-500 dark:text-brand-400"
            >
              Take Timed Assessment <ArrowUpRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </section>
      </div>

      {/* Row 4: Today's Challenges (6 Daily Games) & Weekly Test Progress */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <section className="cx-card p-6 xl:col-span-7">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="flex items-center gap-2 text-base font-bold text-slate-900 dark:text-white">
                <Gamepad2 className="h-4 w-4 text-brand-500" />
                Today&apos;s Challenges (Daily Learning Games)
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                {dailyGamesDone} of {data.todays_challenges.length} daily games completed today
              </p>
            </div>
            <button
              type="button"
              onClick={() => navigate("/challenges")}
              className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:text-brand-500 dark:text-brand-400"
            >
              Open Arena <ArrowUpRight className="h-3.5 w-3.5" />
            </button>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 md:grid-cols-3">
            {data.todays_challenges.map((game) => (
              <button
                key={game.game_type}
                type="button"
                onClick={() => navigate(game.route_path)}
                className="flex flex-col justify-between rounded-xl border border-slate-200/80 p-3.5 text-left transition-all hover:border-brand-400 hover:bg-slate-50/70 dark:border-slate-800 dark:hover:border-brand-500/40 dark:hover:bg-slate-800/40"
              >
                <div>
                  <div className="flex items-center justify-between gap-1.5">
                    <Badge tone={game.completed_today ? "emerald" : "amber"}>
                      {game.completed_today ? "Done" : `+${game.xp_reward} XP`}
                    </Badge>
                    <ArrowUpRight className="h-3.5 w-3.5 text-slate-400" />
                  </div>
                  <p className="mt-2 text-xs font-bold text-slate-900 dark:text-white">
                    {game.title}
                  </p>
                  <p className="mt-0.5 line-clamp-1 text-[11px] text-slate-500 dark:text-slate-400">
                    {game.subtitle}
                  </p>
                </div>
              </button>
            ))}
          </div>
        </section>

        {/* Weekly Test Progress */}
        <section className="cx-card p-6 xl:col-span-5">
          <div className="flex items-start justify-between gap-2">
            <div>
              <h2 className="flex items-center gap-2 text-base font-bold text-slate-900 dark:text-white">
                <CalendarCheck className="h-4 w-4 text-emerald-500" />
                Weekly Assessments
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                {data.weekly_tests.week_label} · {data.weekly_tests.completed_count}/
                {data.weekly_tests.total_count} benchmarks cleared
              </p>
            </div>
            <button
              type="button"
              onClick={() => navigate("/quizzes?tab=weekly")}
              className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:text-brand-500 dark:text-brand-400"
            >
              Weekly Hub <ArrowUpRight className="h-3.5 w-3.5" />
            </button>
          </div>

          <div className="mt-3">
            <ProgressBar
              value={
                (data.weekly_tests.completed_count /
                  Math.max(1, data.weekly_tests.total_count)) *
                100
              }
              colorClass="bg-emerald-500"
              heightClass="h-1.5"
            />
          </div>

          <div className="mt-4 space-y-2.5">
            {data.weekly_tests.tests.map((wt) => (
              <div
                key={wt.category}
                className="flex items-center justify-between gap-3 rounded-xl border border-slate-200/80 px-3.5 py-2.5 dark:border-slate-800"
              >
                <div className="min-w-0">
                  <p className="text-xs font-bold text-slate-900 dark:text-white">
                    {wt.title}
                  </p>
                  <p className="text-[11px] text-slate-500 dark:text-slate-400">
                    {wt.question_count} Qs · {wt.duration_minutes} min ·{" "}
                    {wt.completed && wt.best_score !== null
                      ? `Best: ${wt.best_score}%`
                      : `Up to +${wt.xp_reward} XP`}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => navigate("/quizzes?tab=weekly")}
                  className={
                    wt.completed
                      ? "cx-btn-secondary shrink-0 px-3 py-1.5 text-[11px]"
                      : "cx-btn-primary shrink-0 px-3 py-1.5 text-[11px]"
                  }
                >
                  {wt.completed ? "Completed" : "Take Test"}
                </button>
              </div>
            ))}
          </div>
        </section>
      </div>

      {/* Row 5: Strong & Weak Topics + Achievements & Badges */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Strong and Weak Topics */}
        <section className="cx-card p-6 lg:col-span-7">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="flex items-center gap-2 text-base font-bold text-slate-900 dark:text-white">
                <AlertTriangle className="h-4 w-4 text-amber-500" />
                Strong &amp; Weak Topics
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Real strengths (≥75%) and focus areas identified from your DB submissions
              </p>
            </div>
            <button
              type="button"
              onClick={() => navigate("/skills")}
              className="text-xs font-semibold text-brand-600 hover:text-brand-500 dark:text-brand-400"
            >
              Skill Matrix
            </button>
          </div>

          <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2">
            {/* Strong Topics */}
            <div className="space-y-2.5">
              <p className="flex items-center gap-1.5 text-xs font-bold text-emerald-600 dark:text-emerald-400">
                <ShieldCheck className="h-4 w-4" /> Strong Topics
              </p>
              {data.strong_topics.length === 0 ? (
                <div className="rounded-xl border border-dashed border-slate-200 p-3.5 text-xs text-slate-500 dark:border-slate-800 dark:text-slate-400">
                  Achieve ≥75% accuracy in any coding, quiz, or assessment topic to unlock Strong Topics.
                </div>
              ) : (
                data.strong_topics.map((st) => (
                  <div
                    key={st.topic}
                    className="rounded-xl border border-emerald-200/70 bg-emerald-50/40 p-3 dark:border-emerald-500/20 dark:bg-emerald-500/10"
                  >
                    <div className="flex items-center justify-between gap-2 text-xs">
                      <span className="font-bold text-slate-900 dark:text-white">{st.topic}</span>
                      <span className="font-mono font-bold text-emerald-600 dark:text-emerald-400">
                        {st.accuracy_percent}%
                      </span>
                    </div>
                    <p className="mt-0.5 text-[11px] text-slate-500 dark:text-slate-400">
                      {st.domain} · {st.attempts_count} evaluated items
                    </p>
                  </div>
                ))
              )}
            </div>

            {/* Weak Topics */}
            <div className="space-y-2.5">
              <p className="flex items-center gap-1.5 text-xs font-bold text-amber-600 dark:text-amber-400">
                <AlertTriangle className="h-4 w-4" /> Focus Topics
              </p>
              {data.weak_topics.length === 0 ? (
                <div className="rounded-xl border border-dashed border-slate-200 p-3.5 text-xs text-slate-500 dark:border-slate-800 dark:text-slate-400">
                  No weak topics recorded yet. Complete coding problems or assessments to map focus areas.
                </div>
              ) : (
                data.weak_topics.slice(0, 4).map((item) => (
                  <div
                    key={item.id}
                    className="rounded-xl border border-slate-200/70 p-3 dark:border-slate-800"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-semibold text-slate-900 dark:text-white">
                        {item.topic}
                      </span>
                      <div className="flex items-center gap-1.5">
                        <Badge tone={IMPACT_TONE[item.impact_level]}>{item.impact_level}</Badge>
                        <span className="font-mono text-xs font-bold text-slate-800 dark:text-slate-200">
                          {item.mastery_percent}%
                        </span>
                      </div>
                    </div>
                    <ProgressBar
                      value={item.mastery_percent}
                      colorClass={
                        item.impact_level === "critical"
                          ? "bg-rose-500"
                          : item.impact_level === "moderate"
                          ? "bg-amber-500"
                          : "bg-sky-500"
                      }
                      heightClass="h-1.5 mt-2"
                    />
                  </div>
                ))
              )}
            </div>
          </div>
        </section>

        {/* Achievements and Badges */}
        <section className="cx-card p-6 lg:col-span-5">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="flex items-center gap-2 text-base font-bold text-slate-900 dark:text-white">
                <Award className="h-4 w-4 text-brand-500" />
                Achievements &amp; Badges
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                {earnedBadgesCount} of {data.badges.length} milestone badges unlocked
              </p>
            </div>
            <button
              type="button"
              onClick={() => navigate("/challenges")}
              className="text-xs font-semibold text-brand-600 hover:text-brand-500 dark:text-brand-400"
            >
              View All
            </button>
          </div>

          <div className="mt-4 grid grid-cols-1 gap-2.5 sm:grid-cols-2">
            {data.badges.map((badge) => (
              <div
                key={badge.code}
                className={`flex items-start gap-2.5 rounded-xl border p-3 ${
                  badge.earned
                    ? "border-brand-200 bg-brand-50/50 dark:border-brand-500/30 dark:bg-brand-500/10"
                    : "border-slate-200/70 opacity-65 dark:border-slate-800"
                }`}
              >
                <div
                  className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${
                    badge.earned
                      ? "bg-brand-600 text-white"
                      : "bg-slate-100 text-slate-400 dark:bg-slate-800"
                  }`}
                >
                  {badge.earned ? <Sparkles className="h-4 w-4" /> : <Lock className="h-4 w-4" />}
                </div>
                <div className="min-w-0">
                  <p className="truncate text-xs font-bold text-slate-900 dark:text-white">
                    {badge.name}
                  </p>
                  <p className="text-[11px] text-slate-500 dark:text-slate-400">
                    {badge.earned ? "Unlocked" : `+${badge.xp_bonus} XP`}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </section>
      </div>

      {/* Row 6: Daily Placement Tasks & Learning Progress */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <section className="cx-card p-6 lg:col-span-7">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-bold text-slate-900 dark:text-white">
                Daily Placement Tasks
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                {completedTasksCount} of {data.daily_tasks.length} completed today
              </p>
            </div>
            <Badge tone="emerald">
              {Math.round(
                data.daily_tasks.length
                  ? (completedTasksCount / data.daily_tasks.length) * 100
                  : 0
              )}
              % Done
            </Badge>
          </div>

          <form onSubmit={handleCreateTask} className="mt-4 flex flex-wrap gap-2">
            <input
              type="text"
              placeholder="Add a placement task (e.g., Revise OS Deadlocks)..."
              value={newTaskTitle}
              onChange={(e) => setNewTaskTitle(e.target.value)}
              className="cx-input min-w-[200px] flex-1"
            />
            <select
              value={newTaskCategory}
              onChange={(e) => setNewTaskCategory(e.target.value as TaskCategory)}
              className="cx-input w-auto"
              aria-label="Task category"
            >
              <option value="coding">Coding</option>
              <option value="aptitude">Aptitude</option>
              <option value="resume">Resume</option>
              <option value="interview">Interview</option>
              <option value="learning">Learning</option>
            </select>
            <select
              value={newTaskPriority}
              onChange={(e) => setNewTaskPriority(e.target.value as TaskPriority)}
              className="cx-input w-auto"
              aria-label="Task priority"
            >
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </select>
            <button
              type="submit"
              disabled={addingTask || !newTaskTitle.trim()}
              className="cx-btn-primary px-3.5"
            >
              <Plus className="h-4 w-4" />
              Add
            </button>
          </form>

          <ul className="mt-4 space-y-2.5">
            {data.daily_tasks.length === 0 && (
              <li className="rounded-xl border border-dashed border-slate-200 p-4 text-center text-xs text-slate-500 dark:border-slate-800 dark:text-slate-400">
                No daily tasks added yet. Add a task above or generate a personalized plan from Skill Analysis.
              </li>
            )}
            {data.daily_tasks.map((task) => (
              <li
                key={task.id}
                className="group flex items-center justify-between gap-3 rounded-xl border border-slate-200/70 bg-slate-50/70 px-3.5 py-3 transition-colors hover:border-brand-300/60 dark:border-slate-800 dark:bg-surface-elevatedDark/60"
              >
                <button
                  type="button"
                  onClick={() => void handleToggleTask(task.id, task.is_completed)}
                  className="flex min-w-0 flex-1 items-start gap-3 text-left"
                >
                  {task.is_completed ? (
                    <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-500" />
                  ) : (
                    <Circle className="mt-0.5 h-5 w-5 shrink-0 text-slate-400 group-hover:text-brand-500" />
                  )}
                  <div className="min-w-0">
                    <p
                      className={`text-sm font-medium ${
                        task.is_completed
                          ? "text-slate-400 line-through dark:text-slate-500"
                          : "text-slate-800 dark:text-slate-100"
                      }`}
                    >
                      {task.title}
                    </p>
                    <div className="mt-1 flex flex-wrap items-center gap-2 text-[11px] text-slate-500 dark:text-slate-400">
                      <span className="capitalize">{task.category}</span>
                      <span>·</span>
                      <span className="font-mono">{task.estimated_minutes} min</span>
                    </div>
                  </div>
                </button>

                <div className="flex items-center gap-2">
                  <Badge tone={PRIORITY_TONE[task.priority]}>{task.priority}</Badge>
                  <button
                    type="button"
                    onClick={() => void handleDeleteTask(task.id)}
                    aria-label="Delete task"
                    className="rounded-lg p-1.5 text-slate-400 opacity-70 transition-colors hover:bg-rose-50 hover:text-rose-600 group-hover:opacity-100 dark:hover:bg-rose-500/10 dark:hover:text-rose-400"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </li>
            ))}
          </ul>
        </section>

        <section className="cx-card p-6 lg:col-span-5">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-bold text-slate-900 dark:text-white">
                Learning Progress
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Active curriculum tracks toward placement readiness
              </p>
            </div>
            <Target className="h-4 w-4 text-brand-500" />
          </div>

          <div className="mt-5 space-y-4">
            {data.learning_progress.map((track) => (
              <button
                key={track.id}
                type="button"
                onClick={() => navigate(track.route_path)}
                className="block w-full rounded-xl border border-slate-200/70 p-3.5 text-left transition-all hover:border-brand-300 hover:bg-slate-50/70 dark:border-slate-800 dark:hover:border-brand-500/40 dark:hover:bg-slate-800/40"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-semibold text-slate-900 dark:text-white">
                    {track.title}
                  </span>
                  <span className="font-mono text-xs font-bold text-brand-600 dark:text-brand-400">
                    {Math.round(track.progress_percent)}%
                  </span>
                </div>
                <div className="mt-2">
                  <ProgressBar value={track.progress_percent} />
                </div>
                <div className="mt-2 flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
                  <span>{track.domain}</span>
                  <span className="font-mono">
                    {track.completed_units}/{track.total_units} modules
                  </span>
                </div>
              </button>
            ))}
          </div>
        </section>
      </div>

      {/* Row 7: Recommended Next Activities */}
      <section className="cx-card p-6">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="flex items-center gap-2 text-base font-bold text-slate-900 dark:text-white">
              <Sparkles className="h-4 w-4 text-brand-500" />
              Recommended Next Activities
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              High-ROI actions prioritized for your placement timeline
            </p>
          </div>
        </div>

        <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-3">
          {data.recommended_activities.map((activity) => (
            <div
              key={activity.id}
              className="flex flex-col justify-between gap-3 rounded-xl border border-slate-200/70 p-4 transition-colors hover:border-brand-300/70 dark:border-slate-800 dark:hover:border-brand-500/40"
            >
              <div>
                <div className="flex items-center gap-2">
                  <Badge tone="brand">{activity.category}</Badge>
                  <span className="font-mono text-[11px] text-slate-500 dark:text-slate-400">
                    {activity.estimated_minutes} min · +{activity.xp_reward} XP
                  </span>
                </div>
                <h3 className="mt-2 text-sm font-semibold text-slate-900 dark:text-white">
                  {activity.title}
                </h3>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                  {activity.description}
                </p>
              </div>
              <button
                type="button"
                onClick={() => navigate(activity.route_path)}
                className="cx-btn-secondary w-full py-2 text-xs"
              >
                Start
                <ArrowUpRight className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
