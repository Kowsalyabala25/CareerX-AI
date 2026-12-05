import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  Award,
  CheckCircle2,
  History,
  MessageSquare,
  Mic,
  Play,
  Send,
  Sparkles,
} from "lucide-react";
import { Badge } from "../../components/ui/Badge";
import { LLMStatusBanner } from "../../components/ui/LLMStatusBanner";
import { interviewService } from "../../services/careerxService";
import type {
  InterviewDifficulty,
  InterviewSession,
  InterviewType,
} from "../../types/api";

const TRACK_OPTIONS: { value: InterviewType; label: string; desc: string }[] = [
  { value: "technical", label: "Technical (DSA & CS)", desc: "Algorithms, system design & architecture" },
  { value: "hr", label: "HR & Behavioral", desc: "STAR storytelling, ownership & culture fit" },
  { value: "java", label: "Java Engineering", desc: "JVM, Collections, Concurrency & OOP" },
  { value: "python", label: "Python Engineering", desc: "Memory, GIL, async & Pythonic design" },
  { value: "aptitude", label: "Aptitude & Logic", desc: "Analytical reasoning & structured estimation" },
];

export function MockInterviewPage() {
  const [sessions, setSessions] = useState<InterviewSession[]>([]);
  const [activeSession, setActiveSession] = useState<InterviewSession | null>(null);

  const [track, setTrack] = useState<InterviewType>("technical");
  const [difficulty, setDifficulty] = useState<InterviewDifficulty>("intermediate");
  const [targetRole, setTargetRole] = useState("");
  const [questionCount, setQuestionCount] = useState(4);

  const [answerText, setAnswerText] = useState("");
  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadHistory = useCallback(async () => {
    try {
      const list = await interviewService.listSessions();
      setSessions(list);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load interviews.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadHistory();
  }, [loadHistory]);

  const handleStart = async (e: FormEvent) => {
    e.preventDefault();
    setStarting(true);
    setError(null);
    try {
      const created = await interviewService.startInterview({
        interview_type: track,
        difficulty,
        target_role: targetRole.trim() || undefined,
        total_questions: questionCount,
      });
      setActiveSession(created);
      setAnswerText("");
      await loadHistory();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to start AI interview. Verify LLM configuration."
      );
    } finally {
      setStarting(false);
    }
  };

  const handleSubmitAnswer = async (e: FormEvent) => {
    e.preventDefault();
    if (!activeSession || !answerText.trim() || submitting) return;
    setSubmitting(true);
    setError(null);
    try {
      const updated = await interviewService.submitAnswer(
        activeSession.id,
        answerText.trim()
      );
      setActiveSession(updated);
      setAnswerText("");
      await loadHistory();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to evaluate interview response."
      );
    } finally {
      setSubmitting(false);
    }
  };

  const pendingTurn = activeSession?.turns.find((t) => !t.is_answered) ?? null;

  if (loading) {
    return <div className="cx-card h-80 animate-pulse p-6" />;
  }

  return (
    <div className="space-y-6 animate-fade-up">
      <LLMStatusBanner />

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Left: Start New Interview + Past Sessions */}
        <div className="space-y-5 lg:col-span-4">
          <form onSubmit={handleStart} className="cx-card space-y-4 p-5">
            <div className="flex items-center gap-2">
              <Mic className="h-4 w-4 text-brand-500" />
              <h2 className="text-base font-bold text-slate-900 dark:text-white">
                Configure AI Mock Interview
              </h2>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                Interview Track
              </label>
              <select
                value={track}
                onChange={(e) => setTrack(e.target.value as InterviewType)}
                className="cx-input text-xs"
              >
                {TRACK_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
              <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">
                {TRACK_OPTIONS.find((o) => o.value === track)?.desc}
              </p>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                  Difficulty
                </label>
                <select
                  value={difficulty}
                  onChange={(e) => setDifficulty(e.target.value as InterviewDifficulty)}
                  className="cx-input text-xs"
                >
                  <option value="beginner">Beginner</option>
                  <option value="intermediate">Intermediate</option>
                  <option value="advanced">Advanced</option>
                </select>
              </div>
              <div>
                <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                  Questions
                </label>
                <select
                  value={questionCount}
                  onChange={(e) => setQuestionCount(Number(e.target.value))}
                  className="cx-input text-xs"
                >
                  <option value={3}>3 Questions</option>
                  <option value={4}>4 Questions</option>
                  <option value={5}>5 Questions</option>
                </select>
              </div>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                Target Role (Optional override)
              </label>
              <input
                type="text"
                placeholder="Defaults to your profile role"
                value={targetRole}
                onChange={(e) => setTargetRole(e.target.value)}
                className="cx-input text-xs"
              />
            </div>

            <button
              type="submit"
              disabled={starting}
              className="cx-btn-primary w-full text-xs"
            >
              <Play className="h-4 w-4" />
              {starting ? "Generating Question #1..." : "Start Dynamic AI Interview"}
            </button>
          </form>

          {/* Past Interview History */}
          <div className="cx-card p-5">
            <h3 className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
              <History className="h-4 w-4 text-brand-500" />
              Interview History ({sessions.length})
            </h3>
            {sessions.length === 0 ? (
              <p className="mt-3 text-xs text-slate-500">
                No mock interviews taken yet.
              </p>
            ) : (
              <ul className="mt-3 space-y-2">
                {sessions.map((s) => (
                  <li key={s.id}>
                    <button
                      type="button"
                      onClick={() => setActiveSession(s)}
                      className={`w-full rounded-xl border p-3 text-left text-xs transition-colors ${
                        activeSession?.id === s.id
                          ? "border-brand-500 bg-brand-50/70 dark:bg-brand-500/15"
                          : "border-slate-200/80 hover:border-brand-300 dark:border-slate-800"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-bold uppercase text-slate-900 dark:text-white">
                          {s.interview_type} · {s.difficulty}
                        </span>
                        <Badge tone={s.status === "completed" ? "emerald" : "amber"}>
                          {s.status === "completed" && s.overall_score !== null
                            ? `${s.overall_score}%`
                            : "In Progress"}
                        </Badge>
                      </div>
                      <p className="mt-1 truncate text-[11px] text-slate-500">
                        {s.target_role}
                      </p>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>

        {/* Right: Active Interview Workspace & Performance Report */}
        <div className="lg:col-span-8">
          {!activeSession ? (
            <div className="cx-card flex h-96 flex-col items-center justify-center p-8 text-center">
              <Sparkles className="h-9 w-9 text-brand-500" />
              <h3 className="mt-3 text-lg font-bold text-slate-900 dark:text-white">
                Dynamic AI Mock Interviewer
              </h3>
              <p className="mt-1.5 max-w-md text-xs leading-relaxed text-slate-500 dark:text-slate-400">
                Select a track (Technical, HR, Java, Python, or Aptitude) and start a live session.
                Questions adapt dynamically, and each answer is scored on both technical correctness and communication clarity.
              </p>
            </div>
          ) : (
            <div className="space-y-5">
              {/* Final Report Banner if completed */}
              {activeSession.status === "completed" && activeSession.final_report && (
                <section className="cx-card space-y-4 border-emerald-200/80 p-6 dark:border-emerald-500/30">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <Badge tone="emerald">Interview Performance Report</Badge>
                      <h2 className="mt-2 text-xl font-bold text-slate-900 dark:text-white">
                        {activeSession.interview_type.toUpperCase()} Round Complete
                      </h2>
                    </div>
                    <div className="flex items-center gap-4 font-mono">
                      <div className="text-center">
                        <p className="text-2xl font-extrabold text-brand-600 dark:text-brand-300">
                          {activeSession.overall_score}%
                        </p>
                        <p className="text-[10px] uppercase text-slate-500">Overall</p>
                      </div>
                      <div className="text-center">
                        <p className="text-lg font-bold text-slate-900 dark:text-white">
                          {activeSession.technical_score}%
                        </p>
                        <p className="text-[10px] uppercase text-slate-500">Technical</p>
                      </div>
                      <div className="text-center">
                        <p className="text-lg font-bold text-slate-900 dark:text-white">
                          {activeSession.communication_score}%
                        </p>
                        <p className="text-[10px] uppercase text-slate-500">Comm.</p>
                      </div>
                    </div>
                  </div>

                  <p className="text-sm leading-relaxed text-slate-700 dark:text-slate-300">
                    {activeSession.final_report.summary}
                  </p>

                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                    <div className="rounded-xl bg-emerald-50/70 p-3.5 text-xs dark:bg-emerald-500/10">
                      <p className="font-bold text-emerald-700 dark:text-emerald-300">
                        Strengths
                      </p>
                      <ul className="mt-2 space-y-1 text-slate-700 dark:text-slate-300">
                        {activeSession.final_report.strengths.map((s, i) => (
                          <li key={i}>• {s}</li>
                        ))}
                      </ul>
                    </div>

                    <div className="rounded-xl bg-amber-50/70 p-3.5 text-xs dark:bg-amber-500/10">
                      <p className="font-bold text-amber-700 dark:text-amber-300">
                        Improvements
                      </p>
                      <ul className="mt-2 space-y-1 text-slate-700 dark:text-slate-300">
                        {activeSession.final_report.improvements.map((s, i) => (
                          <li key={i}>• {s}</li>
                        ))}
                      </ul>
                    </div>

                    <div className="rounded-xl bg-brand-50/70 p-3.5 text-xs dark:bg-brand-500/10">
                      <p className="font-bold text-brand-700 dark:text-brand-300">
                        Next Steps
                      </p>
                      <ul className="mt-2 space-y-1 text-slate-700 dark:text-slate-300">
                        {activeSession.final_report.next_steps.map((s, i) => (
                          <li key={i}>• {s}</li>
                        ))}
                      </ul>
                    </div>
                  </div>
                </section>
              )}

              {/* Answered Turns Evaluation Feed */}
              {activeSession.turns
                .filter((t) => t.is_answered)
                .map((turn) => (
                  <div key={turn.id} className="cx-card space-y-3 p-5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <Badge tone="slate">Q{turn.turn_number}</Badge>
                        <Badge tone="cyan">{turn.focus_topic}</Badge>
                      </div>
                      <div className="flex items-center gap-2 font-mono text-xs">
                        <Badge tone="brand">Tech {turn.technical_score}%</Badge>
                        <Badge tone="emerald">Comm {turn.communication_score}%</Badge>
                      </div>
                    </div>

                    <p className="text-sm font-bold text-slate-900 dark:text-white">
                      {turn.question}
                    </p>

                    <div className="rounded-xl border border-slate-200/80 bg-slate-50/70 p-3 text-xs dark:border-slate-800 dark:bg-surface-elevatedDark/50">
                      <span className="font-semibold text-slate-500">Your Answer: </span>
                      <p className="mt-1 whitespace-pre-wrap text-slate-800 dark:text-slate-200">
                        {turn.student_answer}
                      </p>
                    </div>

                    <div className="grid grid-cols-1 gap-3 text-xs sm:grid-cols-2">
                      <div className="rounded-xl border border-brand-200/60 bg-brand-50/40 p-3 dark:border-brand-500/20 dark:bg-brand-500/5">
                        <p className="font-bold text-brand-700 dark:text-brand-300">
                          Technical Feedback
                        </p>
                        <p className="mt-1 text-slate-700 dark:text-slate-300">
                          {turn.technical_feedback}
                        </p>
                      </div>
                      <div className="rounded-xl border border-sky-200/60 bg-sky-50/40 p-3 dark:border-sky-500/20 dark:bg-sky-500/5">
                        <p className="font-bold text-sky-700 dark:text-sky-300">
                          Communication Feedback
                        </p>
                        <p className="mt-1 text-slate-700 dark:text-slate-300">
                          {turn.communication_feedback}
                        </p>
                      </div>
                    </div>

                    {turn.ideal_answer_points.length > 0 && (
                      <div className="text-xs">
                        <p className="font-semibold text-slate-600 dark:text-slate-300">
                          Key Ideal Answer Points:
                        </p>
                        <ul className="mt-1 space-y-1 text-slate-500 dark:text-slate-400">
                          {turn.ideal_answer_points.map((pt, idx) => (
                            <li key={idx} className="flex items-start gap-1.5">
                              <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-500" />
                              <span>{pt}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                ))}

              {/* Active Pending Question Form */}
              {pendingTurn && (
                <form onSubmit={handleSubmitAnswer} className="cx-card space-y-4 p-6">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <Badge tone="brand">
                        Question {pendingTurn.turn_number} of {activeSession.total_questions}
                      </Badge>
                      <Badge tone="cyan">{pendingTurn.focus_topic}</Badge>
                    </div>
                    <Award className="h-4 w-4 text-brand-500" />
                  </div>

                  <div className="flex items-start gap-3">
                    <MessageSquare className="mt-1 h-5 w-5 shrink-0 text-brand-500" />
                    <p className="text-base font-bold text-slate-900 dark:text-white">
                      {pendingTurn.question}
                    </p>
                  </div>

                  <textarea
                    rows={6}
                    required
                    value={answerText}
                    onChange={(e) => setAnswerText(e.target.value)}
                    placeholder="Type a clear, structured answer (explain reasoning, edge cases, complexity, or STAR context)..."
                    className="cx-input"
                  />

                  <div className="flex justify-end">
                    <button
                      type="submit"
                      disabled={submitting || answerText.trim().length < 2}
                      className="cx-btn-primary text-xs"
                    >
                      <Send className="h-4 w-4" />
                      {submitting
                        ? "Evaluating Answer with AI..."
                        : "Submit Answer for AI Evaluation"}
                    </button>
                  </div>
                </form>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
