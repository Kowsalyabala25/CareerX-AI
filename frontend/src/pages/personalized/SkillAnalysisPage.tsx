import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertCircle,
  ArrowUpRight,
  CalendarPlus,
  CheckCircle2,
  Compass,
  Map,
  Repeat,
  Sparkles,
} from "lucide-react";
import { Badge } from "../../components/ui/Badge";
import { LLMStatusBanner } from "../../components/ui/LLMStatusBanner";
import { ProgressBar } from "../../components/ui/ProgressBar";
import { aiSkillsService, personalizedService } from "../../services/careerxService";
import type { AISkillRoadmap, PersonalizedInsights } from "../../types/api";

const STATUS_TONE = {
  strong: "emerald",
  improving: "amber",
  weak: "rose",
} as const;

export function SkillAnalysisPage() {
  const navigate = useNavigate();
  const [insights, setInsights] = useState<PersonalizedInsights | null>(null);
  const [roadmap, setRoadmap] = useState<AISkillRoadmap | null>(null);
  const [loading, setLoading] = useState(true);
  const [generatingPlan, setGeneratingPlan] = useState(false);
  const [generatingRoadmap, setGeneratingRoadmap] = useState(false);
  const [planMessage, setPlanMessage] = useState<string | null>(null);
  const [aiError, setAiError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    try {
      const [ins, latestMap] = await Promise.all([
        personalizedService.getInsights(),
        aiSkillsService.getLatestRoadmap(),
      ]);
      setInsights(ins);
      setRoadmap(latestMap);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load skill analysis.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleGenerateDailyPlan = async () => {
    setGeneratingPlan(true);
    setPlanMessage(null);
    try {
      const created = await personalizedService.generatePlan();
      setPlanMessage(
        created.length > 0
          ? `Added ${created.length} personalized task(s) to your Dashboard Daily Plan.`
          : "Your Daily Plan already contains today's personalized tasks."
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate daily plan.");
    } finally {
      setGeneratingPlan(false);
    }
  };

  const handleGenerateAIRoadmap = async () => {
    setGeneratingRoadmap(true);
    setAiError(null);
    try {
      const generated = await aiSkillsService.generateRoadmap();
      setRoadmap(generated);
    } catch (err) {
      setAiError(
        err instanceof Error
          ? err.message
          : "Failed to generate AI learning roadmap. Verify LLM configuration."
      );
    } finally {
      setGeneratingRoadmap(false);
    }
  };

  if (loading) {
    return <div className="cx-card h-80 animate-pulse p-6" />;
  }

  if (error || !insights) {
    return (
      <div className="cx-card p-6 text-sm text-rose-500">
        {error ?? "Personalized insights unavailable."}
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-fade-up">
      <LLMStatusBanner />

      {/* Header Banner */}
      <div className="cx-card flex flex-wrap items-center justify-between gap-4 p-6">
        <div>
          <Badge tone="brand">AI Skill Gap Analysis &amp; Roadmap</Badge>
          <h2 className="mt-2 text-xl font-bold text-slate-900 dark:text-white">
            Skill Gap Diagnosis, Repeated Mistakes &amp; Learning Roadmap
          </h2>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
            Computed from {insights.total_coding_submissions} coding submissions and{" "}
            {insights.total_quiz_attempts} quiz attempts.
          </p>
        </div>

        <div className="flex flex-wrap gap-2.5">
          <button
            type="button"
            disabled={generatingPlan}
            onClick={() => void handleGenerateDailyPlan()}
            className="cx-btn-secondary text-xs"
          >
            <CalendarPlus className="h-4 w-4" />
            {generatingPlan ? "Adding..." : "Sync Daily Tasks"}
          </button>

          <button
            type="button"
            disabled={generatingRoadmap}
            onClick={() => void handleGenerateAIRoadmap()}
            className="cx-btn-primary text-xs"
          >
            <Sparkles className="h-4 w-4" />
            {generatingRoadmap ? "Analyzing with AI..." : "Generate AI Learning Roadmap"}
          </button>
        </div>
      </div>

      {planMessage && (
        <div className="flex items-center justify-between gap-3 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-semibold text-emerald-700 dark:border-emerald-500/30 dark:bg-emerald-500/10 dark:text-emerald-300">
          <span className="flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4" />
            {planMessage}
          </span>
          <button
            type="button"
            onClick={() => navigate("/dashboard")}
            className="underline"
          >
            View on Dashboard
          </button>
        </div>
      )}

      {aiError && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
          {aiError}
        </div>
      )}

      {/* AI Personalized Learning Roadmap Card */}
      {roadmap && (
        <section className="cx-card space-y-5 p-6">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="flex items-center gap-2 text-base font-bold text-slate-900 dark:text-white">
                <Map className="h-4 w-4 text-brand-500" />
                AI-Generated Personalized Learning Roadmap
              </h3>
              <p className="mt-1 text-xs leading-relaxed text-slate-600 dark:text-slate-300">
                {roadmap.executive_summary}
              </p>
            </div>
            {roadmap.model_used && (
              <Badge tone="cyan">{roadmap.model_used}</Badge>
            )}
          </div>

          {roadmap.improvement_areas.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {roadmap.improvement_areas.map((area, i) => (
                <Badge key={i} tone="amber">
                  Focus: {area}
                </Badge>
              ))}
            </div>
          )}

          {roadmap.weak_topics_analysis.length > 0 && (
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
              {roadmap.weak_topics_analysis.map((item, idx) => (
                <div
                  key={idx}
                  className="rounded-xl border border-slate-200/80 bg-slate-50/70 p-3.5 text-xs dark:border-slate-800 dark:bg-surface-elevatedDark/50"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-bold text-slate-900 dark:text-white">
                      {item.topic}
                    </span>
                    <Badge tone={item.priority === "High" ? "rose" : "amber"}>
                      {item.priority} · Target {item.target_accuracy}
                    </Badge>
                  </div>
                  <p className="mt-1.5 text-slate-600 dark:text-slate-300">
                    {item.root_cause}
                  </p>
                </div>
              ))}
            </div>
          )}

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
            {roadmap.roadmap_phases.map((phase, idx) => (
              <div
                key={idx}
                className="rounded-xl border border-brand-200/70 bg-brand-50/40 p-4 dark:border-brand-500/25 dark:bg-brand-500/5"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold text-brand-700 dark:text-brand-300">
                    {phase.phase}
                  </span>
                  <Badge tone="brand">{phase.duration}</Badge>
                </div>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {phase.focus_topics.map((t) => (
                    <Badge key={t} tone="slate">
                      {t}
                    </Badge>
                  ))}
                </div>
                <ul className="mt-3 space-y-1.5 text-xs text-slate-700 dark:text-slate-300">
                  {phase.milestones.map((m, mIdx) => (
                    <li key={mIdx} className="flex items-start gap-1.5">
                      <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-500" />
                      <span>{m}</span>
                    </li>
                  ))}
                </ul>
                <p className="mt-3 border-t border-brand-200/60 pt-2 text-[11px] font-medium text-slate-600 dark:border-brand-500/20 dark:text-slate-400">
                  Practice: {phase.recommended_practice}
                </p>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Topic Mastery & Repeated Mistakes */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <section className="cx-card p-6 lg:col-span-7">
          <h3 className="flex items-center gap-2 text-base font-bold text-slate-900 dark:text-white">
            <Compass className="h-4 w-4 text-brand-500" />
            Topic Accuracy Breakdown
          </h3>
          {insights.topic_breakdown.length === 0 ? (
            <p className="mt-4 rounded-xl border border-dashed border-slate-300 p-4 text-xs text-slate-500 dark:border-slate-700">
              Submit a coding problem or timed quiz to generate live topic mastery metrics.
            </p>
          ) : (
            <div className="mt-4 space-y-4">
              {insights.topic_breakdown.map((topic) => (
                <div
                  key={`${topic.domain}-${topic.topic}`}
                  className="rounded-xl border border-slate-200/70 p-3.5 dark:border-slate-800"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-semibold text-slate-900 dark:text-white">
                        {topic.topic}
                      </span>
                      <Badge tone={STATUS_TONE[topic.status]}>{topic.status}</Badge>
                    </div>
                    <span className="font-mono text-xs font-bold text-slate-900 dark:text-white">
                      {topic.accuracy_percent}% ({topic.attempts_count} checks)
                    </span>
                  </div>
                  <div className="mt-2">
                    <ProgressBar
                      value={topic.accuracy_percent}
                      colorClass={
                        topic.status === "weak"
                          ? "bg-rose-500"
                          : topic.status === "improving"
                          ? "bg-amber-500"
                          : "bg-emerald-500"
                      }
                    />
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="cx-card p-6 lg:col-span-5">
          <h3 className="flex items-center gap-2 text-base font-bold text-slate-900 dark:text-white">
            <Repeat className="h-4 w-4 text-rose-500" />
            Repeated Mistake Tracker
          </h3>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
            Recurring errors detected across failed test cases and wrong quiz answers
          </p>

          {insights.repeated_mistakes.length === 0 ? (
            <div className="mt-4 rounded-xl border border-dashed border-slate-300 p-4 text-xs text-slate-500 dark:border-slate-700">
              No repeated mistake patterns recorded yet.
            </div>
          ) : (
            <ul className="mt-4 space-y-3">
              {insights.repeated_mistakes.map((m) => (
                <li
                  key={m.id}
                  className="flex items-start justify-between gap-3 rounded-xl border border-rose-200/70 bg-rose-50/50 p-3.5 dark:border-rose-500/20 dark:bg-rose-500/5"
                >
                  <div className="flex items-start gap-2.5">
                    <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-500" />
                    <div>
                      <p className="text-xs font-bold text-slate-900 dark:text-white">
                        {m.mistake_pattern}
                      </p>
                      <p className="mt-0.5 text-[11px] text-slate-500 dark:text-slate-400">
                        {m.domain} · {m.topic}
                      </p>
                    </div>
                  </div>
                  <Badge tone="rose">{m.occurrence_count}x</Badge>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>

      {/* Recommended Exercises */}
      <section className="cx-card p-6">
        <h3 className="flex items-center gap-2 text-base font-bold text-slate-900 dark:text-white">
          <Sparkles className="h-4 w-4 text-brand-500" />
          Recommended Remedial Exercises
        </h3>
        <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          {insights.recommended_exercises.map((ex, idx) => (
            <div
              key={`${ex.slug}-${idx}`}
              className="flex flex-col justify-between rounded-xl border border-slate-200/80 p-4 dark:border-slate-800"
            >
              <div>
                <div className="flex items-center gap-2">
                  <Badge tone="brand">{ex.exercise_type}</Badge>
                  <Badge tone="slate">{ex.difficulty}</Badge>
                </div>
                <h4 className="mt-2.5 text-sm font-bold text-slate-900 dark:text-white">
                  {ex.title}
                </h4>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                  {ex.reason}
                </p>
              </div>
              <button
                type="button"
                onClick={() => navigate(ex.route_path)}
                className="cx-btn-secondary mt-4 w-full py-2 text-xs"
              >
                Launch Exercise <ArrowUpRight className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
