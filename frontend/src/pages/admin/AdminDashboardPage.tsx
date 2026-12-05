import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  BarChart3,
  BookOpen,
  CheckCircle2,
  Code2,
  Plus,
  Shield,
  Trash2,
  Users,
} from "lucide-react";
import { Badge } from "../../components/ui/Badge";
import { adminService } from "../../services/careerxService";
import type {
  AdminContentItem,
  AdminPlatformAnalytics,
  AdminQuestionItem,
  AdminQuizItem,
  AdminStudentItem,
} from "../../types/api";

export function AdminDashboardPage() {
  const [tab, setTab] = useState<
    "analytics" | "students" | "questions" | "quizzes" | "content"
  >("analytics");

  const [analytics, setAnalytics] = useState<AdminPlatformAnalytics | null>(null);
  const [students, setStudents] = useState<AdminStudentItem[]>([]);
  const [questions, setQuestions] = useState<AdminQuestionItem[]>([]);
  const [quizzes, setQuizzes] = useState<AdminQuizItem[]>([]);
  const [content, setContent] = useState<AdminContentItem[]>([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Create Question Form
  const [qTitle, setQTitle] = useState("");
  const [qTopic, setQTopic] = useState("Arrays & Hashing");
  const [qDiff, setQDiff] = useState<"beginner" | "intermediate" | "advanced">("intermediate");
  const [qDesc, setQDesc] = useState("");
  const [qInput, setQInput] = useState("3\n1 2 3\n");
  const [qExpected, setQExpected] = useState("6");

  // Create Quiz Form
  const [qzTitle, setQzTitle] = useState("");
  const [qzCategory, setQzCategory] = useState<"programming" | "aptitude" | "technical">("technical");
  const [qzTopic, setQzTopic] = useState("CS Core");
  const [qzPrompt, setQzPrompt] = useState("");
  const [qzOptA, setQzOptA] = useState("");
  const [qzOptB, setQzOptB] = useState("");
  const [qzOptC, setQzOptC] = useState("");
  const [qzCorrect, setQzCorrect] = useState(0);
  const [qzExpl, setQzExpl] = useState("");

  // Create Learning Content Form
  const [cTitle, setCTitle] = useState("");
  const [cTopic, setCTopic] = useState("Programming Semantics");
  const [cLang, setCLang] = useState<"python" | "java" | "c" | "cpp">("python");
  const [cPrompt, setCPrompt] = useState("");
  const [cCode, setCCode] = useState("print(2 ** 3)");
  const [cOptA, setCOptA] = useState("6");
  const [cOptB, setCOptB] = useState("8");
  const [cExpl, setCExpl] = useState("");

  const loadAll = useCallback(async () => {
    try {
      const [an, st, qs, qzs, ct] = await Promise.all([
        adminService.getAnalytics(),
        adminService.listStudents(),
        adminService.listQuestions(),
        adminService.listQuizzes(),
        adminService.listContent(),
      ]);
      setAnalytics(an);
      setStudents(st);
      setQuestions(qs);
      setQuizzes(qzs);
      setContent(ct);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load admin console.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const makeSlug = (title: string) =>
    `${title
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-|-$/g, "")}-${Date.now().toString().slice(-4)}`;

  const handleToggleStudent = async (st: AdminStudentItem) => {
    setError(null);
    try {
      await adminService.updateStudent(st.id, { is_active: !st.is_active });
      await loadAll();
      setNotice(`Updated account status for ${st.full_name}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update student.");
    }
  };

  const handleCreateQuestion = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await adminService.createQuestion({
        slug: makeSlug(qTitle),
        title: qTitle.trim(),
        difficulty: qDiff,
        topic: qTopic.trim(),
        description: qDesc.trim(),
        xp_reward: 50,
        sample_input: qInput,
        sample_expected: qExpected.trim(),
      });
      setQTitle("");
      setQDesc("");
      setNotice("Coding question added.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create question.");
    }
  };

  const handleCreateQuiz = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await adminService.createQuiz({
        slug: makeSlug(qzTitle),
        title: qzTitle.trim(),
        category: qzCategory,
        topic: qzTopic.trim(),
        difficulty: "intermediate",
        duration_minutes: 10,
        description: `Admin-created ${qzCategory} quiz on ${qzTopic}.`,
        xp_reward: 50,
        questions: [
          {
            prompt: qzPrompt.trim(),
            options: [qzOptA.trim(), qzOptB.trim(), qzOptC.trim()],
            correct_option_index: qzCorrect,
            explanation: qzExpl.trim(),
            topic: qzTopic.trim(),
          },
        ],
      });
      setQzTitle("");
      setQzPrompt("");
      setQzOptA("");
      setQzOptB("");
      setQzOptC("");
      setQzExpl("");
      setNotice("Quiz created.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create quiz.");
    }
  };

  const handleCreateContent = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await adminService.createContent({
        slug: makeSlug(cTitle),
        title: cTitle.trim(),
        challenge_type: "find_output",
        language: cLang,
        difficulty: "intermediate",
        topic: cTopic.trim(),
        prompt: cPrompt.trim(),
        code_snippet: cCode,
        options: [cOptA.trim(), cOptB.trim()],
        correct_option_index: 1,
        explanation: cExpl.trim(),
        xp_reward: 50,
      });
      setCTitle("");
      setCPrompt("");
      setCExpl("");
      setNotice("Learning challenge added.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create content.");
    }
  };

  if (loading) {
    return <div className="cx-card h-80 animate-pulse p-6" />;
  }

  return (
    <div className="space-y-6 animate-fade-up">
      <div className="cx-card flex flex-wrap items-center justify-between gap-3 p-5">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-600 text-white">
            <Shield className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-lg font-bold text-slate-900 dark:text-white">
              CareerX AI Admin Control Center
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Manage students, coding questions, quizzes, gamified learning content, and platform metrics.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap gap-1.5">
          {[
            { key: "analytics", label: "Platform Analytics", icon: BarChart3 },
            { key: "students", label: `Students (${students.length})`, icon: Users },
            { key: "questions", label: `Questions (${questions.length})`, icon: Code2 },
            { key: "quizzes", label: `Quizzes (${quizzes.length})`, icon: CheckCircle2 },
            { key: "content", label: `Content (${content.length})`, icon: BookOpen },
          ].map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.key}
                type="button"
                onClick={() => setTab(item.key as typeof tab)}
                className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-2 text-xs font-semibold transition-all ${
                  tab === item.key
                    ? "bg-brand-600 text-white"
                    : "border border-slate-200 bg-white text-slate-600 hover:bg-slate-50 dark:border-slate-800 dark:bg-surface-dark dark:text-slate-300"
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                {item.label}
              </button>
            );
          })}
        </div>
      </div>

      {notice && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-semibold text-emerald-700 dark:border-emerald-500/30 dark:bg-emerald-500/10 dark:text-emerald-300">
          {notice}
        </div>
      )}

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
          {error}
        </div>
      )}

      {tab === "analytics" && analytics && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { label: "Total Students", val: analytics.total_students },
            { label: "Active Students", val: analytics.active_students },
            { label: "Avg Readiness Score", val: `${analytics.avg_readiness_score}%` },
            { label: "Coding Questions", val: analytics.total_coding_questions },
            { label: "Coding Submissions", val: analytics.total_coding_submissions },
            { label: "Accepted Code", val: analytics.accepted_submissions },
            { label: "Quizzes / Attempts", val: `${analytics.total_quizzes} / ${analytics.total_quiz_attempts}` },
            { label: "Interviews / ATS Scans", val: `${analytics.total_mock_interviews} / ${analytics.total_ats_scans}` },
          ].map((m) => (
            <div key={m.label} className="cx-card p-5">
              <p className="text-xs text-slate-500 dark:text-slate-400">{m.label}</p>
              <p className="mt-2 font-mono text-2xl font-bold text-slate-900 dark:text-white">
                {m.val}
              </p>
            </div>
          ))}
        </div>
      )}

      {tab === "students" && (
        <div className="cx-card overflow-hidden">
          <div className="divide-y divide-slate-200/70 dark:divide-slate-800">
            {students.map((st) => (
              <div
                key={st.id}
                className="flex flex-wrap items-center justify-between gap-4 px-6 py-4 text-xs"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-bold text-slate-900 dark:text-white">
                      {st.full_name}
                    </span>
                    <Badge tone={st.role === "admin" ? "brand" : "slate"}>{st.role}</Badge>
                    <Badge tone={st.is_active ? "emerald" : "rose"}>
                      {st.is_active ? "Active" : "Suspended"}
                    </Badge>
                  </div>
                  <p className="mt-1 text-slate-500">
                    {st.email} · {st.college || "No college"} · {st.target_role}
                  </p>
                </div>
                <div className="flex items-center gap-4">
                  <span className="font-mono text-slate-600 dark:text-slate-300">
                    {st.overall_readiness_score}% ready · {st.xp_points} XP
                  </span>
                  {st.role !== "admin" && (
                    <button
                      type="button"
                      onClick={() => void handleToggleStudent(st)}
                      className="cx-btn-secondary px-3 py-1.5 text-xs"
                    >
                      {st.is_active ? "Suspend" : "Activate"}
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === "questions" && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <form onSubmit={handleCreateQuestion} className="cx-card space-y-3 p-5 lg:col-span-5">
            <h3 className="flex items-center gap-1.5 text-sm font-bold text-slate-900 dark:text-white">
              <Plus className="h-4 w-4 text-brand-500" /> Add Coding Question
            </h3>
            <input required placeholder="Title" value={qTitle} onChange={(e) => setQTitle(e.target.value)} className="cx-input text-xs" />
            <div className="grid grid-cols-2 gap-2">
              <input required placeholder="Topic" value={qTopic} onChange={(e) => setQTopic(e.target.value)} className="cx-input text-xs" />
              <select value={qDiff} onChange={(e) => setQDiff(e.target.value as typeof qDiff)} className="cx-input text-xs">
                <option value="beginner">Beginner</option>
                <option value="intermediate">Intermediate</option>
                <option value="advanced">Advanced</option>
              </select>
            </div>
            <textarea required rows={3} placeholder="Problem description..." value={qDesc} onChange={(e) => setQDesc(e.target.value)} className="cx-input text-xs" />
            <div className="grid grid-cols-2 gap-2">
              <input required placeholder="Sample stdin" value={qInput} onChange={(e) => setQInput(e.target.value)} className="cx-input font-mono text-xs" />
              <input required placeholder="Sample expected" value={qExpected} onChange={(e) => setQExpected(e.target.value)} className="cx-input font-mono text-xs" />
            </div>
            <button type="submit" className="cx-btn-primary w-full text-xs">Create Question</button>
          </form>

          <div className="cx-card divide-y divide-slate-200/70 lg:col-span-7 dark:divide-slate-800">
            {questions.map((q) => (
              <div key={q.id} className="flex items-center justify-between gap-3 px-5 py-3.5 text-xs">
                <div>
                  <p className="font-bold text-slate-900 dark:text-white">{q.title}</p>
                  <p className="text-slate-500">{q.topic} · {q.difficulty} · +{q.xp_reward} XP</p>
                </div>
                <button
                  type="button"
                  onClick={async () => {
                    await adminService.deleteQuestion(q.id);
                    await loadAll();
                  }}
                  className="rounded-lg p-1.5 text-slate-400 hover:text-rose-500"
                  aria-label="Delete question"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === "quizzes" && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <form onSubmit={handleCreateQuiz} className="cx-card space-y-3 p-5 lg:col-span-5">
            <h3 className="flex items-center gap-1.5 text-sm font-bold text-slate-900 dark:text-white">
              <Plus className="h-4 w-4 text-brand-500" /> Create Timed Quiz
            </h3>
            <input required placeholder="Quiz Title" value={qzTitle} onChange={(e) => setQzTitle(e.target.value)} className="cx-input text-xs" />
            <div className="grid grid-cols-2 gap-2">
              <select value={qzCategory} onChange={(e) => setQzCategory(e.target.value as typeof qzCategory)} className="cx-input text-xs">
                <option value="technical">Technical</option>
                <option value="programming">Programming</option>
                <option value="aptitude">Aptitude</option>
              </select>
              <input required placeholder="Topic" value={qzTopic} onChange={(e) => setQzTopic(e.target.value)} className="cx-input text-xs" />
            </div>
            <input required placeholder="Question Prompt" value={qzPrompt} onChange={(e) => setQzPrompt(e.target.value)} className="cx-input text-xs" />
            <div className="grid grid-cols-3 gap-2">
              <input required placeholder="Option A" value={qzOptA} onChange={(e) => setQzOptA(e.target.value)} className="cx-input text-xs" />
              <input required placeholder="Option B" value={qzOptB} onChange={(e) => setQzOptB(e.target.value)} className="cx-input text-xs" />
              <input required placeholder="Option C" value={qzOptC} onChange={(e) => setQzOptC(e.target.value)} className="cx-input text-xs" />
            </div>
            <div className="grid grid-cols-2 gap-2">
              <select value={qzCorrect} onChange={(e) => setQzCorrect(Number(e.target.value))} className="cx-input text-xs">
                <option value={0}>Correct: A</option>
                <option value={1}>Correct: B</option>
                <option value={2}>Correct: C</option>
              </select>
              <input required placeholder="Explanation" value={qzExpl} onChange={(e) => setQzExpl(e.target.value)} className="cx-input text-xs" />
            </div>
            <button type="submit" className="cx-btn-primary w-full text-xs">Create Quiz</button>
          </form>

          <div className="cx-card divide-y divide-slate-200/70 lg:col-span-7 dark:divide-slate-800">
            {quizzes.map((qz) => (
              <div key={qz.id} className="flex items-center justify-between gap-3 px-5 py-3.5 text-xs">
                <div>
                  <p className="font-bold text-slate-900 dark:text-white">{qz.title}</p>
                  <p className="text-slate-500">{qz.category} · {qz.topic} · {qz.question_count} Qs</p>
                </div>
                <button
                  type="button"
                  onClick={async () => {
                    await adminService.deleteQuiz(qz.id);
                    await loadAll();
                  }}
                  className="rounded-lg p-1.5 text-slate-400 hover:text-rose-500"
                  aria-label="Delete quiz"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === "content" && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <form onSubmit={handleCreateContent} className="cx-card space-y-3 p-5 lg:col-span-5">
            <h3 className="flex items-center gap-1.5 text-sm font-bold text-slate-900 dark:text-white">
              <Plus className="h-4 w-4 text-brand-500" /> Add Gamified Challenge
            </h3>
            <input required placeholder="Challenge Title" value={cTitle} onChange={(e) => setCTitle(e.target.value)} className="cx-input text-xs" />
            <div className="grid grid-cols-2 gap-2">
              <input required placeholder="Topic" value={cTopic} onChange={(e) => setCTopic(e.target.value)} className="cx-input text-xs" />
              <select value={cLang} onChange={(e) => setCLang(e.target.value as typeof cLang)} className="cx-input text-xs">
                <option value="python">Python</option>
                <option value="java">Java</option>
                <option value="c">C</option>
                <option value="cpp">C++</option>
              </select>
            </div>
            <input required placeholder="Prompt" value={cPrompt} onChange={(e) => setCPrompt(e.target.value)} className="cx-input text-xs" />
            <textarea required rows={3} placeholder="Code snippet" value={cCode} onChange={(e) => setCCode(e.target.value)} className="cx-input font-mono text-xs" />
            <div className="grid grid-cols-2 gap-2">
              <input required placeholder="Wrong Option A" value={cOptA} onChange={(e) => setCOptA(e.target.value)} className="cx-input text-xs" />
              <input required placeholder="Correct Option B" value={cOptB} onChange={(e) => setCOptB(e.target.value)} className="cx-input text-xs" />
            </div>
            <input required placeholder="Explanation" value={cExpl} onChange={(e) => setCExpl(e.target.value)} className="cx-input text-xs" />
            <button type="submit" className="cx-btn-primary w-full text-xs">Publish Challenge</button>
          </form>

          <div className="cx-card divide-y divide-slate-200/70 lg:col-span-7 dark:divide-slate-800">
            {content.map((c) => (
              <div key={c.id} className="flex items-center justify-between gap-3 px-5 py-3.5 text-xs">
                <div>
                  <p className="font-bold text-slate-900 dark:text-white">{c.title}</p>
                  <p className="text-slate-500">{c.challenge_type} · {c.language.toUpperCase()} · {c.topic}</p>
                </div>
                <button
                  type="button"
                  onClick={async () => {
                    await adminService.deleteContent(c.id);
                    await loadAll();
                  }}
                  className="rounded-lg p-1.5 text-slate-400 hover:text-rose-500"
                  aria-label="Delete challenge"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
